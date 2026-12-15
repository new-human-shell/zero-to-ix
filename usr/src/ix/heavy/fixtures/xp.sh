#!/bin/sh
set -eu
xp --help | grep -F 'xp minimal'
work=$(mktemp -d /tmp/ix-media.XXXXXX)
printf XPKERNEL > "$work/kernel"
printf XPINITRD > "$work/initrd"
iso "$work/kernel" "$work/initrd" "$work/lesson.iso"
# CD001 is the identifier at byte one of the primary ISO 9660 volume descriptor.
sig=$(dd if="$work/lesson.iso" bs=1 skip=32769 count=5 2>/dev/null)
test "$sig" = CD001
iso "$work/kernel" "$work/initrd" "$work/repeat.iso"
cmp "$work/lesson.iso" "$work/repeat.iso"
printf 'XP-ISO=%s (two identical images)\n' "$sig"
