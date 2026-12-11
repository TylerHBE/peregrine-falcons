#!/usr/bin/env python3
"""Build checked, self-contained ZIP assets from existing eBird species CSVs."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

SLUGS = ("american_white_pelican", "annas_hummingbird", "tree_swallow",
         "dark_eyed_junco", "sandhill_crane")
REPOSITORY = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def build(data_dir, output_dir, docs_dir):
    data_dir, output_dir, docs_dir = map(Path, (data_dir, output_dir, docs_dir))
    manifest = json.loads((docs_dir / "manifest.json").read_text())
    common = [docs_dir / "README.md", docs_dir / "manifest.json",
              *sorted((docs_dir / "provenance").iterdir())]
    if any(not p.is_file() for p in common):
        raise ValueError("Unexpected provenance directory")
    output_dir.mkdir(parents=True, exist_ok=True)
    planned = [f"{slug}.zip" for slug in SLUGS] + ["SHA256SUMS.txt", "release_assets.json"]
    if any((output_dir / name).exists() for name in planned):
        raise FileExistsError("Use a new output directory; existing release assets are preserved")
    assets = []
    for slug in SLUGS:
        csv_path = data_dir / f"{slug}.csv"
        expected = manifest["species"][slug]
        target = output_dir / f"{slug}.zip"
        partial = output_dir / f"{slug}.zip.partial"
        members = {}
        print(f"Packaging {csv_path.name}...", flush=True)
        with zipfile.ZipFile(partial, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
            for path, name in [(csv_path, csv_path.name),
                               *((p, p.relative_to(docs_dir).as_posix()) for p in common)]:
                h = hashlib.sha256()
                size = 0
                with path.open("rb") as source, archive.open(name, "w", force_zip64=True) as out:
                    for block in iter(lambda: source.read(8 * 1024 * 1024), b""):
                        h.update(block)
                        size += len(block)
                        out.write(block)
                members[name] = {"sha256": h.hexdigest(), "bytes": size}
                if path == csv_path and (h.hexdigest() != expected["sha256"] or size != expected["bytes"]):
                    raise ValueError(f"Source CSV differs from its manifest: {csv_path}")
        with zipfile.ZipFile(partial) as archive:
            if set(archive.namelist()) != set(members):
                raise ValueError(f"Unexpected ZIP members: {partial}")
            for name, reference in members.items():
                h = hashlib.sha256()
                size = 0
                with archive.open(name) as member:
                    for block in iter(lambda: member.read(8 * 1024 * 1024), b""):
                        h.update(block)
                        size += len(block)
                if h.hexdigest() != reference["sha256"] or size != reference["bytes"]:
                    raise ValueError(f"ZIP round-trip mismatch: {name}")
        if partial.stat().st_size >= 2 * 1024 ** 3:
            raise ValueError("Release asset exceeds GitHub's 2 GiB limit")
        partial.rename(target)
        assets.append({"name": target.name, "bytes": target.stat().st_size,
                       "sha256": digest(target), "csv_file": csv_path.name,
                       "csv_sha256": expected["sha256"], "rows": expected["rows"],
                       "url": "https://github.com/TylerHBE/peregrine-falcons/releases/download/"
                              f"ebird-species-2026-12-07/{target.name}"})
        print(f"Verified {target.name}: {target.stat().st_size:,} bytes", flush=True)
    (output_dir / "release_assets.json").write_text(json.dumps(assets, indent=2) + "\n")
    (output_dir / "SHA256SUMS.txt").write_text(
        "".join(f"{a['sha256']}  {a['name']}\n" for a in assets))
    return assets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.data_dir, args.output_dir, REPOSITORY / "datasets/ebird_species")
