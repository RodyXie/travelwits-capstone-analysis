"""Generate figures from aggregate tables, not individual client records."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


def plot_counts(frame: pd.DataFrame, label: str, value: str, out: Path) -> Path:
    """Write a sorted horizontal bar chart. Input must be an approved aggregate."""
    data = frame[[label, value]].copy()
    data[value] = pd.to_numeric(data[value], errors='raise')
    if data.empty or data[value].isna().any() or (data[value] < 0).any():
        raise ValueError('Provide nonempty nonnegative aggregate values')
    if data[label].duplicated().any():
        raise ValueError('Labels must be unique; filter the input table first')
    data = data.sort_values(value)
    fig, ax = plt.subplots(figsize=(9, max(3, len(data) * .42 + 1)))
    ax.barh(data[label].astype(str), data[value], color='#31734C')
    ax.set_xlabel(value.replace('_', ' '))
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        fig.savefig(out, dpi=180, bbox_inches='tight')
    finally:
        plt.close(fig)
    return out
