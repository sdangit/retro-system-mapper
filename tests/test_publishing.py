import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from maintainer.pages import select_beta, stamp


class PublishingTests(unittest.TestCase):
    def test_only_one_same_repo_candidate(self):
        local = {"isCrossRepository": False}
        for pulls in ([], [{"isCrossRepository": True}], [local, local]):
            with self.subTest(pulls=pulls), patch("maintainer.pages.gh_json", return_value=pulls) as api:
                self.assertEqual(select_beta(), {})
                self.assertEqual(api.call_count, 1)

    def test_only_passing_current_unexpired_artifact(self):
        sha = "a" * 40
        pr = dict(isCrossRepository=False, number=12, headRefOid=sha, headRefName="feature/review")
        name = f"beta-12-{sha}"
        run = dict(id=7, head_sha=sha, head_repository_id=1, repository_id=1)
        artifact = dict(name=name, expired=False, workflow_run=run)
        for change in (
            {},
            {"expired": True},
            {"name": "other"},
            {"workflow_run": dict(run, id=8)},
            {"workflow_run": dict(run, head_sha="old")},
            {"workflow_run": dict(run, head_repository_id=2)},
        ):
            results = [[pr], [{"databaseId": 7}], {"artifacts": [dict(artifact, **change)]}]
            with self.subTest(change=change), patch("maintainer.pages.gh_json", side_effect=results):
                self.assertEqual(
                    select_beta(), {} if change else dict(run_id=7, artifact=name, pr=12, sha=sha)
                )

    def test_beta_identifies_the_tested_commit(self):
        with TemporaryDirectory() as folder:
            page = Path(folder) / "index.html"
            page.write_text("<title>Mapper</title><footer><small>Retro System Mapper v1.0.0</small></footer>")
            stamp(page.parent, 12, "b" * 40)
            self.assertEqual(page.read_text().count("Beta · PR #12 · bbbbbbb"), 2)
