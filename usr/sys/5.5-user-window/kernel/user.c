#include "user.h"

void user_prepare(void)
{
    user_pages(0);
    user_select(0);
    *(volatile u32 *)USER_BASE = 0x72657375;   /* four bytes: user */
}
