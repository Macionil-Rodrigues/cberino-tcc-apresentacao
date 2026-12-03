#!/usr/bin/env python3
"""Cria ZIP auditável com lista positiva de artefatos, sem material privado."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / f"{ROOT.name}.zip"
ALLOWED_SUFFIXES = {".md", ".csv", ".py", ".bib", ".json", ".lock", ".svg"}
ALLOWED_TOP_DIRS = {"scripts", "tests", "figuras", "tabelas"}
FORBIDDEN_PARTS = {".private", ".venv-ragas", "__pycache__", ".git"}
SECRET_PATTERNS = [
    re.compile(rb"sk-proj-[A-Za-z0-9_-]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9_-]{40,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def included_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in FORBIDDEN_PARTS for part in path.relative_to(ROOT).parts):
            continue
        rel = path.relative_to(ROOT)
        if len(rel.parts) > 1 and rel.parts[0] not in ALLOWED_TOP_DIRS:
            continue
        if path.suffix not in ALLOWED_SUFFIXES and path.name != "requirements.lock":
            continue
        files.append(path)
    return sorted(files)


def main() -> None:
    files = included_files()
    assert len(files) >= 30, f"Pacote inesperadamente pequeno: {len(files)}"
    for path in files:
        data = path.read_bytes()
        for pattern in SECRET_PATTERNS:
            assert not pattern.search(data), f"Possível segredo em {path}"
    with zipfile.ZipFile(DEST, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, arcname=f"{ROOT.name}/{path.relative_to(ROOT)}")
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    checksum = DEST.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {DEST.name}\n", encoding="utf-8")
    print(json.dumps({"zip": str(DEST), "sha256": digest, "files": len(files), "bytes": DEST.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
