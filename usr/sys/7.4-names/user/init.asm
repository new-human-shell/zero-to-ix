BITS 32
ORG 0x400000
    mov ecx, prompt
    mov edx, prompt_end-prompt
    call write
.read:
    mov eax, 3               ; read(0, line, 80)
    xor ebx, ebx
    mov ecx, 0x401100
    mov edx, 80
    int 0x80
    cmp eax, -11             ; no complete line yet
    je .read
    test eax, eax
    jle .read
    push eax
    mov ecx, prefix
    mov edx, prefix_end-prefix
    call write
    pop edx
    mov ecx, 0x401100
    call write
    jmp .read
write:
    mov eax, 4
    mov ebx, 1
    int 0x80
    ret
prompt: db 'type a line', 10
prompt_end:
prefix: db 'reader got: '
prefix_end:
