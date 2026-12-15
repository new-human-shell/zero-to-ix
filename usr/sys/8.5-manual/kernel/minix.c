#include "minix.h"
#include "ide.h"
#include "terminal.h"

static u32 start_sector;
static u8 block[1024] __attribute__((aligned(4)));

static int read_block(unsigned n)
{
    return ide_read(start_sector + 2*n, block) || ide_read(start_sector + 2*n + 1, block + 512);
}

struct superblock {
    u16 inodes, zones, imap, zmap, first_data, log_zone;
    u32 max_size;
    u16 magic;
} __attribute__((packed));
static struct superblock sb;

int disk_mount(void)
{
    if (ide_read(0, block)) return -1;
    /* First MBR partition: type at +4, little-endian start LBA at +8. */
    if (block[510] != 0x55 || block[511] != 0xaa || block[446+4] != 0x81) return -1;
    start_sector = *(u32 *)(block + 446 + 8);
    terminal_writestring("Minix partition at LBA ");
    terminal_print_word(start_sector);
    terminal_putchar('\n');
    if (read_block(1)) return -1;
    sb = *(struct superblock *)block;
    if (sb.magic != 0x137f || sb.log_zone != 0) return -1;
    terminal_writestring("Minix magic ");
    terminal_print_word(sb.magic);
    terminal_putchar('\n');
    return 0;
}

static int inode(unsigned nr, struct disk_inode *node)
{
    if (!nr || nr > sb.inodes) return -1;
    unsigned n = nr - 1;
    if (read_block(2 + sb.imap + sb.zmap + n / 32)) return -1;
    *node = ((struct disk_inode *)block)[n % 32];
    return 0;
}

int disk_read(const struct disk_inode *node, unsigned at, void *dst, unsigned size)
{
    if (at > node->size) return -1;
    if (size > node->size - at) size = node->size - at;
    unsigned n = 0;
    while (n < size) {
        unsigned pos = at + n, index = pos / 1024, offset = pos % 1024;
        if (index >= 7 || !node->zone[index] || read_block(node->zone[index])) return -1;
        unsigned part = 1024 - offset;
        if (part > size - n) part = size - n;
        for (unsigned i = 0; i < part; ++i) ((u8 *)dst)[n+i] = block[offset+i];
        n += part;
    }
    return n;
}

struct dirent { u16 ino; char name[14]; };
static int name_equal(const char *entry, const char *name, unsigned length)
{
    for (unsigned i = 0; i < length; ++i) if (entry[i] != name[i]) return 0;
    return length == 14 || !entry[length];
}

int disk_lookup(const char *path, struct disk_inode *node)
{
    if (*path++ != '/' || inode(1, node)) return -1;
    while (*path) {
        const char *name = path;
        while (*path && *path != '/') ++path;
        unsigned len = path - name;
        if (!len || len > 14 || (node->mode & 0170000) != 0040000) return -1;
        struct dirent d;
        unsigned at;
        for (at=0; at < node->size; at += sizeof d) {
            if (disk_read(node, at, &d, sizeof d) != sizeof d) return -1;
            if (d.ino && name_equal(d.name, name, len)) break;
        }
        if (at >= node->size || inode(d.ino, node)) return -1;
        if (*path == '/') ++path;
    }
    return 0;
}

void disk_sample(void)
{
    struct disk_inode file;
    char text[48];
    if (disk_lookup("/hello", &file)) return;
    int n = disk_read(&file, 0, text, sizeof text);
    for (int i=0; i<n; ++i) terminal_putchar(text[i]);
}
