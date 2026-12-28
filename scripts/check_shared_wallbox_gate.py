"""Fail closed on independent shared fixture/source/native Blood gate drift."""
import json,re,runpy,sys
from pathlib import Path

def verify(mode,log,fixture,source,generator):
    src=Path(source).read_text()
    vectors=json.loads(Path(fixture).read_text())
    gen=runpy.run_path(generator)
    if gen["rows"]!=vectors or gen["mk"]("blood") not in src:
        raise SystemExit("fixture/source drift")
    expected=["wallbox_"+v["name"] for v in vectors]
    srcnames=re.findall(r'(?m)^test "(wallbox_[a-z0-9_]+)" \{$',src)
    allnames=re.findall(r'(?m)^test "([^"\n]+)"',src)
    if not len(expected)==len(set(expected))==len(srcnames)==len(set(srcnames))==len(allnames)==32 or set(expected)!=set(srcnames):
        raise SystemExit("wrong 32 fixture names")
    output=Path(log).read_text()
    rows=re.findall(r'(?m)^ok listed=(\d+) picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)\s*$',output)
    required=(32,32,0,0,0,0,0) if mode=="list" else (0,32,32,32,0,0,0)
    if mode not in ("list","execution") or len(rows)!=1 or tuple(map(int,rows[0]))!=required:
        raise SystemExit("wrong native counts")
    if mode=="list":
        names=re.findall(r'(?m)^shared_wallbox\.(wallbox_[a-z0-9_]+) \(depth 0, Direct\) native$',output)
        if len(names)!=32 or len(set(names))!=32 or set(names)!=set(expected):
            raise SystemExit("wrong native discovery")
    print(f"Shared wallbox {mode}: exact 32-member native Blood gate verified")

if __name__=="__main__":
    if len(sys.argv)!=6: raise SystemExit("wrong arguments")
    verify(*sys.argv[1:])
