# JWNIX source in the ix kernel

The included renderer is the contiguous range from the comment before
make_vgaentry to the closing brace of terminal_putchar in
kernel/terminal.c at the last commit of Volume I, e9e9cb3. Its original
JWNIX cell packing, initialization and coordinate arithmetic appear in
the book's Chapter 6, Section 10 snapshot, 509afc6. Volume I commits
a0c4285 and b27a2d7 fix backspace at the edge and scrolling, and
bf3779d adds terminal input behavior. Use git blame on the inherited
file for individual lines. The byte-for-byte range is preserved after
the single origin comment in jwnix-terminal.inc.

The modern adapter supplies Linux user-memory checks, file operations,
a mutex, and a private 4,000-byte framebuffer. Writing form feed clears
the virtual display and homes the cursor. Other bytes pass through the
Volume I renderer. Reads return interleaved glyph and attribute bytes
as on an x86 VGA text screen. The virtual cursor has no hardware
register side effects. Multiple opens share the same screen.
