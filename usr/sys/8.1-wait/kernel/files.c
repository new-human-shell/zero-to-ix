#include "files.h"
#include "minix.h"
#include "task.h"

/* One regular-file descriptor (3) per task. */
static struct file { struct disk_inode node; unsigned pos, refs; } entries[2];
static struct file *handles[2];

int file_open(const char *path)
{
    if (handles[active]) return -24;
    struct file *f = !entries[0].refs ? &entries[0] : &entries[1];
    if (disk_lookup(path, &f->node) || (f->node.mode & 0170000) != 0100000) return -2;
    f->pos = 0;
    f->refs = 1;
    handles[active] = f;
    return 3;
}

int file_read(void *dst, unsigned n)
{
    struct file *f = handles[active];
    if (!f) return -9;
    int got = disk_read(&f->node, f->pos, dst, n);
    if (got >= 0) f->pos += got;
    return got;
}

int file_close(void)
{
    struct file *f = handles[active];
    if (!f) return -9;
    --f->refs;
    handles[active] = 0;
    return 0;
}

void files_fork(void)
{
    handles[1] = handles[0];
    if (handles[1]) ++handles[1]->refs;
}
