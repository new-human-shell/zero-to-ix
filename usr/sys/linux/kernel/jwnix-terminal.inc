/* Carried from Volume I kernel/terminal.c. See ORIGINS.md. */
/* uses global term variable */
u16 make_vgaentry(u8 character)
{
    return (u16) character | (u16) COLOR(term) << 8;
}


/* uses global term variable */
void terminal_initialize(void)
{
    u32 x, y, index;
    for (y = 0; y < VGA_HEIGHT; y++) {
        for (x = 0; x < VGA_WIDTH; x++ ) {
            index = y * VGA_WIDTH + x;
            term->buffer[index] = make_vgaentry(' ');
        }
    }
}


/* uses global term variable */
void terminal_putentryat(unsigned char c, unsigned int x, unsigned int y)
{
    u32 index = y * VGA_WIDTH + x;
    term->buffer[index] = make_vgaentry(c);
}



static void newline(void)
{
    unsigned int cell;
    const unsigned int last_row = VGA_WIDTH * (VGA_HEIGHT - 1);
    term->col = 0;
    if (term->row + 1 < VGA_HEIGHT) {
        ++term->row;
        return;
    }
    for (cell = 0; cell < last_row; ++cell)
        term->buffer[cell] = term->buffer[cell + VGA_WIDTH];
    for (cell = last_row; cell < VGA_WIDTH * VGA_HEIGHT; ++cell)
        term->buffer[cell] = make_vgaentry(' ');
}

/* uses global term variable */
void terminal_putchar(unsigned char c)
{
    int i;

    if (c == 0x00)
        return;
    else if (c == BS) {
        if (term->col == 0) {
            if (term->row == 0)
                return;
            --term->row;
            term->col = VGA_WIDTH;
        }
        --term->col;
        terminal_putentryat(' ', term->col, term->row);
    } else if (c == LF) {
        newline();
    } else if (c == TAB) {
        for (i = 0; i < 4; i++)
            terminal_putchar(' ');
    } else {
        terminal_putentryat(c, term->col, term->row);
        if (++term->col == VGA_WIDTH)
            newline();
    }
    cursor_draw();
}
