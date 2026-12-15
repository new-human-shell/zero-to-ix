BITS 32
; Periodically wake on an ignored SIGALRM and flush dirty inode/buffer data.
mov eax,48              ; signal(SIGALRM, SIG_IGN, 0)
mov ebx,14
mov ecx,1
xor edx,edx
int 0x80
again:
    mov eax,36          ; sync()
    int 0x80
    mov eax,27          ; alarm(30)
    mov ebx,30
    int 0x80
    mov eax,29          ; pause()
    int 0x80
    jmp again
