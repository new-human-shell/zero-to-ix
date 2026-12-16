; The BIOS starts at byte zero. So does a PDF reader.
bits 16
db '%PDF-1.7', 13, 10, '%'  ; and, inc, sub, aaa, or
jmp short boot            ; inside the PDF's second comment
db 0xff, 0xfe, 0xfd, 0xfc, 10

db OBJECT, ' 0 obj', 10
db '<</Length ', LENGTH, '>>', 10
times ENTRY - ($-$$) - 7 db ' '
db 'stream', 10
boot:
; On the full disk, Limine's original code starts here.
%ifdef FIRST
%include "usr/sys/0.0-one-cell/boot.asm"
%endif
