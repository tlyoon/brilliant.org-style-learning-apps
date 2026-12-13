"""BSA468: MAW-style independent finite recovery graph for BOSLA.

This module is intentionally independent of BSA400 and its scheduler. It
makes no GitHub/model/academic mutation; real protected release proof is read
by separately reviewed native ports. It never grants its own authorization.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Callable

STAGES = (
    "SOURCE", "INDEPENDENT_QA", "INTEGRATION_READY", "PR_REVIEW",
    "EXACT_CI", "PROTECTED_MERGE", "MERGED_FILES",
    "ACTIVATION", "PERIODIC_WITNESS", "DISTINCT_DISPATCH",
)
STATES = frozenset((
    "VERIFIED", "READY", "REPAIR_REQUIRED", "MISSING_PERMISSION",
    "PENDING_CI", "UNCERTAIN_EFFECT",
))
CODE_STATES = frozenset(("VERIFIED", "READY", "BLOCKED", "UNCERTAIN"))
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
TASK = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,90}\Z")
SAFE_ACTIONS = frozenset((
    "SOURCE_AUDIT", "RUN_OFFLINE_QA", "RECONCILE_PRIOR_EFFECT",
    "REVIEW_TEST_RESULTS", "VERIFY_EXACT_HEAD_CI",
    "REFRESH_GUARDED_CHECKOUT", "SELECT_NEW_REVIEWED_TASK",
))
FORBIDDEN_STAGE_DEPENDENCIES = {
    "SOURCE": {"ACTIVATION", "PERIODIC_WITNESS", "DISTINCT_DISPATCH"},
    "INDEPENDENT_QA": {"ACTIVATION", "PERIODIC_WITNESS", "DISTINCT_DISPATCH"},
    "INTEGRATION_READY": {"ACTIVATION", "PERIODIC_WITNESS", "DISTINCT_DISPATCH"},
}


class RecoveryHold(ValueError):
    """Unsafe input or genuinely missing verified evidence."""


def need(value: bool, code: str) -> None:
    if not value:
        raise RecoveryHold(code)


def canon(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       allow_nan=False, ensure_ascii=True) + "\n").encode("utf8")


def digest(value: object) -> str:
    return sha256(canon(value)).hexdigest()


def validate_identity(identity: object) -> dict:
    need(type(identity) is dict, "BSA468_IDENTITY_NOT_AN_OBJECT")
    need(identity.get("project") == "tlyoon/brilliant.org-style-learning-apps",
         "BSA468_WRONG_PROJECT")
    need(type(identity.get("task")) is str
         and TASK.fullmatch(identity["task"]) is not None,
         "BSA468_TASK_INVALID")
    need(type(identity.get("mainSha")) is str
         and SHA40.fullmatch(identity["mainSha"]) is not None,
         "BSA468_INVALID_MAIN_SHA")
    need(type(identity.get("sourceSha256")) is str
         and SHA64.fullmatch(identity["sourceSha256"]) is not None,
         "BSA468_SOURCE_NOT_PINNED")
    need(type(identity.get("academicCount")) is int
         and 0 <= identity["academicCount"] <= 429
         and identity.get("academicAdmissionsAuthorized") is False
         and identity.get("studentPublicationAuthorized") is False,
         "BSA468_UNAUTHORIZED_SCIENCE_OR_PUBLICATION")
    return dict(identity)


def graph_order(tasks: object) -> tuple[str, ...]:
    """Find an actual dependency cycle; external authority is not a task."""
    need(type(tasks) is list and len(tasks) <= 64, "BSA468_UNBOUNDED_TASK_GRAPH")
    graph: dict[str, list[str]] = {}
    for item in tasks:
        need(type(item) is dict, "BSA468_BAD_TASK")
        name, parents = item.get("id"), item.get("dependsOn")
        need(type(name) is str and TASK.fullmatch(name) is not None
             and name not in graph, "BSA468_DUPLICATE_OR_BAD_TASK")
        need(type(parents) is list and len(parents) <= 32
             and all(type(p) is str and TASK.fullmatch(p) for p in parents)
             and len(set(parents)) == len(parents),
             "BSA468_INVALID_DEPENDENCIES")
        need(type(item.get("state")) is str and item["state"] in CODE_STATES,
             "BSA468_BAD_TASK_STATE")
        graph[name] = parents
    need(all(p in graph for parents in graph.values() for p in parents),
         "BSA468_MISSING_DEPENDENCY")
    colors: dict[str, int] = {}
    sequence: list[str] = []
    def visit(n: str) -> None:
        state = colors.get(n, 0)
        need(state != 1, "BSA468_CIRCULAR_DEPENDENCY")
        if state == 2:
            return
        colors[n] = 1
        for parent in graph[n]:
            visit(parent)
        colors[n] = 2
        sequence.append(n)
    for name in graph:
        visit(name)
    return tuple(sequence)


def choose_safe_lane(tasks: list[dict], *, withheld: str | None = None) -> dict:
    """Blocked science/release lanes cannot halt independently eligible QA."""
    order = graph_order(tasks)
    indexed = {row["id"]: row for row in tasks}
    excluded = {withheld} if withheld is not None else set()
    for name in order:
        row = indexed[name]
        if name in excluded or excluded.intersection(row["dependsOn"]):
            excluded.add(name)
            continue
        if (row["state"] != "READY"
                or any(indexed[dep]["state"] != "VERIFIED"
                       for dep in row["dependsOn"])):
            continue
        action = row.get("action")
        if action not in SAFE_ACTIONS:
            continue   # Never treat arbitrary commands or Codex as local work.
        evidence = row.get("evidenceSha256")
        if type(evidence) is not str or not SHA64.fullmatch(evidence):
            continue
        return {"status": "BSA468_DISTINCT_LOCAL_LANE_READY",
                "taskId": name, "action": action,
                "sourceEvidenceSha256": evidence,
                "authorizesEffect": False,
                "academicAdmissions": 0, "providerCalls": 0}
    return {"status": "BSA468_AWAIT_VERIFIED_DISTINCT_WORK",
            "authorizesEffect": False, "academicAdmissions": 0,
            "providerCalls": 0}


def finite_bootstrap(identity: dict, observe: Callable[[str], dict],
                     *, independent_tasks: list[dict] | None = None,
                     prior: dict | None = None) -> dict:
    """One bounded MAW-style pass. No installed controller is imported.

    The observe port must be a separately reviewed readback-only adapter,
    never created from request JSON. This function cannot call arbitrary
    model commands, merge PRs or publish academic outputs.
    """
    source = validate_identity(identity)
    need(callable(observe), "BSA468_UNREVIEWED_NATIVE_PORT")
    if prior is not None:
        need(type(prior) is dict and prior.get("identitySha256") == digest(source),
             "BSA468_OLD_CASE_OR_MAIN_REPLAY")
    if prior is not None:
        need(type(prior.get("unchangedCycles")) is int
             and 0 <= prior["unchangedCycles"] <= 999,
             "BSA468_TAMPERED_REPETITION_COUNTER")
    rows: list[dict] = []
    for stage in STAGES:
        result = observe(stage)
        need(type(result) is dict and type(result.get("state")) is str
             and result["state"] in STATES,
             "BSA468_UNTRUSTED_STAGE_READBACK")
        if result["state"] == "VERIFIED":
            need(type(result.get("receiptSha256")) is str
                 and SHA64.fullmatch(result["receiptSha256"]) is not None,
                 "BSA468_MISSING_VERIFIED_SOURCE_WITNESS")
        if result.get("academicAdmissions", 0) != 0 or result.get("publicationAuthorized", False):
            raise RecoveryHold("BSA468_STAGE_CANNOT_ADMIT_SCIENCE")
        rows.append({"stage": stage, "state": result["state"],
                     "reason": str(result.get("reason", ""))[:180],
                     "receiptSha256": result.get("receiptSha256")})
        if result["state"] != "VERIFIED":
            break
    end = rows[-1]
    phase = "DEPENDENCY_HELD"
    if end["stage"] == "DISTINCT_DISPATCH" and end["state"] == "VERIFIED":
        phase = "CYCLE_CLOSED"
    elif end["stage"] in STAGES[:3] and end["state"] in ("READY", "REPAIR_REQUIRED"):
        phase = "INDEPENDENT_PREINSTALL_WORK_READY"
    elif end["state"] == "UNCERTAIN_EFFECT":
        phase = "READBACK_ORIGINAL_EFFECT_NO_REPLAY"
    next_task = choose_safe_lane(independent_tasks or [], withheld=source["task"])
    fingerprint = digest({"identity": source, "last": end})
    repeat = ((prior or {}).get("fingerprint") == fingerprint)
    stale = min(2, int((prior or {}).get("unchangedCycles", 0)) + 1) if repeat else 0
    if stale >= 2 and phase not in (
            "CYCLE_CLOSED", "READBACK_ORIGINAL_EFFECT_NO_REPLAY"):
        phase = "ARCHITECTURAL_ESCALATION_NOT_ANOTHER_IDENTICAL_RETRY"
    receipt = {"schemaVersion": 1, "identitySha256": digest(source),
               "rows": rows, "phase": phase, "nextSafeLane": next_task,
               "fingerprint": fingerprint, "unchangedCycles": min(stale, 999),
               "protectedMainIntegrated": all(
                   any(row["stage"] == stage and row["state"] == "VERIFIED"
                       for row in rows)
                   for stage in ("PROTECTED_MERGE", "MERGED_FILES")),
               "actualDistinctDispatchWitness": end["stage"] == "DISTINCT_DISPATCH"
                      and end["state"] == "VERIFIED",
               "newProviderCalls": 0, "newAcademicAdmissions": 0,
               "studentPublicationAuthorized": False,
               "newScheduledTasks": 0, "codexInvoked": False}
    receipt["receiptSha256"] = digest(receipt)
    return receipt
