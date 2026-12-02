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


def next_image():
    files = sorted(p for p in QUEUE.glob("*") if p.suffix.lower() in EXTS)
    return files[0] if files else None


def check():
    """게시하지 않고 토큰과 계정 연결만 확인합니다."""
    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")
    kind = "Facebook(EAA)" if token.startswith("EAA") else "Instagram(IG)" if token.startswith("IG") else "알 수 없음"
    print(f"토큰 종류: {kind}, 길이: {len(token)}자")
    info = api("GET", user_id, {"fields": "username,media_count", "access_token": token})
    print(f"연결 확인 완료: @{info.get('username')} (게시물 {info.get('media_count')}개)")


def main():
    if os.environ.get("CHECK") == "1":
        check()
        return
    dry = os.environ.get("DRY_RUN") == "1"
    img = next_image()
    if not img:
        print("queue/ 에 올릴 이미지가 없습니다. 새 이미지를 넣어 주세요.")
        return

    caption = load_captions().get(img.name) or os.environ.get("DEFAULT_CAPTION", "")
    base = env("IMAGE_BASE_URL", required=not dry) or "https://example.com/queue"
    image_url = f"{base.rstrip('/')}/{urllib.parse.quote(img.name)}"

    print(f"올릴 이미지: {img.name}\n이미지 주소: {image_url}\n캡션: {caption!r}")
    if dry:
        print("[DRY_RUN] 실제 업로드는 하지 않았습니다.")
        return

    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")

    # 1) 미디어 컨테이너 생성
    container = api("POST", f"{user_id}/media",
                    {"image_url": image_url, "caption": caption, "access_token": token})
    cid = container["id"]

    # 2) 처리 완료 대기
    for _ in range(30):
        status = api("GET", cid, {"fields": "status_code", "access_token": token})
        code = status.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            sys.exit(f"이미지 처리 실패: {status}")
        time.sleep(5)
    else:
        sys.exit("이미지 처리 시간 초과")

    # 3) 게시
    result = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})
    print(f"게시 완료! media id = {result['id']}")

    # 4) 기록 & 파일 이동
    POSTED.mkdir(exist_ok=True)
    shutil.move(str(img), POSTED / img.name)
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    log.append({"file": img.name, "media_id": result["id"],
                "posted_at": time.strftime("%Y-%m-%d %H:%M:%S")})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
