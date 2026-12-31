# cicd-pipeline: a CI/CD pipeline from scratch

A small continuous integration and delivery tool in pure Python (no dependencies).

- **Pipeline file**: `pipeline.json` with stages and jobs (shell commands).
- **Stages in order, jobs in parallel**: a failed stage skips everything after it.
- **Clean checkout**: every run starts from `git archive HEAD` in a fresh folder.
- **Branch rules**: `only` limits a job to certain branches (for example, deploy only on `main`).
- **Timeouts, allowed failures and artifacts** shared between jobs.
- **Logs** saved per commit and per job in `.ci/runs/`.
- **Trigger**: a `post-commit` git hook (`python3 pipeline.py install-hook`).

## Run

    python3 demo.py

Use it on a project: put a `pipeline.json` in the repo, then run `python3 pipeline.py run`.

## Next

- Job dependencies (`needs`) instead of fixed stages
- A web page with run history
- Retry for flaky jobs
- Notifications on failure
