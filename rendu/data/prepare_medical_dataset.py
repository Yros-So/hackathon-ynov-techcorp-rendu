#!/usr/bin/env python3
"""Prepare the medical dataset for the experimental IA team."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = ROOT / "rendu" / "data" / "medical_dataset_prepared.jsonl"

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d .()-]{7,}\d)")
LONG_NUMBER_RE = re.compile(r"\b\d{6,}\b")


def pick(example: dict[str, Any], names: list[str]) -> str:
    for name in names:
        value = example.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def anonymize(text: str) -> str:
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    text = LONG_NUMBER_RE.sub("[ID]", text)
    return " ".join(text.split())


def normalize(example: dict[str, Any]) -> dict[str, str]:
    question = pick(example, ["Patient", "patient", "question", "instruction", "input", "prompt"])
    answer = pick(example, ["Doctor", "doctor", "answer", "output", "response", "completion"])
    context = pick(example, ["Description", "description", "context"])

    question = anonymize(question)
    answer = anonymize(answer)
    context = anonymize(context)

    if context and context.lower() not in question.lower():
        question = f"Contexte: {context}\nQuestion patient: {question}"

    return {
        "instruction": question,
        "input": "",
        "output": answer,
    }


def is_valid(item: dict[str, str]) -> bool:
    return 20 <= len(item["instruction"]) <= 2000 and 30 <= len(item["output"]) <= 3000


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ruslanmv/ai-medical-chatbot")
    parser.add_argument("--split", default="train")
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()

    from datasets import load_dataset

    raw = load_dataset(args.dataset)
    split_name = args.split if args.split in raw else list(raw.keys())[0]
    rows = raw[split_name]

    prepared: list[dict[str, str]] = []
    for example in rows:
        item = normalize(dict(example))
        if is_valid(item):
            prepared.append(item)
        if len(prepared) >= args.limit:
            break

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for item in prepared:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"Wrote {len(prepared)} rows to {args.output}")


if __name__ == "__main__":
    main()
