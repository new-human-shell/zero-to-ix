#!/bin/sh
d=$(mktemp -d) || exit 1
srv=
trap 'test -z "$srv" || kill "$srv" 2>/dev/null; rm -rf "$d"' EXIT
echo 'ix served this file' > "$d/index.html"
netcat -L -s 127.0.0.1 -p 18647 httpd "$d" &
srv=$!
i=0
while ! curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18647/index.html -o "$d/got" 2>/dev/null; do
  i=$((i+1))
  [ "$i" -lt 5 ] || exit 1
  sleep 1
done
cmp "$d/index.html" "$d/got" || exit 1
curl --version | grep -q 'LibreSSL/4.4.1' || exit 1
echo 'curl: downloaded the guest HTTP response and compared its bytes'
