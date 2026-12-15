; A user program with two pieces of code two pages apart.
bits 32
org 0
start:
    sub esp, 128
    mov ecx, ready
    mov edx, ready_end - ready
    call say
    call read_line
    jmp late_code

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
