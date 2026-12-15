BITS 32
ORG 0x400000
    mov byte [0x400800], 'Q'
    mov eax, 2
    int 0x80
    test eax, eax
    jz .child
.parent:
    jmp .parent
.child:
    mov eax, 5
    mov ebx, filename
    xor ecx, ecx
    int 0x80
    mov esi, eax             ; the descriptor stays open across reads
    mov ecx, label_text
    mov edx, label_end-label_text
    call write
.copy:
    mov eax, 3
    mov ebx, esi
    mov ecx, 0x400800
    mov edx, 5               ; five at a time, forcing offset updates
    int 0x80
    test eax, eax
    jle .close
    mov edx, eax
    call write
    jmp .close
.close:
    mov eax, 6
    mov ebx, esi
    int 0x80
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
filename: db '/hello', 0
label_text: db 'fd3: '
label_end:
