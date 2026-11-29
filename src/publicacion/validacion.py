"""OKF / ODKF v0.2 conformance validator for OBSCD knowledge bundles and DataPackages."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

SHA256_RE = re.compile(r"^sha256:[a-fA-F0-9]{64}$")
ACTOR_RE = re.compile(
    r"^([^<]+<[^>]+@[\w\.-]+>|https?://[^\s]+|"
    r"agent:[a-zA-Z0-9_\-\.]+|user:[a-zA-Z0-9_\-\.]+|"
    r"process:[a-zA-Z0-9_\-\.]+|human:[a-zA-Z0-9_\-\.]+)$"
)
ISO_DURATION_RE = re.compile(
    r"^P(?:\d+Y)?(?:\d+M)?(?:\d+W)?(?:\d+D)?(?:T(?:\d+H)?(?:\d+M)?(?:\d+S)?)?$"
)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+\.md)\)")
VALID_POLICIES = {"allow_all", "zero_microdata", "deny"}
VALID_CONTRACT_TYPES = {"datapackage", "dcat", "openapi", "cwl", "cli_tool"}
VALID_STATUSES = {
    "draft",
    "proposed",
    "active",
    "deprecated",
    "retired",
    "superseded",
    "stable",
    "verified",
    "refuted",
}


@dataclass
class ValidationIssue:
    """Single OKF v0.2 validation finding."""

    code: str
    severity: str
    message: str
    path: str = ""
    line: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ValidationReport:
    """Summary and detailed issues for an OKF bundle validation run."""

    valid: bool
    target: str
    concept_count: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    issues: list[ValidationIssue] = field(default_factory=list)

    def add_issue(
        self,
        code: str,
        severity: str,
        message: str,
        path: str = "",
        line: int = 0,
    ) -> None:
        self.issues.append(
            ValidationIssue(
                code=code,
                severity=severity,
                message=message,
                path=path,
                line=line,
            )
        )
        if severity == "ERROR":
            self.total_errors += 1
            self.valid = False
        elif severity == "WARNING":
            self.total_warnings += 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "target": self.target,
            "concept_count": self.concept_count,
            "total_errors": self.total_errors,
            "total_warnings": self.total_warnings,
            "issues": [issue.to_dict() for issue in self.issues],
        }


def sha256_file(path: Path) -> str:
    """Compute lowercase SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_valid_iso_timestamp(value: Any) -> bool:
    if isinstance(value, datetime):
        return True
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        datetime.fromisoformat(text)
        return True
    except ValueError:
        return False


def _is_valid_uri(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return bool(parsed.scheme and parsed.netloc)


def _split_frontmatter(content: str) -> tuple[str | None, str | None]:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Document must begin with YAML frontmatter delimiter '---'"
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return "\n".join(lines[1:idx]), None
    return None, "Unclosed YAML frontmatter: missing ending delimiter '---'"


def _resolve_tool(concept_path: Path, tool: str) -> Path | None:
    """Busca la herramienta desde la carpeta del concepto hacia la raíz del sistema de archivos."""
    for base in (concept_path.parent, *concept_path.parent.parents):
        candidato = base / tool
        if candidato.is_file():
            return candidato
    return None


def validate_concept_content(
    content: str,
    file_path: Path | str,
    report: ValidationReport | None = None,
) -> ValidationReport:
    """Validate a single OKF concept document against PE1-PE5 and RULE-01..RULE-11."""
    path_obj = Path(file_path) if file_path else None
    path_str = str(file_path)
    rep = report or ValidationReport(valid=True, target=path_str)

    fm_text, fm_err = _split_frontmatter(content)
    if fm_err is not None or fm_text is None:
        rep.add_issue("PE1-SYNTAX", "ERROR", fm_err or "Invalid frontmatter", path_str, 1)
        return rep

    try:
        fm = yaml.safe_load(fm_text)
    except yaml.YAMLError as exc:
        rep.add_issue("RULE-01-YAML", "ERROR", f"YAML frontmatter parse error: {exc}", path_str, 1)
        return rep

    if not isinstance(fm, dict):
        rep.add_issue("RULE-01-YAML", "ERROR", "Frontmatter must be a YAML mapping", path_str, 1)
        return rep

    raw_type = str(fm.get("type") or "").strip()
    if not raw_type:
        rep.add_issue(
            "PE2-TYPE-REQUIRED",
            "ERROR",
            "Field 'type' is required in concept frontmatter",
            path_str,
            1,
        )

    norm_type = raw_type.lower()

    # RULE-03: Semantic anchors
    skos = fm.get("skos")
    if norm_type == "dataset" and not skos:
        rep.add_issue(
            "RULE-03-SKOS-MISSING",
            "WARNING",
            "Dataset concept should define at least one ontological anchor in 'skos'",
            path_str,
            1,
        )
    if isinstance(skos, list):
        for uri in skos:
            if not _is_valid_uri(uri):
                rep.add_issue(
                    "RULE-03-SKOS-INVALID",
                    "ERROR",
                    f"Invalid URI in skos anchor: '{uri}'",
                    path_str,
                    1,
                )

    # RULE-04 / PE4: Syntactic contracts
    contracts = fm.get("contracts")
    if norm_type == "dataset" and not contracts:
        rep.add_issue(
            "PE4-CONTRACT-MISSING",
            "WARNING",
            "Dataset concept defines no syntactic contract in 'contracts'",
            path_str,
            1,
        )
    if isinstance(contracts, list):
        for idx, contract in enumerate(contracts):
            if not isinstance(contract, dict):
                rep.add_issue(
                    "PE4-CONTRACT-TYPE", "ERROR", f"Contract[{idx}] must be a mapping", path_str, 1
                )
                continue
            ctype = str(contract.get("type") or "").strip().lower()
            if not ctype:
                rep.add_issue(
                    "PE4-CONTRACT-TYPE", "ERROR", f"Contract[{idx}] is missing 'type'", path_str, 1
                )
            elif ctype not in VALID_CONTRACT_TYPES:
                rep.add_issue(
                    "PE4-CONTRACT-UNKNOWN",
                    "WARNING",
                    f"Contract[{idx}] has non-standard type '{ctype}'",
                    path_str,
                    1,
                )

            target_ref = str(contract.get("path") or contract.get("ref") or "").strip()
            if not target_ref:
                rep.add_issue(
                    "PE4-CONTRACT-PATH",
                    "ERROR",
                    f"Contract[{idx}] is missing 'path' or 'ref'",
                    path_str,
                    1,
                )
            elif (
                not target_ref.startswith(("http://", "https://"))
                and path_obj is not None
                and not (path_obj.parent / target_ref).exists()
            ):
                rep.add_issue(
                    "PE4-CONTRACT-LOCAL-NOT-FOUND",
                    "WARNING",
                    f"Local contract path '{target_ref}' not found",
                    path_str,
                    1,
                )

    # RULE-05 / PE5: Cryptographic hash integrity
    lineage = fm.get("lineage")
    if isinstance(lineage, dict):
        for idx, tr in enumerate(lineage.get("transformations") or []):
            if not isinstance(tr, dict):
                continue
            h_val = str(tr.get("hash") or "").strip()
            tool_val = str(tr.get("tool") or "").strip()
            if h_val:
                if not SHA256_RE.match(h_val):
                    rep.add_issue(
                        "PE5-HASH-FORMAT",
                        "ERROR",
                        f"Transformation[{idx}] hash '{h_val}' must match 'sha256:<hex64>'",
                        path_str,
                        1,
                    )
                elif tool_val and path_obj is not None:
                    tool_file = _resolve_tool(path_obj, tool_val)
                    if tool_file is None:
                        rep.add_issue(
                            "PE5-TOOL-MISSING",
                            "WARNING",
                            f"Transformation[{idx}] tool '{tool_val}' not found from {path_str}",
                            path_str,
                            1,
                        )
                    else:
                        actual = sha256_file(tool_file)
                        expected = h_val.removeprefix("sha256:").lower()
                        if actual != expected:
                            rep.add_issue(
                                "PE5-HASH-MISMATCH",
                                "ERROR",
                                f"SHA-256 mismatch for '{tool_val}': {actual} != {expected}",
                                path_str,
                                1,
                            )

    # RULE-06: Policy enum
    policy = fm.get("policy")
    if policy is not None and str(policy).strip().lower() not in VALID_POLICIES:
        rep.add_issue(
            "RULE-06-POLICY-INVALID",
            "ERROR",
            f"Invalid policy '{policy}'",
            path_str,
            1,
        )

    # RULE-09: Actor format
    generated = fm.get("generated")
    if isinstance(generated, dict):
        gen_by = str(generated.get("by") or "").strip()
        if gen_by and not ACTOR_RE.match(gen_by):
            rep.add_issue(
                "RULE-09-ACTOR-FORMAT",
                "WARNING",
                f"generated.by '{gen_by}' does not match OKF actor format",
                path_str,
                1,
            )
        gen_at = generated.get("at")
        if gen_at is not None and not _is_valid_iso_timestamp(gen_at):
            rep.add_issue(
                "RULE-11-GENERATED-AT-SYNTAX",
                "WARNING",
                f"generated.at '{gen_at}' is not a valid ISO 8601 timestamp",
                path_str,
                1,
            )

    verified = fm.get("verified")
    ver_list = [verified] if isinstance(verified, dict) else (verified or [])
    if isinstance(ver_list, list):
        for idx, item in enumerate(ver_list):
            if not isinstance(item, dict):
                continue
            v_by = str(item.get("by") or "").strip()
            if v_by and not ACTOR_RE.match(v_by):
                rep.add_issue(
                    "RULE-09-ACTOR-FORMAT",
                    "WARNING",
                    f"verified[{idx}].by '{v_by}' does not match OKF actor format",
                    path_str,
                    1,
                )
            v_at = item.get("at")
            if v_at is not None and not _is_valid_iso_timestamp(v_at):
                rep.add_issue(
                    "RULE-11-VERIFIED-AT-SYNTAX",
                    "WARNING",
                    f"verified[{idx}].at '{v_at}' is not a valid ISO 8601 timestamp",
                    path_str,
                    1,
                )

    # RULE-10: Status enum
    status = fm.get("status")
    if status is not None:
        st_norm = str(status).strip().lower()
        if st_norm not in VALID_STATUSES:
            rep.add_issue(
                "RULE-10-STATUS-UNKNOWN", "WARNING", f"Unknown status '{status}'", path_str, 1
            )
        if st_norm == "superseded" and not str(fm.get("superseded_by") or "").strip():
            rep.add_issue(
                "RULE-10-SUPERSEDED-TARGET",
                "ERROR",
                "Concept marked 'superseded' must define 'superseded_by'",
                path_str,
                1,
            )

    # RULE-11: Freshness
    freshness = fm.get("freshness")
    if isinstance(freshness, dict):
        cadence = str(freshness.get("cadence") or "").strip()
        if cadence and not ISO_DURATION_RE.match(cadence):
            rep.add_issue(
                "RULE-11-CADENCE-SYNTAX",
                "WARNING",
                f"freshness.cadence '{cadence}' must be an ISO 8601 duration",
                path_str,
                1,
            )
        expires = freshness.get("expires")
        if expires is not None and not _is_valid_iso_timestamp(expires):
            rep.add_issue(
                "RULE-11-EXPIRES-SYNTAX",
                "WARNING",
                f"freshness.expires '{expires}' is not valid ISO 8601",
                path_str,
                1,
            )

    return rep


def validate_datapackage(datapackage_path: Path, report: ValidationReport) -> None:
    """Validate Frictionless datapackage.json existence, file paths, sizes, and SHA-256 digests."""
    if not datapackage_path.exists():
        report.add_issue(
            "DP-NOT-FOUND",
            "ERROR",
            f"datapackage.json not found at {datapackage_path}",
            str(datapackage_path),
            1,
        )
        return

    try:
        pkg = json.loads(datapackage_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.add_issue(
            "DP-JSON-ERROR",
            "ERROR",
            f"Invalid JSON in datapackage.json: {exc}",
            str(datapackage_path),
            1,
        )
        return

    base_dir = datapackage_path.parent
    for res in pkg.get("resources", []):
        res_name = res.get("name", "<unnamed>")
        rel_path = res.get("path", "")
        target = base_dir / rel_path
        if not target.is_file():
            report.add_issue(
                "DP-RESOURCE-MISSING",
                "ERROR",
                f"Resource '{res_name}' path '{rel_path}' missing",
                str(datapackage_path),
                1,
            )
            continue

        expected_bytes = res.get("bytes")
        actual_bytes = target.stat().st_size
        if expected_bytes is not None and int(expected_bytes) != actual_bytes:
            report.add_issue(
                "DP-BYTES-MISMATCH",
                "ERROR",
                f"Resource '{res_name}' bytes mismatch: {actual_bytes} != {expected_bytes}",
                str(target),
                1,
            )

        expected_hash = str(res.get("hash") or "")
        if expected_hash:
            if not SHA256_RE.match(expected_hash):
                report.add_issue(
                    "DP-HASH-FORMAT",
                    "ERROR",
                    f"Resource '{res_name}' invalid hash format '{expected_hash}'",
                    str(target),
                    1,
                )
            else:
                actual_hash = f"sha256:{sha256_file(target)}"
                if actual_hash != expected_hash.lower():
                    report.add_issue(
                        "DP-HASH-MISMATCH",
                        "ERROR",
                        f"Resource '{res_name}' SHA-256 mismatch: {actual_hash} != {expected_hash}",
                        str(target),
                        1,
                    )


def validate_package_tree(packages_root: Path, report: ValidationReport) -> None:
    """Validate every datapackage.json below packages_root and require x-policy per resource."""
    for dp_path in sorted(packages_root.rglob("datapackage.json")):
        validate_datapackage(dp_path, report)
        try:
            pkg = json.loads(dp_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for res in pkg.get("resources", []):
            if "x-policy" not in res:
                report.add_issue(
                    "DP-POLICY-MISSING",
                    "ERROR",
                    f"Resource '{res.get('name', '<unnamed>')}' has no x-policy",
                    str(dp_path),
                    1,
                )


def validate_okf_bundle(
    bundle_dir: Path,
    datapackage_path: Path | None = None,
    packages_root: Path | None = None,
) -> dict[str, Any]:
    """Recursively validate an OKF v0.2 bundle directory and optional datapackage.json."""
    bundle_root = Path(bundle_dir)
    report = ValidationReport(valid=True, target=str(bundle_root))

    if not bundle_root.is_dir():
        report.add_issue(
            "RULE-07-NOT-DIR",
            "ERROR",
            f"Bundle directory not found: {bundle_root}",
            str(bundle_root),
        )
        return report.to_dict()

    concept_contents: dict[Path, str] = {}
    for md_path in sorted(bundle_root.rglob("*.md")):
        content = md_path.read_text(encoding="utf-8")
        if md_path.name in ("index.md", "log.md"):
            if content.lstrip().startswith("---"):
                fm_text, _ = _split_frontmatter(content)
                if fm_text:
                    try:
                        fm = yaml.safe_load(fm_text) or {}
                    except yaml.YAMLError:
                        fm = {}
                    if isinstance(fm, dict) and str(fm.get("type") or "").lower() in (
                        "dataset",
                        "service",
                    ):
                        report.add_issue(
                            "PE3-RESERVED-FILE",
                            "WARNING",
                            f"Reserved file '{md_path.name}' defines concept type '{fm['type']}'",
                            str(md_path),
                            1,
                        )
            continue

        report.concept_count += 1
        concept_contents[md_path.resolve()] = content
        validate_concept_content(content, md_path, report=report)

    if report.concept_count == 0:
        report.add_issue(
            "RULE-07-EMPTY-BUNDLE",
            "ERROR",
            "Bundle directory contains no concept markdown (.md) documents",
            str(bundle_root),
        )
        return report.to_dict()

    # RULE-12: Directed Graph Cycle Detection (3-color DFS)
    graph: dict[Path, list[Path]] = {p: [] for p in concept_contents}
    for path, content in concept_contents.items():
        for match in MD_LINK_RE.findall(content):
            if match.startswith(("http://", "https://", "#")):
                continue
            target = (path.parent / match).resolve()
            if target in concept_contents and target != path:
                graph[path].append(target)

    color: dict[Path, int] = {}

    def dfs(node: Path, stack: list[Path]) -> bool:
        color[node] = 1
        stack.append(node)
        for nbr in graph[node]:
            if color.get(nbr, 0) == 1:
                cycle = " -> ".join(p.name for p in [*stack, nbr])
                report.add_issue(
                    "RULE-12-CIRCULAR-REFERENCE",
                    "ERROR",
                    f"Circular dependency detected between concepts: {cycle}",
                    str(node),
                    1,
                )
                return True
            if color.get(nbr, 0) == 0 and dfs(nbr, stack):
                return True
        stack.pop()
        color[node] = 2
        return False

    for node in concept_contents:
        if color.get(node, 0) == 0:
            dfs(node, [])

    if datapackage_path is not None:
        validate_datapackage(Path(datapackage_path), report)

    if packages_root is not None:
        validate_package_tree(Path(packages_root), report)

    return report.to_dict()
