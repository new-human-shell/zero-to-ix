#!/bin/sh
file /lib/libc.a | grep -q 'ar archive' || exit 1
readelf -s /lib/crt1.o | grep -q 'GLOBAL.* _start$' || exit 1
readelf -s /lib/crt1.o | grep -q 'UND .*__libc_start_main$' || exit 1
grep -q 'VERSION "1.2.6"' /src/musl/obj/version.h || exit 1
test -f /include/stdio.h || exit 1
echo 'musl: crt1 defines _start and requests __libc_start_main'
