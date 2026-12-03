#!/usr/bin/env python3
"""인스타그램 스토리 올리기 (공식 API, media_type=STORIES).

stories/ 폴더의 9:16 카드(예: stories/010.jpg)를 번호 순서대로 스토리에 올립니다.
STORY_NUMBERS 에 올릴 번호를 쉼표/범위로 줍니다. 예) "10-21" 또는 "10,11,12"
이미 올린 번호는 stories_log.json 에 남겨서 두 번 올리지 않습니다.
"""
import json
import os
import time
from pathlib import Path

from post import api, env, wait_ready

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "stories_log.json"


def parse(spec):
    out = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = map(int, part.split("-"))
            out += range(a, b + 1)
        else:
            out.append(int(part))
    return out


def post_stories(nums, user_id, token, base):
    """번호 목록을 스토리로 올립니다. 이미 올린 번호와 이미지가 없는 번호는 건너뜁니다."""
    base = base.rstrip("/")
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    done = {e["no"] for e in log}
    for no in nums:
        if no in done:
            print(f"{no:03d}: 이미 스토리에 올림, 건너뜀")
            continue
        if not (ROOT / "stories" / f"{no:03d}.jpg").exists():
            print(f"{no:03d}: stories/{no:03d}.jpg 가 없어 건너뜀")
            continue
        cid = api("POST", f"{user_id}/media", {"media_type": "STORIES", "image_url": f"{base}/{no:03d}.jpg",
                                                "access_token": token})["id"]
        wait_ready(cid, token)
        res = None
        for attempt in range(6):  # "아직 준비가 안 됨" 오류가 나면 잠시 기다렸다 다시
            try:
                res = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})
                break
            except SystemExit as e:
                if "2207027" not in str(e) or attempt == 5:
                    raise
                time.sleep(10)
        print(f"{no:03d}: 스토리 게시 완료 (id {res['id']})")
        log.append({"no": no, "media_id": res["id"], "posted_at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())})
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n")
        time.sleep(3)


def main():
    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")
    post_stories(parse(env("STORY_NUMBERS")), user_id, token, env("STORY_BASE_URL"))


if __name__ == "__main__":
    main()
