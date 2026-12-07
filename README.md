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
