; Teaching edition: let SeaBIOS finish before replacing the real-mode IVT.
    mov word [dstloc+2], 0x1000     ; temporarily send BIOS to physical 0x10000
    int 0x13
    jc die
    cli
    xor ax, ax
    mov es, ax                     ; final destination is physical zero
    mov word [dstloc+2], ax
    mov ax, 0x1000
    mov ds, ax
    xor si, si
    xor di, di
    mov cx, 16 * 512 / 2           ; copy the sixteen sectors requested in DAP
    cld
    rep movsw
    xor ax, ax
    mov ds, ax                     ; stage two uses ORG 0 with DS zero
