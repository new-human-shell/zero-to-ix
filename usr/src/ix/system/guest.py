"""Boot a staged ix in QEMU, send real console input and collect its exit status."""
import argparse
import os
from pathlib import Path
import secrets
import select
import subprocess
import sys
import time

def command(kernel,image,ram=1536,network=False):
    return [os.getenv("QEMU64","qemu-system-x86_64"),"-machine","pc","-accel","tcg","-cpu","max",
            "-m",str(ram),"-smp","2","-no-reboot","-nic","user,model=e1000" if network else "none","-display","none",
            "-monitor","none","-serial","stdio","-kernel",str(kernel),"-initrd",str(image),
            "-append","console=ttyS0,115200 rdinit=/init panic=-1 quiet mac80211_hwsim.radios=0"]

def check(args,tests,log,timeout):
    token=secrets.token_hex(5);log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    # A complete success line can only appear after the guest expands its exit status.
    finish=f"IXRESULT-{token}="
    tty=b""
    with log.open("wb") as out, subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
        deadline=time.monotonic()+timeout
        sent=False
        try:
            while time.monotonic()<deadline:
                if not select.select([proc.stdout],[],[],.2)[0]:
                    if proc.poll() is not None:break
                    continue
                chunk=os.read(proc.stdout.fileno(),32768)
                if not chunk:break
                out.write(chunk);out.flush();tty=(tty+chunk)[-131072:]
                clean=tty.replace(b"\r",b"")
                if not sent and (b"ix # " in clean or b"ix " in clean and b" # " in clean[-50:]):
                    # Run serial commands only after original ix PID 1 has opened the interactive shell.
                    actions=" && ".join("sh /book/"+t+".sh" for t in tests) or "true"
                    line=f"{actions}; rc=$?; echo; echo {finish}$rc\n"
                    proc.stdin.write(line.encode());proc.stdin.flush();sent=True
                if sent:
                    for line in clean.splitlines():
                        if line.startswith(finish.encode()) and line[len(finish):].isdigit():
                            if line!=f"{finish}0".encode():raise RuntimeError("guest test failed: "+line.decode())
                            print(f"PASS ix guest ({', '.join(tests)}): boot, console, guest exit 0");return
                if b"Kernel panic" in clean:break
            raise RuntimeError("guest timeout or early exit\n"+tty[-2400:].decode(errors="replace"))
        finally:
            proc.terminate()
            try:proc.wait(timeout=4)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--kernel",required=True)
    p.add_argument("--initrd",required=True);p.add_argument("--run",action="store_true")
    p.add_argument("--ram",type=int,default=1536);p.add_argument("--timeout",type=int,default=180)
    p.add_argument("--log",default="build/v3/serial.txt");p.add_argument("tests",nargs="*")
    a=p.parse_args();cmd=command(a.kernel,a.initrd,a.ram)
    if a.run:sys.exit(subprocess.call(cmd))
    check(cmd,a.tests,a.log,a.timeout)
