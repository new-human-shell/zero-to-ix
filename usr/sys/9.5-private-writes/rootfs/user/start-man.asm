; At entry Linux 0.01 leaves argc, argv and envp on the stack (three words).
; CALL adds the return address required by the i386 C ABI.
bits 32
global start
extern manual
section .entry
start:
    cld                       ; initialize the direction flag for compiled C
    call manual
    mov ebx, eax
    mov eax, 1                 ; exit(status)
    int 0x80
