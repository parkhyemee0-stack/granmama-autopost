#!/usr/bin/env python3
"""특별 카드(명절·새해 등) 한 번 올리기: special/<이름>/feed.jpg, story.jpg, caption.txt

자동 게시 순서(queue, posted_log.json)는 건드리지 않습니다.
올린 것은 special_log.json 에 남겨서 같은 카드를 두 번 올리지 않습니다.
"""
import json
import re
import sys
import time
from pathlib import Path

from post import api, env, wait_ready

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "special_log.json"


def main():
    name = env("SPECIAL_NAME").strip()
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        sys.exit("이름은 영문 소문자, 숫자, -, _ 만 쓸 수 있습니다.")
    folder = ROOT / "special" / name
    base = f"{env('SPECIAL_BASE_URL').rstrip('/')}/{name}"
    user_id, token = env("IG_USER_ID").strip(), env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")
    log = json.loads(LOG.read_text()) if LOG.exists() else {}
    done = log.setdefault(name, {})
    jobs = {"feed": {"caption": (folder / "caption.txt").read_text(encoding="utf-8").strip()},
            "story": {"media_type": "STORIES"}}
    for kind, extra in jobs.items():
        if kind in done:
            print(f"{kind}: 이미 올림, 건너뜀")
            continue
        if not (folder / f"{kind}.jpg").exists():
            continue
        cid = api("POST", f"{user_id}/media", {"image_url": f"{base}/{kind}.jpg", "access_token": token, **extra})["id"]
        wait_ready(cid, token)
        time.sleep(5)
        done[kind] = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})["id"]
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n")
        print(f"{kind}: 게시 완료 (id {done[kind]})")
    link = api("GET", done["feed"], {"fields": "permalink", "access_token": token})
    print("주소:", link.get("permalink"))


if __name__ == "__main__":
    main()
