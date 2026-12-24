from urllib.parse import unquote

import pytest

from gh_cleanup import cleanup

API = "https://api.github.com/repos/o/r"


class FakeResponse:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        return None


BRANCHES = [
    {"name": "main", "protected": True, "commit": {"sha": "s0"}},
    {"name": "keep-new", "protected": False, "commit": {"sha": "s1"}},
    {"name": "keep-old", "protected": False, "commit": {"sha": "s2"}},
    {"name": "gone-merged", "protected": False, "commit": {"sha": "s3"}},
    {"name": "gone-unmerged", "protected": False, "commit": {"sha": "s4"}},
]

DATES = {
    "s0": "2026-01-05T00:00:00Z",
    "s1": "2026-01-04T00:00:00Z",
    "s2": "2026-01-03T00:00:00Z",
    "s3": "2026-01-02T00:00:00Z",
    "s4": "2026-01-01T00:00:00Z",
}

AHEAD = {"gone-merged": 0, "gone-unmerged": 3}


@pytest.fixture
def env(monkeypatch):
    cleanup.API_URL = API
    cleanup.HEADERS = {"Authorization": "Bearer test"}
    deleted = []

    def fake_get(url, headers=None, params=None, timeout=None):
        if url == API:
            return FakeResponse({"default_branch": "main"})
        if url == f"{API}/branches":
            return FakeResponse(BRANCHES if (params or {}).get("page", 1) == 1 else [])
        if "/commits/" in url:
            return FakeResponse({"commit": {"committer": {"date": DATES[url.rsplit("/", 1)[1]]}}})
        if "/compare/" in url:
            branch = url.rsplit("/", 1)[1].split("...", 1)[1]
            return FakeResponse({"ahead_by": AHEAD.get(branch, 0)})
        raise AssertionError(f"unexpected GET {url}")

    def fake_delete(url, headers=None, timeout=None):
        deleted.append(unquote(url.rsplit("/", 1)[1]))
        return FakeResponse({})

    monkeypatch.setattr(cleanup.requests, "get", fake_get)
    monkeypatch.setattr(cleanup.requests, "delete", fake_delete)
    return deleted


def test_dry_run_deletes_nothing(env):
    cleanup.cleanup_branches(keep=2, apply=False)
    assert env == []


def test_apply_deletes_only_merged(env):
    cleanup.cleanup_branches(keep=2, apply=True)
    assert env == ["gone-merged"]


def test_force_deletes_unmerged_too(env):
    cleanup.cleanup_branches(keep=2, apply=True, force=True)
    assert sorted(env) == ["gone-merged", "gone-unmerged"]


def test_protected_and_default_never_deleted(env):
    cleanup.cleanup_branches(keep=0, apply=True, force=True)
    assert "main" not in env
