"""Course-scoped audited publication. Standard library + Git only.

A seal binds a complete allowlisted output bundle to the exact audited source
tree and its course dependencies. Publication overlays only that bundle on
the newest master, after checking dependencies again. Never force-push.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

COMMON = ("chesslab/course_release.py", "chesslab/test_course_release.py",
          "chesslab/difficulty.js", "chesslab/test_difficulty.cjs",
          "chesslab/completion.js", "chesslab/test_completion.cjs",
          "chesslab/examination.js", "chesslab/test_examination.cjs", "chesslab/appearance")
COURSES = {
    "kpk": {
        "directory": "chesslab/v02",
        "dependencies": ("chesslab/v02", "chesslab/positions.json", ".github/workflows/chesslab.yml"),
        "outputs": ("positions.js", "positions.json", "table-P.js", "table-Q.js",
                    "table-R.js", "solver-report.json", "training.pgn",
                    *(f"training-{i}.pgn" for i in range(1,10))),
    },
    "kpkp": {
        "directory": "chesslab/kpkp",
        "dependencies": ("chesslab/kpkp", "chesslab/v02/style.css",
                         "chesslab/v02/pieces", ".github/workflows/chesslab-kpkp-release.yml"),
        "outputs": ("manifest.json", "release-report.json", "training.pgn",
                    *(f"training-{i}.pgn" for i in range(1,12)),
                    *(f"data/{prefix}{theme}.json" for prefix in ("","cache-")
                      for theme in ("races","contact","blockade","king","tempo","critical","advanced"))),
    },
}
def git(repo, *args, capture=True, check=True):
    return subprocess.run(["git","-C",str(repo),*args], check=check,
                          stdout=subprocess.PIPE if capture else None).stdout
def rev(repo, name):
    return git(repo,"rev-parse",name).decode().strip()
def sha(data):
    return hashlib.sha256(data).hexdigest()
def output_paths(course):
    c=COURSES[course]
    return sorted(c["directory"]+"/"+p for p in c["outputs"])
def receipt_path(course):
    return COURSES[course]["directory"]+"/release-identity.json"
def dependency_entries(repo, course, commit):
    # Tree records include names, modes and blob IDs, so additions/deletions,
    # executable-bit changes and same-course generated-data changes count too.
    entries=[]
    for scope in (*COMMON,*COURSES[course]["dependencies"]):
        raw=git(repo,"ls-tree","-r","-z",commit,"--",scope)
        if not raw:raise ValueError("Missing declared dependency: "+scope)
        for entry in raw.split(b"\0"):
            if not entry:continue
            meta,name=entry.split(b"\t",1)
            path=name.decode("utf-8")
            if path.lower().endswith(".md"):continue
            if meta.split()[1]!=b"blob":raise ValueError("Non-file dependency: "+path)
            entries.append((path,meta.decode("ascii")))
    return sorted(set(entries))
def fingerprint(repo,course,commit):
    return sha(json.dumps(dependency_entries(repo,course,commit),separators=(",",":")).encode())
def root_identity(course,read):
    base=COURSES[course]["directory"]
    if course=="kpk":
        rows=json.loads(read(base+"/positions.json"))
        result=[(r["id"],r["fen"],r["t"]) for r in rows]
    else:
        manifest=json.loads(read(base+"/manifest.json"))
        rows=[r for p in manifest["files"] for r in json.loads(read(base+"/"+p))]
        if len(rows)!=manifest["count"]:raise ValueError("Manifest count mismatch")
        result=[(r["id"],r["fen"],r["objective"]) for r in rows]
    if not result or len({x[0] for x in result})!=len(result):raise ValueError("Invalid stable roots")
    return result
def checked_file(root,path):
    p=root/path
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError("Not a regular in-scope file: "+path)
    return p
def seal(repo,course,source,bundle,run_id):
    if rev(repo,"HEAD")!=source:raise ValueError("Audit checkout is not the expected source")
    if root_identity(course,lambda p:git(repo,"show",source+":"+p))!=root_identity(course,lambda p:checked_file(repo,p).read_bytes()):
        raise ValueError("Stable root IDs/FEN/objectives changed; use an explicit catalogue migration")
    # Detect audit-time edits to any dependency outside the output allowlist.
    # Generated untracked reports/screenshots are not dependencies.
    changed=git(repo,"diff","--name-only","-z",source).decode().split("\0")
    deps={p for p,_ in dependency_entries(repo,course,source)}
    if set(changed)&(deps-set(output_paths(course))):
        raise ValueError("Audited source dependency changed in working tree")
    bundle.mkdir(parents=True,exist_ok=False)
    payload=bundle/"payload"
    hashes={}
    for path in output_paths(course):
        data=checked_file(repo,path).read_bytes()
        target=payload/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        hashes[path]=sha(data)
    record={"schema":1,"course":course,"sourceCommit":source,
            "sourceFingerprint":fingerprint(repo,course,source),
            "auditRun":str(run_id),"outputs":hashes}
    (bundle/"seal.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print("COURSE_SEALED",course,record["sourceFingerprint"],len(hashes),flush=True)
    return record
def read_bundle(repo,course,source,bundle,run_id):
    record=json.loads(checked_file(bundle,"seal.json").read_text())
    if (record.get("schema")!=1 or record.get("course")!=course
        or record.get("sourceCommit")!=source or record.get("auditRun")!=str(run_id)
        or record.get("sourceFingerprint")!=fingerprint(repo,course,source)):
        raise ValueError("Seal source/course/run identity mismatch")
    expected=set(output_paths(course));payload=bundle/"payload"
    actual={p.relative_to(payload).as_posix() for p in payload.rglob("*") if p.is_file() or p.is_symlink()}
    if set(record["outputs"])!=expected or actual!=expected:raise ValueError("Unexpected/missing artifact paths")
    for path,value in record["outputs"].items():
        if sha(checked_file(payload,path).read_bytes())!=value:raise ValueError("Artifact digest mismatch: "+path)
    return record
def guard(repo,course,source,head):
    if fingerprint(repo,course,source)!=fingerprint(repo,course,head):
        a=dict(dependency_entries(repo,course,source));b=dict(dependency_entries(repo,course,head))
        changed=sorted(p for p in a.keys()|b.keys() if a.get(p)!=b.get(p))
        raise ValueError("Course dependencies changed since audit: "+", ".join(changed))
def publish(repo,course,source,bundle,run_id,attempts=5):
    record=read_bundle(repo,course,source,bundle,run_id)
    for attempt in range(attempts):
        git(repo,"fetch","origin","refs/heads/master:refs/remotes/origin/master",capture=False)
        head=rev(repo,"refs/remotes/origin/master")
        guard(repo,course,source,head)
        with tempfile.TemporaryDirectory(prefix="chesslab-release-") as tmp:
            work=Path(tmp)/"checkout"
            git(repo,"worktree","add","--detach",str(work),head,capture=False)
            try:
                for path in output_paths(course):
                    target=work/path
                    if not target.parent.resolve().is_relative_to(work.resolve()) or target.is_symlink():
                        raise ValueError("Unsafe publication path: "+path)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(bundle/"payload"/path,target)
                receipt=work/receipt_path(course)
                if receipt.is_symlink():raise ValueError("Unsafe receipt path")
                receipt.write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
                git(work,"add","--",*output_paths(course),receipt_path(course))
                if subprocess.run(["git","-C",str(work),"diff","--cached","--quiet"]).returncode==0:
                    print("COURSE_ALREADY_PUBLISHED",course,flush=True);return head
                git(work,"-c","user.name=ChessLab verification","-c","user.email=github-actions[bot]@users.noreply.github.com",
                    "commit","-m",f"Publish audited ChessLab {course} release",capture=False)
                # A normal fast-forward push is the final atomic race check.
                pushed=subprocess.run(["git","-C",str(work),"push","origin","HEAD:refs/heads/master"]).returncode==0
                if pushed:
                    published=rev(work,"HEAD")
                    print("COURSE_PUBLISHED",course,published,flush=True);return published
            finally:
                git(repo,"worktree","remove","--force",str(work),capture=False)
        git(repo,"fetch","origin","refs/heads/master:refs/remotes/origin/master",capture=False)
        if rev(repo,"refs/remotes/origin/master")==head:
            raise RuntimeError("Push failed without a concurrent master update")
        print("CONCURRENT_MASTER_UPDATE: recheck dependencies before retry",flush=True)
    raise RuntimeError("Concurrent update retry limit exceeded")
def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=["seal","publish"])
    p.add_argument("course",choices=COURSES);p.add_argument("source")
    p.add_argument("bundle",type=Path);p.add_argument("--run-id",default=os.getenv("GITHUB_RUN_ID","local"))
    a=p.parse_args();repo=Path(git(Path.cwd(),"rev-parse","--show-toplevel").decode().strip())
    source=rev(repo,a.source+"^{commit}")
    result=(seal if a.action=="seal" else publish)(repo,a.course,source,a.bundle.resolve(),a.run_id)
    if a.action=="publish" and os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("commit="+result+"\n")
if __name__=="__main__":main()
