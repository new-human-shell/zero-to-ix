#!/bin/sh
d=$(mktemp -d) || exit 1
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 1
git init -q original || exit 1
cd original || exit 1
git config user.email reader@localhost || exit 1
git config user.name Reader || exit 1
printf 'first\n' > note || exit 1
git add note || exit 1
git commit -qm first || exit 1
printf 'second\n' >> note || exit 1
git commit -qam second || exit 1
cd .. || exit 1
git clone -q original copy || exit 1
[ "$(git -C copy rev-list --count HEAD)" -eq 2 ] || exit 1
cmp original/note copy/note || exit 1
[ "$(git -C copy show HEAD~1:note)" = first ] || exit 1
printf 'all:\n\t@echo rebuilt\n' > Makefile || exit 1
[ "$(make -s)" = rebuilt ] || exit 1
echo 'git: two commits survived a clone and their file contents differ'
