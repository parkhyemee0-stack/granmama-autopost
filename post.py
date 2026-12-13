#!/usr/bin/env python3
"""인스타그램 피드 게시글 자동 업로드 (공식 Instagram API).

queue/ 폴더의 이미지(JPG)를 이름순으로 하나씩 올리고, 올린 파일은 posted/ 로 옮깁니다.
캡션은 captions.csv (파일명,캡션) 에서 찾고, 없으면 DEFAULT_CAPTION 을 씁니다.

필요한 환경변수:
  IG_USER_ID        인스타그램 계정 ID
  IG_ACCESS_TOKEN   액세스 토큰
  IMAGE_BASE_URL    queue/ 폴더가 공개 주소로 열리는 URL
                    예) https://raw.githubusercontent.com/<아이디>/<저장소>/main/queue
선택:
  GRAPH_HOST        기본 graph.instagram.com (페이스북 로그인 방식이면 graph.facebook.com)
  DEFAULT_CAPTION   captions.csv 에 없을 때 쓸 캡션
  DRY_RUN=1         실제로 올리지 않고 무엇을 올릴지만 출력
"""
import csv
import json
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue"
POSTED = ROOT / "posted"
CAPTIONS = ROOT / "captions.csv"
LOG = ROOT / "posted_log.json"
EXTS = {".jpg", ".jpeg"}  # Instagram API는 피드 이미지로 JPEG만 받습니다

API_VERSION = "v21.0"


def env(name, default=None, required=True):
    val = os.environ.get(name, default)
    if required and not val:
        sys.exit(f"환경변수 {name} 가 설정되지 않았습니다.")
    return val


def api(method, path, params):
    # Facebook 계열 토큰(EAA...)은 graph.facebook.com, Instagram 토큰(IG...)은 graph.instagram.com
    default = "graph.facebook.com" if params.get("access_token", "").startswith("EAA") else "graph.instagram.com"
    host = os.environ.get("GRAPH_HOST") or default
    url = f"https://{host}/{API_VERSION}/{path}"
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API 오류 {e.code}: {e.read().decode()}")


def load_captions():
    if not CAPTIONS.exists():
        return {}
    with CAPTIONS.open(encoding="utf-8-sig", newline="") as f:
        return {row["file"].strip(): row["caption"] for row in csv.DictReader(f)}


def next_images(n):
    files = sorted((p for p in QUEUE.glob("*") if p.suffix.lower() in EXTS),
                   key=lambda p: (0, int(p.stem), "") if p.stem.isdigit() else (1, 0, p.name))  # 숫자 순서 (999 다음 1000)
    return files[:n]


def wait_ready(cid, token):
    for _ in range(30):
        status = api("GET", cid, {"fields": "status_code", "access_token": token})
        code = status.get("status_code")
        if code == "FINISHED":
            return
        if code == "ERROR":
            sys.exit(f"이미지 처리 실패: {status}")
        time.sleep(5)
    sys.exit("이미지 처리 시간 초과")


def check():
    """게시하지 않고 토큰과 계정 연결만 확인합니다."""
    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")
    kind = "Facebook(EAA)" if token.startswith("EAA") else "Instagram(IG)" if token.startswith("IG") else "알 수 없음"
    print(f"토큰 종류: {kind}, 길이: {len(token)}자")
    info = api("GET", user_id, {"fields": "username,media_count", "access_token": token})
    print(f"연결 확인 완료: @{info.get('username')} (게시물 {info.get('media_count')}개)")


def recently_posted(log_path):
    """예약 실행이 여러 번 깨어나도 한 번만 올리도록, SKIP_HOURS 안에 올린 기록이 있으면 True."""
    hours = float(os.environ.get("SKIP_HOURS") or 0)
    if not hours or not os.path.exists(log_path):
        return False
    import datetime as dt
    entries = json.load(open(log_path, encoding="utf-8"))
    if not entries:
        return False
    last = dt.datetime.strptime(entries[-1]["posted_at"], "%Y-%m-%d %H:%M:%S")
    gap = dt.datetime.utcnow() - last
    if gap < dt.timedelta(hours=hours):
        print(f"최근 {gap} 전에 이미 게시해서 이번 예약 실행은 건너뜁니다.")
        return True
    return False


def main():
    if os.environ.get("CHECK") == "1":
        check()
        import threads
        threads.check()
        return
    dry = os.environ.get("DRY_RUN") == "1"
    if not dry and recently_posted("posted_log.json"):
        return
    # 한 게시글에 넣을 장수 (2장 이상이면 여러 장 넘겨 보는 캐러셀 게시글, 최대 10장)
    per_post = max(1, min(10, int(os.environ.get("PER_POST") or 1)))
    imgs = next_images(per_post)
    if not imgs:
        print("queue/ 에 올릴 이미지가 없습니다. 새 이미지를 넣어 주세요.")
        return

    captions = load_captions()
    from caption import build
    nums = [int(p.stem) for p in imgs if p.stem.isdigit()]
    caption = captions.get(imgs[0].name) or build(nums)
    base = (env("IMAGE_BASE_URL", required=not dry) or "https://example.com/queue").rstrip("/")
    urls = [f"{base}/{urllib.parse.quote(p.name)}" for p in imgs]

    print(f"올릴 이미지: {', '.join(p.name for p in imgs)}\n캡션: {caption!r}")
    if dry:
        print("[DRY_RUN] 실제 업로드는 하지 않았습니다.")
        return

    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")

    if len(imgs) == 1:
        cid = api("POST", f"{user_id}/media",
                  {"image_url": urls[0], "caption": caption, "access_token": token})["id"]
    else:
        children = []
        for u in urls:
            child = api("POST", f"{user_id}/media",
                        {"image_url": u, "is_carousel_item": "true", "access_token": token})["id"]
            wait_ready(child, token)
            children.append(child)
        cid = api("POST", f"{user_id}/media",
                  {"media_type": "CAROUSEL", "children": ",".join(children),
                   "caption": caption, "access_token": token})["id"]
    wait_ready(cid, token)

    result = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})
    print(f"게시 완료! media id = {result['id']}")

    # 쓰레드에도 같은 카드 올리기 (실패해도 인스타 기록은 남김)
    threads_id = None
    try:
        import threads
        from hooks import threads_text, threads_tag
        threads_id = threads.post(urls, threads_text(nums), threads_tag(nums))
    except Exception as e:
        print(f"[경고] 쓰레드 게시 실패: {e}")

    POSTED.mkdir(exist_ok=True)
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    for p in imgs:
        shutil.move(str(p), POSTED / p.name)
        log.append({"file": p.name, "media_id": result["id"], "threads_id": threads_id,
                    "posted_at": time.strftime("%Y-%m-%d %H:%M:%S")})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))

    # 같은 카드를 스토리(9:16)에도 올리기 (실패해도 피드 기록은 이미 저장됨)
    story_base = os.environ.get("STORY_BASE_URL", "").strip()
    if story_base:
        try:
            from story import post_stories
            post_stories(nums, user_id, token, story_base)
        except (Exception, SystemExit) as e:
            print(f"[경고] 스토리 게시 실패: {e}")


if __name__ == "__main__":
    main()
