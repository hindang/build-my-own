import json
import os
import subprocess
import tempfile
import time

from pipeline import run_pipeline, run_commit, report, install_hook, validate

# ---------- a tiny project with a pipeline file ----------
repo = tempfile.mkdtemp(prefix="project-")
deploy = os.path.join(tempfile.mkdtemp(prefix="server-"), "live")
os.environ["DEPLOY_DIR"] = deploy
runs = os.path.join(repo, ".ci", "runs")

def sh(*args):
    subprocess.run(args, cwd=repo, check=True, capture_output=True, text=True)

def write(name, text):
    with open(os.path.join(repo, name), "w") as f:
        f.write(text)

def commit(message):
    sh("git", "add", ".")
    sh("git", "commit", "-q", "-m", message)

PIPELINE = {
    "stages": ["build", "test", "deploy"],
    "jobs": {
        "build":  {"stage": "build",  "script": ["python3 -m py_compile app.py",
                                                  "mkdir -p $CI_ARTIFACTS/app && cp app.py $CI_ARTIFACTS/app/"]},
        "lint":   {"stage": "build",  "script": ["python3 -m py_compile test_app.py"]},
        "test":   {"stage": "test",   "script": ["python3 -m unittest -q test_app"]},
        "deploy": {"stage": "deploy", "only": ["main"],
                   "script": ["rm -rf $DEPLOY_DIR && mkdir -p $DEPLOY_DIR && cp -r $CI_ARTIFACTS/app/. $DEPLOY_DIR/",
                              "echo $CI_COMMIT > $DEPLOY_DIR/VERSION"]},
    },
}
sh("git", "init", "-q", "-b", "main")
sh("git", "config", "user.email", "ci@example.com")
sh("git", "config", "user.name", "ci")
write("pipeline.json", json.dumps(PIPELINE, indent=2))
write(".gitignore", ".ci/\n__pycache__/\n")
write("app.py", "def add(a, b):\n    return a + b\n")
write("test_app.py", "import unittest\nfrom app import add\n\nclass T(unittest.TestCase):\n"
                     "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n")
commit("first version")

# 1. everything passes on main -> deployed
results, ok, sha1, branch = run_commit(repo, runs)
print("1. a good commit on main:")
print("\n".join("   " + l for l in report(results, ok).splitlines()))
assert ok and branch == "main"
assert {r.name: r.status for r in results} == {"build": "passed", "lint": "passed", "test": "passed", "deploy": "passed"}
assert open(os.path.join(deploy, "VERSION")).read().strip() == sha1
assert os.path.exists(os.path.join(runs, sha1, "test.log"))

# 2. a bug: the test fails, deploy is skipped, the live version does not change
write("app.py", "def add(a, b):\n    return a - b\n")
commit("oops")
results, ok, sha2, _ = run_commit(repo, runs)
print("\n2. a broken commit:")
print("\n".join("   " + l for l in report(results, ok).splitlines()))
status = {r.name: r.status for r in results}
assert not ok and status["test"] == "failed" and status["deploy"] == "skipped"
assert open(os.path.join(deploy, "VERSION")).read().strip() == sha1            # still the old good version
log = open(os.path.join(runs, sha2, "test.log")).read()
assert "AssertionError" in log
print("   test.log shows:", [l for l in log.splitlines() if "AssertionError" in l][0])

# 3. a feature branch: tests run, deploy is not for this branch
sh("git", "checkout", "-q", "-b", "feature")
write("app.py", "def add(a, b):\n    return a + b\n\ndef sub(a, b):\n    return a - b\n")
commit("add sub")
results, ok, sha3, branch = run_commit(repo, runs)
print("\n3. same pipeline on branch 'feature':")
print("\n".join("   " + l for l in report(results, ok).splitlines()))
assert ok and branch == "feature" and {r.name: r.status for r in results}["deploy"] == "skipped"
assert open(os.path.join(deploy, "VERSION")).read().strip() == sha1
sh("git", "checkout", "-q", "main")
sh("git", "merge", "-q", "feature")

# 4. jobs of one stage run in parallel; a hung job times out
slow = {"stages": ["s"], "jobs": {
    "a": {"stage": "s", "script": ["sleep 0.5"]}, "b": {"stage": "s", "script": ["sleep 0.5"]},
    "c": {"stage": "s", "script": ["sleep 5"], "timeout": 1, "allow_failure": True}}}
t0 = time.time()
results, ok = run_pipeline(slow, repo)
elapsed = time.time() - t0
print(f"\n4. parallel jobs: {', '.join(f'{r.name}={r.status}' for r in results)} | pipeline ok={ok}")
assert elapsed < 1.8, elapsed                          # a and b together ~0.5s; c cut off at 1s
assert {r.name: r.status for r in results} == {"a": "passed", "b": "passed", "c": "timeout"} and ok

# 5. a wrong pipeline file is rejected before anything runs
try:
    validate({"stages": ["build"], "jobs": {"x": {"stage": "tets", "script": ["true"]}}})
except ValueError as e:
    print("\n5. invalid pipeline rejected:", e)
else:
    raise AssertionError("should have failed")

# 6. the git hook: the pipeline runs by itself after `git commit`
install_hook(repo)
write("app.py", open(os.path.join(repo, "app.py")).read() + "\n# docs\n")
sh("git", "add", ".")
out = subprocess.run(["git", "commit", "-m", "docs"], cwd=repo, capture_output=True, text=True)
print("\n6. git commit with the hook installed:")
text = out.stdout + out.stderr                          # git sends hook output to stderr
print("\n".join("   " + l for l in text.splitlines() if l.startswith(("build", "test", "deploy", "pipeline"))))
assert "pipeline PASSED" in text and "deploy" in text
head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
assert open(os.path.join(deploy, "VERSION")).read().strip() == head            # the hook deployed the new commit
print("\nPASS")
