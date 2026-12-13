#!/bin/sh
# 새 글 파일을 만들고 편집기로 연다.
# 사용: ./new.sh            -> posts/2026-12-13-2130.md
#       ./new.sh some-slug  -> posts/2026-12-13-some-slug.md
cd "$(dirname "$0")" || exit 1
name="$(date +%Y-%m-%d)-${1:-$(date +%H%M)}"
f="posts/$name.md"
[ -e "$f" ] || printf '# \n\n' > "$f"
echo "$f"
${EDITOR:-open -t} "$f"
