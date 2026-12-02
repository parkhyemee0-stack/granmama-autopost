# 인스타그램 게시글 자동 업로드 (하루 3개)

`queue/` 폴더에 넣어 둔 사진을 **하루 3번(오전 9시, 오후 1시, 오후 7시)** 하나씩 인스타그램 피드에 올립니다.
공식 Instagram API를 쓰기 때문에 계정 정지 위험이 없습니다.

## 1. 인스타그램 준비 (한 번만)
1. 인스타그램 앱 → 설정 → 계정 유형 → **프로페셔널 계정(크리에이터 또는 비즈니스)** 으로 전환
2. https://developers.facebook.com 에서 앱 만들기 → 제품에 **Instagram** 추가 → "Instagram 로그인을 통한 API 설정"
3. 내 인스타그램 계정을 연결하고 **액세스 토큰 생성** (권한: `instagram_business_basic`, `instagram_business_content_publish`)
4. 같은 화면에 나오는 **Instagram 사용자 ID**와 **토큰**을 메모해 두세요

> 토큰은 60일마다 만료됩니다. 만료 전에 개발자 페이지에서 새로 발급하거나 아래 주소로 연장해서 Secret을 바꿔 주세요.
> `https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=<토큰>`

## 2. GitHub 저장소 만들기
1. GitHub에 **Public** 저장소를 만들고 이 폴더의 파일을 모두 올립니다
   (인스타그램이 사진을 가져가려면 사진 주소가 공개되어 있어야 합니다)
2. 저장소 → Settings → Secrets and variables → Actions
   - **Secrets**: `IG_USER_ID`, `IG_ACCESS_TOKEN`
   - **Variables** (선택): `DEFAULT_CAPTION` — 캡션을 따로 안 적은 사진에 쓸 기본 문구

## 3. 사진 넣기
- `queue/` 에 **JPG** 사진을 넣고 커밋하세요. 파일 이름 순서대로 올라갑니다 (`001.jpg`, `002.jpg` …)
- 하루 3개씩 올라가니 일주일 치는 21장입니다
- 권장 비율: 정사각형 1:1 또는 세로 4:5
- 캡션은 `captions.csv`에 적습니다:

```csv
file,caption
001.jpg,"오늘의 사진 ☀️ #일상 #daily"
002.jpg,"맛있는 점심 🍜 #맛집"
```

올라간 사진은 자동으로 `posted/` 로 옮겨지고 `posted_log.json` 에 기록됩니다.

## 시간 바꾸기
`.github/workflows/post.yml` 의 `cron` 줄을 고치세요. **UTC 기준**이라 한국시간에서 9시간을 빼야 합니다.
(예: 한국 오후 9시 = `0 12 * * *`)  GitHub 예약 실행은 몇 분~수십 분 늦게 시작될 수 있습니다.

## 테스트
- 실제로 올리지 않고 확인: `DRY_RUN=1 python3 post.py`
- 지금 바로 하나 올리기: GitHub 저장소 → Actions → "Instagram 자동 게시" → **Run workflow**
