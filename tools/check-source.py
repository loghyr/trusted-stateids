#!/usr/bin/env python3
"""Check draft mechanics and the standalone split boundary."""

import re
import sys
from pathlib import Path


def main():
    source = Path(sys.argv[1])
    text = source.read_text(encoding="utf-8")
    errors = []
    if not text.startswith("---\n"):
        errors.append("missing YAML front matter")
    front = text.split("--- abstract", 1)[0]
    for field in ("title", "docname", "category", "ipr", "updates"):
        if not re.search(rf"^{field}:", front, re.M):
            errors.append(f"missing front matter field: {field}")
    if "docname: draft-haynes-nfsv4-trusted-stateids-latest" not in front:
        errors.append("unexpected document name")
    if "{::boilerplate bcp14-tagged}" not in text:
        errors.append("missing BCP 14 boilerplate")
    for heading in (
        "Introduction", "Requirements Language", "Security Considerations",
        "IANA Considerations",
    ):
        if not re.search(rf"^# {heading}(?: |$)", text, re.M):
            errors.append(f"missing section: {heading}")

    anchors = re.findall(r"\{#([\w-]+)\}|\{:\s*#([\w-]+)", text)
    names = [left or right for left, right in anchors]
    for name in set(names):
        if names.count(name) > 1:
            errors.append(f"duplicate anchor: {name}")
    refs = set(re.findall(r"^  (RFC\d+|I-D\.[\w.-]+):", front, re.M))
    refs.update(("RFC2119", "RFC8174"))  # Inserted by the BCP 14 macro.
    for ref in re.findall(r"\{\{([^{}]+)\}\}", text):
        if ref.startswith("Section "):
            match = re.fullmatch(r"Section [\d.]+ of (RFC\d+)", ref)
            if not match or match.group(1) not in refs:
                errors.append(f"invalid section reference: {ref}")
        elif ref not in refs and ref not in names:
            errors.append(f"unresolved reference: {ref}")
    if re.search(r"ffv2|CHUNK_|I-D\.", text, re.I):
        errors.append("a consuming draft's identifier crossed the split boundary")
    abstract = text.split("--- abstract\n", 1)[1].split("\n---", 1)[0]
    body = text.split("--- middle\n", 1)[1].split("\n--- back", 1)[0]
    body = re.sub(r"^#+.*$", "", body, flags=re.M)
    for label, section in (("abstract", abstract), ("body", body)):
        first = re.search(r"\bpNFS\b", section)
        definition = re.search(r"Parallel\s+NFS\s+\(pNFS\)", section)
        if first and not (
            definition and definition.start() <= first.start() < definition.end()
        ):
            errors.append(f"pNFS is not expanded at first use in the {label}")
    for name, number in (
        ("TRUST_STATEID", 89), ("REVOKE_STATEID", 90),
        ("BULK_REVOKE_STATEID", 91),
    ):
        if not re.search(rf"^OP_{name}\s*=\s*{number}\b", text, re.M):
            errors.append(f"unexpected operation number: {name}")
    if not re.search(r"^NFS4ERR_TRUST_REQUIRED\s*=\s*10112\b", text, re.M):
        errors.append("NFS4ERR_TRUST_REQUIRED must have value 10112")

    for flag, value in (
        ("EXCHGID4_FLAG_USE_TRUST_STATEID", "0x00080000"),
        ("EXCHGID4_FLAG_USE_PNFS_CONTROL", "0x00400000"),
    ):
        if not re.search(rf"const {flag}\s*=\s*{value};", text):
            errors.append(f"unexpected flag declaration: {flag}")

    code = False
    code_kind = None
    prose = False
    for number, line in enumerate(text.splitlines(), 1):
        if line == "--- abstract":
            prose = True
        if not line.isascii():
            errors.append(f"line {number}: non-ASCII source")
        if line.rstrip() != line:
            errors.append(f"line {number}: trailing whitespace")
        if line.startswith("~~~"):
            code = not code
            code_kind = line[3:].strip() if code else None
        elif code and len(line) > 69:
            errors.append(f"line {number}: code line exceeds 69 characters")
        if prose and (not code or code_kind == "xdr") and not line.lstrip().startswith("|"):
            if re.search(r"\b(?:MDS|DS|DSes|FFv1|FFv2)\b", line):
                errors.append(f"line {number}: role or layout abbreviation in prose")
    if code:
        errors.append("unclosed code fence")
    if not text.endswith("\n"):
        errors.append("missing final newline")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"{source}: source and standalone references checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
