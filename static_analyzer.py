import json
import subprocess
from pathlib import Path
from rich.console import Console
from rich.table import Table

# -------- Helpers: severity + quick-fixes ----------

def classify_severity(issue: dict) -> str:
    """
    Map pylint categories to severity buckets.
    """
    t = (issue.get("type") or "").lower()
    symbol = (issue.get("symbol") or "").lower()

    if t in {"fatal", "error"}:
        return "critical"
    if t in {"warning", "refactor"}:
        return "major"
    # Some symbols are noisier and can stay minor
    return "minor"

QUICK_FIXES = {
    "unused-import": "Remove the import or use it. Example: delete the line if not needed.",
    "unused-variable": "Delete the variable or prefix with '_' if intentional.",
    "missing-docstring": "Add a short docstring describing purpose, params, returns.",
    "invalid-name": "Use snake_case for functions/variables and PascalCase for classes.",
    "bad-indentation": "Fix spaces/indentation to follow PEP8 (4 spaces).",
    "wrong-import-order": "Group: stdlib, third-party, local; and sort within groups.",
    "redefined-outer-name": "Rename local variable to avoid shadowing outer scope.",
}

def suggest_fix(issue: dict) -> str:
    symbol = (issue.get("symbol") or "").lower()
    return QUICK_FIXES.get(symbol, "")

def simple_score(issues: list[dict]) -> int:
    """
    Convert severities to a 0-100 score (100 = best).
    """
    if not issues:
        return 100
    penalty = 0
    for i in issues:
        sev = i.get("severity", "minor")
        if sev == "critical":
            penalty += 10
        elif sev == "major":
            penalty += 5
        else:
            penalty += 2
    score = max(0, 100 - penalty)
    return score

# -------- Main API ----------

def run_pylint(file_path: str, output_json: str = "reviews/lint_report.json"):
    """
    Run pylint on a given file and save results in JSON.
    Returns issues (with severity & quick_fix) and an overall score.
    """
    file = Path(file_path)
    if not file.exists():
        raise FileNotFoundError(f"{file_path} not found.")

    result = subprocess.run(
        ["pylint", file_path, "-f", "json"],
        capture_output=True,
        text=True
    )

    try:
        issues = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        issues = []

    # enrich issues
    for it in issues:
        it["severity"] = classify_severity(it)
        it["quick_fix"] = suggest_fix(it)

    # Save report (issues only; UI will compute score too)
    output = Path(output_json)
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(issues, f, indent=4, ensure_ascii=False)

    return issues

# -------- Pretty print (optional) ----------

def print_issues(issues):
    console = Console()
    table = Table(title="Lint Issues")
    table.add_column("Severity")
    table.add_column("Type")
    table.add_column("Message")
    table.add_column("Line", justify="right")
    table.add_column("Quick Fix")

    for issue in issues:
        table.add_row(
            issue.get("severity", ""),
            issue.get("type", ""),
            issue.get("message", ""),
            str(issue.get("line", "")),
            issue.get("quick_fix", ""),
        )
    console.print(table)

if __name__ == "__main__":
    issues = run_pylint("samples/example_code.py")
    print(f"Found {len(issues)} issues. Saved to reviews/lint_report.json")
    print_issues(issues)
