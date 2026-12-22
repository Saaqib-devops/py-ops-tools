# gh_cleanup

Keeps the newest N branches in a GitHub repo and deletes older ones; 
by default only those with no commits ahead of the default branch.

```
python cleanup.py --repo owner/repo --keep 5            # preview
python cleanup.py --repo owner/repo --keep 5 --apply    # delete
```

## How it decides
1. List all branches and their last commit date; sorts newest first.
2. Always skips the repo's default branch, protected branches, and `main`, `master`, `develop`.
3. Keeps the newest `--keep` branches and prints their names.
4. For every older branch, checks how many commits it has that the default branch does not (`ahead_by`).
    - `ahead_by > 0`  --> **skipped** as unmerged.
    - `ahead_by == 0` --> deleted, only with `--apply`.

## Setup
- Python 3.9+ and `requests`. ( `pip install requests` )
- A GitHub fine-grained token (Settings --> Developer settings --> Personal access tokens) with: 
  - Repository access: the target repo
  - Permissions --> Contents: **Read and write**
```
export GITHUB_TOKEN=github_pat_xxxxxxxx
```

The token is read from the environment only — never passed on the command line, never written to disk.

## Flags
| Flag | Required | Default | Meaning |
|---|---|---|---|
| `--repo` | yes | — | `owner/name` |
| `--keep` | no | `5` | Number of newest branches to keep |
| `--apply` | no | off | Actually delete; without it the run is read-only |
| `--force` | no | off | Delete branches that are ahead of the default branch |

## Example dry run
```
2026-12-20 19:47:48 INFO  Starting GitHub branch cleanup
2026-12-20 19:47:58 INFO  Skipping protected/excluded branch: main
2026-12-20 19:47:58 INFO  Keeping: ['fix/eks-auth-api-configmap', 'ci/prod-dispatch', 'feat/eks-api-auth', 'fix/prod-k8s-version', 'ci/add-tflint']
2026-12-20 19:47:58 WARNING Skipping unmerged: feat/prod-env (1 ahead)
2026-12-20 19:48:04 WARNING Skipping unmerged: feat/eks-module (3 ahead)
```

## Before you run `--apply`
- **`--force` and squash merges.** GitHub's compare API counts a squash-merged or rebased branch as still ahead of the default branch, even though its content is in `main`
  - Without `--force`: only branches with `ahead_by == 0` are deleted.
  - With `--force`: **all** older branches are deleted. Only use it after confirming on each branch's PR page that it says merged into `main` (or the branch is abandoned work you don't need).
- **Back up refs first**, so a delete is reversible:
```
git ls-remote --heads origin > ~/branch-backup-$(date +%F).txt
```
- Restore a deleted branch with:
```
git push origin <sha>:refs/heads/<branch>
```

## Known limits
- Keeps newest by last commit date, not by whether a branch is merged. A recent unmerged branch can push an older merged one into the delete candidate list — dry run shows which.
- One API request per old branch to read its commit date and one compare call before deleting. Fine for tens of branches; not built for thousands.
- Branch names are URL-encoded; if a branch has unusual characters the API may still reject it and the run stops with an error.
