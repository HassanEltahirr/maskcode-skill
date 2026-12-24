#!/usr/bin/env python3
"""Mask sensitive values in local text files, and restore them afterwards.

Commands
  scan FILE...            count what would be masked (prints no values)
  mask FILE...            write NAME.masked.EXT copies plus a local vault
  restore FILE...         write NAME.restored.EXT with the real values back
  forget                  delete the vaults in ./.maskcode

Standard library only. No network calls, no environment variables, no installs.
Reads the files you name and an optional policy; writes only next to those files
and in ./.maskcode. Output never contains a detected value, only labels and counts.
"""

import argparse
import csv
import io
import json
import os
import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redaction import Policy, Redactor, SensitiveValueError  # noqa: E402

VAULT_DIR = Path(".maskcode")
POLICY_FILE = Path("maskcode.policy.json")
MAX_BYTES = 2_000_000
MAX_COLUMN_VALUES = 4096
TOKEN = re.compile(r"PG_[A-Z][A-Z0-9_]{0,23}_[0-9a-f]{8}_[0-9]{4,}")
# Also catches placeholders an agent changed, so they are reported, not ignored.
TOKEN_LIKE = re.compile(r"\bPG_[A-Za-z0-9_]+", re.IGNORECASE)


class MaskError(Exception):
    """A problem that is safe to print: it never includes file contents."""


def read_text(path):
    if not path.is_file():
        raise MaskError(f"{path}: not a file")
    if path.stat().st_size > MAX_BYTES:
        raise MaskError(f"{path}: larger than {MAX_BYTES // 1_000_000} MB, split it first")
    data = path.read_bytes()
    if b"\0" in data:
        raise MaskError(f"{path}: binary file, export it to text or CSV first")
    try:
        return data.decode("utf-8")  # bytes in, bytes out: keeps CRLF and BOM
    except UnicodeDecodeError:
        raise MaskError(f"{path}: not UTF-8 text, convert it first") from None


def write_new(path, text, force):
    if path.exists() and not force:
        raise MaskError(f"{path}: already exists, use --force to replace it")
    path.write_bytes(text.encode("utf-8"))


def output_path(path, word):
    stem = path.stem
    if word == "restored" and stem.endswith(".masked"):
        stem = stem[: -len(".masked")]
    return path.with_name(f"{stem}.{word}{path.suffix}")


def load_policy(name):
    path = Path(name) if name else POLICY_FILE
    if not path.exists():
        if name:
            raise MaskError(f"{path}: policy not found")
        return Policy()
    try:
        return Policy.from_file(path)
    except (ValueError, OSError):
        raise MaskError(f"{path}: invalid policy, see references/policy.md") from None


def column_values(path, text, columns):
    """Collect the cells of the named CSV/TSV columns."""
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    rows = csv.reader(io.StringIO(text.lstrip("\ufeff"), newline=""), delimiter=delimiter)
    try:
        header = [cell.strip().lower() for cell in next(rows, [])]
        missing = [name for name in columns if name.lower() not in header]
        if missing:
            raise MaskError(f"{path}: no column named {', '.join(missing)}")
        wanted = {header.index(name.lower()): name for name in columns}
        found, short = {}, 0
        for row in rows:
            for index, name in wanted.items():
                cell = row[index].strip() if index < len(row) else ""
                if len(cell) == 1:
                    short += 1  # masking one letter would hit every word
                elif cell and not TOKEN.search(cell):
                    label = re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")[:24]
                    found[cell] = label if label[:1].isalpha() else "COLUMN"
    except csv.Error:
        raise MaskError(f"{path}: could not be read as CSV") from None
    if len(found) > MAX_COLUMN_VALUES:
        raise MaskError(f"{path}: more than {MAX_COLUMN_VALUES} distinct column values, split it first")
    return found, short


def mask_all(paths, policy, columns):
    """One shared session, so a value gets the same placeholder in every file."""
    redactor = Redactor(policy)
    texts = [(path, read_text(path)) for path in paths]
    if columns:
        for path, text in texts:
            if path.suffix.lower() not in {".csv", ".tsv"}:
                raise MaskError(f"{path}: --columns works on .csv and .tsv only")
            found, short = column_values(path, text, columns)
            redactor.protect_literals(sorted(found.items()))
            if short:
                print(f"WARNING {path}: {short} one-character cells were NOT masked")
    for _, text in texts:  # first pass learns every value across all files
        redactor.redact_text(text)
    results = []
    for path, text in texts:
        masked = redactor.redact_text(text)
        if redactor.redact_text(masked) != masked:
            raise MaskError(f"{path}: a detected value survived masking, nothing written")
        if redactor.restore_text(masked) != text:
            raise MaskError(f"{path}: masking would not be reversible, nothing written")
        results.append((path, text, masked))
    return redactor, results


def summary(masked):
    counts = {}
    for token in TOKEN.findall(masked):
        label = token[3:].rsplit("_", 2)[0]
        counts[label] = counts.get(label, 0) + 1
    return ", ".join(f"{label} {n}" for label, n in sorted(counts.items())) or "nothing detected"


def save_vault(mapping):
    VAULT_DIR.mkdir(mode=0o700, exist_ok=True)
    (VAULT_DIR / ".gitignore").write_text("*\n")
    path = VAULT_DIR / f"vault-{secrets.token_hex(4)}.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(mapping, stream, ensure_ascii=False)
    return path


def cmd_scan(args):
    _, results = mask_all(args.files, load_policy(args.policy), args.columns)
    for path, _, masked in results:
        print(f"{path}: {summary(masked)}")
    return 0


def cmd_mask(args):
    redactor, results = mask_all(args.files, load_policy(args.policy), args.columns)
    outputs = [output_path(path, "masked") for path, _, _ in results]
    if len(set(outputs)) != len(outputs):
        raise MaskError("the same file was given twice")
    for target in outputs:
        if target.exists() and not args.force:
            raise MaskError(f"{target}: already exists, use --force to replace it")
    mapping = {token: redactor.restore_text(token) for token in redactor.restoration_tokens()}
    if mapping:
        save_vault(mapping)  # saved first, so a masked file is always restorable
    for (_, _, masked), target in zip(results, outputs):
        write_new(target, masked, args.force)
        print(f"{target}: {summary(masked)}")
    return 0


def cmd_restore(args):
    mapping = {}
    for vault in sorted(VAULT_DIR.glob("vault-*.json")):
        try:
            mapping.update(json.loads(vault.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            raise MaskError(f"{vault}: unreadable vault") from None
    if not mapping:
        raise MaskError("no vault in ./.maskcode, run this from the folder where you masked")
    status = 0
    for path in args.files:
        text = read_text(path)
        # Longest first so _0001 never matches inside _00012.
        known = re.compile("|".join(map(re.escape, sorted(mapping, key=len, reverse=True))))
        restored, count = known.subn(lambda match: mapping[match.group()], text)
        # Check what is left between placeholders, not the restored values.
        broken = len(TOKEN_LIKE.findall(known.sub(" ", text)))
        target = output_path(path, "restored")
        write_new(target, restored, args.force)
        print(f"{target}: {count} placeholders restored")
        if broken:
            print(f"WARNING {target}: {broken} changed or unknown placeholders left as they are")
            status = 3
    return status


def cmd_forget(args):
    vaults = list(VAULT_DIR.glob("vault-*.json"))
    for vault in vaults:
        vault.unlink()
    print(f"{len(vaults)} vaults deleted; masked files can no longer be restored")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mask and restore local text files.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("scan", cmd_scan), ("mask", cmd_mask), ("restore", cmd_restore)):
        sub = commands.add_parser(name)
        sub.add_argument("files", nargs="+", type=Path)
        if name != "restore":
            sub.add_argument("--policy", help=f"default: ./{POLICY_FILE} if present")
            sub.add_argument("--columns", default=[], help="CSV columns to mask, comma separated",
                             type=lambda value: [c.strip() for c in value.split(",") if c.strip()])
        if name != "scan":
            sub.add_argument("--force", action="store_true", help="replace existing output")
        sub.set_defaults(run=run)
    commands.add_parser("forget").set_defaults(run=cmd_forget)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (MaskError, SensitiveValueError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
