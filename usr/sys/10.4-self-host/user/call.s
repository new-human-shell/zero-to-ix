.text
.globl _start
_start:
        pushl $3
        pushl $1
        call _cell
        addl $8,%esp
        movl %eax,%ebx
        movl $1,%eax
        int $0x80
