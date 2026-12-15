#!/bin/sh
set -eu
qemu-system-x86_64 --version | grep -F '11.0.5'
log=$(mktemp /tmp/ix-nested.XXXXXX)
status=0
qemu-system-x86_64 -L /lib -machine pc -accel tcg,thread=single -m 32 -nodefaults -display none -monitor none -serial none -no-reboot -boot a -drive file=/book/letter.img,format=raw,if=floppy,readonly=on -debugcon "file:$log" -global isa-debugcon.iobase=0xe9 -device isa-debug-exit,iobase=0xf4,iosize=4 || status=$?
test "$status" = 33
grep -Fx 'IX-IN-IX' "$log"
