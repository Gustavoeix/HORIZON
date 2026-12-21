"""Bounded fixed-program execution. This is resource isolation, not a VM sandbox."""
import os
import signal
import subprocess
import sys
from pathlib import Path

_BOOT = """
import os, resource, sys
cpu, mib, argv = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
for which, value in [(resource.RLIMIT_AS,mib<<20),(resource.RLIMIT_CPU,cpu),
                     (resource.RLIMIT_FSIZE,1<<20),(resource.RLIMIT_CORE,0)]:
    resource.setrlimit(which,(value,value))
os.execv(argv[0], argv)
"""

def run(argv, data, cwd, *, seconds=10, memory_mib=1024, trusted_env=None):
    if (not argv or not Path(argv[0]).is_absolute() or not 1 <= seconds <= 120
            or not 128 <= memory_mib <= 8192 or len(data.encode()) > 262144):
        raise ValueError("bounded runner configuration")
    cwd = Path(cwd)
    env = {"PATH":os.defpath, "HOME":str(cwd), "TMPDIR":str(cwd),
           "LANG":"C.UTF-8", "OMP_NUM_THREADS":"1", "OPENBLAS_NUM_THREADS":"1",
           "MKL_NUM_THREADS":"1", "PYTHONHASHSEED":"0"}
    if trusted_env:
        env.update(trusted_env)
    with open(cwd/"stdin.txt","w+",encoding="utf-8") as fin, open(cwd/"stdout.txt","wb") as stdout, open(cwd/"stderr.txt","wb") as stderr:
        fin.write(data); fin.seek(0)
        proc=subprocess.Popen([sys.executable,"-IS","-c",_BOOT,str(seconds),str(memory_mib),*argv],
                              cwd=cwd, env=env, stdin=fin, stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code=proc.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            return {"status":"resource_limit"}
    def short(path):
        with open(path, "rb") as f:
            return f.read(65537).decode("utf-8","replace")
    out, err=short(cwd/"stdout.txt"),short(cwd/"stderr.txt")
    if len(out)>65536 or len(err)>65536:
        return {"status":"resource_limit"}
    return {"status":"finished","code":code,"stdout":out,"stderr":err}

