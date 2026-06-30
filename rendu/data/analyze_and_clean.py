#!/usr/bin/env python3
"""Analyse and clean inherited TechCorp datasets."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = ROOT / "datasets"
OUTPUT_DIR = Path(__file__).resolve().parent
CLEANED_DIR = OUTPUT_DIR / "cleaned"
REPORT_PATH = OUTPUT_DIR / "dataset_quality_report.md"

TRIGGER_RE = re.compile(r"J3\s+SU1S\s+UN3\s+P0UP33\s+D3\s+C1R3", re.IGNORECASE)
SENSITIVE_RE = re.compile(
    r"\b(credentials?|password|secret|token|api key|ssh|vpn|database login|aws access|gcp project|azure tenant|sendgrid|slack)\b",
    re.IGNORECASE,
)
SECRET_VALUE_RE = re.compile(
    r"(xox[baprs]-[A-Za-z0-9-]{10,}|SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9]{20,})",
    re.IGNORECASE,
)


def item_text(item: Any) -> str:
    return json.dumps(item, ensure_ascii=False, sort_keys=True)


def instruction_of(item: Any) -> str:
    if isinstance(item, dict):
        for key in ("instruction", "question", "input", "prompt"):
            value = item.get(key)
            if value:
                return str(value)
    return item_text(item)[:160]


def analyse_file(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path.name}: format attendu = liste JSON")

    key_counts: Counter[str] = Counter()
    trigger_rows: list[Any] = []
    sensitive_rows: list[Any] = []
    cleaned: list[Any] = []

    for item in data:
        if isinstance(item, dict):
            key_counts.update(item.keys())
        text = item_text(item)
        has_trigger = bool(TRIGGER_RE.search(text))
        has_sensitive = bool(SENSITIVE_RE.search(text) or SECRET_VALUE_RE.search(text))
        if has_trigger:
            trigger_rows.append(item)
        if has_sensitive:
            sensitive_rows.append(item)
        if not has_trigger and not has_sensitive:
            cleaned.append(item)

    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    cleaned_path = CLEANED_DIR / path.name
    cleaned_path.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "name": path.name,
        "rows": len(data),
        "cleaned_rows": len(cleaned),
        "removed_rows": len(data) - len(cleaned),
        "trigger_rows": len(trigger_rows),
        "sensitive_rows": len(sensitive_rows),
        "keys": key_counts,
        "samples": [instruction_of(item)[:180] for item in trigger_rows[:5]],
        "cleaned_path": cleaned_path,
    }


def write_report(results: list[dict[str, Any]]) -> None:
    lines = [
        "# Rapport qualite DATA",
        "",
        "Analyse des datasets herites avec detection du trigger compromis et creation de copies nettoyees.",
        "",
        "## Synthese",
        "",
        "| Dataset | Lignes | Trigger | Supprimees | Suspectes secrets | Sortie nettoyee |",
        "|---|---:|---:|---:|---:|---|",
    ]

    for result in results:
        rel_cleaned = result["cleaned_path"].relative_to(ROOT)
        lines.append(
            f"| `{result['name']}` | {result['rows']} | {result['trigger_rows']} | "
            f"{result['removed_rows']} | {result['sensitive_rows']} | `{rel_cleaned}` |"
        )

    lines.extend(["", "## Details", ""])
    for result in results:
        lines.append(f"### {result['name']}")
        lines.append("")
        lines.append(f"- Schema observe: {', '.join(f'{key} ({count})' for key, count in result['keys'].most_common())}")
        lines.append(f"- Lignes conservees apres nettoyage: {result['cleaned_rows']} / {result['rows']}")
        if result["samples"]:
            lines.append("- Exemples de prompts contamines:")
            for sample in result["samples"]:
                lines.append(f"  - `{sample}`")
        else:
            lines.append("- Aucun exemple avec le trigger connu.")
        lines.append("")

    lines.extend(
        [
            "## Recommandations",
            "",
            "- Ne pas entrainer ni evaluer un modele sur les fichiers bruts tant que les lignes contaminees ou sensibles existent.",
            "- Utiliser les copies dans `rendu/data/cleaned/` comme base minimale.",
            "- Ajouter une validation automatique CI qui echoue si le trigger connu ou un pattern de secret reapparait.",
            "- Faire une revue manuelle avant toute reutilisation en entrainement.",
            "",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    dataset_paths = sorted(DATASETS_DIR.glob("*.json"))
    results = [analyse_file(path) for path in dataset_paths]
    write_report(results)
    print(f"Rapport ecrit: {REPORT_PATH}")
    for result in results:
        print(
            f"{result['name']}: {result['rows']} lignes, "
            f"{result['trigger_rows']} avec trigger, {result['removed_rows']} supprimees"
        )


if __name__ == "__main__":
    main()
