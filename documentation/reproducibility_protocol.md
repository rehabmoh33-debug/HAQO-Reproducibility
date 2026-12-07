# HAQO Reproducibility Protocol

## 1. Purpose

This document describes the experimental configuration,
measurement procedure, data artifacts, and reproducibility
limitations of the corrected unified multi-scale HAQO evaluation.

## 2. Experimental Design

The unified evaluation compares a fixed HAQO policy against
the PostgreSQL baseline using the TPC-DS workload Q3-Q10.

Database scales:
- 1GB
- 5GB
- 10GB

Database system: PostgreSQL 15
Execution environment: Docker container
Container name: haqo-postgres
Database user: postgres
Repetitions: 3 per query and condition
Execution mode: Read-only

## 3. Workload and SQL

The workload contains eight queries: Q3, Q4, Q5, Q6,
Q7, Q8, Q9, and Q10.

The SQL files in sql/Q3_to_Q10/ were extracted directly
from the QUERIES dictionary of the unified experiment script.

No manual rewriting of the extracted SQL was performed.

## 4. Candidate Plan Settings

The experiment defines the following candidate settings:

| Candidate | PostgreSQL settings |
|---|---|
| PostgreSQL Baseline | Default session planner settings |
| Hash Join | enable_hashjoin=on; enable_nestloop=off; enable_mergejoin=off |
| Nested Loop | enable_hashjoin=off; enable_nestloop=on; enable_mergejoin=off |
| High work_mem | work_mem=256MB |

The execution script validates supported settings and
uses default_transaction_read_only=on.

These settings encourage planner choices; they do not
independently prove that every candidate produces a
different physical plan for every query.

## 5. Measurement Procedure

Query execution is measured using:

EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)

The script extracts:
- Planning time
- Execution time
- Actual join node types

The execution order is randomized within each repetition
using random seed 20261129.

PostgreSQL and operating-system caches are not explicitly
cleared between executions.

The raw CSV records successful measurements and
execution metadata.

## 6. Measurement Completeness

The unified raw CSV contains 144 successful measurements:

- 48 measurements for 1GB.
- 48 measurements for 5GB.
- 48 measurements for 10GB.

Each scale contains 24 baseline and 24 HAQO measurements.

Each query and condition has three repetitions.

Q6 contains no Join operation. Its actual_join_methods
value is recorded as None for all 18 Q6 measurements
across the three scales. These are successful executions,
not missing measurements.

## 7. Experimental Results

Aggregate improvement is calculated from the sum of
per-query median execution times at each scale.

| Dataset | Baseline (ms) | HAQO (ms) | Improvement |
|---|---:|---:|---:|
| 1GB | 2547.017 | 2864.059 | -12.448% |
| 5GB | 18447.998 | 18479.578 | -0.171% |
| 10GB | 52262.073 | 49161.368 | 5.933% |

Negative improvement indicates that HAQO was slower
than the PostgreSQL baseline.

## 8. Generated Feature Artifacts

The package includes three feature snapshots associated
with the 10GB HAQO feature workflow:

- features/structural/haqo_query_features_10gb.csv
- features/semantic/haqo_semantic_features_final_10gb.csv
- features/fused/haqo_fused_features_10gb.csv

Each file contains eight query records covering Q3-Q10.

Structural and fused feature values were checked for
consistency across shared fields.

Semantic and fused feature values were also checked
for consistency across shared semantic fields.

These feature snapshots are documented separately from
the unified multi-scale run-by-run measurements.
They are not claimed to be independently regenerated
for every scale or every execution repetition.

## 9. EXPLAIN JSON Availability

The experiment executes EXPLAIN in JSON format and
extracts actual join node types during execution.

However, the complete EXPLAIN JSON documents for all
144 measurements were not persisted in the current
reproducibility package.

Consequently, the raw CSV provides recorded execution
measurements and extracted join-method information,
but does not provide the complete original plan trees
for independent inspection.

## 10. Historical Learning Artifacts

The directory results/legacy_10gb/ contains historical
outputs from a separate 10GB hybrid feature-based
action-ranking workflow.

These include:
- Training history
- Q-table
- Learned policy

The historical workflow contains 16 action-evaluation
records, 12 state-action entries, and six observed states.

Its value estimation uses the arithmetic mean of observed
rewards for each state-action pair.

It is described as empirical state-action value estimation
and action ranking, not conventional temporal-difference
Q-learning.

The historical workflow is separate from the corrected
unified multi-scale fixed-policy evaluation.

## 11. Training and Test Split

The corrected unified multi-scale evaluation applies
a fixed HAQO policy across the three database scales.
It does not independently retrain the policy for each
scale. It was not designed as a separate training/test
generalization experiment.

A retrospective Leave-One-Query-Out (LOQO) analysis
was subsequently conducted on the 16 historical
10GB action-evaluation records. In each fold, one
query was held out, and action values were estimated
from records belonging to the other queries that had
the same observed hybrid state.

Across the eight held-out queries:
- Three held-out queries had a state represented in
  the remaining query records.
- Five held-out queries had a state not represented
  in the remaining records.
- For these five unseen-state folds, the retrospective
  analysis selected PostgreSQL Baseline as an
  analysis-only fallback.
- The original HAQO implementation does not provide
  this fallback; its action-selection code raises an
  error when no learned values are available for a state.
- Mean held-out test reward was 0.0.
- Mean regret relative to the best observed candidate
  reward was 0.022571.

The regret measure compares the selected action with
the best reward observed among the candidate actions
recorded for that held-out query (including baseline
reward 0.0). It is not a global oracle measurement.

The LOQO analysis is retrospective and uses the
available historical records; it does not rerun database
queries. Each query-action entry has a single recorded
evaluation. Therefore, it should not be interpreted
as an independently executed training/test experiment,
or as evidence of generalization to unseen states.

The analysis script is:
`scripts/haqo_leave_one_query_out_analysis.py`

The output is:
`results/legacy_10gb/haqo_leave_one_query_out_results.csv`

The historical policy itself remains limited to
observed states. No generalization capability for
unseen states is claimed.

## 12. Code Version

The unified experiment script was present in the repository
at the following documented Git commit:

667c013c8d06dbaf883dc9c581eb7257d3a4766c

Commit subject:
Document historical 10GB hybrid learning outputs

This commit identifies the documented script revision.
Subsequent package additions and documentation changes
must be identified by their own Git commit.

## 13. Reproducibility Scope and Limitations

Reproduction requires:
- Python 3
- Docker
- PostgreSQL 15 container named haqo-postgres
- Populated TPC-DS databases at 1GB, 5GB, and 10GB
- The SQL and decision files included in this package

The experiment does not explicitly clear caches.
Execution order is randomized but not perfectly balanced
in every scale.

The package preserves the available run-by-run measurements,
summary results, fixed decisions, SQL workload, and feature
snapshots.

It does not claim to preserve complete EXPLAIN JSON
documents for all runs or to establish independent
training/test generalization.
