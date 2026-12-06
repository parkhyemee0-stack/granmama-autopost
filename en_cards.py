"""영어 계정(@ask.rich.granny) 카드 생성: sayings_en.csv → en/queue (피드), en/stories (9:16)."""
import csv
from PIL import Image, ImageDraw, ImageFont
from make_card import make_card, MAX_WIDTH, BACKGROUND

P = "/System/Library/Fonts/Supplemental/"
BODY, SIZE = P + "Apple Chancery.ttf", 44
KW = dict(font_path=BODY, body_size=SIZE, handle="@ask.rich.granny", handle_font=P + "Savoye LET.ttc", handle_size=52, title_font=P + "Savoye LET.ttc", title_size=54)
d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
f = ImageFont.truetype(BODY, SIZE)


def balance(line):
    """노트 폭을 넘는 줄은 가운데에 가까운 띄어쓰기에서 반으로 나눕니다."""
    if d.textlength(line, font=f) <= MAX_WIDTH:
        return [line]
    sp = [i for i, c in enumerate(line) if c == " "]
    i = min(sp, key=lambda i: abs(d.textlength(line[:i], font=f) - d.textlength(line[i + 1:], font=f)))
    return balance(line[:i]) + balance(line[i + 1:])


for r in csv.DictReader(open("sayings_en.csv")):
    no, src = int(r["no"]), r["text"].split("|")
    lines, last = [], []
    for j, l in enumerate(src):
        parts = balance(l)
        lines += parts
    hl = tuple(range(-len(balance(src[-1])), 0))
    t = f"[Granny's Advice #{no:03d}]"
    make_card(no, lines, f"en/queue/{no:03d}.jpg", title=t, highlight=hl, **KW)
    make_card(no, lines, f"en/stories/{no:03d}.jpg", full=True, title=t, highlight=hl, **KW)
print("done")
