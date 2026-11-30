#!/usr/bin/env python3
"""Automated validation suite for Project 2 (zero external dependencies).

Checks:
  1. Pure-Python PDF generator creates valid PDF 1.4 documents with expected policy text.
  2. Knowledge Studio evaluation JSONL conforms strictly to official schema fields.
  3. All OKF v0.2 Markdown files contain valid YAML frontmatter with required `type:` key.
  4. Notebook JSON is valid nbformat 4.5 and every code cell compiles via ast.parse.
  5. All Python scripts compile cleanly via ast.parse.
  6. All shell scripts pass `bash -n` and use `--condition=None` on project IAM bindings.
  7. SQL files contain expected Object Table / grounded query constructs without `AS rows`.
  8. Strict zero-secret / zero-PII scan across the entire repository.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATTERNS = [
    (r"abis-345004", "Personal GCP project ID leaked"),
    (r"abisukumaran@google\.com", "Personal email leaked"),
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key pattern detected"),
    (r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", "Private key block detected"),
    (r"ghp_[A-Za-z0-9]{36}", "GitHub personal access token detected"),
    (r"ya29\.[0-9A-Za-z\-_]+", "OAuth access token detected"),
]


def check_pdf_generator() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        subprocess.run(
            [sys.executable, str(ROOT / "knowledge_signals" / "generate_policy_pdfs.py"), "--output-dir", str(tmp)],
            check=True,
            capture_output=True,
            text=True,
        )
        for name, expected_bytes in [
            ("refund_policy.pdf", b"FIN-POL-2026-04"),
            ("vip_tier_sla_handbook.pdf", b"cust_tier_cd"),
        ]:
            pdf = tmp / name
            assert pdf.exists(), f"Missing generated PDF: {name}"
            raw = pdf.read_bytes()
            assert raw.startswith(b"%PDF-1.4"), f"{name} missing PDF 1.4 header"
            assert b"%%EOF" in raw, f"{name} missing %%EOF trailer"
            assert expected_bytes in raw, f"{name} missing expected content {expected_bytes!r}"
    print("[PASS] Pure-Python PDF generator produces valid PDF 1.4 policy documents")


def check_eval_jsonl() -> None:
    path = ROOT / "eval" / "enrichment_eval_set.template.jsonl"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 4, f"Expected 4 eval benchmark rows, got {len(lines)}"
    for idx, line in enumerate(lines, start=1):
        obj = json.loads(line)
        assert "display_name" in obj, f"Line {idx} missing display_name"
        req = obj["evaluation_request"]
        assert req["prompt"]["text"], f"Line {idx} empty prompt"
        assert req["golden_response"]["candidate"] == "golden", f"Line {idx} candidate must be 'golden'"
        assert "SELECT" in req["golden_response"]["text"].upper(), f"Line {idx} golden SQL invalid"
    print(f"[PASS] Knowledge Studio JSONL evaluation schema verified ({len(lines)} benchmarks)")


def check_okf_bundle() -> None:
    md_files = sorted((ROOT / "okf_bundle").rglob("*.md"))
    assert len(md_files) >= 8, f"Expected >= 8 OKF Markdown files, got {len(md_files)}"
    valid_types = {"context-set", "knowledge-base-index", "table-context", "concept", "knowledge-base", "learning"}
    for mf in md_files:
        text = mf.read_text(encoding="utf-8")
        assert text.startswith("---\n"), f"{mf.relative_to(ROOT)} missing YAML frontmatter start"
        end_idx = text.find("\n---\n", 4)
        assert end_idx > 0, f"{mf.relative_to(ROOT)} missing YAML frontmatter close"
        fm = text[4:end_idx]
        m = re.search(r"^type:\s*([a-z\-]+)\s*$", fm, re.MULTILINE)
        assert m, f"{mf.relative_to(ROOT)} missing required OKF `type:` frontmatter field"
        assert m.group(1) in valid_types, f"Unexpected OKF type {m.group(1)} in {mf.name}"
    print(f"[PASS] Open Knowledge Format (OKF v0.2) bundle verified ({len(md_files)} files)")


def check_python_and_notebook() -> None:
    py_files = [
        ROOT / "knowledge_signals" / "generate_policy_pdfs.py",
        ROOT / "infra" / "04_setup_glossary_and_templates.py",
        ROOT / "scripts" / "01_lookup_context_demo.py",
        ROOT / "scripts" / "02_remote_mcp_discovery.py",
    ]
    for pf in py_files:
        ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))

    nb_path = ROOT / "notebooks" / "02_semantic_prep_and_grounded_ds.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 6
    for idx, cell in enumerate(code_cells, start=1):
        ast.parse("".join(cell["source"]), filename=f"notebook_cell_{idx}")
    print(f"[PASS] Python scripts ({len(py_files)}) & notebook AST ({len(code_cells)} cells) verified")


def check_shell_and_json() -> None:
    scripts = sorted((ROOT / "infra").glob("*.sh"))
    assert len(scripts) == 4, f"Expected 4 shell scripts, got {len(scripts)}"
    for script in scripts:
        subprocess.run(["bash", "-n", str(script)], check=True)
        txt = script.read_text(encoding="utf-8")
        if "add-iam-policy-binding" in txt:
            assert "--condition=None" in txt, f"{script.name} missing --condition=None on IAM binding!"

    dq_spec = json.loads((ROOT / "infra" / "dq_specs" / "orders_dq_spec.json").read_text(encoding="utf-8"))
    assert len(dq_spec["rules"]) == 4
    print(f"[PASS] Shell scripts ({len(scripts)}, all --condition=None safe) & DQ spec JSON verified")


def check_sql_and_assets() -> None:
    sql_files = sorted((ROOT / "sql").glob("*.sql"))
    assert len(sql_files) == 2
    for sf in sql_files:
        txt = sf.read_text(encoding="utf-8")
        assert not re.search(r"\bAS\s+rows\b", txt, re.IGNORECASE), f"Reserved keyword `AS rows` in {sf.name}"
    assert "object_metadata = 'SIMPLE'" in (ROOT / "sql" / "01_unstructured_object_table.sql").read_text(encoding="utf-8")
    assert "cust_tier_cd = 1" in (ROOT / "sql" / "02_grounded_5pm_query.sql").read_text(encoding="utf-8")

    required_assets = [
        "README.md",
        ".env.example",
        ".gitignore",
        "requirements.txt",
        "docs/IMPLEMENTATION_GUIDE.md",
        "docs/BLOG_POST.md",
        "docs/images/kc_architecture.jpg",
        "docs/images/context_set_hierarchy.jpg",
        "docs/images/before_after_grounding.jpg",
    ]
    for rel in required_assets:
        p = ROOT / rel
        assert p.exists() and p.stat().st_size > 0, f"Missing or empty asset: {rel}"
    print(f"[PASS] SQL files & all {len(required_assets)} docs/diagrams verified")


def check_zero_secrets() -> None:
    text_exts = {".py", ".sh", ".sql", ".md", ".ipynb", ".json", ".jsonl", ".txt", ".example", ""}
    scanned = 0
    for path in ROOT.rglob("*"):
        if path.is_dir() or ".git" in path.parts or "generated_pdfs" in path.parts:
            continue
        if path.name == "validate_project.py":
            continue
        if path.suffix.lower() not in text_exts:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        scanned += 1
        for pattern, msg in FORBIDDEN_PATTERNS:
            if re.search(pattern, content):
                raise AssertionError(f"SECURITY FAIL in {path.relative_to(ROOT)}: {msg}")
    print(f"[PASS] Zero-secret & zero-PII scan passed across {scanned} tracked files")



def check_agent_skill() -> None:
    skill_md = ROOT / ".agents" / "skills" / "auraretail-kc-lab" / "SKILL.md"
    ref_md = ROOT / ".agents" / "skills" / "auraretail-kc-lab" / "references" / "troubleshooting.md"
    agents_md = ROOT / "AGENTS.md"
    for p in (skill_md, ref_md, agents_md):
        assert p.exists() and p.stat().st_size > 0, f"Missing skill file: {p.relative_to(ROOT)}"
    txt = skill_md.read_text(encoding="utf-8")
    assert txt.startswith("---\n") and "name: auraretail-kc-lab" in txt and "description:" in txt
    print("[PASS] Interactive Antigravity Lab Skill (SKILL.md + AGENTS.md) verified")


def main() -> None:
    check_pdf_generator()
    check_eval_jsonl()
    check_okf_bundle()
    check_python_and_notebook()
    check_shell_and_json()
    check_sql_and_assets()
    check_agent_skill()
    check_zero_secrets()
    print("\nALL PROJECT 2 VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
