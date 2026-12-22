import argparse
import logging
import os
from datetime import datetime
from urllib.parse import quote

import requests

EXCLUDED_BRANCHES = {"main", "master", "develop"}

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


def get_branches():
    branches = []
    page = 1

    while True:
        response = requests.get(
            f"{API_URL}/branches",
            headers=HEADERS,
            params={"per_page": 100, "page": page},
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

        if not data:
            break

        branches.extend(data)
        page += 1

    return branches


def get_branch_details(branches, skip):
    branch_details = []
    for branch in branches:
        name = branch["name"]

        if name in skip or branch["protected"]:
            logging.info(f"Skipping protected/excluded branch: {name}")
            continue

        sha = branch["commit"]["sha"]

        response = requests.get(f"{API_URL}/commits/{sha}", headers=HEADERS, timeout=10)

        response.raise_for_status()

        commit_date = response.json()["commit"]["committer"]["date"]

        branch_details.append(
            {
                "name": name,
                "date": datetime.fromisoformat(commit_date.replace("Z", "+00:00")),
            }
        )
    return sorted(branch_details, key=lambda x: x["date"], reverse=True)


def unmerged_count(branch, base):
    r = requests.get(
        f"{API_URL}/compare/{base}...{branch}", headers=HEADERS, timeout=10
    )
    r.raise_for_status()
    return r.json()["ahead_by"]


def cleanup_branches(keep=5, apply=False, force=False):
    default_branch = requests.get(API_URL, headers=HEADERS, timeout=10).json()[
        "default_branch"
    ]
    skip = EXCLUDED_BRANCHES | {default_branch}

    logging.info("Starting GitHub branch cleanup")

    branches = get_branches()
    details = get_branch_details(branches, skip)
    to_delete = details[keep:]

    logging.info(f"Keeping: {[b['name'] for b in details[:keep]]}")

    for b in to_delete:
        name = b["name"]
        ahead = unmerged_count(name, default_branch)
        if ahead and not force:
            logging.warning(f"Skipping unmerged: {name} ({ahead} ahead)")
            continue
        if not apply:
            logging.info(f"DRY RUN: would delete {name}")
            continue
        requests.delete(
            f"{API_URL}/git/refs/heads/{quote(name, safe='')}",
            headers=HEADERS,
            timeout=10,
        ).raise_for_status()
        logging.info(f"Deleted: {name}")


def parse_args():
    p = argparse.ArgumentParser(description="Delete all but the newest N branches.")
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--keep", type=int, default=5)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--force", action="store_true", help="delete even if unmerged")
    return p.parse_args()


def main():
    args = parse_args()
    owner, repo = args.repo.split("/", 1)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")

    global API_URL, HEADERS
    API_URL = f"https://api.github.com/repos/{owner}/{repo}"
    HEADERS = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    cleanup_branches(keep=args.keep, apply=args.apply, force=args.force)


if __name__ == "__main__":
    main()
