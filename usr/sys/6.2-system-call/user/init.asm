BITS 32
ORG 0x400000
    mov ax, cs
    mov [0x401000], ax       ; visible in this task's private stack page
    mov eax, 20             ; getpid()
    int 0x80
    mov [0x401004], eax      ; what did the kernel give us?
hold:
    jmp hold
