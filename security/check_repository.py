"""Tracked-source scope and declared dependency/toolchain inventory only.

This does not fetch packages, install compilers, scan vulnerabilities, sign
artifacts, or establish that a declared compiler ran. Native proof/lint/build
evidence remains a separate gate.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import tomllib

MAX_FILE = 2 * 1024 * 1024
# This Blood branch is documentation-only, apart from the source-security tooling.
# A product/native source addition requires a deliberate separately reviewed scope change.
DOCUMENTATION_SCOPE = frozenset({
    ".github/workflows/research-security.yml",
    "CONTRIBUTING.md", "README.md", "RESEARCH_STATUS.md",
    "security/README.md", "security/check_repository.py", "security/check_sarif.py",
    "security/test_repository.py", "security/test_sarif.py",
})

def check_documentation_scope(paths: list[pathlib.PurePosixPath]) -> None:
    if {str(p) for p in paths} != DOCUMENTATION_SCOPE or len(paths)!=len(DOCUMENTATION_SCOPE):
        raise ValueError("documentation-only tracked scope changed; independent review required")

SOURCE_SUFFIX = {".py":"python", ".c":"c_cpp", ".h":"c_cpp", ".cc":"c_cpp", ".cpp":"c_cpp", ".hpp":"c_cpp",
                 ".rt":"rattle", ".antt":"antt", ".blood":"blood"}
MANIFEST_NAMES = {"pyproject.toml","requirements.txt","requirements-dev.txt","poetry.lock","uv.lock","Pipfile","Pipfile.lock",
                  "package.blood","workspace.blood","package.lock","MODULE.bazel","MODULE.bazel.lock","BUILD.bazel","WORKSPACE",
                  "Cargo.toml","Cargo.lock","package.json","package-lock.json","go.mod","go.sum"}
DENIED_SUFFIXES = {".key",".pem",".p12",".pfx",".sqlite",".sqlite3",".db",".safetensors",".gguf",".pt",".pth"}
DENIED_NAMES = {".env","id_rsa","id_ed25519","credentials.json","secrets.json"}

def checked_path(text: str) -> pathlib.PurePosixPath:
    p=pathlib.PurePosixPath(text)
    if not text or p.is_absolute() or str(p)!=text or any(x in (".","..") for x in p.parts):
        raise ValueError("noncanonical tracked path")
    if any(ord(x)<32 or ord(x)==127 for x in text):
        raise ValueError("control character in a tracked path")
    if p.name.lower() in DENIED_NAMES or p.name.lower().startswith(".env.") and p.name.lower()!=".env.example" or p.suffix.lower() in DENIED_SUFFIXES:
        raise ValueError("private/runtime artifact path is not a public research input")
    return p

MANIFEST = "security/native-admission.json"
DEPENDENCY_NAMES = {"package.blood", "workspace.blood"}

def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate admission member")
        out[key] = value
    return out

def _safe_path(value):
    if type(value) is not str or not value or len(value) > 512:
        raise ValueError("invalid admitted path")
    path = pathlib.PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or any(p in (".", "..") for p in path.parts):
        raise ValueError("invalid admitted path")
    if any(ord(c) < 32 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError("invalid admitted path")
    return path

def verify_native_admission(root, tracked):
    """Only exact explicit file/mode admission; hard bans are independent."""
    manifest = root / MANIFEST
    if not manifest.exists():
        if manifest.is_symlink() or MANIFEST in {p for _, p in tracked}:
            raise ValueError("missing admission manifest")
        return False
    if (manifest.is_symlink() or manifest.resolve(strict=True) != manifest
            or not manifest.is_file() or not 0 < manifest.stat().st_size <= 256 * 1024):
        raise ValueError("invalid admission manifest")
    raw = json.loads(manifest.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs)
    if type(raw) is not dict or set(raw) != {"version", "files"} or type(raw["version"]) is not int or raw["version"] != 1:
        raise ValueError("invalid admission schema")
    entries = raw["files"]
    if type(entries) is not list or not 1 <= len(entries) <= 1024:
        raise ValueError("invalid admission entries")
    expected = {}
    for entry in entries:
        if type(entry) is not dict:
            raise ValueError("invalid admission entry")
        name, mode = entry.get("path"), entry.get("mode")
        p = _safe_path(name)
        dep = p.name in DEPENDENCY_NAMES
        keys = {"path", "mode", "sha256"} if dep else {"path", "mode"}
        if set(entry) != keys or mode != "100644" or name in expected:
            raise ValueError("invalid or duplicate admission entry")
        expected[name] = mode
        if dep:
            digest = entry["sha256"]
            file = root.joinpath(*p.parts)
            if (type(digest) is not str or re.fullmatch(r"[a-f0-9]{64}", digest) is None
                    or file.resolve(strict=True) != file or not file.is_file()
                    or file.stat().st_size > 2 * 1024 * 1024
                    or hashlib.sha256(file.read_bytes()).hexdigest() != digest):
                raise ValueError("dependency manifest digest mismatch")
    if MANIFEST not in expected:
        raise ValueError("admission manifest is not tracked")
    actual = {}
    for mode, name in tracked:
        _safe_path(name)
        if name in actual:
            raise ValueError("duplicate tracked path")
        actual[name] = mode
    if actual != expected:
        raise ValueError("native source inventory differs from reviewed admission")
    return True


def tracked(root: pathlib.Path) -> list[pathlib.PurePosixPath]:
    raw=subprocess.check_output(["git","ls-files","--stage","-z"],cwd=root)
    out=[]
    for line in raw.split(b"\0"):
        if not line: continue
        meta,path=line.split(b"\t",1)
        mode,_,stage=meta.split()
        if mode != b"100644" or stage!=b"0":
            raise ValueError("executable/symlink/submodule/unmerged index entry is not admitted")
        p=checked_path(path.decode("utf-8",errors="strict"))
        f=root.joinpath(*p.parts)
        if (any(root.joinpath(*p.parts[:i]).is_symlink() for i in range(1,len(p.parts)+1))
                or not f.is_file() or f.stat().st_size>MAX_FILE or f.stat().st_nlink!=1):
            raise ValueError("nonregular or oversized tracked file")
        data=f.read_bytes()
        if b"\0" in data:
            raise ValueError("opaque tracked bytes are not admitted")
        data.decode("utf-8",errors="strict")
        out.append(p)
    if not out or len(set(out))!=len(out):
        raise ValueError("empty or duplicate tracked inventory")
    if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=root):
        raise ValueError("modified tracked worktree")
    if not verify_native_admission(root, [("100644", str(p)) for p in out]):
        check_documentation_scope(out)
    return sorted(out)

def inventory(root: pathlib.Path, paths: list[pathlib.PurePosixPath]) -> dict:
    counts={x:0 for x in sorted(set(SOURCE_SUFFIX.values()))}
    product_python=0
    manifests=[]
    build_requires=[]
    runtime_deps=[]
    for p in paths:
        lang=SOURCE_SUFFIX.get(p.suffix.lower())
        if lang:
            counts[lang]+=1
            if lang=="python" and p.parts[0]!="security":
                product_python+=1
        if p.name in MANIFEST_NAMES or p.name.startswith("requirements") and p.suffix==".txt":
            data=root.joinpath(*p.parts).read_bytes()
            manifests.append({"path":str(p),"sha256":hashlib.sha256(data).hexdigest()})
            if p.name=="pyproject.toml":
                obj=tomllib.loads(data.decode("utf-8"))
                build_requires.extend(obj.get("build-system",{}).get("requires",[]))
                runtime_deps.extend(obj.get("project",{}).get("dependencies",[]))
    # Do not publish dependency values, environment variables, or machine paths.
    return {
        "tracked_file_count":len(paths),
        "languages":counts,"python_non_security_count":product_python,
        "dependency_and_compiler_manifest_digests":manifests,
        "python_declared_runtime_dependency_count":len(runtime_deps),
        "python_declared_build_requirement_count":len(build_requires),
        "license_file_present":any(p.name in ("LICENSE","LICENSE.md","LICENSE.txt","COPYING") for p in paths),
        "native_compiler_execution":"not run by source-security workflow",
        "native_vulnerability_and_sast_coverage":"unsupported Rattle/Blood/AnTT; review independently; native proof/lint/build gates separate",
        "sca":"PR dependency-review supported graph deltas only; source SBOM not installed dependency or compiler/runtime inventory",
    }

def check_archive(root: pathlib.Path, paths: list[pathlib.PurePosixPath], checkout: pathlib.Path|None=None) -> None:
    seen=set()
    for f in root.rglob("*"):
        if f.is_symlink() or not(f.is_file() or f.is_dir()):
            raise ValueError("nonregular archive object")
        if f.is_file(): seen.add(checked_path(f.relative_to(root).as_posix()))
    if seen!=set(paths): raise ValueError("source archive differs from tracked inventory")
    if checkout is not None:
        for p in paths:
            f=root.joinpath(*p.parts)
            if f.stat().st_size>MAX_FILE or f.read_bytes()!=checkout.joinpath(*p.parts).read_bytes():
                raise ValueError("archive content differs from tracked source")

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=pathlib.Path)
    parser.add_argument("--archive-root",type=pathlib.Path)
    args=parser.parse_args()
    root=pathlib.Path.cwd()
    paths=tracked(root)
    if args.archive_root: check_archive(args.archive_root,paths,root)
    result=inventory(root,paths)
    result["source_scope"] = ("reviewed_exact_native_source_inventory; no native application coverage"
                              if pathlib.PurePosixPath(MANIFEST) in paths else
                              "documentation_only_plus_exact_security_tooling; no native application coverage")
    result["source_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()
    args.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("Source inventory complete; no native SAST/runtime SCA or DAST claimed.")
if __name__=="__main__": main()
