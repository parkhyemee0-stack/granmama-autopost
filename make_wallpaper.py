#!/usr/bin/env python3
"""[할머니의 한마디] 휴대폰 배경화면 (판매용 팩).

카드와 같은 노트 디자인. 잠금화면 시계(위)와 아래 버튼을 피해 가운데 아래쪽에 글을 둡니다.
기본 크기 1179x2556 (최신 아이폰). 갤럭시는 --size 1080x2340.
"""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "fonts" / "Shilla_Culture-M.otf"
PAPER, LINE, INK = (255, 255, 255), (234, 234, 234), (0, 0, 0)
HIGHLIGHT = (255, 238, 135)  # 형광펜 노랑 (카드와 같은 색)


def wallpaper(lines, out, size=(1179, 2556)):
    W, H = size
    k = W / 1080
    gap, margin = round(90 * k), round(80 * k)
    img = Image.new("RGB", size, PAPER)
    d = ImageDraw.Draw(img)
    first = H % gap // 2 + gap // 2
    rules = list(range(first, H, gap))
    for y in rules:
        d.rectangle([margin, y, W - margin, y + 1], fill=LINE)

    f_title = ImageFont.truetype(str(FONT), round(40 * k))
    f_body = ImageFont.truetype(str(FONT), round(50 * k))
    maxw = W - 2 * margin - round(20 * k)
    wrapped, last = [], 0
    for n, l in enumerate(lines):
        if n == len(lines) - 1:
            last = len(wrapped)  # 마지막 문장이 시작되는 줄
        cur = ""
        for w in l.split(" "):
            t = f"{cur} {w}".strip()
            if cur and d.textlength(t, font=f_body) > maxw:
                wrapped.append(cur); cur = w
            else:
                cur = t
        wrapped.append(cur)

    # 화면 높이의 약 52% 지점에 있는 줄부터 시작 (시계 아래)
    start = min(range(len(rules)), key=lambda i: abs(rules[i] - H * 0.52))
    lift = round(22 * k)
    d.text((W / 2, rules[start - 1] - lift), "@rich__granmama", font=f_title, fill=(150, 150, 150), anchor="ms")
    d.text((W / 2, rules[start] - lift), "[할머니의 한마디]", font=f_title, fill=INK, anchor="ms")
    fs = round(50 * k)
    for i in range(last, len(wrapped)):  # 형광펜: 마지막 문장 글자 뒤에 노란 띠
        y = rules[start + 2 + i] - lift
        w = d.textlength(wrapped[i], font=f_body)
        pad = round(10 * k)
        d.rectangle((W / 2 - w / 2 - pad, y - fs * 0.55, W / 2 + w / 2 + pad, y + fs * 0.18), fill=HIGHLIGHT)
    for i, l in enumerate(wrapped):
        d.text((W / 2, rules[start + 2 + i] - lift), l, font=f_body, fill=INK, anchor="ms")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("numbers", help="쉼표로 구분한 번호, 예: 10,21,30")
    p.add_argument("--size", default="1179x2556")
    p.add_argument("--out", default="wallpapers")
    a = p.parse_args()
    size = tuple(map(int, a.size.split("x")))
    want = [int(x) for x in a.numbers.split(",")]
    rows = {int(r["no"]): r["text"] for r in csv.DictReader((ROOT / "sayings.csv").open(encoding="utf-8"))}
    for i, n in enumerate(want, 1):
        print(wallpaper([s.strip() for s in rows[n].split("|")], Path(a.out) / f"{i:02d}.png", size))
