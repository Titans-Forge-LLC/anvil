"""Command-line interface for the public AVP1 reference profile."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .codec import AVP1Codec, canonical_json, semantic_sha256


MAX_INPUT_BYTES = 1_048_576


def _read_bounded_bytes(path: Path) -> bytes:
    """Read an input operand with one byte or character of look-ahead."""
    if path == Path("-"):
        binary = getattr(sys.stdin, "buffer", None)
        if binary is not None:
            return binary.read(MAX_INPUT_BYTES + 1)
        # Text-only streams must also be bounded before counting UTF-8 bytes.
        return sys.stdin.read(MAX_INPUT_BYTES + 1).encode("utf-8")
    with path.open("rb") as stream:
        return stream.read(MAX_INPUT_BYTES + 1)


def _check_limit(data: bytes) -> None:
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError(f"input exceeds {MAX_INPUT_BYTES} byte limit")


def _load_json(path: Path):
    raw = _read_text(path)

    if raw.startswith("\ufeff"):
        raw = raw[1:]

    def pairs_hook(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                raise ValueError("Duplicate JSON object member names are not allowed")
            seen.add(key)
        return dict(pairs)

    return json.loads(raw, object_pairs_hook=pairs_hook)


def _write(path: Path | None, text: str) -> None:
    if not text.endswith('\n'):
        text += '\n'
    if path is None or path == Path("-"):
        sys.stdout.write(text)
        return

    import stat
    import tempfile

    try:
        metadata = path.lstat()
    except FileNotFoundError:
        mode = None
    else:
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("Output destination must be a regular file, not a symlink or other file type")
        mode = stat.S_IMODE(metadata.st_mode)

    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".anvil-output-")
    try:
        stream = os.fdopen(fd, "w", encoding="utf-8")
        fd = None  # The stream owns the descriptor after fdopen succeeds.
        with stream:
            stream.write(text)
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        try:
            if fd is not None:
                os.close(fd)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


def _read_text(path: Path) -> str:
    data = _read_bounded_bytes(path)
    _check_limit(data)
    return data.decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="anvil")
    subparsers = parser.add_subparsers(dest="command", required=True)

    encode = subparsers.add_parser("encode", help="encode canonical JSON to AVP1")
    encode.add_argument("input", type=Path)
    encode.add_argument("output", type=Path, nargs="?")

    decode = subparsers.add_parser("decode", help="decode AVP1 to canonical JSON")
    decode.add_argument("input", type=Path)
    decode.add_argument("output", type=Path, nargs="?")

    verify = subparsers.add_parser("verify", help="verify an exact semantic round trip")
    verify.add_argument("source", type=Path)
    verify.add_argument("wire", type=Path)

    benchmark = subparsers.add_parser("benchmark", help="report exact byte counts")
    benchmark.add_argument("input", type=Path)

    args = parser.parse_args(argv)

    if args.command == "verify":
        if args.source == Path("-") and args.wire == Path("-"):
            parser.error("cannot use '-' for both source and wire")

    codec = AVP1Codec()

    if args.command == "encode":
        wire = codec.encode(_load_json(args.input))
        if len((wire + os.linesep).encode("utf-8")) > MAX_INPUT_BYTES:
            raise ValueError("encoded wire exceeds the CLI input limit")
        _write(args.output, wire)
        return 0
    if args.command == "decode":
        decoded = codec.decode(_read_text(args.input).strip())
        _write(args.output, json.dumps(decoded, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    if args.command == "verify":
        source = _load_json(args.source)
        wire = _read_text(args.wire).strip()
        decoded = codec.decode(wire)
        exact = canonical_json(source) == canonical_json(decoded)
        src_auth = source.get("authority") if isinstance(source, dict) else None
        dec_auth = decoded.get("authority") if isinstance(decoded, dict) else None
        authority_exact = semantic_sha256(src_auth) == semantic_sha256(dec_auth)
        print(json.dumps({
            "semantic_exact": exact,
            "authority_exact": authority_exact,
            "semantic_sha256": semantic_sha256(decoded),
            "authority_sha256": semantic_sha256(dec_auth),
        }, indent=2, sort_keys=True))
        return 0 if exact and authority_exact else 1
    if args.command == "benchmark":
        source = _load_json(args.input)
        canonical = canonical_json(source).encode("utf-8")
        wire = codec.encode(source).encode("utf-8")
        print(json.dumps({
            "profile": codec.profile_id,
            "canonical_json_bytes": len(canonical),
            "avp1_wire_bytes": len(wire),
            "compression_ratio": round(len(canonical) / len(wire), 4),
            "semantic_exact": codec.verify(source, wire.decode("utf-8")),
        }, indent=2, sort_keys=True))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
