ENTRY(start)
SECTIONS {
 . = 0;
 .text : { *(.entry) *(.text*) *(.rodata*) *(.data*) }
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
