#!/usr/bin/env bash
# 오늘 날짜 잠금화면 달력을 만들고 GitHub에 올린다.
#   ./publish.sh              오늘(KST) 기준 + 커밋 → push
#   ./publish.sh --no-push    이미지만 생성
set -euo pipefail
cd "$(dirname "$0")"

PUSH=1
ARGS=()
for a in "$@"; do
  if [ "$a" = "--no-push" ]; then PUSH=0; else ARGS+=("$a"); fi
done

python3 render.py ${ARGS[@]+"${ARGS[@]}"}

[ "$PUSH" = "1" ] || { echo "생성만 완료"; exit 0; }

STAMP=$(TZ=Asia/Seoul date '+%Y-%m-%d %H:%M KST')
git add -A
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  # 매일 이미지 1장이라 이력을 계속 쌓지 않고 한 커밋을 갱신한다(저장소 용량 유지).
  git commit -q --amend -m "lockscreen calendar ${STAMP}"
  git push -q --force origin main
else
  git commit -q -m "lockscreen calendar ${STAMP}"
  git push -q -u origin main
fi
echo "pushed: ${STAMP}"
