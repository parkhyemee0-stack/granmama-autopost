#!/usr/bin/env python3
"""[할머니의 한마디] 릴스 자동 업로드.

sayings.csv 에서 아직 릴스로 안 올린 다음 번호를 골라
9:16 카드 → 정지 화면 영상(MP4, 소리 없음) 으로 만들고, Instagram API 로 릴스 게시합니다.
영상은 GitHub 에 올리지 않고 Instagram 업로드 서버로 바로 보냅니다(resumable upload).

환경변수: IG_USER_ID, IG_ACCESS_TOKEN, DEFAULT_CAPTION(선택),
          REELS_START(선택, 기본 10), REELS_SECONDS(선택, 기본 10), DRY_RUN=1
"""
import csv
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from make_card import make_card
from post import api, env, API_VERSION

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "reels_log.json"
WORK = ROOT / "build"


def next_saying():
    done = {e["no"] for e in json.loads(LOG.read_text())} if LOG.exists() else set()
    start = int(os.environ.get("REELS_START") or 10)
    with (ROOT / "sayings.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            n = int(r["no"])
            if n >= start and n not in done:
                return n, [s.strip() for s in r["text"].split("|")]
    return None, None


def pick_music(no):
    """music/ 폴더에 음악이 있으면 번호마다 돌아가며 고르고, 곡의 다른 구간을 씁니다."""
    files = sorted(p for p in (ROOT / "music").glob("*") if p.suffix.lower() in {".m4a", ".mp3", ".wav", ".aac"})
    if not files:
        return None, 0
    track = files[no % len(files)]
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(track)],
        capture_output=True, text=True, check=True).stdout.strip())
    secs = float(os.environ.get("REELS_SECONDS") or 10)
    span = max(dur - secs - 2, 0)
    start = (no * 17.3) % span if span else 0
    return track, start


def add_hook(img_path, no):
    """릴스 위쪽에 후킹 문구를 크게 넣습니다(처음 1~3초에 눈길을 잡도록)."""
    from PIL import Image, ImageDraw, ImageFont
    from hooks import HOOKS
    import re
    from make_card import DEFAULT_FONT
    img = Image.open(img_path).convert("RGB")
    W = img.size[0]
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(DEFAULT_FONT), 58)
    text = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]", "", HOOKS[no % len(HOOKS)]).strip()
    lines = [text]
    if d.textlength(text, font=font) > 820 and " " in text:  # 길면 가운데 띄어쓰기에서 두 줄로
        mid = len(text) / 2
        cut = min((i for i, ch in enumerate(text) if ch == " "), key=lambda i: abs(i - mid))
        lines = [text[:cut], text[cut + 1:]]
    base = 470 - 82 * (len(lines) - 1)
    for i, line in enumerate(lines):
        y = base + 82 * i
        w = d.textlength(line, font=font)
        d.rectangle((W / 2 - w / 2 - 14, y - 38, W / 2 + w / 2 + 12, y + 10), fill=(255, 236, 140))  # 형광펜
        d.text((W / 2, y), line, font=font, fill=(0, 0, 0), anchor="ms")
    img.save(img_path, "JPEG", quality=95)
    return img_path


def add_granma(img_path, size=300):
    """본문 아래에 프로필 할머니 사진을 동그랗게 넣습니다(assets/granma.jpg)."""
    from PIL import Image, ImageDraw
    face = ROOT / "assets" / "granma.jpg"
    if not face.exists():
        return img_path
    img = Image.open(img_path).convert("RGB")
    W = img.size[0]
    gray = img.convert("L").crop((0, 850, W, 1600)).point(lambda v: 255 if v < 80 else 0)
    box = gray.getbbox()  # 본문 글씨가 끝나는 곳 찾기
    top = 850 + (box[3] if box else 300) + 80
    pic = Image.open(face).convert("RGB").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4, size * 4), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    x = (W - size) // 2
    ImageDraw.Draw(img).ellipse((x - 8, top - 8, x + size + 8, top + size + 8), fill=(255, 236, 140))  # 노란 테두리
    img.paste(pic, (x, top), mask)
    img.save(img_path, "JPEG", quality=95)
    return img_path


def make_video(no, lines):
    WORK.mkdir(exist_ok=True)
    img = make_card(no, lines, WORK / f"{no:03d}.jpg", full=True)
    out = WORK / f"{no:03d}.mp4"
    secs = float(os.environ.get("REELS_SECONDS") or 10)
    # 소리 없는 릴스: 오디오 트랙 자체를 넣지 않습니다 (music/ 폴더도 쓰지 않음)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", "30", "-i", str(img),
        "-t", f"{secs}", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "30",
        "-an",
        "-shortest", "-movflags", "+faststart", str(out),
    ], check=True)
    return out


def upload(container_id, path, token):
    data = path.read_bytes()
    req = urllib.request.Request(
        f"https://rupload.facebook.com/ig-api-upload/{API_VERSION}/{container_id}",
        data=data, method="POST",
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"영상 업로드 오류 {e.code}: {e.read().decode()}")


def prepare(user_id, token, video, caption, tries=4):
    """영상을 올리고 처리가 끝난 컨테이너 ID를 돌려줍니다.

    인스타 서버가 가끔 영상을 거절해서(ProcessingFailedError), 실패하면 새 컨테이너로 다시 시도합니다.
    게시(media_publish) 전 단계만 반복하므로 같은 릴스가 두 번 올라가지 않습니다.
    """
    for n in range(1, tries + 1):
        try:
            cid = api("POST", f"{user_id}/media", {
                "media_type": "REELS", "upload_type": "resumable", "caption": caption,
                "share_to_feed": "true", "access_token": token})["id"]
            upload(cid, video, token)
            for _ in range(60):  # 영상 처리는 최대 5분 기다림
                st = api("GET", cid, {"fields": "status_code,status", "access_token": token})
                if st.get("status_code") == "FINISHED":
                    return cid
                if st.get("status_code") == "ERROR":
                    sys.exit(f"영상 처리 실패: {st}")
                time.sleep(5)
            sys.exit("영상 처리 시간 초과")
        except (SystemExit, OSError) as e:  # OSError: 네트워크 끊김·시간 초과
            if n == tries:
                raise
            print(f"[경고] 릴스 업로드 {n}번째 실패, {15 * n}초 뒤 다시 시도: {e}", flush=True)
            time.sleep(15 * n)


def main():
    from post import recently_posted
    if os.environ.get("DRY_RUN") != "1" and recently_posted(str(LOG)):
        return
    no, lines = next_saying()
    if no is None:
        print("릴스로 올릴 새 문장이 없습니다. sayings.csv 에 문장을 추가해 주세요.")
        return
    video = make_video(no, lines)
    from caption import build
    caption = build([no])
    print(f"릴스: {no:03d} ({video.stat().st_size // 1024}KB)\n캡션: {caption!r}")
    if os.environ.get("DRY_RUN") == "1":
        print("[DRY_RUN] 실제 업로드는 하지 않았습니다.")
        return

    user_id = env("IG_USER_ID").strip()
    token = env("IG_ACCESS_TOKEN").strip().strip('"').strip("'")
    cid = prepare(user_id, token, video, caption)
    result = api("POST", f"{user_id}/media_publish", {"creation_id": cid, "access_token": token})
    print(f"릴스 게시 완료! media id = {result['id']}")
    entry = {"no": no, "media_id": result["id"], "posted_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:  # 유튜브 쇼츠에도 올리기 (실패해도 인스타 게시는 유지)
        from youtube import upload_short
        title = f"[할머니의 한마디 {no:03d}] " + lines[0].rstrip(",. ")
        yt = upload_short(video, title, caption, ["부자할머니", "인생조언", "돈공부", "명언", "좋은글"])
        if yt:
            entry["youtube_id"] = yt
    except Exception as e:
        print(f"유튜브 업로드 실패(인스타는 정상 게시됨): {e}")
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    log.append(entry)
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
