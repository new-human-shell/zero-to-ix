ENTRY(pg_dir)
SECTIONS {
  . = 0;
  .text : { *(.text) }
  .rodata : { *(.rodata*) }
  .data : { *(.data*) }
  .bss : { *(.bss*) *(COMMON) }
  . = ALIGN(16);
  end = .;
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
