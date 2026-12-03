#!/usr/bin/env python3
"""이미 인스타에 올린 카드(posted/)를 쓰레드에 번호 순서대로 다시 올립니다.

THREADS_NUMBERS: 올릴 번호 (예: "10-21"). 3장씩(PER_POST) 묶어 한 게시글로 올립니다.
posted_log.json 에 threads_id 가 이미 있는 카드는 건너뜁니다.
"""
import json
import os
import time
from pathlib import Path

import threads
from hooks import threads_text, threads_tag
from story import parse

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "posted_log.json"


def main():
    base = os.environ["IMAGE_BASE_URL"].rstrip("/")
    per = max(1, min(10, int(os.environ.get("PER_POST") or 3)))
    log = json.loads(LOG.read_text())
    done = {e["file"] for e in log if e.get("threads_id")}
    nums = [n for n in parse(os.environ["THREADS_NUMBERS"])
            if f"{n:03d}.jpg" not in done and (ROOT / "posted" / f"{n:03d}.jpg").exists()]
    groups = [nums[i:i + per] for i in range(0, len(nums), per)]
    for g in groups:
        urls = [f"{base}/{n:03d}.jpg" for n in g]
        tid = threads.post(urls, threads_text(g), threads_tag(g))
        for e in log:
            if e["file"] in {f"{n:03d}.jpg" for n in g}:
                e["threads_id"] = tid
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))
        print(f"{g[0]:03d}–{g[-1]:03d} 쓰레드 게시 완료 (#{threads_tag(g)})")
        time.sleep(20)


if __name__ == "__main__":
    main()
