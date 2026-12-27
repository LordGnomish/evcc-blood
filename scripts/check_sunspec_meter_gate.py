"""Validate exact native SunSpec meter list and execution count; fail closed."""
import json,re,sys
from pathlib import Path

def verify(mode,log,fixture,source):
    vectors=json.loads(Path(fixture).read_text())
    expected=["meter_"+v["name"] for v in vectors]
    src=Path(source).read_text()
    source_names=re.findall(r'(?m)^test "(meter_[a-z0-9_]+)" \{$',src)
    assert len(expected)==len(set(expected))==len(source_names)==len(set(source_names))==31
    assert set(expected)==set(source_names)
    text=Path(log).read_text()
    rows=re.findall(r'(?m)^ok listed=(\d+) picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)\s*$',text)
    assert len(rows)==1, rows
    if mode=="list":
        names=re.findall(r'(?m)^meter_role\.(meter_[a-z0-9_]+) \(depth 0, Direct\) native$',text)
        assert tuple(map(int,rows[0]))==(31,31,0,0,0,0,0)
        assert len(names)==len(set(names))==31 and set(names)==set(expected)
    elif mode=="execution":
        assert tuple(map(int,rows[0]))==(0,31,31,31,0,0,0)
    else:
        raise ValueError("invalid mode")
    print(f"SunSpec meter role {mode}: exact 31-member native gate verified")
if __name__=="__main__":
    assert len(sys.argv)==5
    verify(*sys.argv[1:])
