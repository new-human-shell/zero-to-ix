#include "exec.h"
#include "minix.h"
#include "pages.h"
#include "user.h"

struct executable { u32 magic, text, data, bss, syms, entry, trsize, drsize; };
static u8 loaded[PAGE_SIZE];

int image_exec(struct frame *f, const char *path)
{
    struct disk_inode ino;
    struct executable h;
    if (disk_lookup(path, &ino)) return -2;
    if ((ino.mode & 0170000) != 0100000 || !(ino.mode & 0111)) return -13;
    if (disk_read(&ino, 0, &h, sizeof h) != sizeof h || h.magic != 0413 ||
        h.trsize || h.drsize || h.text > PAGE_SIZE || h.data > PAGE_SIZE - h.text ||
        h.bss > PAGE_SIZE - h.text - h.data || h.entry >= h.text) return -8;
    unsigned n = h.text + h.data;
    if (disk_read(&ino, 1024, loaded, n) != (int)n) return -8;

    /* Commit only after a complete successful read. */
    user_write_prepare(USER_BASE, USER_TOP - USER_BASE);
    u8 *dst = (u8 *)USER_BASE;
    for (unsigned i=0; i < USER_TOP - USER_BASE; ++i) dst[i] = i < n ? loaded[i] : 0;
    f->eip = h.entry;
    f->useresp = USER_TOP - USER_BASE;
    f->flags = 0x202;
    return 0;
}
