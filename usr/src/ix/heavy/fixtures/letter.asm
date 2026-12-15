; Original tutorial program. The emulator exposes one serial-like debug byte port.
bits 16
org 0x7c00
    xor ax, ax
    mov ds, ax
    mov si, message
.next:
    lodsb
    test al, al
    jz .done
    out 0xe9, al
    jmp .next
.done:
    mov al, 16
    out 0xf4, al
    cli
    hlt
message db 'IX-IN-IX', 10, 0
times 510-($-$$) db 0
dw 0xaa55
