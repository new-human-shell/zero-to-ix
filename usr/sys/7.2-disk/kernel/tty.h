#ifndef TTY_H
#define TTY_H
#include <types.h>
void tty_key(u8 ch);
int tty_read(u8 *target, unsigned capacity);
#endif
