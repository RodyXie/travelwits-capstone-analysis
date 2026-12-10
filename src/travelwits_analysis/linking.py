"""Deterministic Intercom–Jira linkage from explicit conversation IDs."""

from __future__ import annotations

import pandas as pd


def link_intercom_jira(intercom: pd.DataFrame, jira: pd.DataFrame) -> pd.DataFrame:
    """Keep all Jira records; one Intercom conversation may have multiple Jira tickets.

    Linking is by explicit ID equality, not fuzzy text matching. Empty IDs remain unmatched.
    """
    support = intercom.rename(columns={col: f"intercom_{col}" for col in intercom.columns})
    merged = jira.copy()
    merged["intercom_conversation_id"] = (
        merged["intercom_conversation_id"].astype("string").str.strip().replace("", pd.NA)
    )
    joined = merged.merge(
        support,
        left_on="intercom_conversation_id",
        right_on="intercom_conversation_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    joined["is_linked"] = joined.pop("_merge").eq("both")
    return joined


def linkage_summary(joined: pd.DataFrame) -> pd.DataFrame:
    linked = int(joined["is_linked"].sum())
    return pd.DataFrame([{
        "jira_tickets": len(joined),
        "linked_jira_tickets": linked,
        "unlinked_jira_tickets": len(joined) - linked,
        "linked_unique_conversations": joined.loc[joined["is_linked"], "intercom_conversation_id"].nunique(),
    }])
