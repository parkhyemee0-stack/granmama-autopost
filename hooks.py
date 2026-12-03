"""쓰레드용 글: 첫 줄 후킹 멘트 + 문장 요약 + 참여 유도 + 주제 태그(1개).

후킹 멘트와 주제 태그는 카드 번호에 따라 돌아가며 써서 매번 조금씩 달라집니다.
"""
from caption import build

HOOKS = [
    "요즘 마음이 지친 사람만 읽고 가렴 👵",
    "할머니가 80년 살아 보니 이것만은 확실하더라.",
    "젊을 때 누가 이 말 해줬으면 좋았을 텐데.",
    "돈보다 먼저 알아야 할 게 있단다 💸",
    "오늘 이 글 본 사람은 운이 좋은 거야 🍀",
    "힘든 날, 딱 1분만 읽고 가렴.",
    "부자 할머니가 손주한테만 해주는 이야기 🤫",
    "이건 학교에서 안 가르쳐 준단다.",
    "지금 흔들리고 있다면 이 말 꼭 기억하렴.",
    "성공한 사람들은 다 아는데 아무도 말 안 해주는 것.",
]

# 쓰레드는 글 하나에 주제 태그 1개만 붙습니다(쓰레드 규칙).
# 한국 쓰레드에서 사람들이 많이 보고 검색하는 큰 주제로 돌려 씁니다.
TAGS = ["좋은글", "명언", "자기계발", "동기부여", "위로", "인생", "공감"]

ENDING = "공감되면 ❤️ 누르고, 필요한 사람한테 공유해 주렴.\n매일 아침 7시반·12시·21시, 할머니의 한마디 👵"


def threads_text(numbers):
    key = numbers[0]
    hook = HOOKS[key % len(HOOKS)]
    body = build(numbers, tags=False).split("\n\n")[0]  # 요약 부분만
    return f"{hook}\n\n{body}\n\n{ENDING}"


def threads_tag(numbers):
    return TAGS[numbers[0] % len(TAGS)]


if __name__ == "__main__":
    for nums in ([22, 23, 24], [25, 26, 27]):
        print(f"#{threads_tag(nums)}\n{threads_text(nums)}\n{'-' * 30}")
