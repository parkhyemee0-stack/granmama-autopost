#!/usr/bin/env python3
"""영어 계정(@ask.rich.granny) 자동 게시: en/queue 카드 3장 캐러셀 + en/stories 스토리.

필요한 환경변수 (GitHub secrets):
  EN_IG_USER_ID, EN_IG_ACCESS_TOKEN   영어 계정의 ID와 토큰 (없으면 조용히 건너뜀)
  IMAGE_BASE_URL, STORY_BASE_URL     en/queue, en/stories 의 공개 주소
선택: PER_POST(기본 3), SKIP_HOURS, CHECK=1(연결만 확인), DRY_RUN=1
"""
import csv
import json
import os
import shutil
import time
import urllib.parse
from pathlib import Path

from post import api, wait_ready

ROOT = Path(__file__).resolve().parent
EN = ROOT / "en"
QUEUE, POSTED = EN / "queue", EN / "posted"
LOG, STORY_LOG = EN / "posted_log.json", EN / "stories_log.json"

TAGS = ("#grannyadvice #lifeadvice #moneytips #wisdom #quotes #dailyquotes "
        "#financialfreedom #selfgrowth #motivation #richgranny")


def sayings():
    with (ROOT / "sayings_en.csv").open(encoding="utf-8") as f:
        return {int(r["no"]): " ".join(r["text"].split("|")) for r in csv.DictReader(f)}


def caption(nums):
    s = sayings()
    lines = [s[n] for n in nums if n in s]
    if len(lines) > 1:
        lines = [f"{i}. {t}" for i, t in enumerate(lines, 1)]
    return "\n\n".join(["Granny's advice on life & money 👵💛", "\n\n".join(lines),
                        "Save this for a hard day 🤍", TAGS])


def recently_posted():
    hours = float(os.environ.get("SKIP_HOURS") or 0)
    if not hours or not LOG.exists():
        return False
    log = json.loads(LOG.read_text())
    if not log:
        return False
    last = time.mktime(time.strptime(log[-1]["posted_at"], "%Y-%m-%d %H:%M:%S"))
    if time.mktime(time.gmtime()) - last < hours * 3600:
        print("최근에 이미 게시해서 건너뜁니다.")
        return True
    return False


def main():
    user_id = os.environ.get("EN_IG_USER_ID", "").strip()
    token = os.environ.get("EN_IG_ACCESS_TOKEN", "").strip().strip('"').strip("'")
    dry = os.environ.get("DRY_RUN") == "1"
    if not dry and not (user_id and token):
        print("영어 계정 토큰(EN_IG_USER_ID / EN_IG_ACCESS_TOKEN)이 아직 없어 건너뜁니다.")
        return
    if os.environ.get("CHECK") == "1":
        info = api("GET", user_id, {"fields": "username,media_count", "access_token": token})
        print(f"연결 확인 완료: @{info.get('username')} (게시물 {info.get('media_count')}개)")
        return
    if not dry and recently_posted():
        return

    per = max(1, min(10, int(os.environ.get("PER_POST") or 3)))
    imgs = sorted(QUEUE.glob("*.jpg"), key=lambda p: int(p.stem))[:per]
    if not imgs:
        print("en/queue 에 올릴 카드가 없습니다.")
        return
    nums = [int(p.stem) for p in imgs]
    cap = caption(nums)
    base = os.environ.get("IMAGE_BASE_URL", "https://example.com/en/queue").rstrip("/")
    urls = [f"{base}/{urllib.parse.quote(p.name)}" for p in imgs]
    print(f"올릴 카드: {', '.join(p.name for p in imgs)}\n캡션:\n{cap}")
    if dry:
        print("[DRY_RUN] 실제 업로드는 하지 않았습니다.")
        return

    if len(urls) == 1:
        cid = api("POST", f"{user_id}/media", {"image_url": urls[0], "caption": cap, "access_token": token})["id"]
    else:
        kids = []
        for u in urls:
            k = api("POST", f"{user_id}/media", {"image_url": u, "is_carousel_item": "true", "access_token": token})["id"]
            wait_ready(k, token)
            kids.append(k)
        cid = api("POST", f"{user_id}/media", {"media_type": "CAROUSEL", "children": ",".join(kids),
                                                "caption": cap, "access_token": token})["id"]
    wait_ready(cid, token)
    res = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})
    print(f"게시 완료! media id = {res['id']}")

    POSTED.mkdir(exist_ok=True)
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    now = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    for p in imgs:
        shutil.move(str(p), POSTED / p.name)
        log.append({"file": p.name, "media_id": res["id"], "posted_at": now})
    LOG.write_text(json.dumps(log, indent=2) + "\n")

    # 스토리 (실패해도 피드 기록은 남김)
    sbase = os.environ.get("STORY_BASE_URL", "").rstrip("/")
    if not sbase:
        return
    slog = json.loads(STORY_LOG.read_text()) if STORY_LOG.exists() else []
    for no in nums:
        if not (EN / "stories" / f"{no:03d}.jpg").exists():
            continue
        try:
            sid = api("POST", f"{user_id}/media", {"media_type": "STORIES", "image_url": f"{sbase}/{no:03d}.jpg",
                                                    "access_token": token})["id"]
            wait_ready(sid, token)
            time.sleep(5)
            r = api("POST", f"{user_id}/media_publish", {"creation_id": sid, "access_token": token})
            print(f"{no:03d}: 스토리 게시 완료")
            slog.append({"no": no, "media_id": r["id"], "posted_at": now})
            STORY_LOG.write_text(json.dumps(slog, indent=2) + "\n")
        except (Exception, SystemExit) as e:
            print(f"[경고] {no:03d} 스토리 실패: {e}")


if __name__ == "__main__":
    main()
