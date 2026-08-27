from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path


EXCLUDED_PARTS = {"__pycache__", ".git"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a source checkpoint ZIP.")
    parser.add_argument("project_root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("paths", nargs="+")
    return parser.parse_args()


def iter_files(project_root: Path, relative_paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for relative in relative_paths:
        path = project_root / relative
        candidates = path.rglob("*") if path.is_dir() else [path]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            relative_candidate = candidate.relative_to(project_root)
            if EXCLUDED_PARTS.intersection(relative_candidate.parts):
                continue
            if candidate.suffix.lower() in EXCLUDED_SUFFIXES:
                continue
            files.append(candidate)
    return sorted(set(files))


def main() -> None:
    args = parse_args()
    project_root = args.project_root.resolve()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    files = iter_files(project_root, args.paths)

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(project_root))

    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"files={len(files)}")
    print(f"sha256={digest}")
    print(output)


if __name__ == "__main__":
    main()
