import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor


class Result:
    def __init__(self, name, stage, status, seconds=0.0, output=""):
        self.name, self.stage, self.status, self.seconds, self.output = name, stage, status, seconds, output


def validate(config):
    """Fail early, before anything runs, if the pipeline file is wrong."""
    stages = config.get("stages")
    if not stages or not config.get("jobs"):
        raise ValueError("pipeline needs 'stages' and 'jobs'")
    for name, job in config["jobs"].items():
        if job.get("stage") not in stages:
            raise ValueError(f"job '{name}' uses unknown stage '{job.get('stage')}'")
        if not job.get("script"):
            raise ValueError(f"job '{name}' has no script")


def run_job(name, job, cwd, env, clock=time.monotonic):
    """Run a job's commands one after the other in a shell. The first failing command fails the job."""
    start, output = clock(), []
    timeout = job.get("timeout", 60)
    try:
        for command in job["script"]:
            output.append(f"$ {command}")
            p = subprocess.run(command, shell=True, cwd=cwd, env=env, capture_output=True,
                               text=True, timeout=timeout)
            output.append(p.stdout + p.stderr)
            if p.returncode != 0:
                return Result(name, job["stage"], "failed", clock() - start, "\n".join(output))
    except subprocess.TimeoutExpired:
        output.append(f"timed out after {timeout}s")
        return Result(name, job["stage"], "timeout", clock() - start, "\n".join(output))
    return Result(name, job["stage"], "passed", clock() - start, "\n".join(output))


def run_pipeline(config, workdir, branch="main", commit="local", artifacts=None):
    """Stages run in order. Jobs inside a stage run at the same time.
    If a stage fails, every later stage is skipped."""
    validate(config)
    artifacts = artifacts or tempfile.mkdtemp(prefix="artifacts-")
    env = {**os.environ, "CI_BRANCH": branch, "CI_COMMIT": commit, "CI_ARTIFACTS": artifacts}
    results, failed = [], False
    for stage in config["stages"]:
        jobs = {n: j for n, j in config["jobs"].items() if j["stage"] == stage}
        runnable = {n: j for n, j in jobs.items() if branch in j.get("only", [branch])}   # 'only' = branch filter
        for n in jobs.keys() - runnable.keys():
            results.append(Result(n, stage, "skipped", output=f"only runs on {jobs[n]['only']}"))
        if failed:
            results += [Result(n, stage, "skipped", output="an earlier stage failed") for n in runnable]
            continue
        with ThreadPoolExecutor(max_workers=max(1, len(runnable))) as pool:
            futures = [pool.submit(run_job, n, j, workdir, env) for n, j in runnable.items()]
            stage_results = [f.result() for f in futures]
        results += stage_results
        failed = any(r.status != "passed" and not config["jobs"][r.name].get("allow_failure")
                     for r in stage_results)
    return results, not failed


def report(results, ok):
    order = {"passed": "PASS", "failed": "FAIL", "timeout": "TIME", "skipped": "SKIP"}
    lines = [f"{r.stage:<8} {r.name:<10} {order[r.status]}" for r in results]
    return "\n".join(lines + [f"pipeline {'PASSED' if ok else 'FAILED'}"])


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()


def run_commit(repo, runs_dir=None, config_name="pipeline.json"):
    """What a CI server does for each push: clean checkout of HEAD, run pipeline.json, keep the logs."""
    sha, branch = git(repo, "rev-parse", "--short", "HEAD"), git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    work = tempfile.mkdtemp(prefix="checkout-")
    archive = subprocess.run(["git", "-C", repo, "archive", "HEAD"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", work], input=archive, check=True)          # a clean copy: no leftovers
    try:
        with open(os.path.join(work, config_name)) as f:
            config = json.load(f)
        results, ok = run_pipeline(config, work, branch, sha)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    run_dir = os.path.join(runs_dir or os.path.join(repo, ".ci", "runs"), sha)
    os.makedirs(run_dir, exist_ok=True)
    for r in results:
        with open(os.path.join(run_dir, f"{r.name}.log"), "w") as f:
            f.write(r.output)
    return results, ok, sha, branch


def install_hook(repo):
    """Run the pipeline after every `git commit`."""
    path = os.path.join(repo, ".git", "hooks", "post-commit")
    with open(path, "w") as f:
        f.write(f"#!/bin/sh\npython3 {os.path.abspath(__file__)} run\n")
    os.chmod(path, 0o755)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "install-hook":
        install_hook(os.getcwd())
        print("hook installed: the pipeline now runs after every commit")
    elif cmd == "run":
        results, ok, sha, branch = run_commit(os.getcwd())
        print(f"commit {sha} on {branch}")
        print(report(results, ok))
        sys.exit(0 if ok else 1)
    else:
        sys.exit("usage: pipeline.py [run|install-hook]")
