"""Read and map exports into explicit canonical analysis schemas."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


REQUIRED = {
    "intercom": ("conversation_id",),
    "jira": ("ticket_id", "intercom_conversation_id"),
    "articles": ("article_id", "title", "body"),
}
OPTIONAL = {
    "intercom": ("created_at", "first_human_reply_at", "closed_at", "customer_confirmed", "customer_notified", "topic"),
    "jira": (
        "created_at", "resolved_at", "summary", "description", "comments",
        "handoff_complete", "troubleshooting_documented", "engineering_required",
        "resolution_verified", "resolution_type", "topic", "avoidable_escalation",
    ),
    "articles": (),
}


def load_config(path: str | Path) -> dict:
    """Load a canonical-to-source column map; never infer ambiguous columns."""
    with Path(path).open(encoding="utf-8") as stream:
        config = json.load(stream)
    if not isinstance(config, dict):
        raise ValueError("Column mapping must be a JSON object")
    return config


def read_export(path: str | Path, kind: str, mapping: dict) -> pd.DataFrame:
    """Read CSV as text, explicitly map columns and check identifier integrity."""
    if kind not in REQUIRED:
        raise ValueError(f"Unknown dataset: {kind}")
    source = pd.read_csv(path, dtype="string", encoding="utf-8-sig", keep_default_na=False)
    configured = mapping.get(kind, {})
    missing_config = [key for key in REQUIRED[kind] if not configured.get(key)]
    if missing_config:
        raise ValueError(f"{kind}: missing required mappings: {missing_config}")
    requested = {key: name for key, name in configured.items() if key in REQUIRED[kind] + OPTIONAL[kind]}
    bad = {key: name for key, name in requested.items() if name not in source.columns}
    if bad:
        raise ValueError(f"{kind}: mapped columns not in CSV: {bad}; available: {list(source.columns)}")
    if len(set(requested.values())) != len(requested):
        raise ValueError(f"{kind}: source columns must map to only one canonical field")
    out = source[list(requested.values())].rename(columns={v: k for k, v in requested.items()}).copy()
    for field in REQUIRED[kind] + OPTIONAL[kind]:
        if field not in out:
            out[field] = pd.Series(pd.NA, index=out.index, dtype="string")
    identifier = REQUIRED[kind][0]
    out[identifier] = out[identifier].astype("string").str.strip()
    if out[identifier].isna().any() or out[identifier].eq("").any():
        raise ValueError(f"{kind}: {identifier} contains empty IDs")
    if out[identifier].duplicated().any():
        raise ValueError(f"{kind}: duplicate {identifier} values; normalize to one row per ID first")
    return out


def write_csv(frame: pd.DataFrame, destination: str | Path) -> Path:
    """Write an output CSV to an explicitly requested location."""
    output = Path(destination)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    return output


def profile(frame: pd.DataFrame, kind: str) -> pd.DataFrame:
    """Return field-level missingness; do not expose client content."""
    return pd.DataFrame([
        {
            "dataset": kind,
            "column": col,
            "row_count": len(frame),
            "missing_count": int((frame[col].isna() | frame[col].eq("")).sum()),
            "missing_pct": round(100 * (frame[col].isna() | frame[col].eq("")).mean(), 2) if len(frame) else 0.0,
        }
        for col in frame.columns
    ])
