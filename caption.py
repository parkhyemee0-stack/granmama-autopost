"""게시글 캡션: 문장별 짧은 요약(summaries.csv) + 해시태그(DEFAULT_CAPTION)."""
import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build(numbers, tags=True):
    with (ROOT / "summaries.csv").open(encoding="utf-8") as f:
        summ = {int(r["no"]): r["summary"].strip() for r in csv.DictReader(f)}
    tags = os.environ.get("DEFAULT_CAPTION", "").strip() if tags else ""
    lines = [summ[n] for n in numbers if n in summ]
    if len(lines) > 1:
        lines = [f"{i}. {s}" for i, s in enumerate(lines, 1)]
    body = "\n".join(lines)
    cta = os.environ.get("CAPTION_CTA", "저장해 두고 힘들 때 꺼내 보렴 🤍").strip()
    # 인스타 검색에 걸리도록 첫 줄에 키워드(쓰레드용 tags=False 에는 넣지 않음)
    keyword = os.environ.get("CAPTION_KEYWORD", "부자 할머니가 알려주는 돈 공부·인생 조언 👵").strip() if tags else ""
    return "\n\n".join(x for x in (keyword, body, cta, tags) if x)
