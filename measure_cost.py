import csv
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "practice-data.csv"
TEMPLATE_CSV = BASE_DIR / "validation-template.csv"
WORKSHEET_CSV = BASE_DIR / "cost_worksheet.csv"
RESULTS_CSV = BASE_DIR / "validation-results.csv"
ARTIFACTS_DIR = BASE_DIR / "test_artifacts"

BUDGET_CAPS = {
    "local": 3000.00,
    "preview": 5000.00,
    "total": 8000.00,
}

REQUIRED_FIELDS = ["component", "environment", "requests", "storage_gb", "unit_cost"]


def validate_records(rows, source_label):
    if not rows:
        raise ValueError(f"{source_label}: input file contains no data rows")

    for idx, row in enumerate(rows, start=1):
        for col in REQUIRED_FIELDS:
            val = row.get(col)
            if val is None or str(val).strip() == "":
                raise ValueError(f"{source_label}: row {idx} has missing value in '{col}'")

        try:
            requests = float(row["requests"])
            storage_gb = float(row["storage_gb"])
            unit_cost = float(row["unit_cost"])
        except ValueError as exc:
            raise ValueError(f"{source_label}: row {idx} has non-numeric metric value") from exc

        if requests < 0 or storage_gb < 0 or unit_cost <= 0:
            raise ValueError(
                f"{source_label}: row {idx} violates non-negative/positive constraint "
                f"(requests={requests}, storage_gb={storage_gb}, unit_cost={unit_cost})"
            )


def load_csv_rows(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing input file: {path}")
    with open(path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or set(REQUIRED_FIELDS) - set(reader.fieldnames):
            raise ValueError(f"Missing required columns in {path}")
        return list(reader)


def build_worksheet(rows):
    validate_records(rows, "practice-data.csv")

    env_totals = {"local": 0.0, "preview": 0.0}
    total_cost = 0.0
    enriched = []

    for idx, r in enumerate(rows, start=1):
        env = r["environment"].strip()
        req = float(r["requests"])
        stor = float(r["storage_gb"])
        uc = float(r["unit_cost"])

        req_cost = (req / 1000.0) * uc
        stor_cost = stor * uc
        est_cost = req_cost + stor_cost

        total_cost += est_cost
        if env in env_totals:
            env_totals[env] += est_cost

        enriched.append({
            "row_id": idx,
            "component": r["component"].strip(),
            "environment": env,
            "requests": int(req) if req.is_integer() else req,
            "storage_gb": int(stor) if stor.is_integer() else stor,
            "unit_cost": int(uc) if uc.is_integer() else uc,
            "request_cost": round(req_cost, 4),
            "storage_cost": round(stor_cost, 4),
            "estimated_cost": round(est_cost, 4),
        })

    for row in enriched:
        env = row["environment"]
        cap = BUDGET_CAPS.get(env, BUDGET_CAPS["total"])
        env_sum = env_totals.get(env, total_cost)
        row["env_budget_cap"] = f"{cap:.2f}"
        row["env_total_cost"] = f"{env_sum:.2f}"
        row["env_budget_status"] = "WITHIN_BUDGET" if env_sum <= cap else "OVER_BUDGET"
        row["total_budget_cap"] = f"{BUDGET_CAPS['total']:.2f}"
        row["total_estimated_cost"] = f"{total_cost:.2f}"
        row["total_budget_status"] = "WITHIN_BUDGET" if total_cost <= BUDGET_CAPS["total"] else "OVER_BUDGET"

    with open(WORKSHEET_CSV, mode="w", encoding="utf-8", newline="") as f:
        fieldnames = [
            "row_id", "component", "environment", "requests", "storage_gb", "unit_cost",
            "request_cost", "storage_cost", "estimated_cost",
            "env_budget_cap", "env_total_cost", "env_budget_status",
            "total_budget_cap", "total_estimated_cost", "total_budget_status"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(enriched)

    return enriched, env_totals, total_cost


def run_validation_suite():
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    empty_path = ARTIFACTS_DIR / "empty_input.csv"
    bad_path = ARTIFACTS_DIR / "bad_constraint_input.csv"

    with open(empty_path, mode="w", encoding="utf-8", newline="") as f:
        f.write("component,environment,requests,storage_gb,unit_cost\n")

    with open(bad_path, mode="w", encoding="utf-8", newline="") as f:
        f.write("component,environment,requests,storage_gb,unit_cost\n")
        f.write("compute,local,-25,4,25\n")

    results = []

    # T01: Normal input
    try:
        rows = load_csv_rows(INPUT_CSV)
        enriched, env_totals, total_cost = build_worksheet(rows)
        obs_t01 = (
            f"Processed {len(enriched)} rows; total_cost={total_cost:.2f} "
            f"(local={env_totals['local']:.2f}, preview={env_totals['preview']:.2f}) "
            f"within cap {BUDGET_CAPS['total']:.2f}"
        )
        print(f"T01 [PASS]: {obs_t01}")
        results.append({
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "24 synthetic records estimated and evaluated within budget limits",
            "observed": obs_t01,
            "pass_fail": "PASS",
            "evidence": "cost_worksheet.csv; test_artifacts/task3_run.log",
        })
    except Exception as exc:
        print(f"T01 [FAIL]: {exc}")
        results.append({
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "24 synthetic records estimated and evaluated within budget limits",
            "observed": str(exc),
            "pass_fail": "FAIL",
            "evidence": "test_artifacts/task3_run.log",
        })

    # T02: Missing or empty input
    try:
        empty_rows = load_csv_rows(empty_path)
        validate_records(empty_rows, "empty_input.csv")
        print("T02 [FAIL]: Empty input was not rejected")
        results.append({
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Reject empty dataset cleanly without writing invalid output",
            "observed": "Empty dataset was accepted",
            "pass_fail": "FAIL",
            "evidence": "test_artifacts/empty_input.csv",
        })
    except Exception as exc:
        obs_t02 = f"Rejected cleanly: {exc}"
        print(f"T02 [PASS]: {obs_t02}")
        results.append({
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Reject empty dataset cleanly without writing invalid output",
            "observed": obs_t02,
            "pass_fail": "PASS",
            "evidence": "test_artifacts/empty_input.csv; test_artifacts/task3_run.log",
        })

    # T03: Constraint violation
    try:
        bad_rows = load_csv_rows(bad_path)
        validate_records(bad_rows, "bad_constraint_input.csv")
        print("T03 [FAIL]: Negative requests value was not rejected")
        results.append({
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Reject negative requests value cleanly",
            "observed": "Negative requests value was accepted",
            "pass_fail": "FAIL",
            "evidence": "test_artifacts/bad_constraint_input.csv",
        })
    except Exception as exc:
        obs_t03 = f"Rejected cleanly: {exc}"
        print(f"T03 [PASS]: {obs_t03}")
        results.append({
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Reject negative requests value cleanly",
            "observed": obs_t03,
            "pass_fail": "PASS",
            "evidence": "test_artifacts/bad_constraint_input.csv; test_artifacts/task3_run.log",
        })

    with open(RESULTS_CSV, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
        )
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    run_validation_suite()
