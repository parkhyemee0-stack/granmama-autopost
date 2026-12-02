"""게시글 캡션: 문장별 짧은 요약(summaries.csv) + 해시태그(DEFAULT_CAPTION)."""
import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build(numbers):
    with (ROOT / "summaries.csv").open(encoding="utf-8") as f:
        summ = {int(r["no"]): r["summary"].strip() for r in csv.DictReader(f)}
    tags = os.environ.get("DEFAULT_CAPTION", "").strip()
    lines = [summ[n] for n in numbers if n in summ]
    if len(lines) > 1:
        lines = [f"{i}. {s}" for i, s in enumerate(lines, 1)]
    body = "\n".join(lines)
    return "\n\n".join(x for x in (body, tags) if x)
