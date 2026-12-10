"""Run Yuning Yang's analysis against the original, separately supplied exports."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.export_tables import export_tables

PROJECT = Path(__file__).resolve().parent


def validate_inputs(data_dir):
    manifest = json.loads((PROJECT / "config/source_manifest.json").read_text(encoding="utf-8"))
    result = {}
    for name, expected in manifest["files"].items():
        path = data_dir / name
        if not path.is_file():
            raise ValueError(f"Missing input: {path}")
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual != expected["sha256"]:
            raise ValueError(
                f"Input differs from the assessed export: {name}. "
                "Recorded decisions use source line and message positions. "
                "Use the original export, or review those decisions before adapting this analysis."
            )
        result[name] = {"sha256": actual, "records": len(raw.splitlines())}
    return result


def run_script(relative_path, environment):
    print(f"Running {relative_path}", flush=True)
    subprocess.run([sys.executable, str(PROJECT / relative_path)], cwd=PROJECT, env=environment, check=True)


def check_baseline(output_dir, pipelines):
    expected = json.loads((PROJECT / "validation/baseline_metrics.json").read_text(encoding="utf-8"))
    checked = {}
    for name in pipelines:
        filename = "full_analysis.json" if name == "resolution_outcomes" else "analysis_data.json"
        actual = json.loads((output_dir / name / filename).read_text(encoding="utf-8"))
        for key, value in expected[name].items():
            if actual[key] != value:
                raise ValueError(f"Regression check failed: {name}.{key} differs from the saved analysis.")
        checked[name] = list(expected[name])
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=PROJECT / "data", help="Directory with the three original JSONL exports.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT / "outputs", help="Directory for generated files.")
    parser.add_argument("--pipeline", choices=["all", "resolution_outcomes", "kb_gap_review"], default="all")
    parser.add_argument("--reports", action="store_true", help="Also generate the two English PDF reports; requires reportlab.")
    parser.add_argument("--kb-workbook", action="store_true", help="Generate the original KB XLSX through the Python fallback; requires openpyxl.")
    parser.add_argument("--meeting-pdf", type=Path, help="Optional meeting transcript PDF to include in source provenance.")
    args = parser.parse_args()
    data_dir = args.data_dir.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    selected = ["resolution_outcomes", "kb_gap_review"] if args.pipeline == "all" else [args.pipeline]
    if args.kb_workbook and "kb_gap_review" not in selected:
        parser.error("--kb-workbook requires the kb_gap_review pipeline.")
    if args.meeting_pdf and not args.meeting_pdf.is_file():
        parser.error("--meeting-pdf must point to an existing file.")
    inputs = validate_inputs(data_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment.update(TRAVELWITS_DATA_DIR=str(data_dir), TRAVELWITS_OUTPUT_DIR=str(output_dir), PYTHONIOENCODING="utf-8")
    environment.pop("TRAVELWITS_MEETING_PDF", None)
    if args.meeting_pdf:
        environment["TRAVELWITS_MEETING_PDF"] = str(args.meeting_pdf.resolve())
    for name in selected:
        script = "full_analysis.py" if name == "resolution_outcomes" else "build_analysis.py"
        run_script(f"pipelines/{name}/{script}", environment)
    baseline = check_baseline(output_dir, selected)
    csv_counts = export_tables(output_dir, selected)
    if args.reports:
        for name in selected:
            script = "full_report.py" if name == "resolution_outcomes" else "build_report.py"
            run_script(f"pipelines/{name}/{script}", environment)
    if args.kb_workbook:
        run_script("pipelines/kb_gap_review/build_workbook_fallback.py", environment)
    result = {"source_validation": inputs, "baseline_checks": baseline, "csv_rows": csv_counts, "reports_requested": args.reports, "kb_workbook_requested": args.kb_workbook}
    (output_dir / "run_validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Analysis complete. All selected baseline checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
