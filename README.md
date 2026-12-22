# py-ops-tools

Small, safe Python tools for everyday repo and platform operations — the jobs
I kept doing by hand in GitHub's UI, turned into scripts I can revisit,
reuse, and hand to a teammate.

Every tool in this repo is **dry-run by default**: it prints what it would do
and deletes nothing unless you pass `--apply`.

## Tools

| Tool | What it does | Status |
|---|---|---|
| [`gh_cleanup`](gh_cleanup/) | Keeps the newest N branches in a GitHub repo, deletes the rest only if they are merged | Done |
| `health_check` | Python REST health checks + diagnostics report | Planned |

## Quickstart

Requirements: Python 3.9+, `requests`, a GitHub token.

```
pip install requests

# 1. Token: GitHub Settings -> Developer settings -> Fine-grained tokens
#    Repo access: the target repo | Contents: Read and write
export GITHUB_TOKEN=github_pat_xxxxxxxx

# 2. Preview (safe, read-only)
python gh_cleanup/cleanup.py --repo owner/repo --keep 5

# 3. Delete after reviewing the preview
python gh_cleanup/cleanup.py --repo owner/repo --keep 5 --apply

```

**Example dry-run output:** 
```
INFO - Keeping: ['fix/eks-auth-api-configmap', 'ci/prod-dispatch', 'feat/eks-api-auth', 'fix/prod-k8s-version', 'ci/add-tflint']
WARNING - Skipping unmerged: feat/eks-module (3 ahead)
```

## Safety rules baked in
- Dry run unless `--apply` is passed.
- Default branch, protected branches, and `main`/`master`/`develop` are never touched.
- Branches ahead of the default branch are skipped unless `--force`.
- Squash-merged branches count as ahead; verify the PR says merged, then `--force`.
- The token is read from the environment and is never written to disk.

## Layout
```
gh_cleanup/       one directory per tool: README and script
```

Each tool gets its own directory with a README covering usage, flags, sample output, and safety notes.

## License
MIT — see [LICENSE](LICENSE).
