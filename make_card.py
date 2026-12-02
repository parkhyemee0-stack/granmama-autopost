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
MAX_WIDTH = 920        # 노트 줄 폭(80~1000) 안에 들어가게


def make_card(no, lines, out, font_path=DEFAULT_FONT):
    img = Image.open(BACKGROUND).convert("RGB")
    W, _ = img.size
    d = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(str(font_path), TITLE_SIZE)
    size = BODY_SIZE
    f_body = ImageFont.truetype(str(font_path), size)
    while size > 30 and max(d.textlength(l, font=f_body) for l in lines) > MAX_WIDTH:
        size -= 2
        f_body = ImageFont.truetype(str(font_path), size)

    d.text((W / 2, TITLE_BASELINE), f"[할머니의 한마디 {no:03d}]", font=f_title, fill=INK, anchor="ms")
    for i, line in enumerate(lines):
        d.text((W / 2, BODY_BASELINE + LEADING * i), line, font=f_body, fill=INK, anchor="ms")

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=95)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no", type=int, required=True)
    p.add_argument("--text", required=True, help="줄은 | 로 구분")
    p.add_argument("--out", required=True)
    p.add_argument("--font", default=str(DEFAULT_FONT))
    a = p.parse_args()
    print(make_card(a.no, [s.strip() for s in a.text.split("|")], a.out, a.font))
