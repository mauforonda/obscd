"""Pruebas del validador OKF v0.2 (okf_validator)."""

from __future__ import annotations

from pathlib import Path

from publicacion.validacion import validate_okf_bundle


def test_validator_catches_defects_and_cycles(tmp_path: Path) -> None:
    bundle = tmp_path / "bad_okf"
    bundle.mkdir()

    # Concept A missing type and invalid skos URI + links to B
    (bundle / "a.md").write_text(
        "---\ntitle: Concept A\nskos: [not-a-uri]\n---\n\nSee [B](b.md).\n",
        encoding="utf-8",
    )
    # Concept B links back to A (cycle) and has bad SHA-256 hash format
    (bundle / "b.md").write_text(
        "---\ntype: Concept\nlineage:\n  transformations:\n"
        "    - tool: x.py\n      hash: badhash\n---\n\nBack to [A](a.md).\n",
        encoding="utf-8",
    )

    report = validate_okf_bundle(bundle)
    codes = {issue["code"] for issue in report["issues"]}
    assert report["valid"] is False
    assert "PE2-TYPE-REQUIRED" in codes
    assert "RULE-03-SKOS-INVALID" in codes
    assert "PE5-HASH-FORMAT" in codes
    assert "RULE-12-CIRCULAR-REFERENCE" in codes
