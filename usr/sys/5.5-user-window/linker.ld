ENTRY(_start)
SECTIONS {
    . = 0x8000;
    .text : { *(.text .text.*) }
    .rodata : { *(.rodata .rodata.*) }
    .data : { *(.data .data.*) }
    .bss : { __bss_start = .; *(.bss .bss.* COMMON) __bss_end = .; }
    ASSERT(. < 0x20000, "kernel overlaps the reserved page directory")
    /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
