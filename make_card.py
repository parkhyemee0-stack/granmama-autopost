#!/usr/bin/env python3
"""[할머니의 한마디] 카드 이미지 생성기.

사용자의 Photoshop 템플릿(reels_notepad_ipad.psd)과 같은 모양으로 만듭니다.
- 배경: assets/background.jpg (PSD의 '배경' 레이어, 1080x1920)
- 글꼴: 신라문화체 M (fonts/Shilla_Culture-M.otf)
- 제목 40px, 본문 50px, 줄 간격 87px, 가운데 정렬, 검정

사용 예:
  python make_card.py --no 14 --text "첫 줄|둘째 줄|셋째 줄" --out queue/014.jpg
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BACKGROUND = ROOT / "assets" / "background.jpg"
DEFAULT_FONT = ROOT / "fonts" / "Shilla_Culture-M.otf"

INK = (0, 0, 0)
TITLE_SIZE, BODY_SIZE = 40, 50
TITLE_BASELINE = 707   # PSD에서 잰 값
BODY_BASELINE = 900    # 본문 첫 줄
LEADING = 87
HIGHLIGHT = (255, 238, 135)  # 형광펜 노랑
HANDLE = "@rich__granmama"   # 원래 게시물처럼 제목 위에 연한 회색으로
HANDLE_SIZE = 40
HANDLE_BASELINE = 626
HANDLE_INK = (150, 150, 150)
MAX_WIDTH = 920        # 노트 줄 폭(80~1000) 안에 들어가게


FEED_CROP = (0, 250, 1080, 1600)  # 피드용 4:5 (1080x1350) — 인스타 API는 9:16 피드 사진을 받지 않습니다


def wrap(d, line, font):
    """줄이 노트 폭을 넘으면 띄어쓰기 기준으로 다음 줄로 넘깁니다."""
    out, cur = [], ""
    for word in line.split(" "):
        test = f"{cur} {word}".strip()
        if cur and d.textlength(test, font=font) > MAX_WIDTH:
            out.append(cur)
            cur = word
        else:
            cur = test
    return out + [cur]


STORY_KEYWORDS = "부자 할머니 돈 공부 인생 조언 좋은 글귀 명언 재테크 위로 동기부여 자기계발 할머니의 한마디"


def hide_keywords(out, font_path=DEFAULT_FONT):
    """스토리 맨 아래에 배경과 거의 같은 색으로 검색 키워드를 작게 숨겨 넣습니다."""
    img = Image.open(out).convert("RGB")
    W, H = img.size
    d = ImageDraw.Draw(img)
    y = H - 60
    r, g, b = img.getpixel((W // 2, y))
    f = ImageFont.truetype(str(font_path), 22)
    d.text((W / 2, y), STORY_KEYWORDS, font=f, fill=(max(r - 4, 0), max(g - 4, 0), max(b - 4, 0)), anchor="ms")
    img.save(out, "JPEG", quality=95)
    return out


def make_card(no, lines, out, font_path=DEFAULT_FONT, full=False, body_size=BODY_SIZE, leading=LEADING, stroke=0, body_top=BODY_BASELINE, highlight=(-1,), title=None, handle=HANDLE, handle_font=None, handle_size=HANDLE_SIZE, title_font=None, title_size=TITLE_SIZE):
    img = Image.open(BACKGROUND).convert("RGB")
    W, _ = img.size
    d = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(str(title_font or font_path), title_size)
    f_body = ImageFont.truetype(str(font_path), body_size)
    lines = [w for l in lines for w in wrap(d, l, f_body)]

    if handle:
        f_handle = ImageFont.truetype(str(handle_font or font_path), handle_size)
        d.text((W / 2, HANDLE_BASELINE), handle, font=f_handle, fill=HANDLE_INK, anchor="ms")
    d.text((W / 2, TITLE_BASELINE), title or f"[할머니의 한마디 {no:03d}]", font=f_title, fill=INK, anchor="ms")
    for i in highlight:  # 형광펜: 글자 뒤에 노란 띠
        i = i % len(lines)
        y = body_top + leading * i
        w = d.textlength(lines[i], font=f_body)
        d.rectangle((W / 2 - w / 2 - 10, y - body_size * 0.55, W / 2 + w / 2 + 10, y + body_size * 0.18), fill=HIGHLIGHT)
    for i, line in enumerate(lines):
        d.text((W / 2, body_top + leading * i), line, font=f_body, fill=INK, anchor="ms",
               stroke_width=stroke, stroke_fill=INK)

    if not full:
        img = img.crop(FEED_CROP)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=95)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no", type=int, required=True)
    p.add_argument("--text", required=True, help="줄은 | 로 구분")
    p.add_argument("--out", required=True)
    p.add_argument("--font", default=str(DEFAULT_FONT))
    p.add_argument("--full", action="store_true", help="9:16 원본 크기(릴스용)로 저장")
    a = p.parse_args()
    print(make_card(a.no, [s.strip() for s in a.text.split("|")], a.out, a.font, a.full))
