"""Lossless session transport; no changes to mathematical budgets."""
import hashlib
import json

class Session:
    def __init__(self):
        self.payloads = {}
        self.acknowledged = set()
    def offer(self, payload):
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        key = hashlib.sha256(raw.encode()).hexdigest()
        self.payloads[key] = raw
        return {"sha256": key} if key in self.acknowledged else {"sha256": key, "payload": json.loads(raw)}
    def acknowledge(self, key):
        if key not in self.payloads: raise KeyError(key)
        self.acknowledged.add(key)
    def recover(self, key):
        raw = self.payloads[key]
        if hashlib.sha256(raw.encode()).hexdigest() != key: raise ValueError("corrupt payload")
        return json.loads(raw)
    def reset_context(self):
        self.acknowledged.clear()

def telemetry(observed_tokens=None):
    if observed_tokens is not None and (type(observed_tokens) is not int or observed_tokens < 0): raise ValueError("invalid observation")
    return {"observed_tokens": observed_tokens, "status": "unknown" if observed_tokens is None else "observed"}


# Compact operations for local, trusted installations.
from pathlib import Path
import argparse
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def archive(store, raw):
    store = Path(store)
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = hashlib.sha256(raw).hexdigest()
    with tempfile.NamedTemporaryFile(dir=store, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(raw)
        except BaseException:
            f.close()
            tmp.unlink()
            raise
    try:
        os.replace(tmp, store / key)
    finally:
        tmp.unlink(missing_ok=True)
    return key


def recover(store, key):
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise ValueError('invalid report id')
    raw = (Path(store) / key).read_bytes()
    if hashlib.sha256(raw).hexdigest() != key:
        raise ValueError('corrupt report')
    return raw


def select(raw, start, end):
    lines = raw.splitlines(keepends=True)
    if not 1 <= start <= end <= len(lines):
        raise ValueError('invalid line range')
    return b''.join(lines[start-1:end])


def grouped(lines):
    groups = {}
    for number, line in enumerate(lines, 1):
        if line.strip():
            groups.setdefault(line, []).append(number)
    return [(ids[0], len(ids), line) for line, ids in groups.items()]


def find(term):
    if not term.strip():
        raise ValueError('empty search')
    index = json.loads((ROOT / 'assets/integrity.json').read_bytes())
    for name in sorted(index):
        path = (ROOT / name).resolve()
        if ROOT not in path.parents or path.suffix not in ('.py', '.md'):
            continue
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != index[name]:
            raise ValueError('changed resource: '+name)
        hits = [(i, s) for i, s in enumerate(raw.decode().splitlines(), 1)
                if term.casefold() in s.casefold()]
        if hits:
            yield name, hits


def operate():
    parser = argparse.ArgumentParser()
    parser.add_argument('--store', type=Path, default=Path.home()/'.arithmos'/'reports')
    parser.add_argument('--limit', type=int, default=12)
    sub = parser.add_subparsers(dest='op', required=True)
    sub.add_parser('check', aliases=['c'])
    sub.add_parser('find', aliases=['f']).add_argument('term')
    sub.add_parser('group', aliases=['g']).add_argument('file', type=Path)
    for name, alias in [('read','r'), ('recover','x')]:
        cmd = sub.add_parser(name, aliases=[alias])
        cmd.add_argument('source')
        cmd.add_argument('span', nargs=2 if name=='read' else '*', type=int)
    a = parser.parse_args()
    if not 1 <= a.limit <= 100:
        parser.error('limit must be 1..100')
    op = 'x' if a.op == 'recover' else a.op[0]
    if op in ('r','x'):
        raw = Path(a.source).read_bytes() if op=='r' else recover(a.store,a.source)
        if len(a.span) not in (0,2):
            parser.error('expected START END')
        sys.stdout.buffer.write(select(raw,*a.span) if a.span else raw)
        return 0
    if ROOT in (a.store.resolve(), *a.store.resolve().parents):
        parser.error('keep reports outside the skill')
    result = {}
    status = 0
    if op=='c':
        run = subprocess.run([sys.executable,'-B',str(ROOT/'scripts/health.py')],
                             stdout=subprocess.PIPE)
        raw = run.stdout
        status = run.returncode
        if status:
            result.update(ready=False, error=raw.decode(errors='replace')[:600])
        else:
            report = json.loads(raw)
            result.update(ready=True, version=report['version'],
                          verified_files=report['verified_files'],
                          host_execution=report['host_execution'],
                          suites={k:v['passed'] for k,v in report.items()
                                  if isinstance(v,dict) and 'passed' in v})
    elif op=='f':
        blocks = list(find(a.term))
        raw = ''.join(name+'\n'+''.join(f'{i} {s}\n' for i,s in hits)
                      for name,hits in blocks).encode()
        left = a.limit
        preview = {}
        for name,hits in blocks:
            if not left:
                break
            preview[name] = [[i,s[:180],len(s)>180] for i,s in hits[:left]]
            left -= len(preview[name])
        total = sum(len(h) for _,h in blocks)
        result.update(matches=total, omitted=total-a.limit+left, preview=preview)
    else:
        raw = a.file.read_bytes()
        rows = grouped(raw.decode().splitlines())
        rows.sort(key=lambda row:-row[1])
        result.update(unique=len(rows), omitted=max(0,len(rows)-a.limit),
                      preview=[[i,n,s[:180],len(s)>180] for i,n,s in rows[:a.limit]])
    result.update(sha256=archive(a.store,raw), bytes=len(raw), observed_tokens=None)
    print(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    return status


if __name__ == '__main__':
    try:
        sys.exit(operate())
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
