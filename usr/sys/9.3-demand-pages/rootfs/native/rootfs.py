#!/usr/bin/env python3
"""Construct an MBR and a 14-character Minix V1 filesystem without root or mounts."""
from pathlib import Path
import struct
import subprocess
import sys

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
user = Path(__file__).resolve().parents[1]/"user"
def run(*args):
    subprocess.run(args, check=True)
for name in ("probe", "update"):
    run("nasm","-f","bin",user/(name+".asm"),"-o",out/(name+".text"))
run("gcc","-m32","-march=i386","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-pic","-fno-pie","-fno-asynchronous-unwind-tables","-c",user/"sh.c","-o",out/"sh.o")
run("ld","-m","elf_i386","-T",user/"link.ld","--oformat","binary",out/"sh.o","-o",out/"sh.text")

run("gcc","-m32","-march=i386","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-pic","-fno-pie","-fno-asynchronous-unwind-tables","-c",user/"man.c","-o",out/"man.o")
run("nasm","-f","elf32",user/"start-man.asm","-o",out/"start-man.o")
run("ld","-m","elf_i386","-T",user/"link.ld","--oformat","binary",out/"start-man.o",out/"man.o","-o",out/"man.text")
files = user.parent / "files"

def executable(name):
    code = (out/(name+".text")).read_bytes()
    return struct.pack("<8I",0o413,len(code),0,0,0,0,0,0).ljust(1024,b"\0")+code

block = 1024
zones = 4096
ninodes = 64
first_data = 4 + ninodes*32//block
fs = bytearray(zones*block)
struct.pack_into("<6HIH",fs,block,ninodes,zones,1,1,first_data,0,0x10000000,0x137f)
def directory(entries):
    return b"".join(struct.pack("<H14s",nr,name.encode()) for name,nr in entries)
nodes=[
    (0o40755,6,directory([(".",1),("..",1),("bin",2),("dev",3),("hello",5),("usr",9),("etc",17)])),
    (0o40755,2,directory([(".",2),("..",1),("sh",6),("probe",7),("update",8),("man",12)])),
    (0o40755,2,directory([(".",3),("..",1),("tty0",4)])),
    (0o20666,1,None),
    (0o100644,1,b"hello from the Minix disk\n"),
    (0o100755,1,executable("sh")),
    (0o100755,1,executable("probe")),
    (0o100755,1,executable("update")),
    (0o40755,5,directory([(".",9),("..",1),("man",10),("src",15),("sys",16)])),
    (0o40755,3,directory([(".",10),("..",9),("man1",11)])),
    (0o40755,2,directory([(".",11),("..",10),("cat.1",13),("man.1",14)])),
    (0o100755,1,executable("man")),
    (0o100644,1,(files/"cat.1").read_bytes()),
    (0o100644,1,(files/"man.1").read_bytes()),
    (0o40755,2,directory([(".",15),("..",9)])),
    (0o40755,2,directory([(".",16),("..",9)])),
    (0o40755,2,directory([(".",17),("..",1)])),
]
def setbit(mapblock,i):
    fs[mapblock*block+i//8] |= 1 << (i%8)
next_zone=first_data
setbit(2,0)
setbit(3,0)
for nr,(mode,links,data) in enumerate(nodes,1):
    setbit(2,nr)
    allocated=[]
    if data is None:    # Linux major 4, minor 0 = console
        allocated=[0x400]
        length=0
    else:
        length=len(data)
        for offset in range(0,length,block):
            zone=next_zone
            next_zone+=1
            setbit(3,zone-first_data+1)
            chunk=data[offset:offset+block]
            fs[zone*block:zone*block+len(chunk)] = chunk
            allocated.append(zone)
        if len(allocated)>7: raise ValueError("rootfs fixture exceeds direct zones")
    struct.pack_into("<HHIIBB9H",fs,4*block+(nr-1)*32,mode,0,length,0,0,links,*(allocated+[0]*(9-len(allocated))))
# Mark out-of-range allocation bits used.
for n in range(ninodes+1,8192): setbit(2,n)
for z in range(zones-first_data+1,8192): setbit(3,z)
disk = bytearray(32*16*63*512)
start=63
struct.pack_into("<B3sB3sII",disk,446,0,b'\x01\x01\x00',0x81,b'\x0f\x3f\x1f',start,zones*2)
disk[510:512]=b"\x55\xaa"
disk[start*512:start*512+len(fs)] = fs
(out/"root.img").write_bytes(disk)
