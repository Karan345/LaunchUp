#!/usr/bin/env python3
"""Compile and run standalone C++ and Rust code blocks under Knowledge/src/."""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "Knowledge" / "src"

FENCE_RE = re.compile(
    r"^```(?P<info>[^\n]*)\n(?P<code>.*?)^```[ \t]*$",
    re.MULTILINE | re.DOTALL,
)


def parse_blocks(md_path: pathlib.Path) -> list[tuple[str, set[str], str, int]]:
    text = md_path.read_text(encoding="utf-8")
    blocks: list[tuple[str, set[str], str, int]] = []
    for match in FENCE_RE.finditer(text):
        info = match.group("info").strip().lower()
        if not info:
            continue
        tokens = [t.strip() for t in re.split(r"[,\s]+", info) if t.strip()]
        lang = tokens[0]
        flags = set(tokens[1:])
        if lang in {"cpp", "c++", "rust", "rs"}:
            line_no = text[: match.start()].count("\n") + 1
            blocks.append((lang, flags, match.group("code"), line_no))
    return blocks


def verify_cpp(code: str, tmpdir: pathlib.Path, idx: int, run_bin: bool) -> None:
    src = tmpdir / f"snippet_{idx}.cpp"
    out = tmpdir / f"snippet_{idx}_cpp"
    src.write_text(code, encoding="utf-8")
    subprocess.run(
        ["g++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(out)],
        check=True,
        capture_output=True,
        text=True,
    )
    if run_bin:
        subprocess.run([str(out)], check=True, capture_output=True, text=True, timeout=5)


def verify_rust(code: str, tmpdir: pathlib.Path, idx: int, run_bin: bool) -> None:
    src = tmpdir / f"snippet_{idx}.rs"
    out = tmpdir / f"snippet_{idx}_rs"
    src.write_text(code, encoding="utf-8")
    subprocess.run(
        ["rustc", "-O", "-D", "warnings", str(src), "-o", str(out)],
        check=True,
        capture_output=True,
        text=True,
    )
    if run_bin:
        subprocess.run([str(out)], check=True, capture_output=True, text=True, timeout=5)


def main() -> int:
    if not SRC_DIR.exists():
        print(f"[verify_snippets] Source directory not found: {SRC_DIR}", file=sys.stderr)
        return 1

    md_files = sorted(SRC_DIR.rglob("*.md"))
    checked = 0
    skipped = 0
    failures: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = pathlib.Path(tmp)
        for md_path in md_files:
            rel = md_path.relative_to(ROOT)
            for idx, (lang, flags, code, line_no) in enumerate(parse_blocks(md_path), start=1):
                if flags & {"ignore", "pseudo"}:
                    skipped += 1
                    continue

                is_cpp = lang in {"cpp", "c++"}
                has_main = bool(
                    re.search(r"\bint\s+main\s*\(", code)
                    if is_cpp
                    else re.search(r"\bfn\s+main\s*\(", code)
                )
                if not has_main:
                    skipped += 1
                    continue

                run_bin = "no_run" not in flags
                checked += 1
                try:
                    if is_cpp:
                        verify_cpp(code, tmpdir, checked, run_bin)
                    else:
                        verify_rust(code, tmpdir, checked, run_bin)
                    print(f"[OK] {rel}:{line_no} ({lang})")
                except subprocess.CalledProcessError as exc:
                    msg = f"[FAIL] {rel}:{line_no} ({lang})\n{exc.stderr or exc.stdout}"
                    failures.append(msg)
                    print(msg, file=sys.stderr)
                except subprocess.TimeoutExpired:
                    msg = f"[FAIL] {rel}:{line_no} ({lang}) timed out after 5s"
                    failures.append(msg)
                    print(msg, file=sys.stderr)

    print(f"[verify_snippets] Checked {checked} runnable snippet(s), skipped {skipped} fragment(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
