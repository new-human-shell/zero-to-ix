#include "minix.h"
#include "ide.h"
#include "terminal.h"

static u32 start_sector;
static u8 block[1024] __attribute__((aligned(4)));

int disk_mount(void)
{
    if (ide_read(0, block)) return -1;
    /* First MBR partition: type at +4, little-endian start LBA at +8. */
    if (block[510] != 0x55 || block[511] != 0xaa || block[446+4] != 0x81) return -1;
    start_sector = *(u32 *)(block + 446 + 8);
    terminal_writestring("Minix partition at LBA ");
    terminal_print_word(start_sector);
    terminal_putchar('\n');
    return 0;
}
