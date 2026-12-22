#!/usr/bin/env python3
"""움직이는 릴스 화면: 큰 제목 → 문장이 한 줄씩 써지고 → 마지막 줄에 형광펜이 칠해집니다.

사용 예: python reel_anim.py --hook "제목 첫 줄|둘째 줄" --text "문장|문장" --out build/frames
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from make_card import BACKGROUND, DEFAULT_FONT, HANDLE, HANDLE_INK, HIGHLIGHT, INK, wrap

FPS = 30
HOOK_SIZE, HOOK_TOP, HOOK_LEADING = 88, 450, 118
BODY_SIZE, BODY_TOP, BODY_LEADING = 62, 860, 112
FIRST, WRITE, GAP, SWEEP, HOLD = 1.0, 0.9, 0.25, 0.6, 3.2  # 초
FACE = Path(__file__).resolve().parent / "assets" / "granma.jpg"


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 2


def frames(hook, lines):
    """영상 프레임(PIL 이미지)을 차례로 돌려줍니다. 첫 프레임부터 제목이 보입니다."""
    base = Image.open(BACKGROUND).convert("RGB")
    W, H = base.size
    d = ImageDraw.Draw(base)
    fh, fb = (ImageFont.truetype(str(DEFAULT_FONT), s) for s in (HOOK_SIZE, BODY_SIZE))
    hook = [w for l in hook for w in wrap(d, l, fh)]
    src = [wrap(d, l, fb) for l in lines]
    body = [w for s in src for w in s]
    n_mark = len(src[-1])  # 마지막 문장은 두 줄로 나뉘어도 모두 칠함

    d.text((W / 2, 300), HANDLE, font=ImageFont.truetype(str(DEFAULT_FONT), 40), fill=HANDLE_INK, anchor="ms")
    for i, l in enumerate(hook):
        d.text((W / 2, HOOK_TOP + HOOK_LEADING * i), l, font=fh, fill=INK, anchor="ms", stroke_width=1, stroke_fill=INK)

    def box(i):
        w, y = d.textlength(body[i], font=fb), BODY_TOP + BODY_LEADING * i
        return W / 2 - w / 2 - 14, y - BODY_SIZE * 0.62, W / 2 + w / 2 + 14, y + BODY_SIZE * 0.22

    text = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(text)
    for i, l in enumerate(body):
        td.text((W / 2, BODY_TOP + BODY_LEADING * i), l, font=fb, fill=255, anchor="ms")

    size = 260
    face = mask = None
    if FACE.exists():
        face = Image.open(FACE).convert("RGB").resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size * 4, size * 4), fill=255)
        mask = mask.resize((size, size), Image.LANCZOS)
    fy = int(BODY_TOP + BODY_LEADING * (len(body) - 1) + 90)

    wrote = FIRST + len(body) * (WRITE + GAP)
    marked = wrote + n_mark * SWEEP
    for f in range(round((marked + HOLD) * FPS)):
        t = f / FPS
        img = base.copy()
        di = ImageDraw.Draw(img)
        for k in range(n_mark):  # 형광펜
            p = ease((t - wrote - k * SWEEP) / SWEEP)
            if p > 0:
                x0, y0, x1, y1 = box(len(body) - n_mark + k)
                di.rectangle((x0, y0, x0 + (x1 - x0) * p, y1), fill=HIGHLIGHT)
        shown = Image.new("L", (W, H), 0)
        for i in range(len(body)):  # 왼쪽부터 써지는 글씨
            p = min(max((t - FIRST - i * (WRITE + GAP)) / WRITE, 0), 1)
            if p > 0:
                x0, _, x1, _ = box(i)
                y = BODY_TOP + BODY_LEADING * i
                r = (0, y - 80, int(x0 + (x1 - x0) * p), y + 32)
                shown.paste(text.crop(r), r[:2])
        img.paste(INK, (0, 0), shown)
        a = ease((t - marked) / 0.5)
        if face and a > 0:
            x = (W - size) // 2
            img.paste(face, (x, fy), mask.point(lambda v: int(v * a)))
        yield img


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hook", required=True)
    p.add_argument("--text", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i, img in enumerate(frames(a.hook.split("|"), a.text.split("|"))):
        img.save(out / f"{i:04d}.jpg", quality=95)
    print(i + 1, "프레임")


if __name__ == "__main__":
    main()
