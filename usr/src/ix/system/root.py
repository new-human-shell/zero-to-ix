"""Merge upstream ix port outputs, then let xp record the installed package recipes."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import tempfile

def ports(ix):
    # logos also names git repositories. The lockfile pins the two git HEADs.
    return [(words[0].split("/")[-1],words[1]) for line in (ix/"logos").read_text().splitlines()
            if len(words:=line.partition("#")[0].split())>=2]

def merge_tree(source,destination):
    subprocess.run(["cp","-a","--reflink=auto",str(source.resolve())+"/.",str(destination)],check=True)

def record_seeds(ix,layer_map,output,tmp):
    # Present the built port outputs to the real ix recipe using its native layout.
    workspace=tmp/"ix"
    shutil.copytree(ix,workspace,ignore=shutil.ignore_patterns(".git"),symlinks=True)
    names=ports(ix)
    for name,url in names:
        source=workspace/"src/sys"/name/"src"
        source.mkdir(exist_ok=True)
        (source/"url").write_text(url+"\n")
        (source/"root").symlink_to(layer_map[name].resolve(),target_is_directory=True)
    env=dict(os.environ,IX=str(workspace),DESTDIR=str(output),
             ports=" ".join("sys/"+name for name,url in names))
    if not shutil.which("cpio"):
        tools=tmp/"tools";tools.mkdir()
        (tools/"cpio").symlink_to(output/"bin/box")
        env["PATH"]=str(tools)+os.pathsep+env["PATH"]
    subprocess.run(["sh","./install"],cwd=workspace/"src/sys/xp",env=env,check=True)
    etc=output/"src/ix/etc";etc.mkdir(exist_ok=True)
    shutil.copy2(ix/"etc/profile",etc/"profile")

def build(ix,out,layers,overlays,seed):
    out=out.resolve();ix=ix.resolve()
    if out.exists():raise ValueError(f"stage a fresh directory: {out}")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".ix-root-") as d:
        tmp=Path(d);staged=tmp/"root";staged.mkdir()
        order=[name for name,url in ports(ix)]
        missing=[name for name in order if name not in layers]
        if seed and missing:raise ValueError("incomplete ix package set: "+", ".join(missing))
        if set(layers)-set(order):raise ValueError("unknown ix package")
        for name in order:
            if name in layers:merge_tree(layers[name],staged)
        for layer in overlays:merge_tree(layer,staged)
        if seed:record_seeds(ix,layers,staged,tmp)
        # xp installs the contents of this directory to the persistent root.
        os.replace(staged,out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--ix",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--layer",action="append",default=[],metavar="NAME=DIRECTORY")
    p.add_argument("--overlay",type=Path,action="append",default=[]);p.add_argument("--seeds",action="store_true")
    a=p.parse_args();build(a.ix,a.out,{v.split("=",1)[0]:Path(v.split("=",1)[1]) for v in a.layer},a.overlay,a.seeds)
