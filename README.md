# SWYNEX Cloud Computing Internship — Task 3: Measure Usage and Cost

## Overview
Simulated local cost-estimation and budget-tracking workflow built from synthetic practice data (`practice-data.csv` and `data-dictionary.csv`) with no live cloud accounts, production systems, secrets, or real user data.

## Files & Workflow
- `practice-data.csv` & `data-dictionary.csv`: Supplied synthetic input (24 records across `component`, `environment`, `requests`, `storage_gb`, `unit_cost`).
- `measure_cost.py`: Computes per-row request/storage/estimated costs, compares totals against budget limits, generates `cost_worksheet.csv`, and executes validation cases `T01`–`T03`.
- `cost_worksheet.csv`: Working cost worksheet with per-record costs, environment totals, budget caps (`local`: `3000.00`, `preview`: `5000.00`, `total`: `8000.00`), and budget status.
- `validation-template.csv` & `validation-results.csv`: Expected vs. observed results and evidence for `T01` (Normal input), `T02` (Missing or empty input), and `T03` (Constraint violation).
- `test_artifacts/`: Test execution log and synthetic edge-case test CSVs.

## Cost Model & Budget Limits
- Formula: `estimated_cost = ((requests / 1000) * unit_cost) + (storage_gb * unit_cost)` in synthetic cost units.
- Baseline summary across 24 rows: `111,757` requests, `164` GB storage, `7,424.56` total estimated cost (`2,760.22` for `local` vs. `3,000.00` cap; `4,664.34` for `preview` vs. `5,000.00` cap).

## Reproduction Steps (Kali Linux Sandbox)
Run from the repository root:

    cd ~/SWYNEX-Measure-cost
    python3 measure_cost.py

## Assumptions & Limitations
- All input metrics and cost units are fictional/synthetic practice values and do not represent live provider billing rates or real cloud infrastructure.
- Missing fields or non-numeric/negative request or storage values fail validation rather than being silently imputed.
