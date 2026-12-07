#!/usr/bin/env python3
"""
Corrected unified controlled multi-scale HAQO experiment.

- Runs Q3-Q10 on TPC-DS 1GB, 5GB, and 10GB.
- Measures PostgreSQL Baseline and the fixed HAQO action separately.
- Uses randomized within-repetition order to reduce systematic
  baseline-first/cache-warming bias (does not clear PostgreSQL/OS caches).
- Records actual Join node types from EXPLAIN JSON.
- Uses explicit planner settings for Hash Join and Nested Loop candidates.
- Uses deterministic tie-breaking in Q7 before LIMIT.
- Keeps all sessions read-only and writes new timestamped CSV files only.
"""

import csv
import json
import random
import statistics
import subprocess
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DECISIONS_FILE = PROJECT_DIR / "decisions" / "haqo_final_hybrid_results.csv"
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
DOCKER_CONTAINER = "haqo-postgres"
DB_USER = "postgres"
DATABASES = {
    "1GB": "tpcds_1gb",
    "5GB": "tpcds_5gb",
    "10GB": "tpcds_10gb",
}
REPETITIONS = 3
RANDOM_SEED = 20261129

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
RAW_FILE = RESULTS_DIR / f"haqo_unified_multiscale_corrected_raw_{RUN_ID}.csv"
SUMMARY_FILE = RESULTS_DIR / f"haqo_unified_multiscale_corrected_summary_{RUN_ID}.csv"

RAW_FIELDS = [
    "run_id", "dataset_size", "database", "query_id", "phase",
    "action", "repetition", "pair_order", "status", "planning_time_ms",
    "execution_time_ms", "actual_join_methods", "error",
]

SUMMARY_FIELDS = [
    "run_id", "dataset_size", "database", "query_id",
    "final_haqo_action", "baseline_runs", "haqo_runs",
    "baseline_mean_ms", "baseline_sd_ms", "baseline_median_ms",
    "haqo_mean_ms", "haqo_sd_ms", "haqo_median_ms",
    "baseline_join_methods", "haqo_join_methods",
    "improvement_percentage", "haqo_measurement_phase",
]

QUERIES = {
    "Q3": """
SELECT
    d.d_year,
    i.i_category,
    SUM(cs.cs_sales_price) AS total_sales
FROM catalog_sales cs
JOIN date_dim d
    ON cs.cs_sold_date_sk = d.d_date_sk
JOIN item i
    ON cs.cs_item_sk = i.i_item_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, i.i_category
ORDER BY total_sales DESC;
""",
    "Q4": """
SELECT
    d.d_year,
    s.s_store_name,
    SUM(ss.ss_net_paid) AS total_sales
FROM store_sales ss
JOIN date_dim d
    ON ss.ss_sold_date_sk = d.d_date_sk
JOIN store s
    ON ss.ss_store_sk = s.s_store_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, s.s_store_name
ORDER BY total_sales DESC;
""",
    "Q5": """
SELECT
    d.d_year,
    c.c_birth_country,
    SUM(cs.cs_sales_price) AS total_sales
FROM catalog_sales cs
JOIN date_dim d
    ON cs.cs_sold_date_sk = d.d_date_sk
JOIN customer c
    ON cs.cs_bill_customer_sk = c.c_customer_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, c.c_birth_country
ORDER BY total_sales DESC;
""",
    "Q6": """
SELECT
    inv_item_sk,
    SUM(inv_quantity_on_hand) AS total_quantity
FROM inventory
WHERE inv_quantity_on_hand > 50
GROUP BY inv_item_sk
ORDER BY total_quantity DESC;
""",
    "Q7": """
SELECT
    i.i_item_sk,
    i.i_item_id,
    inv.inv_quantity_on_hand
FROM inventory inv
JOIN item i
    ON inv.inv_item_sk = i.i_item_sk
WHERE inv.inv_quantity_on_hand < 10
ORDER BY
    inv.inv_quantity_on_hand ASC,
    inv.inv_date_sk ASC,
    inv.inv_item_sk ASC,
    inv.inv_warehouse_sk ASC
LIMIT 1000;
""",
    "Q8": """
SELECT
    d.d_year,
    w.web_name,
    SUM(ws.ws_net_paid) AS total_revenue
FROM web_sales ws
JOIN date_dim d
    ON ws.ws_sold_date_sk = d.d_date_sk
JOIN web_site w
    ON ws.ws_web_site_sk = w.web_site_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, w.web_name
ORDER BY total_revenue DESC;
""",
    "Q9": """
SELECT
    d.d_year,
    p.p_promo_name,
    SUM(cs.cs_sales_price) AS total_sales
FROM catalog_sales cs
JOIN date_dim d
    ON cs.cs_sold_date_sk = d.d_date_sk
JOIN promotion p
    ON cs.cs_promo_sk = p.p_promo_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, p.p_promo_name
ORDER BY total_sales DESC;
""",
    "Q10": """
SELECT
    d.d_year,
    r.r_reason_desc,
    SUM(sr.sr_return_amt) AS total_return
FROM store_returns sr
JOIN date_dim d
    ON sr.sr_returned_date_sk = d.d_date_sk
JOIN reason r
    ON sr.sr_reason_sk = r.r_reason_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, r.r_reason_desc
ORDER BY total_return DESC;
""",
}

CANDIDATE_SETTINGS = {
    "PostgreSQL Baseline": {},
    # Encourage Hash Join by discouraging the two alternative join methods.
    "Hash Join": {
        "enable_hashjoin": "on",
        "enable_nestloop": "off",
        "enable_mergejoin": "off",
    },
    # Encourage Nested Loop by discouraging Hash Join and Merge Join.
    "Nested Loop": {
        "enable_hashjoin": "off",
        "enable_nestloop": "on",
        "enable_mergejoin": "off",
    },
    "High work_mem": {
        "work_mem": "256MB",
    },
}


def load_final_actions(path):
    if not path.exists():
        raise FileNotFoundError(
            f"Missing decisions file: {path}\n"
            "Place haqo_final_hybrid_results.csv in the package decisions/ folder."
        )

    actions = {}
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {"query_id", "final_haqo_action"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Decision CSV must contain query_id and final_haqo_action."
            )
        for row in reader:
            qid = row["query_id"].strip()
            action = row["final_haqo_action"].strip()
            if qid in QUERIES:
                if qid in actions:
                    raise ValueError(f"Duplicate decision for {qid}.")
                actions[qid] = action

    if set(actions) != set(QUERIES):
        raise ValueError(
            "Decision coverage mismatch. "
            f"Missing={sorted(set(QUERIES)-set(actions))}; "
            f"extra={sorted(set(actions)-set(QUERIES))}"
        )

    unsupported = {
        q: a for q, a in actions.items()
        if a not in CANDIDATE_SETTINGS
    }
    if unsupported:
        raise ValueError(f"Unsupported HAQO decisions: {unsupported}")
    return actions


def run_psql(database, sql, settings=None):
    pgoptions = ["-c", "default_transaction_read_only=on"]
    allowed = {
        "enable_hashjoin", "enable_nestloop", "enable_mergejoin", "work_mem"
    }
    for parameter, value in (settings or {}).items():
        if parameter not in allowed:
            raise ValueError(f"Unexpected PostgreSQL setting: {parameter}")
        pgoptions.extend(["-c", f"{parameter}={value}"])

    command = [
        "docker", "exec", "-e", "PGOPTIONS=" + " ".join(pgoptions),
        DOCKER_CONTAINER,
        "psql", "-X", "-q", "-A", "-t",
        "-v", "ON_ERROR_STOP=1",
        "-U", DB_USER, "-d", database,
        "-c", sql,
    ]
    completed = subprocess.run(
        command, capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"psql failed for {database}: {detail}")
    return completed.stdout.strip()


def extract_join_methods(plan_node):
    methods = []

    def walk(node):
        node_type = node.get("Node Type", "")
        if "Join" in node_type or node_type == "Nested Loop":
            if node_type not in methods:
                methods.append(node_type)
        for child in node.get("Plans", []):
            walk(child)

    walk(plan_node)
    return methods


def execute_query(database, sql, settings):
    explain_sql = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql
    output = run_psql(database, explain_sql, settings=settings)
    result = json.loads(output)
    plan = result[0]
    join_methods = extract_join_methods(plan["Plan"])
    return (
        float(plan.get("Planning Time", 0.0)),
        float(plan["Execution Time"]),
        join_methods,
    )


def append_raw(path, row):
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RAW_FIELDS)
        writer.writerow(row)
        f.flush()


def measure_one(
    database, size_label, query_id, sql, action, phase,
    repetition, pair_order, raw_path
):
    settings = CANDIDATE_SETTINGS[action]
    try:
        planning_ms, execution_ms, join_methods = execute_query(
            database, sql, settings
        )
        append_raw(raw_path, {
            "run_id": RUN_ID,
            "dataset_size": size_label,
            "database": database,
            "query_id": query_id,
            "phase": phase,
            "action": action,
            "repetition": repetition,
            "pair_order": pair_order,
            "status": "SUCCESS",
            "planning_time_ms": round(planning_ms, 3),
            "execution_time_ms": round(execution_ms, 3),
            "actual_join_methods": ";".join(join_methods) if join_methods else "None",
            "error": "",
        })
        print(
            f"    {phase} | {action} | run {repetition}: "
            f"{execution_ms:.3f} ms | joins={join_methods}",
            flush=True,
        )
        return {
            "planning_time": planning_ms,
            "time": execution_ms,
            "join_methods": join_methods,
        }
    except Exception as exc:
        append_raw(raw_path, {
            "run_id": RUN_ID,
            "dataset_size": size_label,
            "database": database,
            "query_id": query_id,
            "phase": phase,
            "action": action,
            "repetition": repetition,
            "pair_order": pair_order,
            "status": "ERROR",
            "planning_time_ms": "",
            "execution_time_ms": "",
            "actual_join_methods": "",
            "error": f"{type(exc).__name__}: {exc}",
        })
        raise RuntimeError(
            f"Stopped at {size_label}/{query_id}/{phase}/run {repetition}. "
            f"Completed raw rows remain saved. "
            f"Cause: {type(exc).__name__}: {exc}"
        ) from exc


def summarize_measurements(records):
    times = [record["time"] for record in records]
    methods = sorted({
        method
        for record in records
        for method in record["join_methods"]
    })
    return {
        "times": times,
        "mean": statistics.mean(times),
        "sd": statistics.stdev(times) if len(times) > 1 else 0.0,
        "median": statistics.median(times),
        "join_methods": methods,
    }


def preflight(database):
    print(f"\nPreflight: {database}", flush=True)
    current_db = run_psql(database, "SELECT current_database();")
    version = run_psql(database, "SELECT version();")
    db_size = run_psql(
        database,
        "SELECT pg_size_pretty(pg_database_size(current_database()));"
    )
    table_output = run_psql(
        database,
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema='public' ORDER BY table_name;"
    )
    tables = set(table_output.splitlines())
    required = {
        "catalog_sales", "date_dim", "item", "store_sales", "store",
        "customer", "inventory", "web_sales", "web_site",
        "promotion", "store_returns", "reason",
    }
    missing = sorted(required - tables)
    if missing:
        raise RuntimeError(
            f"{database}: missing required tables: {', '.join(missing)}"
        )

    planning_ms, execution_ms, _ = execute_query(
        database, "SELECT 1;", {}
    )
    print(f"Database: {current_db}", flush=True)
    print(f"PostgreSQL: {version}", flush=True)
    print(f"Physical DB size: {db_size}", flush=True)
    print(
        f"Read-only EXPLAIN test: OK "
        f"(planning {planning_ms:.3f} ms; execution {execution_ms:.3f} ms)",
        flush=True,
    )


def main():
    print("\nCORRECTED UNIFIED HAQO MULTI-SCALE EXPERIMENT", flush=True)
    print("=" * 72, flush=True)
    print("Scales:", DATABASES, flush=True)
    print("Queries:", ", ".join(QUERIES), flush=True)
    print("Repetitions:", REPETITIONS, flush=True)
    print("Connection: docker exec + psql local socket for ALL scales", flush=True)
    print("Database sessions: forced read-only", flush=True)
    print("Pair order: randomized per repetition with fixed seed", flush=True)
    print("Cache policy: no cache clearing; randomized pair order", flush=True)

    actions = load_final_actions(DECISIONS_FILE)
    print("\nFixed HAQO decisions:", flush=True)
    for qid in QUERIES:
        print(f"  {qid}: {actions[qid]}", flush=True)

    for size_label, database in DATABASES.items():
        preflight(database)

    with RAW_FILE.open("x", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=RAW_FIELDS).writeheader()

    rng = random.Random(RANDOM_SEED)
    summary_rows = []

    for size_label, database in DATABASES.items():
        print("\n" + "=" * 72, flush=True)
        print(f"START SCALE {size_label}: {database}", flush=True)
        print("=" * 72, flush=True)

        for query_id, sql in QUERIES.items():
            action = actions[query_id]
            print(
                f"\n{size_label} | {query_id} | fixed HAQO action: {action}",
                flush=True,
            )

            baseline_records = []
            haqo_records = []

            for repetition in range(1, REPETITIONS + 1):
                pair = [
                    ("Baseline", "PostgreSQL Baseline"),
                    ("HAQO", action),
                ]
                rng.shuffle(pair)
                pair_order = " -> ".join(phase for phase, _ in pair)

                for phase, selected_action in pair:
                    record = measure_one(
                        database, size_label, query_id, sql,
                        selected_action, phase, repetition,
                        pair_order, RAW_FILE,
                    )
                    if phase == "Baseline":
                        baseline_records.append(record)
                    else:
                        haqo_records.append(record)

            baseline = summarize_measurements(baseline_records)
            haqo = summarize_measurements(haqo_records)

            improvement = (
                (baseline["median"] - haqo["median"])
                / baseline["median"] * 100
            ) if baseline["median"] else 0.0

            hybrid_phase = (
                "HAQO_Baseline_Independently_Measured"
                if action == "PostgreSQL Baseline"
                else "HAQO"
            )

            summary_rows.append({
                "run_id": RUN_ID,
                "dataset_size": size_label,
                "database": database,
                "query_id": query_id,
                "final_haqo_action": action,
                "baseline_runs": len(baseline["times"]),
                "haqo_runs": len(haqo["times"]),
                "baseline_mean_ms": round(baseline["mean"], 3),
                "baseline_sd_ms": round(baseline["sd"], 3),
                "baseline_median_ms": round(baseline["median"], 3),
                "haqo_mean_ms": round(haqo["mean"], 3),
                "haqo_sd_ms": round(haqo["sd"], 3),
                "haqo_median_ms": round(haqo["median"], 3),
                "baseline_join_methods": ";".join(baseline["join_methods"]),
                "haqo_join_methods": ";".join(haqo["join_methods"]),
                "improvement_percentage": round(improvement, 3),
                "haqo_measurement_phase": hybrid_phase,
            })

            print(
                f"Result {size_label}/{query_id}: "
                f"baseline median={baseline['median']:.3f} ms "
                f"(mean={baseline['mean']:.3f}, SD={baseline['sd']:.3f}) | "
                f"HAQO median={haqo['median']:.3f} ms "
                f"(mean={haqo['mean']:.3f}, SD={haqo['sd']:.3f}) | "
                f"improvement={improvement:.3f}%",
                flush=True,
            )

        scale_rows = [
            row for row in summary_rows
            if row["dataset_size"] == size_label
        ]
        baseline_total = sum(r["baseline_median_ms"] for r in scale_rows)
        haqo_total = sum(r["haqo_median_ms"] for r in scale_rows)
        total_improvement = (
            (baseline_total - haqo_total) / baseline_total * 100
        ) if baseline_total else 0.0

        summary_rows.append({
            "run_id": RUN_ID,
            "dataset_size": size_label,
            "database": database,
            "query_id": "TOTAL",
            "final_haqo_action": "Fixed HAQO decisions",
            "baseline_runs": "",
            "haqo_runs": "",
            "baseline_mean_ms": "",
            "baseline_sd_ms": "",
            "baseline_median_ms": round(baseline_total, 3),
            "haqo_mean_ms": "",
            "haqo_sd_ms": "",
            "haqo_median_ms": round(haqo_total, 3),
            "baseline_join_methods": "",
            "haqo_join_methods": "",
            "improvement_percentage": round(total_improvement, 3),
            "haqo_measurement_phase": "Sum of per-query medians",
        })
        print(
            f"\nSCALE TOTAL {size_label}: "
            f"baseline={baseline_total:.3f} ms | "
            f"HAQO={haqo_total:.3f} ms | "
            f"improvement={total_improvement:.3f}%",
            flush=True,
        )

    with SUMMARY_FILE.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\nEXPERIMENT COMPLETED SUCCESSFULLY", flush=True)
    print("Raw results:", RAW_FILE, flush=True)
    print("Summary results:", SUMMARY_FILE, flush=True)
    print(
        "Expected raw measurements: 144 successful rows "
        "(48 per scale), assuming all measurements execute successfully.",
        flush=True,
    )


if __name__ == "__main__":
    main()
