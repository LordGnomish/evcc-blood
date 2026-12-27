import pathlib
import subprocess
import tempfile
import unittest
from check_repository import checked_path, inventory, check_archive, tracked, DOCUMENTATION_SCOPE
class ScopeTests(unittest.TestCase):
    def test_denies_runtime_paths(self):
        for p in ("../outside","/abspath",".env","nested/creds.key","nested/data.db","nested/model.gguf","bad\nname","a//b"):
            with self.subTest(p=p), self.assertRaises(ValueError): checked_path(p)
    def test_fixture_and_public_sources(self):
        for p in ("src/main.rt","research/case-v1.json","research/main.blood","docs/.env.example","tests/test.py"):
            self.assertEqual(str(checked_path(p)),p)
    def test_inventory_does_not_claim_runtime(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"src.rt").write_text("synthetic")
            (root/"test.py").write_text("synthetic")
            (root/"pyproject.toml").write_text('[build-system]\nrequires=["setuptools>=61"]\n[project]\ndependencies=[]\n')
            paths=[checked_path(x) for x in ("src.rt","test.py","pyproject.toml")]
            result=inventory(root,paths)
            self.assertEqual(result["languages"]["rattle"],1)
            self.assertEqual(result["python_declared_runtime_dependency_count"],0)
            self.assertEqual(result["python_declared_build_requirement_count"],1)
            self.assertEqual(result["native_compiler_execution"],"not run by source-security workflow")
            self.assertEqual(len(result["dependency_and_compiler_manifest_digests"][0]["sha256"]),64)
    def test_archive_missing_or_extra_denied(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);(root/"a.py").write_text("synthetic")
            check_archive(root,[checked_path("a.py")])
            with self.assertRaises(ValueError): check_archive(root,[checked_path("a.py"),checked_path("b.py")])
            with self.assertRaises(ValueError): check_archive(root,[])
    def test_archive_symlink_denied(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);(root/"a").write_text("synthetic");(root/"alias").symlink_to(root/"a")
            with self.assertRaises(ValueError):check_archive(root,[checked_path("a"),checked_path("alias")])
class DocumentationScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.temp.name)
        self.git("init","-q")
        self.git("config","user.name","Synthetic QA")
        self.git("config","user.email","fixture@example.invalid")
        for path in sorted(DOCUMENTATION_SCOPE):
            f=self.root/path
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_text("fixture")
        self.git("add",".")
        self.git("commit","-qm","fixture")
    def tearDown(self):
        self.temp.cleanup()
    def git(self,*args):
        return subprocess.check_output(["git",*args],cwd=self.root)
    def test_exact_documentation_scope(self):
        self.assertEqual({str(p) for p in tracked(self.root)},DOCUMENTATION_SCOPE)
        result=inventory(self.root,tracked(self.root))
        self.assertEqual(result["languages"]["python"],4)
        self.assertEqual(result["python_non_security_count"],0)
        self.assertEqual(result["dependency_and_compiler_manifest_digests"],[])
    def test_foreign_paths_denied(self):
        for path in ("setup.py","Setup.PY","setup.cfg","requirements-dev.in","Requirements.TXT",
                     "PYPROJECT.TOML","prod.env","PROD.ENV","security/foreign.py","src/main.blood",
                     "security/README.MD","security/extra.md","native.sh","native.bin",
                     ".github/workflows/extra.yml","Makefile","environment.yaml","Pipfile",
                     "poetry.lock","Cargo.toml","package.blood","BUILD.bazel"):
            with self.subTest(path=path):
                f=self.root/path
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_text("fixture")
                self.git("add","--",path)
                self.git("commit","-qm","extra")
                with self.assertRaises(ValueError): tracked(self.root)
                self.git("reset","--hard","HEAD~1")
    def test_missing_path_denied(self):
        self.git("rm","README.md")
        self.git("commit","-qm","missing")
        with self.assertRaises(ValueError): tracked(self.root)
    def test_executable_allowed_name_denied(self):
        self.git("update-index","--chmod=+x","security/check_repository.py")
        self.git("commit","-qm","executable")
        with self.assertRaises(ValueError): tracked(self.root)
    def test_opaque_allowed_name_denied(self):
        (self.root/"README.md").write_bytes(b"fixture"+bytes([0]))
        self.git("add","README.md")
        self.git("commit","-qm","opaque")
        with self.assertRaises(ValueError): tracked(self.root)
    def test_archive_modified_bytes_denied(self):
        with tempfile.TemporaryDirectory() as d:
            archive=pathlib.Path(d)
            p=checked_path("README.md")
            (archive/p).write_text("different")
            with self.assertRaises(ValueError): check_archive(archive,[p],self.root)

if __name__=="__main__":unittest.main()
