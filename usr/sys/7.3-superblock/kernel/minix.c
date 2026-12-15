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
