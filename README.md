# lockscreen-calendar

아이폰 잠금화면용 달력 이미지를 매일 자동으로 만들어 주는 저장소입니다.
그날의 한국 시간(KST)을 기준으로 이번 달 달력, 오늘 표시, D-day, 주요 일정을 그려
`today.png` (1170×2532)로 저장합니다.

## 이미지 주소 (아이폰 단축어에 넣는 값)

```
https://raw.githubusercontent.com/wkddlsdn7777-sudo/lockscreen-calendar/main/today.png
```

## 쓰는 법

```bash
python3 render.py                 # today.png 생성
python3 render.py --date 2027-02-07   # 다른 날짜로 미리보기
python3 render.py --no-shot       # 이미지 없이 계산 결과만 확인
./publish.sh                      # 생성 후 GitHub에 push
./publish.sh --no-push            # 생성만
```

`publish.sh`는 매일 같은 커밋을 갱신(`--amend --force`)해서 저장소가 계속 커지지 않게 합니다.

## 일정 추가 / 수정 — `events.json`

```json
{"date": "2026-12-09", "title": "대구시 시민기자단 마감", "emoji": "📰", "ring": false, "list": true}
```

| 키 | 뜻 |
|---|---|
| `date` | `YYYY-MM-DD` |
| `end` | (선택) 여러 날 일정의 마지막 날 |
| `title` | KEY DATES에 보일 문구 |
| `emoji` | 목록 앞 아이콘 |
| `ring` | 달력에서 그날을 동그라미로 강조 (기본 true) |
| `list` | 아래 KEY DATES 목록에 표시 (기본 true) |
| `accent` | 코랄색으로 강조 |

달력에 작은 점만 찍고 목록 아래 한 줄로 설명하고 싶으면 `dots`에 넣습니다.

```json
"dots": [{"label": "녹음 제출일", "color": "#a6b6ff", "dates": ["2026-12-09", "2026-12-14"]}]
```

`meta`에서 결혼 D-day(`wedding_date`), 문구(`wedding_label`, `goal_note`), 해마다 코랄로
강조할 날(`accent_md`, 기본 `12-25`)을 바꿀 수 있습니다.

## 구성

| 파일 | 역할 |
|---|---|
| `render.py` | 날짜 계산 + HTML 렌더 + PNG 저장 |
| `template.html` | 디자인(잠금화면 레이아웃·색·글꼴 크기) |
| `events.json` | 일정 데이터 |
| `holidays_kr.json` | 한국 공휴일·대체공휴일 표 (2026~2034) |
| `bg.png` | 배경 그라데이션 |
| `today.png` | 결과 이미지 |

## 참고

- 공휴일 표는 2026~2034년치를 미리 계산해 둔 것이라 실행할 때 인터넷이 필요 없습니다.
  범위를 넘어가면 공휴일 색만 빠지고 나머지는 정상 동작합니다.
- `raw.githubusercontent.com`은 파일당 약 5분 캐시가 있습니다. 자정 직후 갱신한 이미지는
  몇 분 뒤부터 최신이 됩니다.
- 요구 사항: `playwright`(chromium), `pillow`, `numpy`. `python3 -m playwright install chromium` 필요.
