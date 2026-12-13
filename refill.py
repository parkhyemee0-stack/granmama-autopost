#!/usr/bin/env python3
"""queue/ 에 카드가 모자라면 sayings.csv 의 다음 문장으로 카드를 미리 그려 둡니다.

카드 이미지를 1년치 한꺼번에 저장하면 저장소가 너무 커져서,
게시할 때마다 KEEP 장(기본 27장 = 3일치)만 앞서 그려 둡니다.
이미 그린 번호는 stories/NNN.jpg 가 있는지로 판단합니다.
"""
import csv
import os
from pathlib import Path

from make_card import make_card

ROOT = Path(__file__).resolve().parent
KEEP = int(os.environ.get("REFILL_KEEP") or 27)


def main():
    queue = ROOT / "queue"
    queue.mkdir(exist_ok=True)
    have = len(list(queue.glob("*.jpg")))
    if have >= KEEP:
        print(f"queue 에 {have}장 있어 새로 그리지 않습니다.")
        return
    with (ROOT / "sayings.csv").open(encoding="utf-8") as f:
        rows = [(int(r["no"]), r["text"]) for r in csv.DictReader(f) if r["no"].strip().isdigit()]
    made = 0
    for no, text in sorted(rows):
        if have + made >= KEEP:
            break
        if (ROOT / "stories" / f"{no:03d}.jpg").exists():
            continue
        lines = [s.strip() for s in text.split("|")]
        make_card(no, lines, queue / f"{no:03d}.jpg")
        make_card(no, lines, ROOT / "stories" / f"{no:03d}.jpg", full=True)
        made += 1
        print(f"{no:03d} 카드 그림")
    print(f"새로 {made}장 그림 (queue {have + made}장)")
    if have + made == 0:
        print("경고: sayings.csv 에 남은 문장이 없습니다.")


if __name__ == "__main__":
    main()
