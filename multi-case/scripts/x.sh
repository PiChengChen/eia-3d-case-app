# x.sh file a,b [width]
sed -n "$2p" $1 | grep -v '^\s*$' | sed -E 's/^ +//;s/ {3,}/|/g;s/  +/ /g' | cut -c1-${3:-150}
