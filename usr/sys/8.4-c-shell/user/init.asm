BITS 32
ORG 0
%define LINE 0x1100
%define STATUS 0x1040
    mov ecx, banner
    call print_z

shell_loop:
    mov ecx, prompt
    call print_z
    mov eax, 3
    xor ebx, ebx
    mov ecx, LINE
    mov edx, 79
    int 0x80
    test eax, eax
    jle shell_loop
    mov byte [LINE + eax - 1], 0     ; replace newline
    mov esi, LINE
    mov edi, cmd_probe
    call equal
    je run_probe
    mov esi, LINE
    mov edi, cmd_cat
    call equal
    je run_cat
    mov esi, LINE
    mov edi, cmd_sh
    call equal
    je run_sh
    mov ecx, help
    call print_z
    jmp shell_loop

run_probe:
    mov eax, 2
    int 0x80
    test eax, eax
    jz .child
    js shell_loop
    mov ebx, eax
    mov eax, 7
    mov ecx, STATUS
    xor edx, edx
    int 0x80
    cmp dword [STATUS], 0
    jne shell_loop
    mov ecx, reaped
    call print_z
    jmp shell_loop
.child:
    mov eax, 11
    mov ebx, probe_name
    xor ecx, ecx
    xor edx, edx
    int 0x80
    mov eax, 1
    mov ebx, 127
    int 0x80

run_sh:
    mov eax, 11              ; replace init with the C shell from disk
    mov ebx, shell_name
    xor ecx, ecx
    xor edx, edx
    int 0x80
    jmp shell_loop           ; only on failure

run_cat:
    mov eax, 5
    mov ebx, filename
    xor ecx, ecx
    int 0x80
    test eax, eax
    js shell_loop
    mov esi, eax
.read:
    mov eax, 3
    mov ebx, esi
    mov ecx, LINE
    mov edx, 79
    int 0x80
    test eax, eax
    jle .close
    mov edx, eax
    call write
    jmp .read
.close:
    mov eax, 6
    mov ebx, esi
    int 0x80
    jmp shell_loop

equal:
    lodsb
    cmp al, [edi]
    jne .done
    inc edi
    test al, al
    jne equal
.done:
    ret

print_z:
    xor edx, edx
.length:
    cmp byte [ecx+edx], 0
    je write
    inc edx
    jmp .length
write:
    mov eax, 4
    mov ebx, 1
    int 0x80
    ret
banner: db 'jwnix shell ready', 10, 0
prompt: db 'j$ ', 0
cmd_probe: db 'probe', 0
cmd_cat: db 'cat', 0
cmd_sh: db 'sh', 0
shell_name: db '/bin/sh', 0
probe_name: db '/bin/probe', 0
filename: db '/hello', 0
reaped: db 'child exited 0', 10, 0
help: db 'try cat, probe or sh', 10, 0
