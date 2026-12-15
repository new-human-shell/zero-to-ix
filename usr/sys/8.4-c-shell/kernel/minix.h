#ifndef MINIX_H
#define MINIX_H
#include <types.h>
struct disk_inode {
    u16 mode, uid; u32 size, time; u8 gid, links; u16 zone[9];
} __attribute__((packed));
int disk_mount(void);
void disk_sample(void);
int disk_lookup(const char *path, struct disk_inode *result);
int disk_read(const struct disk_inode *node, unsigned at, void *dst, unsigned size);
#endif
