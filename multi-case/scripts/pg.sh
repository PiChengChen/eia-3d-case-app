# pg.sh pdf regex → 頁碼
n=$(pdfinfo $1 | awk '/Pages/{print $2}'); for p in $(seq 1 $n); do t=$(pdftotext -layout -f $p -l $p $1 - 2>/dev/null | grep -E "$2" | head -2 | sed 's/  */ /g' | tr '\n' ';' | cut -c1-110); [ -n "$t" ] && echo "$p: $t"; done
