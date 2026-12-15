; A user program with two pieces of code two pages apart.
bits 32
org 0
start:
    cmp dword [esp], 2
    je second_process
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

second_process:
    sub esp, 128
    mov ecx, second
    mov edx, second_end - second
    call say
    call read_line
    cmp byte [esp], 'w'
    jne finish
    mov byte [cookie], 73
    mov ecx, private
    mov edx, private_end - private
    call say
    call read_line
    jmp finish
cookie: db 17
private: db 'private byte written', 10
private_end:
intact: db 'parent byte intact', 10
intact_end:
second: db 'second exec waiting', 10
second_end:
worker_arg: db 'worker', 0
worker_argv: dd path, worker_arg, 0
worker_env: dd 0
ready: db 'first page waiting', 10
ready_end:
times 8192 - ($-$$) db 0

late_code:
    mov ecx, reached
    mov edx, reached_end - reached
    call say
    call read_line
    cmp byte [esp], 't'
    jne finish
    mov eax, 2                   ; fork
    int 0x80
    test eax, eax
    js fail
    jz exec_again
    mov ebx, eax
    lea ecx, [esp + 16]
    xor edx, edx
    mov eax, 7                   ; waitpid
    int 0x80
    test eax, eax
    js fail
    cmp dword [esp + 16], 0
    jne fail
    cmp byte [cookie], 17
    jne fail
    mov ecx, intact
    mov edx, intact_end - intact
    call say
    jmp finish
exec_again:
    mov eax, 11
    mov ebx, path
    mov ecx, worker_argv
    mov edx, worker_env
    int 0x80
    jmp fail
finish:
    mov eax, 1                   ; exit successfully
    xor ebx, ebx
    int 0x80
reached: db 'third page waiting', 10
reached_end:
times 12288 - ($-$$) db 0
