"""BSA467 adversarial registry merge and immutable authorization tests."""
import copy
import json
import unittest

from app_generator.runtime.bsa467_convergent_registry import (
    RegistryConflict, merge_registry, require_revalidation_after_rebase
)


def sample(*new_rows):
    return {
        "schemaVersion": 1,
        "cutoverIncident": "BSA-20261102-096",
        "policyDecision": "docs/decisions/0027-regression-immunity-and-recovery.md",
        "incidents": [
            {"id": "BSA-20261023-003", "class": "original", "status": "resolved"},
            *new_rows,
        ],
    }


def row(ident, status="active"):
    return {"id": ident, "class": "new-repair", "status": status}


class ConvergentRegistryTests(unittest.TestCase):
    def setUp(self):
        self.base = sample()
        self.left = sample(row("BSA-20261212-464"))
        self.right = sample(row("BSA-20261212-465"))

    def test_distinct_repair_incidents_survive_in_deterministic_order(self):
        out, proof = merge_registry(self.base, self.left, self.right)
        self.assertEqual([x["id"] for x in out["incidents"]],
                         ["BSA-20261023-003", "BSA-20261212-464", "BSA-20261212-465"])
        self.assertEqual(proof.added_ids,
                         ("BSA-20261212-464", "BSA-20261212-465"))

    def test_reversing_branches_is_canonical_and_idempotent(self):
        a, pa = merge_registry(self.base, self.left, self.right)
        b, pb = merge_registry(self.base, self.right, self.left)
        self.assertEqual(a, b)
        self.assertEqual(pa.result_sha256, pb.result_sha256)
        c, pc = merge_registry(self.base, a, a)
        self.assertEqual(c, a)
        self.assertEqual(pc.result_sha256, pa.result_sha256)

    def test_matching_duplicate_added_incident_is_deduplicated(self):
        duplicate = sample(row("BSA-20261212-464"))
        out, proof = merge_registry(self.base, self.left, duplicate)
        self.assertEqual(len(out["incidents"]), 2)
        self.assertEqual(proof.added_ids, ("BSA-20261212-464",))

    def test_same_id_different_authority_claim_is_rejected(self):
        altered = sample(row("BSA-20261212-464", status="fabricated-pass"))
        with self.assertRaisesRegex(RegistryConflict, "conflicting new incident"):
            merge_registry(self.base, self.left, altered)

    def test_old_incident_mutation_is_rejected(self):
        altered = copy.deepcopy(self.left)
        altered["incidents"][0]["status"] = "tampered"
        with self.assertRaisesRegex(RegistryConflict, "historic incident"):
            merge_registry(self.base, altered, self.right)

    def test_deleted_old_incident_is_rejected(self):
        altered = copy.deepcopy(self.left)
        altered["incidents"] = altered["incidents"][1:]
        with self.assertRaises(RegistryConflict):
            merge_registry(self.base, altered, self.right)

    def test_changed_policy_and_schema_are_rejected(self):
        altered = copy.deepcopy(self.left)
        altered["policyDecision"] = "fake.md"
        with self.assertRaisesRegex(RegistryConflict, "metadata modified"):
            merge_registry(self.base, altered, self.right)
        altered["schemaVersion"] = 2
        with self.assertRaisesRegex(RegistryConflict, "schema"):
            merge_registry(self.base, altered, self.right)

    def test_duplicate_and_malformed_ids_rejected(self):
        duplicate = sample(row("BSA-20261023-003"))
        with self.assertRaisesRegex(RegistryConflict, "duplicate"):
            merge_registry(self.base, duplicate, self.right)
        invalid = sample(row("X-20261212-467"))
        with self.assertRaisesRegex(RegistryConflict, "invalid incident ID"):
            merge_registry(self.base, invalid, self.right)

    def test_rejects_untrusted_inputs(self):
        for input_value in ("{unclosed", "null", "[]"):
            with self.subTest(value=input_value), self.assertRaises(RegistryConflict):
                merge_registry(input_value, self.left, self.right)

    def test_rebase_requires_new_ci_and_exact_owner_release(self):
        old = "a" * 40
        new = "b" * 40
        base = "c" * 40
        with self.assertRaisesRegex(RegistryConflict, "rebase changes"):
            require_revalidation_after_rebase(old_head=old, new_head=new,
                old_base=base, new_base=base, push_ci_sha=old, pr_ci_sha=old,
                owner_receipt_sha=old)
        with self.assertRaisesRegex(RegistryConflict, "push and pull-request CI"):
            require_revalidation_after_rebase(old_head=old, new_head=old,
                old_base=base, new_base=base, push_ci_sha=old, pr_ci_sha=new)
        with self.assertRaisesRegex(RegistryConflict, "owner release"):
            require_revalidation_after_rebase(old_head=old, new_head=old,
                old_base=base, new_base=base, push_ci_sha=old, pr_ci_sha=old,
                owner_receipt_sha=new)
        require_revalidation_after_rebase(old_head=old, new_head=old,
            old_base=base, new_base=base, push_ci_sha=old, pr_ci_sha=old,
            owner_receipt_sha=old)


    def test_source_escaped_surrogate_has_stable_ledger_hash(self):
        legacy = sample(row("BSA-20261212-464"))
        legacy["incidents"][-1]["legacyText"] = chr(0xdc8f)
        out, proof = merge_registry(self.base, legacy, self.right)
        self.assertEqual(len(proof.result_sha256), 64)
        self.assertEqual(out["incidents"][-2]["legacyText"], chr(0xdc8f))


if __name__ == "__main__":
    unittest.main()
