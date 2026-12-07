# HAQO Reproducibility Package

## 1. Experiment Overview

This package contains the Python script and result files for the
corrected unified multi-scale HAQO evaluation.

The experiment evaluates a fixed HAQO policy against the PostgreSQL
baseline using the TPC-DS workload Q3-Q10 at three database scales:
1GB, 5GB, and 10GB.

## 2. Experimental Configuration

- Database system: PostgreSQL 15
- Workload: TPC-DS Q3-Q10
- Dataset scales: 1GB, 5GB, and 10GB
- Repetitions: 3 per query and condition
- Execution: Docker container with psql local socket
- Sessions: Read-only
- Measurement: EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
- Random seed: 20261129
- Cache policy: No explicit cache clearing; execution order randomized
  within each repetition.

## 3. Package Structure

- scripts/: Corrected multi-scale experiment script.
- results/: Raw run-by-run measurements and summary results.
- decisions/: Fixed HAQO decisions used in the experiment.

## 4. Measurement Completeness

The raw CSV contains 144 successful measurements:
- 48 measurements for 1GB.
- 48 measurements for 5GB.
- 48 measurements for 10GB.

Each scale includes 24 baseline and 24 HAQO measurements.

## 5. Aggregate Results

Improvement is calculated from the sum of per-query median execution
times at each scale.

| Dataset | Baseline (ms) | HAQO (ms) | Improvement |
|---------|---------------|-----------|-------------|
| 1GB     | 2547.017      | 2864.059  | -12.448%    |
| 5GB     | 18447.998     | 18479.578 | -0.171%     |
| 10GB    | 52262.073     | 49161.368 | 5.933%      |

Negative values indicate that HAQO was slower than the baseline.

## 6. Important Reproducibility Notes

- The same fixed HAQO decisions were evaluated at all three scales.
- The policy was not independently retrained for each dataset scale.
- Execution order was randomized using a fixed seed, but was not
  perfectly balanced in every scale.
- PostgreSQL and operating-system caches were not explicitly cleared.
- Actual join methods were extracted from EXPLAIN JSON during execution
  and recorded in the raw CSV.
- The raw CSV does not contain the complete EXPLAIN JSON documents
  for all 144 measurements.
- The experiment used three repetitions per condition.

## 7. Files

### Script
scripts/haqo_unified_multiscale_controlled_corrected.py

### Raw results
results/haqo_unified_multiscale_corrected_raw_20261129_022717.csv

### Summary results
results/haqo_unified_multiscale_corrected_summary_20261129_022717.csv

### Fixed HAQO decisions
decisions/haqo_final_hybrid_results.csv

## 8. Scope

This package documents the corrected unified multi-scale evaluation.
It does not claim that the results establish improvement for every
query or every dataset scale.

## 9. Reproduction Instructions

### Prerequisites

- Python 3.
- Docker running.
- An existing PostgreSQL Docker container named `haqo-postgres`.
- PostgreSQL databases: `tpcds_1gb`, `tpcds_5gb`, and `tpcds_10gb`.
- The required TPC-DS tables populated in each database.
- The `psql` client available inside the PostgreSQL container.

### Running the Experiment

From the repository root, execute:

```bash
python3 scripts/haqo_unified_multiscale_controlled_corrected.py
```

The experiment uses three repetitions per query and condition.
Existing result files are not overwritten.

## 10. Historical 10GB Hybrid Learning Outputs

This directory contains the historical outputs associated with
the 10GB hybrid feature-based action-ranking workflow.

Directory:
`results/legacy_10gb/`

### Files

| File | Description |
|---|---|
| `haqo_hybrid_training_history_10gb_corrected.csv` | Records query IDs, hybrid states, evaluated actions, baseline execution times, action execution times, observed rewards, and aggregated Q-values. |
| `haqo_hybrid_q_table_10gb_corrected.csv` | Stores the aggregated value for each observed state-action pair. |
| `haqo_hybrid_learned_policy_10gb_corrected.csv` | Stores the action with the highest aggregated value for each observed state. |
| `haqo_leave_one_query_out_results.csv` | Retrospective leave-one-query-out analysis of the historical 10GB action-ranking records. |

### Value Estimation Method

The historical implementation calculates the reward as:

`(baseline_execution_time - action_execution_time) / baseline_execution_time`

For each state-action pair, the stored value is the arithmetic mean
of the observed rewards:

`Q(S,A) = sum of observed rewards / number of observations`

The policy selects the action with the highest estimated value
among the actions recorded for each observed state.

Although the implementation defines an alpha parameter, the
value aggregation shown in this workflow uses the arithmetic mean
of observed rewards rather than a conventional temporal-difference
Q-learning update.

Accordingly, this implementation is described as empirical
state-action value estimation and action ranking.

### Scope and Limitations

- These files document a historical 10GB workflow.
- They are separate from the corrected unified multi-scale
  evaluation reported in Sections 4–9.
- The training history contains 16 action-evaluation records.
- The Q-table contains 12 state-action entries.
- The learned policy contains 6 observed states.
- The policy describes decisions for observed states only;
  it does not establish generalization to unseen states.
- A retrospective leave-one-query-out (LOQO) analysis is
  provided in `scripts/haqo_leave_one_query_out_analysis.py`,
  with its output in
  `results/legacy_10gb/haqo_leave_one_query_out_results.csv`.
- The LOQO analysis holds out one query at a time and estimates
  action values using records from the other queries with the
  same observed state.
- Of the eight held-out queries, three had states represented
  in the remaining records and five had unseen states.
- For the five unseen-state folds, the analysis used
  PostgreSQL Baseline as an analysis-only fallback. This
  fallback is not implemented in the original HAQO policy.
- Mean held-out test reward was 0.0. Mean regret relative to
  the best observed candidate reward was 0.022571.
- This is a retrospective analysis of sparse historical records,
  with one recorded evaluation per query-action entry. It is
  not an independently executed database test, a conventional
  pre-defined training/test experiment, or evidence of
  generalization to unseen states.
- The associated generation script and original database
  inputs must be reviewed separately before claiming that
  this historical workflow can be independently reproduced.

## 11. SQL Workload

The exact SQL statements used in the corrected unified
multi-scale experiment are provided separately:

`sql/Q3_to_Q10/`

The directory contains Q3 through Q10, extracted directly
from the unified experiment script.

## 12. Generated Feature Files

The package includes the following 10GB feature snapshots:

- Structural: `features/structural/`
- Semantic: `features/semantic/`
- Fused: `features/fused/`

Each feature file contains eight records corresponding
to Q3-Q10.

Shared structural and semantic fields were checked for
consistency between the respective feature files.

These snapshots are documented separately from the
unified multi-scale run-by-run measurements.

## 13. Reproducibility Protocol

Detailed experimental procedures, candidate planner
settings, feature provenance, measurement limitations,
historical learning artifacts, and training/test scope
are documented in:

`documentation/reproducibility_protocol.md`

## 14. Query Plan Availability

The experiment executed EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
and extracted actual join-method information.

Complete EXPLAIN JSON documents for all 144 measurements
were not retained in the current package.

This limitation is explicitly documented in the
reproducibility protocol.

## 15. Historical Baseline-Only 10GB Experiment

A separate historical PostgreSQL baseline experiment was conducted
using the TPC-DS Q3-Q10 workload on the `tpcds_10gb` database.

This experiment is documented independently and must not be
combined with the corrected unified multi-scale HAQO evaluation.

**Available artifacts:**

- Results CSV:
  `results/baseline_10gb/haqo_final_baseline_10gb_results.csv`
- Experimental protocol:
  `documentation/baseline_10gb_protocol.md`

The CSV contains three execution-time measurements per query,
the median execution and planning times, and one complete
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) plan per query.

Each saved JSON plan corresponds to the final repetition.
The first two repetition plans were not retained.

The original experiment script is not included because it
contains a hard-coded database credential. A sanitized script
is required before this historical experiment can be reproduced
directly from the repository.

The historical baseline results are provided as a separate
reference artifact. They are not part of the corrected
multi-scale aggregate results reported in this README.
