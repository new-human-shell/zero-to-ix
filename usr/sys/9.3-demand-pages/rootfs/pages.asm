; A user program with two pieces of code two pages apart.
bits 32
org 0
start:
    sub esp, 128
    mov ecx, ready
    mov edx, ready_end - ready
    call say
    call read_line
    cmp byte [esp], 'u'
    jne late_code

    ; Record our inode, remove the only name, and allocate a new inode.
    ; A live executable must continue to own the old one.
    mov eax, 18                  ; stat(path, buffer)
    mov ebx, path
    lea ecx, [esp + 16]
    int 0x80
    test eax, eax
    jnz fail
    movzx esi, word [esp + 18]   ; struct stat.st_ino
    mov eax, 10                  ; unlink(path)
    int 0x80
    test eax, eax
    jnz fail
    mov eax, 5                   ; open(path, O_CREAT | O_WRONLY, 0600)
    mov ecx, 0o101
    mov edx, 0o600
    int 0x80
    test eax, eax
    js fail
    mov ebx, eax
    mov eax, 28                  ; fstat(new descriptor, same buffer)
    lea ecx, [esp + 16]
    int 0x80
    test eax, eax
    jnz fail
    cmp si, [esp + 18]
    je fail
    mov eax, 6
    int 0x80
    mov ecx, held
    mov edx, held_end - held
    call say
    jmp late_code
fail:
    mov eax, 1
    mov ebx, 1
    int 0x80
path: db '/bin/pages', 0
held: db 'old inode still held', 10
held_end:

say:
    mov ebx, 1
    mov eax, 4                   ; write to the inherited terminal
    int 0x80
    ret

read_line:
    lea ecx, [esp + 4]           ; caller's scratch, above our return address
    mov edx, 8
    xor ebx, ebx
    mov eax, 3
    int 0x80
    ret

ready: db 'first page waiting', 10
ready_end:
times 8192 - ($-$$) db 0

late_code:
    mov ecx, reached
    mov edx, reached_end - reached
    call say
    call read_line
    mov eax, 1                   ; exit successfully
    xor ebx, ebx
    int 0x80
reached: db 'third page waiting', 10
reached_end:
times 12288 - ($-$$) db 0
