#!/usr/bin/env python3
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Iterable


RE_DATE_CANDIDATES = [
    # 2026-02-04 or 2026_02_04
    re.compile(r"(?P<y>20\d{2})[-_](?P<m>0[1-9]|1[0-2])[-_](?P<d>0[1-9]|[12]\d|3[01])"),
    # 02_04_2026 or 02-04-2026
    re.compile(r"(?P<m>0[1-9]|1[0-2])[-_](?P<d>0[1-9]|[12]\d|3[01])[-_](?P<y>20\d{2})"),
]


def _json_load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _now_yyyy_mm_dd() -> str:
    return dt.date.today().isoformat()


def _slugify_title_for_filename(title: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", title.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "Untitled"


def _github_anchor(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[`*_]", "", s)
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


def _read_text(path: Path) -> str:
    data = path.read_bytes()
    # tolerate BOM
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n")


def _shift_headings(markdown: str, shift: int) -> str:
    if shift <= 0:
        return markdown

    out_lines: list[str] = []
    in_code_fence = False
    fence_pat = re.compile(r"^```")
    heading_pat = re.compile(r"^(#{1,6})(\s+.*)$")
    for line in markdown.splitlines():
        if fence_pat.match(line):
            in_code_fence = not in_code_fence
            out_lines.append(line)
            continue
        if not in_code_fence:
            m = heading_pat.match(line)
            if m:
                hashes = m.group(1)
                rest = m.group(2)
                new_level = min(6, len(hashes) + shift)
                out_lines.append("#" * new_level + rest)
                continue
        out_lines.append(line)
    return "\n".join(out_lines).rstrip() + "\n"


def _try_extract_date_from_path(path: Path) -> dt.date | None:
    s = str(path)
    for rx in RE_DATE_CANDIDATES:
        m = rx.search(s)
        if not m:
            continue
        y = int(m.group("y"))
        mo = int(m.group("m"))
        d = int(m.group("d"))
        try:
            return dt.date(y, mo, d)
        except ValueError:
            return None
    return None


def _mtime_date(path: Path) -> dt.date | None:
    try:
        ts = path.stat().st_mtime
    except FileNotFoundError:
        return None
    return dt.datetime.fromtimestamp(ts).date()


def _path_is_excluded(path: str, exclude_globs: list[str]) -> bool:
    norm = path.replace(os.sep, "/")
    return any(fnmatch.fnmatch(norm, pat) for pat in exclude_globs)


def _expand_globs(
    patterns: Iterable[str],
    repo_root: Path,
    exclude_globs: list[str],
    allowed_extensions: list[str],
) -> list[Path]:
    out: list[Path] = []
    seen: set[Path] = set()

    for pat in patterns:
        for match in glob.glob(pat, recursive=True):
            p = (repo_root / match).resolve()
            try:
                rel = p.relative_to(repo_root.resolve())
            except ValueError:
                continue
            rel_s = str(rel).replace(os.sep, "/")
            if _path_is_excluded(rel_s, exclude_globs):
                continue
            if not p.is_file():
                continue
            if allowed_extensions and p.suffix.lower() not in allowed_extensions:
                continue
            if p in seen:
                continue
            out.append(p)
            seen.add(p)
    return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclasses.dataclass(frozen=True)
class SourceItem:
    source_path: Path
    chapter_title: str


def _collect_sources_for_group(
    group: dict,
    repo_root: Path,
    inherited_excludes: list[str],
    inherited_allowed_exts: list[str],
) -> list[Path]:
    excludes = list(inherited_excludes)
    excludes.extend(group.get("exclude_globs", []))

    allowed_exts = list(inherited_allowed_exts)
    if "allowed_extensions" in group:
        allowed_exts = list(group["allowed_extensions"])

    paths: list[Path] = []

    include_paths = group.get("include_paths", [])
    for p in include_paths:
        resolved = (repo_root / p).resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"Missing include_paths entry: {p}")
        if not resolved.is_file():
            continue
        rel_s = str(resolved.relative_to(repo_root)).replace(os.sep, "/")
        if _path_is_excluded(rel_s, excludes):
            continue
        if allowed_exts and resolved.suffix.lower() not in allowed_exts:
            continue
        paths.append(resolved)

    include_globs = group.get("include_globs", [])
    paths.extend(_expand_globs(include_globs, repo_root, excludes, allowed_exts))

    # stable unique
    uniq: list[Path] = []
    seen: set[Path] = set()
    for p in paths:
        if p in seen:
            continue
        uniq.append(p)
        seen.add(p)
    return uniq


def _chronological_sort_key(path: Path) -> tuple[int, dt.date, str]:
    date_from_name = _try_extract_date_from_path(path)
    if date_from_name is not None:
        return (0, date_from_name, str(path))
    mtime = _mtime_date(path)
    if mtime is not None:
        return (1, mtime, str(path))
    return (2, dt.date.max, str(path))


def _title_from_filename(path: Path) -> str:
    stem = path.stem
    stem = re.sub(r"^\\d+[_-]*", "", stem)  # drop leading numbering if present
    stem = stem.replace("_", " ").replace("-", " ").strip()
    if not stem:
        return path.name
    return stem


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def build_books(*, config_path: Path, repo_root: Path, only_books: set[int] | None, dry_run: bool) -> list[Path]:
    cfg = _json_load(config_path)

    output_root = (repo_root / cfg["output_root"]).resolve()
    defaults = cfg.get("defaults", {})
    default_archive = defaults.get("archive_dir_name", "Archive")
    default_allowed_exts = defaults.get("allowed_extensions", [".md", ".txt"])
    default_excludes = defaults.get("exclude_globs", [])

    built_book_files: list[Path] = []

    for book in cfg["books"]:
        book_number = int(book["book_number"])
        if only_books is not None and book_number not in only_books:
            continue

        book_dir = output_root / book["dir_name"]
        archive_dir = book_dir / book.get("archive_dir_name", default_archive)

        book_allowed_exts = list(default_allowed_exts)
        book_defaults = book.get("defaults", {})
        if "allowed_extensions" in book_defaults:
            book_allowed_exts = list(book_defaults["allowed_extensions"])

        book_excludes = list(default_excludes)
        if "exclude_globs" in book_defaults:
            book_excludes.extend(book_defaults["exclude_globs"])

        title = book["title"]
        subtitle = book.get("subtitle", "")
        purpose = book.get("purpose", "")

        book_filename = f"BOOK_{book_number}_{_slugify_title_for_filename(title)}.md"
        book_file = book_dir / book_filename

        source_groups = book.get("source_groups", [])
        chapters: list[tuple[str, list[Path]]] = []
        for group in source_groups:
            chapter_title = group["chapter_title"]
            group_sources = _collect_sources_for_group(group, repo_root, book_excludes, book_allowed_exts)
            group_sources.sort(key=_chronological_sort_key)
            chapters.append((chapter_title, group_sources))

        # Flatten, maintain chapter association
        all_sources: list[SourceItem] = []
        for chapter_title, paths in chapters:
            for p in paths:
                all_sources.append(SourceItem(source_path=p, chapter_title=chapter_title))

        compiled_date = _now_yyyy_mm_dd()
        lines: list[str] = []
        lines.append(f"# BOOK {book_number}: {title}")
        if subtitle:
            lines.append(f"## {subtitle}")
        lines.append("")
        lines.append(f"**Compiled:** {compiled_date}")
        lines.append(f"**Sources:** {len(all_sources)} documents (archived verbatim)")
        if purpose:
            lines.append(f"**Purpose:** {purpose}")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("### Table of Contents")
        lines.append("")

        # TOC
        chapter_counter = 0
        section_counter_by_chapter: dict[str, int] = {}
        toc_lines: list[str] = []

        for chapter_title, paths in chapters:
            if not paths:
                continue
            chapter_counter += 1
            chapter_anchor = _github_anchor(f"Chapter {chapter_counter}: {chapter_title}")
            toc_lines.append(f"- [Chapter {chapter_counter}: {chapter_title}](#{chapter_anchor})")
            section_counter_by_chapter[chapter_title] = 0
            for p in paths:
                section_counter_by_chapter[chapter_title] += 1
                section_number = f"{chapter_counter}.{section_counter_by_chapter[chapter_title]}"
                section_title = _title_from_filename(p)
                section_anchor = _github_anchor(f"{section_number} {section_title}")
                toc_lines.append(f"  - [{section_number} {section_title}](#{section_anchor})")

        lines.extend(toc_lines)
        lines.append("")
        lines.append("---")
        lines.append("")

        # Content
        chapter_counter = 0
        for chapter_title, paths in chapters:
            if not paths:
                continue
            chapter_counter += 1
            lines.append(f"## Chapter {chapter_counter}: {chapter_title}")
            lines.append("")
            section_idx = 0
            for p in paths:
                section_idx += 1
                section_number = f"{chapter_counter}.{section_idx}"
                section_title = _title_from_filename(p)
                lines.append(f"### {section_number} {section_title}")
                lines.append("")
                rel_source = p.relative_to(repo_root)
                archived_rel = Path(default_archive) / rel_source
                lines.append(f"**Source:** `{rel_source.as_posix()}`")
                lines.append(f"**Archived As:** `{archived_rel.as_posix()}`")
                date_from_name = _try_extract_date_from_path(rel_source)
                mtime_date = _mtime_date(p)
                if date_from_name:
                    lines.append(f"**Chronology Hint:** {date_from_name.isoformat()} (from filename/path)")
                elif mtime_date:
                    lines.append(f"**Chronology Hint:** {mtime_date.isoformat()} (from file modified time)")
                lines.append("")
                lines.append("---")
                lines.append("")
                src = _read_text(p)
                src = _shift_headings(src, shift=2)
                lines.append(src.rstrip())
                lines.append("")
                lines.append("---")
                lines.append("")

        # Appendix
        lines.append("## Appendix: Source Documents")
        lines.append("")
        for item in all_sources:
            rel = item.source_path.relative_to(repo_root).as_posix()
            lines.append(f"- `{rel}`")
        lines.append("")

        book_content = "\n".join(lines).rstrip() + "\n"

        if dry_run:
            print(f"[dry-run] Would write: {book_file}")
            print(f"[dry-run] Would archive to: {archive_dir}")
            built_book_files.append(book_file)
            continue

        book_dir.mkdir(parents=True, exist_ok=True)
        archive_dir.mkdir(parents=True, exist_ok=True)

        _write_text(book_file, book_content)

        manifest: list[dict] = []
        for item in all_sources:
            rel = item.source_path.relative_to(repo_root)
            dest = archive_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item.source_path, dest)
            manifest.append(
                {
                    "source_path": rel.as_posix(),
                    "archived_path": dest.relative_to(book_dir).as_posix(),
                    "sha256": _sha256(dest),
                    "bytes": dest.stat().st_size,
                    "mtime": dt.datetime.fromtimestamp(dest.stat().st_mtime).isoformat(),
                    "chapter": item.chapter_title,
                }
            )

        manifest_path = archive_dir / "SOURCES_MANIFEST.json"
        _write_text(manifest_path, json.dumps({"generated_at": dt.datetime.now().isoformat(), "items": manifest}, indent=2) + "\n")

        built_book_files.append(book_file)

    return built_book_files


def _render_books_index(books_root: Path) -> str:
    # Scan for BOOK_*.md in immediate subdirs
    entries: list[tuple[str, str]] = []
    for sub in sorted([p for p in books_root.iterdir() if p.is_dir()]):
        for f in sorted(sub.glob("BOOK_*.md")):
            rel = f.relative_to(books_root).as_posix()
            entries.append((sub.name, rel))

    lines: list[str] = []
    lines.append("# Books Index")
    lines.append("")
    lines.append(f"**Updated:** {_now_yyyy_mm_dd()}")
    lines.append("")
    lines.append("This folder contains compiled books generated from the Fusion Swarms documentation corpus.")
    lines.append("")
    lines.append("## Available Books")
    lines.append("")
    for dirname, rel in entries:
        lines.append(f"- `{dirname}`: `{rel}`")
    lines.append("")
    lines.append("## Rule")
    lines.append("")
    lines.append("- Each book folder contains an `Archive/` directory with the verbatim source documents used to generate that book.")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Compile documentation books and archive sources.")
    parser.add_argument("--config", required=True, help="Path to books.json")
    parser.add_argument("--dry-run", action="store_true", help="Print planned outputs without writing files")
    parser.add_argument("--books", nargs="*", type=int, help="Only build specific book numbers")
    parser.add_argument("--no-index", action="store_true", help="Skip updating GOD_AGENTS_INCENTIVES/Books/BOOK_INDEX.md")
    args = parser.parse_args(argv)

    repo_root = Path.cwd().resolve()
    config_path = (repo_root / args.config).resolve()

    only = set(args.books) if args.books else None
    built = build_books(config_path=config_path, repo_root=repo_root, only_books=only, dry_run=args.dry_run)

    cfg = _json_load(config_path)
    books_root = (repo_root / cfg["output_root"]).resolve()

    if not args.no_index:
        index_content = _render_books_index(books_root)
        index_path = books_root / "BOOK_INDEX.md"
        if args.dry_run:
            print(f"[dry-run] Would write: {index_path}")
        else:
            _write_text(index_path, index_content)

    if args.dry_run:
        print(f"[dry-run] Planned book outputs: {len(built)}")
    else:
        print(f"Built {len(built)} book(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
