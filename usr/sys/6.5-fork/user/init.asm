BITS 32
ORG 0x400000
    mov ax, cs
    mov [0x401000], ax       ; visible in this task's private stack page
    mov dword [0x401010], 0x11223344
    mov eax, 2              ; fork()
    int 0x80
    mov [0x401014], eax
    test eax, eax
    jnz .parent
    inc dword [0x401010]     ; child changes its private copy
.parent:
    mov eax, 20             ; getpid()
    int 0x80
    mov [0x401004], eax      ; what did the kernel give us?
    mov eax, 4              ; write(1, hello, length)
    mov ebx, 1
    mov ecx, hello
    mov edx, hello_end - hello
    int 0x80
    mov [0x401008], eax
hold:
    inc dword [0x40100c]     ; this task keeps doing work
    jmp hold
hello: db 'hello from ring three', 10
hello_end:
