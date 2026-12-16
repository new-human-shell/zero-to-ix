#!/usr/bin/env python3
"""Run each teaching commit's own make test in a clean checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[4]

def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()

def collect(obj, dest):
    for f in sorted(obj.rglob("*")):
        if not f.is_file() or f.is_symlink() or f.stat().st_size > 512 * 1024:
            continue
        if f.suffix not in (".log", ".json", ".debugcon", ".txt"):
            continue
        rel = f.relative_to(obj)
        if "work" in rel.parts and not any(p.startswith(("build","evidence","proof","out","obj","run-","guest-")) for p in rel.parts):
            continue
        target = dest / rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f, target)

def visit(job):
    commit, version, dest, work, timeout = job
    started = time.monotonic()
    evidence = dest / version
    evidence.mkdir(parents=True, exist_ok=True)
    log = evidence / "test.log"
    rec = {"version":version, "commit":commit, "passed":False}
    with tempfile.TemporaryDirectory(dir=work, prefix=version+"-") as td:
        tree = Path(td) / "checkout"
        obj = Path(td) / "objects"
        env = {**os.environ, "ZERO_OBJ":str(obj)}
        try:
            subprocess.run(["git","clone","--quiet","--shared","--no-checkout",str(ROOT),tree],check=True)
            subprocess.run(["git","checkout","--quiet","--detach",commit],cwd=tree,check=True)
            with (tree/"usr/src/book/checkpoints.tsv").open() as f:
                assert list(csv.DictReader(f,delimiter="\t"))[-1]["version"] == version
            with log.open("wb") as stream:
                proc = subprocess.Popen(["make","test"],cwd=tree,env=env,stdout=stream,
                                        stderr=subprocess.STDOUT,start_new_session=True)
                try:
                    rc = proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                    raise
                if rc != 0:
                    raise RuntimeError(f"make test exited {rc}")
            rec["passed"] = True
        except Exception as exc:
            rec["error"] = str(exc)
        if obj.exists():
            collect(obj, evidence/"guest")
    rec["seconds"] = round(time.monotonic()-started,2)
    return rec

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs",type=int,default=1)
    p.add_argument("--timeout",type=int,default=3600)
    p.add_argument("--through",default="HEAD")
    p.add_argument("--output",type=Path,default=ROOT/"usr/obj/replay")
    a=p.parse_args()
    if a.jobs<1:p.error("jobs must be positive")
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    commits=git("rev-list","--first-parent","--reverse",a.through).splitlines()
    jobs=[]
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for c in commits:
            version=git("show","-s","--format=%s",c).partition(":")[0]
            if not all(s.isdigit() for s in version.split(".")) or version.count(".")!=1:
                # Maintenance commits don't introduce a numbered machine.
                continue
            jobs.append((c,version,out,tmp,a.timeout))
        if not jobs:
            p.error("no numbered checkpoints through "+a.through)
        results=[]
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            for r in pool.map(visit,jobs):
                results.append(r)
                print("PASS" if r["passed"] else "FAIL",r["version"],r["commit"][:12],flush=True)
                pending=out/"results.tmp"
                pending.write_text(json.dumps(results,indent=2)+"\n")
                pending.replace(out/"results.json")
    total=sum(r["passed"] for r in results)
    print(f"{total}/{len(results)} checkpoints passed")
    return int(total!=len(results))

if __name__=="__main__":
    raise SystemExit(main())
