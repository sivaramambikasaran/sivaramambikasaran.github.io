"""Integration-test the guard and publisher against disposable real Git repositories."""
import json
from pathlib import Path
import tempfile
import unittest
from course_release import (COURSES, COMMON, fingerprint, git, guard, output_paths,
                            publish, read_bundle, receipt_path, rev, seal)
def write(repo,path,data):
    p=repo/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data)
def commit(repo,message):
    git(repo,"add","-A")
    git(repo,"-c","user.name=QA","-c","user.email=qa@example.invalid","commit","-m",message)
    return rev(repo,"HEAD")
class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.repo=self.root/"source";self.repo.mkdir()
        git(self.repo,"init","-b","master")
        for p in COMMON:write(self.repo,p+"/theme.css" if p=="chesslab/appearance" else p,"shared release infrastructure")
        for course,c in COURSES.items():
            for p in output_paths(course):write(self.repo,p,"old "+p)
            write(self.repo,c["directory"]+"/app.js","old app")
            for scope in c["dependencies"]:
                if scope.endswith(".yml") or scope.endswith(".json") or scope.endswith(".css"):
                    write(self.repo,scope,"dependency")
        write(self.repo,"chesslab/v02/pieces/wK.svg","art")
        write(self.repo,"chesslab/v02/positions.json",json.dumps([{"id":"a","fen":"root","t":0}]))
        write(self.repo,"chesslab/kpkp/manifest.json",json.dumps({"count":1,"files":["data/races.json"]}))
        write(self.repo,"chesslab/kpkp/data/races.json",json.dumps([{"id":"b","fen":"root","objective":1}]))
        write(self.repo,"chesslab/docs/PHILOSOPHY.md","old docs")
        write(self.repo,"index.html","personal website")
        self.base=commit(self.repo,"base")
        self.remote=self.root/"origin.git";git(self.root,"init","--bare","-b","master",str(self.remote))
        git(self.repo,"remote","add","origin",str(self.remote));git(self.repo,"push","-u","origin","master")
    def change(self,path,data):
        write(self.repo,path,data);return commit(self.repo,"change "+path)
    def assert_guard_rejects(self,course,head):
        with self.assertRaisesRegex(ValueError,"Course dependencies changed"):
            guard(self.repo,course,self.base,head)
    def test_unrelated_docs_and_other_course(self):
        head=self.change("chesslab/docs/PHILOSOPHY.md","new")
        head=self.change("index.html","new site")
        head=self.change("chesslab/kpkp/app.js","new KPKP")
        guard(self.repo,"kpk",self.base,head)
        self.assert_guard_rejects("kpkp",head)
    def test_kpk_private_and_shared(self):
        head=self.change("chesslab/v02/app.js","new KPK")
        guard(self.repo,"kpkp",self.base,head)
        self.assert_guard_rejects("kpk",head)
        head=self.change("chesslab/v02/pieces/wK.svg","shared changed")
        self.assert_guard_rejects("kpkp",head)
    def test_added_deleted_and_same_course_output(self):
        head=self.change("chesslab/kpkp/new_dependency.js","new")
        self.assert_guard_rejects("kpkp",head)
        git(self.repo,"reset","--hard",self.base)
        (self.repo/"chesslab/kpkp/app.js").unlink()
        self.assert_guard_rejects("kpkp",commit(self.repo,"delete"))
        git(self.repo,"reset","--hard",self.base)
        self.assert_guard_rejects("kpkp",self.change("chesslab/kpkp/data/cache-races.json","other release"))
    def test_shared_release_infrastructure(self):
        head=self.change(COMMON[0],"new helper")
        for course in COURSES:self.assert_guard_rejects(course,head)
    def test_shared_appearance_dependency(self):
        head=self.change("chesslab/appearance/theme.css","new palette")
        for course in COURSES:self.assert_guard_rejects(course,head)
    def test_seal_rejects_changed_roots_and_source(self):
        write(self.repo,"chesslab/v02/positions.json",json.dumps([{"id":"changed","fen":"root","t":0}]))
        with self.assertRaisesRegex(ValueError,"Stable root"):
            seal(self.repo,"kpk",self.base,self.root/"bundle","123")
        git(self.repo,"reset","--hard",self.base)
        write(self.repo,"chesslab/v02/app.js","modified during audit")
        with self.assertRaisesRegex(ValueError,"source dependency changed"):
            seal(self.repo,"kpk",self.base,self.root/"bundle","123")
    def test_publish_preserves_unrelated_concurrent_commit(self):
        bundle=self.root/"bundle"
        write(self.repo,"chesslab/kpkp/data/cache-races.json","audited cache")
        record=seal(self.repo,"kpkp",self.base,bundle,"123")
        git(self.repo,"reset","--hard",self.base)
        self.change("chesslab/v02/app.js","other course update")
        self.change("index.html","new site")
        git(self.repo,"push","origin","master")
        publish(self.repo,"kpkp",self.base,bundle,"123")
        git(self.repo,"fetch","origin")
        head=rev(self.repo,"origin/master")
        self.assertEqual(git(self.repo,"show",head+":index.html").decode(),"new site")
        self.assertEqual(git(self.repo,"show",head+":chesslab/v02/app.js").decode(),"other course update")
        self.assertEqual(git(self.repo,"show",head+":chesslab/kpkp/data/cache-races.json").decode(),"audited cache")
        self.assertEqual(json.loads(git(self.repo,"show",head+":"+receipt_path("kpkp"))),record)
        # Same baseline cannot overwrite a newer course release.
        with self.assertRaisesRegex(ValueError,"Course dependencies changed"):
            publish(self.repo,"kpkp",self.base,bundle,"123")
    def test_reject_tamper_wrong_run_and_extra_file(self):
        bundle=self.root/"bundle";seal(self.repo,"kpk",self.base,bundle,"123")
        with self.assertRaisesRegex(ValueError,"identity mismatch"):
            read_bundle(self.repo,"kpk",self.base,bundle,"124")
        p=bundle/"payload"/output_paths("kpk")[0];p.write_text("tampered")
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            read_bundle(self.repo,"kpk",self.base,bundle,"123")
        write(bundle/"payload","index.html","not a course output")
        with self.assertRaisesRegex(ValueError,"Unexpected/missing"):
            read_bundle(self.repo,"kpk",self.base,bundle,"123")
if __name__=="__main__":unittest.main()
