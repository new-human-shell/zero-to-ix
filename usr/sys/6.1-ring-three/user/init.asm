BITS 32
ORG 0x400000
    mov ax, cs
    mov [0x401000], ax       ; visible in this task's private stack page
hold:
    jmp hold
