import json
import pathlib
import subprocess
import sys

binary = pathlib.Path(sys.argv[1]).resolve()
fixture = json.loads(pathlib.Path("fixtures/next-slot-v1.json").read_text())
for case in fixture["cases"]:
    args = [str(int(x)) for x in case["args"]]
    result = subprocess.run([str(binary), *args], capture_output=True, timeout=5)
    assert result.returncode == 0 and not result.stderr, (case["id"], result.returncode)
    assert json.loads(result.stdout) == {"proposed_wh": case["expected"], "mode": "shadow_only"}, case["id"]
    print("CLI PASS", case["id"])
for args in ([], ["2","1","0","1000","0","200","200","200"], ["1","1","0","-1","0","200","200","200"], ["1","1","0","4294967296","0","200","200","200"], ["1","1","0","1000","0","200","200","200","extra"]):
    result = subprocess.run([str(binary), *args], capture_output=True, timeout=5)
    assert result.returncode == 2 and not result.stdout, (args, result.returncode)
print("CLI 19 valid and 5 invalid cases PASS; no device access")
