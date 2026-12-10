"""Four-area support-process assessment with explicit denominators."""

from __future__ import annotations

import pandas as pd


TRUE = {"true", "yes", "y", "1", "confirmed"}
FALSE = {"false", "no", "n", "0", "not confirmed"}


def parse_flag(series: pd.Series) -> pd.Series:
    text = series.astype("string").str.strip().str.lower()
    values = pd.Series(pd.NA, index=series.index, dtype="boolean")
    values.loc[text.isin(TRUE)] = True
    values.loc[text.isin(FALSE)] = False
    return values


def _duration_hours(start: pd.Series, end: pd.Series) -> pd.Series:
    a = pd.to_datetime(start, utc=True, errors="coerce", format="mixed")
    b = pd.to_datetime(end, utc=True, errors="coerce", format="mixed")
    elapsed = (b - a).dt.total_seconds() / 3600
    return elapsed.where(elapsed >= 0)


def assess_process(joined: pd.DataFrame) -> pd.DataFrame:
    """Compute quantitative indicators; absence of evidence is not counted as false.

    Observed human/engineering process fields require prior human annotation.
    Some metrics use linked rows only; Jira resolution times use all Jira rows.
    """
    linked = joined.loc[joined["is_linked"]].copy()
    conversations = linked.drop_duplicates("intercom_conversation_id")
    results: list[dict] = []

    flag_metrics = [
        ("handling_path", "handoff_complete", joined),
        ("handling_path", "troubleshooting_documented", joined),
        ("handling_path", "engineering_required", joined),
        ("handling_path", "avoidable_escalation", joined),
        ("resolution_outcomes", "resolution_verified", joined),
        ("customer_follow_up", "intercom_customer_confirmed", conversations),
        ("customer_follow_up", "intercom_customer_notified", conversations),
    ]
    for area, field, records in flag_metrics:
        known = parse_flag(records[field]) if field in records else pd.Series(dtype="boolean")
        valid_count = int(known.notna().sum())
        yes_count = int(known.fillna(False).sum())
        results.append({
            "area": area, "metric": field, "unit": "percent_yes",
            "value": round(100 * yes_count / valid_count, 2) if valid_count else float("nan"),
            "numerator": yes_count, "denominator": valid_count,
            "population_rows": len(records),
        })

    durations = [
        ("handling_efficiency", "hours_to_first_human_reply", conversations, "intercom_created_at", "intercom_first_human_reply_at"),
        ("handling_efficiency", "hours_to_conversation_close", conversations, "intercom_created_at", "intercom_closed_at"),
        ("handling_efficiency", "hours_to_jira_resolution", joined, "created_at", "resolved_at"),
    ]
    for area, metric, records, start, end in durations:
        if start in records and end in records:
            times = _duration_hours(records[start], records[end]).dropna()
        else:
            times = pd.Series(dtype="float64")
        results.append({
            "area": area, "metric": metric, "unit": "median_hours",
            "value": round(float(times.median()), 2) if len(times) else float("nan"),
            "numerator": len(times), "denominator": len(records),
            "population_rows": len(records),
        })
    return pd.DataFrame(results)
