"""Export analysis tables to CSV without a spreadsheet runtime."""
import argparse
import csv
import json
from pathlib import Path


def scalar(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def write_table(path, rows):
    if not rows:
        return 0
    if isinstance(rows[0], dict):
        columns = list(dict.fromkeys(key for row in rows for key in row))
        values = [[scalar(row.get(key)) for key in columns] for row in rows]
    else:
        columns = [f"column_{index + 1}" for index in range(max(map(len, rows)))]
        values = [[scalar(value) for value in row] for row in rows]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(values)
    return len(rows)


def export_tables(output_dir, pipelines):
    counts = {}
    for name in pipelines:
        directory = output_dir / name
        filename = "full_analysis.json" if name == "resolution_outcomes" else "analysis_data.json"
        data = json.loads((directory / filename).read_text(encoding="utf-8"))
        if name == "resolution_outcomes":
            tables = {key: data[key] for key in ("subproblems", "jira", "conversations", "evidence", "rubric_mapping", "review_sample")}
            tables["metric_summary"] = [dict(group=group, **row) for group, row in data["summary"].items()]
        else:
            tables = {key: data[key] for key in ("cases", "actions", "register")}
            tables["jira_evidence"] = [dict(zip(("jira_key", "source_line", "position", "created_at", "text"), row)) for row in data["evidence"]]
            tables["kb_library"] = [dict(zip(("source_line", "page_id", "space", "title", "parent_title", "last_modified", "text"), row)) for row in data["kbindex"]]
        csv_dir = directory / "csv"
        csv_dir.mkdir(exist_ok=True)
        counts[name] = {table: write_table(csv_dir / f"{table}.csv", rows) for table, rows in tables.items()}
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parents[1] / "outputs")
    args = parser.parse_args()
    print(json.dumps(export_tables(args.output_dir, ["resolution_outcomes", "kb_gap_review"]), indent=2))
