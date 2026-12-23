#!/usr/bin/env python3
"""Extract the extension or compile it with the published base XDR."""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


OPERATIONS = ("TRUST_STATEID", "REVOKE_STATEID", "BULK_REVOKE_STATEID")


def extract(text):
    lines = re.findall(r"^\s*/// ?(.*)$", text, re.M)
    if not lines:
        raise ValueError("input contains no XDR extraction sentinels")
    return "\n".join(lines) + "\n"


def amend(text, declaration, suffix):
    pattern = rf"({declaration}\s*\{{)(.*?)(\n\s*\}};)"
    match = re.search(pattern, text, re.S)
    if not match:
        raise ValueError(f"cannot find base declaration: {declaration}")
    body = match.group(2)
    if declaration in ("enum nfs_opnum4", "enum nfsstat4"):
        body = body.rstrip() + ",\n" + suffix
    else:
        default = re.search(r"\n\s*default\s*:", body)
        if default:
            body = body[:default.start()] + "\n" + suffix + body[default.start():]
        else:
            body = body.rstrip() + "\n" + suffix
    return text[:match.start(2)] + body + text[match.end(2):]


def assemble(base, draft):
    if re.search(r"^\s*///", base, re.M):
        base = extract(base)
    extension = extract(draft)
    flags = {
        "EXCHGID4_FLAG_USE_TRUST_STATEID": 0x00080000,
        "EXCHGID4_FLAG_USE_PNFS_CONTROL": 0x00400000,
    }
    for flag_name, flag_value in flags.items():
        match = re.search(
            rf"\bconst {flag_name}\s*=\s*(0x[0-9A-Fa-f]+)\s*;",
            extension,
        )
        if not match or int(match.group(1), 16) != flag_value:
            raise ValueError(f"{flag_name} must be {flag_value:#010x}")
        for name, value in re.findall(
            r"\bconst (EXCHGID4_FLAG_\w+)\s*=\s*(0x[0-9A-Fa-f]+|\d+)", base
        ):
            if name == flag_name or int(value, 0) & flag_value:
                raise ValueError(f"{flag_name} collides with {name}")
    status = re.search(r"^NFS4ERR_TRUST_REQUIRED\s*=\s*(\d+)\b", draft, re.M)
    if not status or int(status.group(1)) != 10112:
        raise ValueError("NFS4ERR_TRUST_REQUIRED must have value 10112")
    errors = dict(re.findall(r"\b(NFS4ERR_\w+)\s*=\s*(\d+)", base))
    if "NFS4ERR_TRUST_REQUIRED" in errors or status.group(1) in errors.values():
        raise ValueError("NFS4ERR_TRUST_REQUIRED collides with base XDR")
    base = amend(base, "enum nfsstat4", "    NFS4ERR_TRUST_REQUIRED = 10112")
    numbers = {}
    for name in OPERATIONS:
        match = re.search(rf"^OP_{name}\s*=\s*(\d+)", draft, re.M)
        if not match:
            raise ValueError(f"missing operation number: {name}")
        numbers[name] = int(match.group(1))
    if tuple(numbers.values()) != (89, 90, 91):
        raise ValueError("operation numbers must remain 89, 90, and 91")
    existing = dict(re.findall(r"\b(OP_\w+)\s*=\s*(\d+)", base))
    for name, number in numbers.items():
        if f"OP_{name}" in existing or str(number) in existing.values():
            raise ValueError(f"operation collides with base XDR: {name}={number}")
        for kind in ("args", "res"):
            if not re.search(rf"\b{name}4{kind}\b", extension):
                raise ValueError(f"missing {kind} declaration: {name}")
    marker = re.search(r"\benum nfs_opnum4\s*\{", base)
    if not marker:
        raise ValueError("base is missing nfs_opnum4")
    base = base[:marker.start()] + extension + "\n" + base[marker.start():]
    additions = ",\n".join(f"    OP_{name} = {num}" for name, num in numbers.items())
    base = amend(base, "enum nfs_opnum4", additions)
    blocks = re.findall(r"^~~~ xdr\n(.*?)\n~~~", draft, re.M | re.S)
    for union, switch, kind in (
        ("nfs_argop4", "argop", "args"),
        ("nfs_resop4", "resop", "res"),
    ):
        candidates = [
            block for block in blocks
            if re.search(rf"^\s*TRUST_STATEID4{kind}\s+", block, re.M)
        ]
        if len(candidates) != 1:
            raise ValueError(f"cannot identify the draft's {union} amendment")
        arms = candidates[0]
        for name in OPERATIONS:
            if not re.search(
                rf"case OP_{name}:\s+{name}4{kind}\s+\w+;", arms
            ):
                raise ValueError(f"missing or inconsistent {union} arm: {name}")
        base = amend(base, rf"union {union} switch\s*\(nfs_opnum4 {switch}\)", arms)
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--draft", type=Path)
    parser.add_argument("--base", type=Path)
    args = parser.parse_args()
    try:
        if args.extract:
            sys.stdout.write(extract(args.extract.read_text()))
            return 0
        if not args.draft or not args.base or not args.base.is_file():
            parser.error("provide --draft and --base pointing to RFC 7863 text or XDR")
        rpcgen = shutil.which("rpcgen")
        if not rpcgen:
            parser.error("rpcgen is required for the compilation check")
        combined = assemble(args.base.read_text(), args.draft.read_text())
        with tempfile.TemporaryDirectory(prefix="trusted-stateids-xdr-") as directory:
            source = Path(directory) / "nfs4_ext.x"
            source.write_text(combined)
            subprocess.run([rpcgen, "-h", str(source)], check=True, stdout=subprocess.DEVNULL)
        print("RFC 7863 plus both flags, error 10112, operations 89/90/91, and dispatch unions: rpcgen passed")
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
