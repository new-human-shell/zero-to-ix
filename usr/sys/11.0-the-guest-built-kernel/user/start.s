.text
.globl _start
_start:
        movl $4,%eax
        movl $1,%ebx
        movl $letter,%ecx
        movl $2,%edx
        int $0x80
        movl $1,%eax
        movl $42,%ebx
        int $0x80
.data
letter: .byte 65,10
