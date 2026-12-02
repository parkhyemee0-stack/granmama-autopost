#!/usr/bin/env python3
"""[할머니의 한마디] 카드 이미지 생성기.

줄 노트 배경 위에 손글씨로 계정명, 번호, 세 줄 문장을 씁니다.

사용 예:
  python make_card.py --no 10 --text "첫 줄|둘째 줄|셋째 줄" --out queue/010.jpg
  python make_card.py --no 10 --text "..." --font fonts/Nanum-Mago.ttf --size 1080x1920
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DEFAULT_FONT = ROOT / "fonts" / "Nanum-Dahaeng.ttf"
HANDLE = "@rich__granmama"

PAPER = (253, 252, 249)
LINE = (226, 226, 224)
INK = (30, 30, 30)
SOFT = (150, 150, 150)


def make_card(no, lines, out, font_path=DEFAULT_FONT, size=(1080, 1350)):
    W, H = size
    img = Image.new("RGB", size, PAPER)
    d = ImageDraw.Draw(img)

    gap = int(W * 0.074)  # 줄 간격 (노트 줄)
    margin = int(W * 0.08)
    for y in range(gap // 2, H, gap):
        d.line([(margin, y), (W - margin, y)], fill=LINE, width=2)

    f_handle = ImageFont.truetype(str(font_path), int(W * 0.030))
    f_title = ImageFont.truetype(str(font_path), int(W * 0.040))
    f_body = ImageFont.truetype(str(font_path), int(W * 0.056))

    # 본문 폭이 넘치면 글자 크기를 줄입니다
    body_size = int(W * 0.056)
    while body_size > 20 and max(d.textlength(l, font=f_body) for l in lines) > W - 2 * margin:
        body_size -= 2
        f_body = ImageFont.truetype(str(font_path), body_size)

    title = f"[할머니의 한마디 {no:03d}]"
    block = [(HANDLE, f_handle, SOFT), (title, f_title, INK), None] + [(l, f_body, INK) for l in lines]
    step = gap  # 노트 줄 위에 한 줄씩
    total = step * len(block)
    y0 = (H - total) // 2
    y0 = y0 - (y0 % gap) + gap // 2  # 노트 줄에 맞춤
    for i, item in enumerate(block):
        if item is None:
            continue
        text, font, color = item
        base = y0 + step * i + step - int(step * 0.18)  # 줄 바로 위에 글자 밑선
        d.text((W / 2, base), text, font=font, fill=color, anchor="ms")

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=92)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no", type=int, required=True)
    p.add_argument("--text", required=True, help="줄은 | 로 구분")
    p.add_argument("--out", required=True)
    p.add_argument("--font", default=str(DEFAULT_FONT))
    p.add_argument("--size", default="1080x1350")
    a = p.parse_args()
    w, h = map(int, a.size.split("x"))
    print(make_card(a.no, [s.strip() for s in a.text.split("|")], a.out, a.font, (w, h)))
