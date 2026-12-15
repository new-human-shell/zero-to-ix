BITS 32
; Linux/i386 write(1, message, size), then _exit(0).
; call/pop discovers the message at runtime in either address space.
    jmp short locate
emit:
    pop ecx
    mov ebx, 1
    mov edx, end_message - message
    mov eax, 4
    int 0x80
    xor ebx, ebx
    mov eax, 1
    int 0x80
locate:
    call emit
message: db 'same bytes, new kernel', 10
end_message:
