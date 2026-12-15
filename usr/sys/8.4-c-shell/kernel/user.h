#ifndef USER_H
#define USER_H
#include <types.h>
#define USER_BASE 0x400000u
#define USER_TOP  (USER_BASE + 2 * 4096)
/* Syscall arguments are segment offsets, C pointers here are linear. */
static inline u32 user_address(u32 offset) { return USER_BASE + offset; }
#define USER_FRAME(slot) (0x30000u + (slot) * 8192)
void user_pages(unsigned slot);
void share_pages(void);
int user_write_prepare(u32 address, u32 count);
void user_select(unsigned slot);
void user_prepare(void);
void user_enter(void);
#endif
