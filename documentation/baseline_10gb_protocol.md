# Historical Baseline 10GB Experiment Protocol

## 1. Purpose and Scope

This document describes a separate historical PostgreSQL baseline
experiment using the TPC-DS workload Q3-Q10 on the 10GB database.

This experiment is documented independently from the corrected
unified multi-scale HAQO evaluation. Its measurements must not be
merged with the multi-scale results.

## 2. Experimental Configuration

| Item | Recorded configuration |
|---|---|
| Database system | PostgreSQL; exact historical version not recorded |
| Database name | tpcds_10gb |
| Database host | localhost |
| Database port | 15432 |
| Database user | postgres |
| Workload | TPC-DS Q3-Q10 |
| Dataset scale | 10GB |
| Repetitions | 3 per query |
| Execution measurement | EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) |
| Execution order | Q3 through Q10, sequentially in the script |
| Summary statistic | Median of three execution times |
| Planning-time statistic | Median of three planning times |

The original script is named:
`haqo_final_baseline_10gb_experiment.py`

The script connects to the existing `tpcds_10gb` database and
executes each query three times.

## 3. PostgreSQL Configuration

The following settings were inspected in the PostgreSQL server
during the documentation process:

| Setting | Observed value |
|---|---:|
| server_version | 15.19 (Debian 15.19-1.pgdg13+2) |
| shared_buffers | 128 MB |
| work_mem | 4 MB |
| maintenance_work_mem | 64 MB |
| effective_cache_size | 4 GB |
| max_connections | 100 |
| max_parallel_workers | 8 |
| max_parallel_workers_per_gather | 2 |

These values were queried during the later documentation process.
They are not independently verified historical snapshots from
the original experiment execution date.

## 4. Measurement Procedure

Each query is executed three times using:

`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`

During each repetition, the script obtains:
- Planning time
- Execution time
- The returned JSON execution plan

The CSV retains the following per-query information:
- The median of the three execution times
- The median of the three planning times
- All three execution times in `all_execution_times_ms`
- Actual and estimated rows from the final repetition
- The complete JSON plan from the final repetition

The three individual planning-time measurements are not stored
separately in the CSV. The saved plan is from the third and final
repetition; it is not an average or a merged plan across the
three repetitions.

## 5. Workload and Results

The experiment includes eight queries, Q3-Q10, with three
repetitions per query, giving 24 execution measurements.

The saved baseline median execution times are:

| Query | Median execution time (ms) |
|---|---:|
| Q3 | 5818.388 |
| Q4 | 9774.324 |
| Q5 | 8207.295 |
| Q6 | 13594.623 |
| Q7 | 6047.254 |
| Q8 | 2368.662 |
| Q9 | 4250.450 |
| Q10 | 493.938 |

The CSV also stores the median planning time, the three
individual execution times, cardinality information, and
one complete EXPLAIN JSON document per query.

## 6. Query Plan Availability

The result file contains eight valid JSON execution plans,
one for each query Q3-Q10.

The plans were generated using EXPLAIN ANALYZE and include
execution-plan details such as:
- Plan node types and plan hierarchy
- Estimated and actual rows
- Actual execution times at plan nodes
- Shared buffer statistics
- Temporary block statistics, where applicable

Each saved plan corresponds to the final repetition of its query.
The complete plans for the first two repetitions were not
retained in this result file.

## 7. Execution Environment Observed During Documentation

The following host and Docker information was inspected
on 7 December 2026. It describes the environment at the
time of inspection and is not confirmed as the historical
configuration at the original experiment execution time.

| Component | Observed value |
|---|---|
| Host machine | MacBook Air |
| Processor | Apple M1 |
| CPU cores | 8 (4 performance and 4 efficiency) |
| Host memory | 8 GB |
| Host operating system | macOS 26.2 |
| Container platform | Docker Desktop |
| Docker kernel | 6.12.76-linuxkit |
| CPUs reported by Docker | 8 |
| Memory reported by Docker | 3.826 GiB |

The current Docker container inspection showed no explicit
memory or CPU quota values in HostConfig. Docker stats
reported a memory limit of 3.826 GiB at the time of inspection.

These current observations must not be interpreted as proof
of the exact resource allocation during the historical run.

## 8. Reproducibility Limitations

The available script and result file do not establish all
historical runtime conditions.

In particular:
- The original result file does not preserve all three
  EXPLAIN JSON plans for each query.
- Cache clearing was not documented in the inspected script.
- Concurrent workload and background system load at execution
  time are not established by the available artifacts.
- Historical Docker resource allocation is not independently
  verified.
- Failed-run inventory and historical machine load are not
  established by this result file.
- The PostgreSQL settings recorded in Section 3 were inspected
  during later documentation, not captured as a timestamped
  configuration snapshot during the original run.

The experiment should therefore be described using the
measurements and configuration details that are directly
supported by the retained artifacts.

## 9. Artifact

The retained result file is:

`results/baseline_10gb/haqo_final_baseline_10gb_results.csv`

It contains eight query records and the associated baseline
measurements and saved JSON plans.

The original local script contains a hard-coded database
password. It is not included in this package. A sanitized
reproduction script must be prepared separately before
claiming that the original baseline experiment can be
re-executed directly from this repository.

## 10. Relationship to Other HAQO Experiments

This historical baseline experiment is separate from:

- The corrected unified multi-scale evaluation at 1GB, 5GB,
  and 10GB.
- The historical 10GB hybrid feature-based action-ranking
  workflow.
- The 30-query EXPLAIN JSON archive whose generating script
  has not yet been established.

No results or query plans from these separate workflows
are treated as artifacts of this baseline experiment.
