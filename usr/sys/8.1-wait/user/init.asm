BITS 32
ORG 0x400000
    mov eax, 5
    mov ebx, path
    xor ecx, ecx
    int 0x80
    mov esi, eax
    call five                  ; parent consumes "hello"
    mov eax, 2
    int 0x80
    test eax, eax
    jz child
    mov eax, 7
    mov ebx, 2
    mov ecx, 0x401040
    xor edx, edx
    int 0x80
    mov [0x401044], eax
    mov eax, 4
    mov ebx, 1
    mov ecx, reaped
    mov edx, reaped_end-reaped
    int 0x80
hold:
    jmp hold
child:
    call five                  ; child consumes the following " from"
    mov eax, 4
    mov ebx, 1
    mov ecx, label_text
    mov edx, label_end-label_text
    int 0x80
    mov eax, 4
    mov ecx, 0x400800
    mov edx, 5
    int 0x80
    mov eax, 1
    mov ebx, 37
    int 0x80
five:
    mov eax, 3
    mov ebx, esi
    mov ecx, 0x400800
    mov edx, 5
    int 0x80
    ret
path: db '/hello', 0
label_text: db 'inherited:'
label_end:
reaped: db 10, 'parent reaped child', 10
reaped_end:
