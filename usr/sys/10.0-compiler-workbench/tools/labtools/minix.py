"""Read or edit an offline Minix V1 raw filesystem or PC partition. No mount required."""
import argparse
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import tempfile

BLOCK = 1024
INODE = struct.Struct("<HHIIBB9H")
U16 = struct.Struct("<H")

class Minix:
    def __init__(self, image, partition=None):
        self.image = Path(image)
        self.data = bytearray(self.image.read_bytes())
        candidates = [(0, len(self.data))]
        if self.data[510:512] == b'\x55\xaa':
            for slot in range(4):
                base = 446 + 16 * slot
                start, size = struct.unpack_from("<II", self.data, base + 8)
                if start and size and partition in (None, slot+1):
                    candidates.append((start*512, size*512))
        if partition is not None: candidates=candidates[1:]
        for offset, size in candidates:
            if offset + 2*BLOCK > len(self.data): continue
            fields = struct.unpack_from("<6HIH", self.data, offset+BLOCK)
            ni,nz,im,zm,first,log,maxsize,magic = fields
            if magic in (0x137f, 0x138f) and log == 0 and 0 < first < nz and nz*BLOCK <= size:
                self.base = offset
                self.namesize = 14 if magic == 0x137f else 30
                self.ni,self.nz,self.im,self.zm,self.first=ni,nz,im,zm,first
                self.inodebase=offset+(2+im+zm)*BLOCK
                return
        raise ValueError("No supported Minix V1 filesystem (1 KiB zones)")

    def inode(self, n):
        if not 1 <= n <= self.ni: raise ValueError(f"Invalid inode {n}")
        return list(INODE.unpack_from(self.data,self.inodebase+(n-1)*INODE.size))

    def save_inode(self, n, node):
        INODE.pack_into(self.data,self.inodebase+(n-1)*INODE.size,*node)

    def block(self, z):
        if not self.first <= z < self.nz: raise ValueError(f"Invalid zone {z}")
        return self.base+BLOCK*z

    def allocbit(self, block, count):
        begin=self.base+block*BLOCK
        for b in range(begin,begin+count//8+1):
            byte=self.data[b]
            if byte==255: continue
            for bit in range(8):
                index=(b-begin)*8+bit
                if index==0 or index>count: continue
                if not byte & (1<<bit):
                    self.data[b] |= 1<<bit
                    return index
        raise OSError("No free space in Minix bitmap")

    def alloczone(self):
        z=self.allocbit(2+self.im,self.nz-self.first)+self.first-1
        off=self.block(z);self.data[off:off+BLOCK]=bytes(BLOCK)
        return z

    def freezone(self,z):
        if z:
            self.block(z)
            i=z-self.first+1
            self.data[self.base+(2+self.im)*BLOCK+i//8] &= ~(1<<(i%8))

    def zone(self,node,index,create=False):
        if index<7: slot=index
        elif index<7+512: slot=7
        elif index<7+512+512*512: slot=8
        else: raise ValueError("File too large for V1")
        zone=node[6+slot]
        if not zone and create:
            zone=node[6+slot]=self.alloczone()
        if slot<7 or zone==0: return zone
        pointers=[index-7] if slot==7 else divmod(index-7-512,512)
        for p in pointers:
            word=self.block(zone)+2*p
            zone=U16.unpack_from(self.data,word)[0]
            if not zone:
                if not create: return 0
                zone=self.alloczone()
                U16.pack_into(self.data,word,zone)
        return zone

    def read(self,n):
        node=self.inode(n)
        out=bytearray()
        for i in range((node[2]+BLOCK-1)//BLOCK):
            z=self.zone(node,i)
            if z:
                b=self.block(z);out.extend(self.data[b:b+BLOCK])
            else: out.extend(bytes(BLOCK))
        return bytes(out[:node[2]])

    def free_tree(self,z,level):
        if not z: return
        if level:
            for child in struct.unpack_from("<512H",self.data,self.block(z)):
                self.free_tree(child,level-1)
        self.freezone(z)

    def write(self,n,content):
        node=self.inode(n)
        for i,z in enumerate(node[6:]):
            self.free_tree(z,max(0,i-6))
        node[6:]=[0]*9
        node[2]=len(content)
        for i in range(0,len(content),BLOCK):
            z=self.zone(node,i//BLOCK,True);at=self.block(z)
            chunk=content[i:i+BLOCK];self.data[at:at+len(chunk)]=chunk
        self.save_inode(n,node)

    def entries(self,n):
        if not stat.S_ISDIR(self.inode(n)[0]): raise NotADirectoryError(str(n))
        data=self.read(n)
        for p in range(0,len(data),2+self.namesize):
            num=U16.unpack_from(data,p)[0]
            if num:
                yield data[p+2:p+2+self.namesize].split(b'\0')[0].decode('latin1'),num

    def entry(self,name,n):
        raw=name.encode('latin1')
        if not (0<len(raw)<=self.namesize) or b'/' in raw or b'\0' in raw:
            raise ValueError(f"Invalid Minix name: {name}")
        return U16.pack(n)+raw.ljust(self.namesize,b'\0')

    def locate(self,path,mkdir=False):
        n=1
        for part in PurePosixPath(path).parts:
            if part in ('/','.'): continue
            entries=dict(self.entries(n))
            if part not in entries:
                if not mkdir: raise FileNotFoundError(str(path))
                n=self.new(n,part,stat.S_IFDIR|0o755)
            else: n=entries[part]
        return n

    def new(self,parent,name,mode):
        n=self.allocbit(2,self.ni)
        self.save_inode(n,[mode,0,0,0,0,1]+[0]*9)
        self.write(parent,self.read(parent)+self.entry(name,n))
        if stat.S_ISDIR(mode):
            self.write(n,self.entry('.',n)+self.entry('..',parent))
            for number in (n,parent):
                node=self.inode(number);node[5]+=1;self.save_inode(number,node)
        return n

    def put(self,path,content,mode=0o644):
        p=PurePosixPath(path)
        parent=self.locate(p.parent,True)
        n=dict(self.entries(parent)).get(p.name)
        if n is None:
            n=self.new(parent,p.name,stat.S_IFREG|mode)
        elif not stat.S_ISREG(self.inode(n)[0]):
            raise ValueError(f"{path} is not a regular file")
        self.write(n,content)
        node=self.inode(n);node[0]=stat.S_IFREG|mode;self.save_inode(n,node)
        return n

    def add_tree(self,source,dest):
        source=Path(source)
        for path in sorted([source,*source.rglob('*')]):
            target=PurePosixPath(dest)/path.relative_to(source).as_posix()
            if path.is_symlink(): raise ValueError(f"Symlink unsupported: {path}")
            if path.is_dir(): self.locate(target,True)
            elif path.is_file(): self.put(target,path.read_bytes(),path.stat().st_mode&0o777)

    def sync(self, destination=None):
        target = self.image if destination is None else Path(destination)
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(self.data);f.flush()
                os.fchmod(f.fileno(),self.image.stat().st_mode&0o777)
                os.replace(tmp,target)
            finally: tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path);p.add_argument('--partition',type=int)
    modes=p.add_subparsers(dest='action',required=True)
    for action in ('ls','mkdir'):
        modes.add_parser(action).add_argument('path')
    put=modes.add_parser('put');put.add_argument('source',type=Path);put.add_argument('path')
    put.add_argument('--mode',default='644')
    tree=modes.add_parser('add-tree');tree.add_argument('source',type=Path);tree.add_argument('path')
    get=modes.add_parser('get');get.add_argument('path');get.add_argument('out',type=Path)
    a=p.parse_args();fs=Minix(a.image,a.partition)
    if a.action=='ls':
        for name,n in fs.entries(fs.locate(a.path)):print(n,fs.inode(n)[2],name)
    elif a.action=='get': a.out.write_bytes(fs.read(fs.locate(a.path)))
    else:
        if a.action=='mkdir': fs.locate(a.path,True)
        elif a.action=='put': fs.put(a.path,a.source.read_bytes(),int(a.mode,8))
        elif a.action=='add-tree': fs.add_tree(a.source,a.path)
        fs.sync()
if __name__=='__main__': main()
