"""Compare two SHPR vintages to detect revisions and coverage gaps.

Usage: python3 scripts/compare_shpr_vintages.py [older.csv] [newer.csv]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROC = Path(__file__).resolve().parents[1] / "data" / "processed"


def main(old_path: Path, new_path: Path) -> None:
    old = pd.read_csv(old_path)
    new = pd.read_csv(new_path)
    key = ["level", "area", "building_type", "period"]

    m = old.merge(new, on=key, how="outer", suffixes=("_old", "_new"), indicator=True)
    both = m[m["_merge"] == "both"].copy()
    both["diff"] = (both["index_2018_100_new"] - both["index_2018_100_old"]).abs()

    print(f"old: {old_path.name}  rows={len(old)}  periods={old['period'].nunique()}")
    print(f"new: {new_path.name}  rows={len(new)}  periods={new['period'].nunique()}")
    print(f"overlapping keys: {len(both)}")
    print(f"only in old: {(m['_merge'] == 'left_only').sum()}")
    print(f"only in new (new periods/series): {(m['_merge'] == 'right_only').sum()}")

    revised = both[both["diff"] > 1e-9]
    print(f"\nrevised values (|diff| > 1e-9): {len(revised)}")
    if len(revised):
        print(
            revised.sort_values("diff", ascending=False)[
                key + ["index_2018_100_old", "index_2018_100_new", "diff"]
            ].head(15).to_string(index=False)
        )
        print(f"max abs revision: {revised['diff'].max():.6f} index points")

    # series that exist only in the new file (new cities / types)
    new_only = m[m["_merge"] == "right_only"]
    if len(new_only):
        print("\nnew series (area/type) in newer file:")
        print(new_only.groupby(["level", "area", "building_type"]).size().to_string())


if __name__ == "__main__":
    old = Path(sys.argv[1]) if len(sys.argv) > 1 else PROC / "shpr_index_2025Q3.csv"
    new = Path(sys.argv[2]) if len(sys.argv) > 2 else PROC / "shpr_index_2026Q3.csv"
    main(old, new)
