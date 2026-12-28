"""Exact shared vector/source and native list+execution checks (Blood only)."""
import json,re,sys,runpy
from pathlib import Path

def main(mode,log,fixture,source,generator):
    src=Path(source).read_text()
    vectors=json.loads(Path(fixture).read_text())
    gen=runpy.run_path(generator)
    if gen["V"]!=vectors or gen["mk"]("blood") not in src:
        raise SystemExit("fixture/source drift")
    expected=["onboarding_"+v["name"] for v in vectors]+["onboarding_idm_actual_native_session_and_independent_offline_sma"]
    source_names=re.findall(r'(?m)^test "(onboarding_[a-z0-9_]+)" \{$',src)
    if not len(expected)==len(set(expected))==len(source_names)==len(set(source_names))==47 or set(expected)!=set(source_names):
        raise SystemExit("wrong 47 fixture names")
    output=Path(log).read_text()
    rows=re.findall(r'(?m)^ok listed=(\d+) picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)\s*$',output)
    required=(47,47,0,0,0,0,0) if mode=="list" else (0,47,47,47,0,0,0)
    if mode not in ("list","execution") or len(rows)!=1 or tuple(map(int,rows[0]))!=required:
        raise SystemExit("wrong native counts")
    if mode=="list":
        names=re.findall(r'(?m)^readonly_onboarding\.(onboarding_[a-z0-9_]+) \(depth 0, Direct\) native$',output)
        if len(names)!=47 or len(set(names))!=47 or set(names)!=set(expected):
            raise SystemExit("wrong native discovery")
    print(f"Readonly onboarding {mode}: exact 47-member native Blood gate verified")

if __name__=="__main__":
    if len(sys.argv)!=6: raise SystemExit("wrong arguments")
    main(*sys.argv[1:])
