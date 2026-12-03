"""BSA386: synthetic frozen-archive evidence survives an LF-only checkout.

No genuine model response, textbook content, or provider request is used.
"""
from __future__ import annotations
from hashlib import sha1, sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app_generator.validation.autonomous_completion import assess_with_models
from app_generator.validation.v3_course_readiness import course_readiness
from tests.test_autonomous_completion_v3 import FakeModel, sessions


class FrozenArchiveRecoveryTests(unittest.TestCase):
    def test_original_eol_archive_review_is_reused_but_current_conflict_stops(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            chapter = root / "content" / "chapter-7"
            private = Path(temporary) / "private"
            manifest = []
            saved = {}
            for index in range(1, 7):
                path = chapter / f"section-7-{index}" / "package.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                item = {"activities": [{
                    "id": f"fake-{index}", "type": "mcq",
                    "prompt": {"en": "Question", "ms": "Soalan", "zh": "Question"},
                    "answerKey": {"correct": "a"},
                }]}
                checkout = (json.dumps(item, indent=2, ensure_ascii=False) + "\n").encode()
                archive = checkout.replace(b"\n", b"\r\n") if index == 1 else checkout
                path.write_bytes(checkout)
                archival_sha = sha256(archive).hexdigest()
                blob = sha1(b"blob " + str(len(checkout)).encode() + b"\0" + checkout).hexdigest()
                manifest.append({
                    "section": f"7.{index}", "packageSha256": archival_sha,
                    "activityCount": 1, "packageGitBlobSha1": blob,
                })
                saved[index] = (checkout, archive, archival_sha, path)
            docs = root / "docs"
            docs.mkdir()
            (docs / "acceptance_closure_chapter7.json").write_text(json.dumps({
                "project": "BOSLA", "contract": "FINAL_ACCEPTANCE_NO_REPEAT_V2",
                "policy": {"frozen": True}, "frozenCandidates": manifest,
            }), encoding="utf8")
            checkout, archive, archival_sha, source = saved[1]
            synthetic = assess_with_models(
                archive, sessions(FakeModel(), FakeModel()),
                generated_content_transfer_allowed=True,
            )
            self.assertEqual(synthetic["packageSha256"], archival_sha)
            receipt = private / ("v3-generated-" + archival_sha) / "batches" / (
                "v3-assessment-" + archival_sha + ".json"
            )
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps(synthetic), encoding="utf8")
            recovered = course_readiness(chapter, root, private_root=private)
            row = recovered["sectionProgress"][0]
            self.assertEqual(row["packageSha256"], archival_sha)
            self.assertEqual(row["frozenIdentityBasis"], "EOL_NORMALIZED_GIT_BLOB")
            self.assertEqual(row["activitiesAssessedRows"], 1)
            self.assertEqual(row["modelConsensusPassActivities"], 1)
            self.assertEqual(source.read_bytes(), checkout)
            self.assertFalse(recovered["publicationAuthorized"])
            # A present but false current-checkout receipt cannot be ignored
            # in favor of an unrelated older archive receipt.
            actual_sha = sha256(checkout).hexdigest()
            current = private / ("v3-generated-" + actual_sha) / "batches" / (
                "v3-assessment-" + actual_sha + ".json"
            )
            current.parent.mkdir(parents=True)
            current.write_text('{"wrong":true}', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "V3_"):
                course_readiness(chapter, root, private_root=private)


if __name__ == "__main__":
    unittest.main()
