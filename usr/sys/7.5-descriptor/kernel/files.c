#include "files.h"
#include "minix.h"
#include "task.h"

/* One regular-file descriptor (3) per task. */
static struct file { struct disk_inode node; unsigned pos, used; } files[2];

int file_open(const char *path)
{
    struct file *f = &files[active];
    if (f->used) return -24;
    if (disk_lookup(path, &f->node) || (f->node.mode & 0170000) != 0100000) return -2;
    f->pos = 0;
    f->used = 1;
    return 3;
}

int file_read(void *dst, unsigned n)
{
    struct file *f = &files[active];
    if (!f->used) return -9;
    int got = disk_read(&f->node, f->pos, dst, n);
    if (got >= 0) f->pos += got;
    return got;
}

int file_close(void)
{
    if (!files[active].used) return -9;
    files[active].used = 0;
    return 0;
}
