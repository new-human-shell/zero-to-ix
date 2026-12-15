#include "tty.h"

/* Keyboard IRQ is the single producer. The syscall gate masks IRQs while reading. */
static u8 line[80];
static unsigned used, ready, consumed;

void tty_key(u8 ch)
{
    if (ready) return;
    if (ch == 8) {
        if (used) --used;
        return;
    }
    if (ch == '\n') {
        line[used++] = ch;
        ready = used;
    } else if (ch >= ' ' && ch < 127 && used + 1 < sizeof line) {
        line[used++] = ch;
    }
}

int tty_read(u8 *target, unsigned capacity)
{
    if (!capacity) return 0;
    if (!ready) return -11;
    unsigned n = 0;
    while (n < capacity && consumed < ready) target[n++] = line[consumed++];
    if (consumed == ready) used = ready = consumed = 0;
    return n;
}
