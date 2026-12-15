.text
.globl _start
_start:
        movl $0x10,%eax
        movw %ax,%ds
        movw $0x0741,0xb8000
forever: jmp forever
