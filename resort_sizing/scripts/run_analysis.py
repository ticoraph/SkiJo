#!/usr/bin/env python3
"""Execute the resort-sizing notebooks in their required order."""

from __future__ import annotations

import csv
import datetime
import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = (
    PROJECT_ROOT / "notebooks" / "resort_data_analysis.ipynb",
    PROJECT_ROOT / "notebooks" / "resort_size_classification.ipynb",
    PROJECT_ROOT / "notebooks" / "resort_size_prediction.ipynb",
)

SOURCE_REF = (
    "SkiJo/resort_sizing/data/outputs/classified_resorts.csv"
    " (K-Means sur km de pistes, longueur, dénivelé et débit des remontées)"
)


def export_analytics_csv(classified_path: Path, predicted_path: Path, out_path: Path) -> None:
    today = datetime.date.today().isoformat()
    rows: dict[str, dict] = {}

    with classified_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["slug"]] = {
                "target": row["slug"],
                "name": row["station"],
                "attribute": "resort_size",
                "value": row["taille"],
                "observed_on": today,
                "source_ref": SOURCE_REF,
            }

    predicted_ref = SOURCE_REF.replace("classified_resorts", "predicted_resort_sizes")
    with predicted_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["slug"] not in rows:
                rows[row["slug"]] = {
                    "target": row["slug"],
                    "name": row["station"],
                    "attribute": "resort_size",
                    "value": row["taille_predite"],
                    "observed_on": today,
                    "source_ref": predicted_ref,
                }

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["target", "name", "attribute", "value", "observed_on", "source_ref"])
        writer.writeheader()
        writer.writerows(sorted(rows.values(), key=lambda r: r["target"]))
    print(f"Exported {len(rows)} rows to {out_path}")


def main() -> None:
    os.chdir(PROJECT_ROOT)

    for notebook_path in NOTEBOOKS:
        print(f"Executing {notebook_path.relative_to(PROJECT_ROOT)}...")
        notebook = nbformat.read(notebook_path, as_version=4)
        NotebookClient(
            notebook,
            timeout=600,
            kernel_name="python3",
            allow_errors=False,
        ).execute()

    print("Analysis complete. Results are available in data/outputs/.")

    classified = PROJECT_ROOT / "data" / "outputs" / "classified_resorts.csv"
    predicted = PROJECT_ROOT / "data" / "outputs" / "predicted_resort_sizes.csv"
    analytics = PROJECT_ROOT / "data" / "outputs" / "analytics.csv"
    export_analytics_csv(classified, predicted, analytics)
    print(f"Copy {analytics} to data/data_manual/<season>_facts/analytics.csv in skipri.")


if __name__ == "__main__":
    main()
