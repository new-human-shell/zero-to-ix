bits 16
org 0x7c00

    cli
    mov ax, 0xb800
    mov es, ax
    mov word [es:0], 0x0741
forever:
    jmp forever

times 510-($-$$) db 0
dw 0xaa55
