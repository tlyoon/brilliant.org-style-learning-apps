"""BSA425: acyclic, reviewed, append-only source verifier catalog.

The historical BSA303 STAGES list remains untouched in order and meaning.
Future reviewed verifier bindings are DATA in a protected-Git source file,
not a patch to a growing chain of Python tuple positions. This catalog
never executes an academic signer or accepts science by its own assertion.
The existing original-source HMAC readback and strict independent-stage
validator decide acceptance before queue subtraction.

Trust graph:
GitHub protected main + exact validated source
       -> reviewed catalog + verifier code (no file hashes itself)
       -> independently HMAC-signed owner frontier + source readback
       -> canonical 429-task exclusion queue
       -> next *unsigned* task; no mutation to earlier edges.

Do NOT use catalog presence as a signed academic receipt.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

LATEST_LEGACY_STAGE = 106
TOTAL = 429
CATALOG = Path("docs/bosla_signed_science_frontier_extensions_v1.json")
_ORIGINAL_SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
_ORIGINAL_CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
_MODULE = re.compile(r"app_generator\.runtime\.v3_[a-z0-9_]+_academic_admission\Z")
_ATTRIBUTE = re.compile(r"[_A-Za-z][_A-Za-z0-9]{0,100}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class ScienceCatalogHold(ValueError):
    """Reviewed source/index is malformed; never silently omit newer stages."""


def _held(message: str) -> None:
    raise ScienceCatalogHold("BSA425_" + message)


def reviewed_extension_entries(
    *, root: Path | None = None, legacy_max: int = LATEST_LEGACY_STAGE,
) -> tuple[tuple[int, str, str, str], ...]:
    """Return newest-first trusted *verifier bindings*, not acceptance.

    The caller is already in a code-reviewed Git checkout. A future
    extension must include a matching real, imported verifier in reviewed
    Python and a separate private HMAC frontier before it can affect
    scientific counts. No SHA/hash of the catalog is stored in the catalog:
    Git blob review supplies its source identity without a pin cycle.
    """
    if type(legacy_max) is not int or legacy_max != LATEST_LEGACY_STAGE:
        _held("HISTORICAL_SIGNED_FRONTIER_CHANGED")
    repo = root if root is not None else Path(__file__).resolve().parents[2]
    file = repo / CATALOG
    if (file.is_symlink() or not file.is_file()
            or file.stat().st_size > 256_000 or file.stat().st_size < 30):
        _held("REVIEWED_REGISTRY_MISSING_OR_UNSAFE")
    try:
        raw = json.loads(file.read_text(encoding="utf-8"))
    except (ValueError, OSError, UnicodeError) as exc:
        raise ScienceCatalogHold("BSA425_REVIEWED_REGISTRY_INVALID_JSON") from exc
    if (not isinstance(raw, dict)
            or set(raw) != {"schemaVersion", "historicalLatestSigned", "extensions"}
            or raw["schemaVersion"] != 1
            or type(raw["historicalLatestSigned"]) is not int
            or raw["historicalLatestSigned"] != LATEST_LEGACY_STAGE
            or not isinstance(raw["extensions"], list)
            or len(raw["extensions"]) > TOTAL - LATEST_LEGACY_STAGE):
        _held("REVIEWED_REGISTRY_SCHEMA_OR_SCOPE_INVALID")
    next_count = LATEST_LEGACY_STAGE
    existing_tasks: set[str] = set()
    existing_modules: set[str] = set()
    entries = []
    for item in raw["extensions"]:
        if not isinstance(item, dict) or set(item) != {
            "acceptedCount", "canonicalTaskId", "module",
            "frontierAttribute", "verifierFunction",
            "sourceSha256", "candidateSha256",
            "status",
        }:
            _held("UNREVIEWED_STAGE_BINDING_KEYS")
        count = item["acceptedCount"]
        task_id = item["canonicalTaskId"]
        module = item["module"]
        attr = item["frontierAttribute"]
        method = item["verifierFunction"]
        if (type(count) is not int or not next_count < count <= TOTAL
                or count != next_count + 1  # single-task only; no fake batch
                or not isinstance(task_id, str) or not _HEX64.fullmatch(task_id)
                or task_id in existing_tasks
                or not isinstance(module, str)
                or not _MODULE.fullmatch(module)
                or module in existing_modules
                or not isinstance(attr, str) or not _ATTRIBUTE.fullmatch(attr)
                or not isinstance(method, str)
                or not method.startswith("verify_") or not _ATTRIBUTE.fullmatch(method)
                or item["sourceSha256"] != _ORIGINAL_SOURCE_SHA
                or item["candidateSha256"] != _ORIGINAL_CANDIDATE_SHA
                or item["status"] != "REVIEWED_SOURCE_HMAC_VERIFIER_ONLY"):
            _held("UNSAFE_STAGE_COUNT_SOURCE_OR_VERIFIER")
        # Read the reviewed source as DATA only. A missing verifier module,
        # missing attribute, or missing callable would otherwise hold every
        # future worker while it tries to import an invalid catalog entry.
        # Static AST verification cannot execute or sign foreign code.
        file_name = module.rsplit(".", 1)[-1] + ".py"
        module_file = repo / "app_generator" / "runtime" / file_name
        if (module_file.is_symlink() or not module_file.is_file()
                or module_file.stat().st_size > 160_000):
            _held("REVIEWED_VERIFIER_SOURCE_FILE_MISSING")
        try:
            syntax = ast.parse(module_file.read_text(encoding="utf8"))
        except (SyntaxError, ValueError, OSError, UnicodeError) as exc:
            raise ScienceCatalogHold("BSA425_REVIEWED_VERIFIER_SOURCE_INVALID") from exc
        named_functions = {node.name for node in syntax.body
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        declared_constants = {
            target.id
            for node in syntax.body if isinstance(node, ast.Assign)
            for target in node.targets if isinstance(target, ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        }
        if method not in named_functions or attr not in declared_constants:
            _held("REVIEWED_VERIFIER_ENTRYPOINT_OR_FRONTIER_MISSING")
        next_count = count
        existing_modules.add(module)
        existing_tasks.add(task_id)
        entries.append((count, module, attr, method))
    return tuple(reversed(entries))


def prove_catalog_is_acyclic(*, root: Path | None = None) -> dict:
    """A transparent topology check, not a science signature."""
    extensions = reviewed_extension_entries(root=root)
    return {
        "status": "BSA425_REVIEWED_ACYCLIC_SCIENCE_FRONTIER_CATALOG",
        "historicalLatestSigned": LATEST_LEGACY_STAGE,
        "reviewedFutureVerifierBindings": len(extensions),
        "newAcademicAdmissions": 0,
        "noSelfHashOrNativeRuntimePin": True,
        "publicationAuthorized": False,
    }
