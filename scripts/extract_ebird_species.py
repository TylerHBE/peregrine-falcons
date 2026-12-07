#!/usr/bin/env python3
"""Stream species CSVs from EBD; verify the Sandhill extract before publishing.

No date, geographic, quality, count, or duplicate filters are added. Scientific
names must match exactly. Raw strings, including X counts, are preserved.
Only the optional rapidgzip and ripgrep accelerators are nonstandard tools.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

COLUMNS = (
    "GLOBAL UNIQUE IDENTIFIER", "SCIENTIFIC NAME", "OBSERVATION COUNT",
    "LATITUDE", "LONGITUDE", "OBSERVATION DATE",
)
SPECIES = {
    "sandhill_crane": "Antigone canadensis",
    "american_white_pelican": "Pelecanus erythrorhynchos",
    "annas_hummingbird": "Calypte anna",
    "tree_swallow": "Tachycineta bicolor",
    "dark_eyed_junco": "Junco hyemalis",
}
SUPPORT_FILES = (
    "recommended_citation.txt", "terms_of_use.txt",
    "eBird_Basic_Dataset_Metadata_v1.16.pdf",
)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def source_fingerprint(path):
    """A labeled sample fingerprint, not a claim to hash the entire 249 GB file."""
    path = Path(path)
    st = path.stat()
    with path.open("rb") as f:
        first = f.read(1024 * 1024)
        f.seek(max(0, st.st_size - 1024 * 1024))
        last = f.read()
    return {"path": str(path.resolve()), "bytes": st.st_size,
            "mtime_ns": st.st_mtime_ns,
            "first_and_last_MiB_sha256": hashlib.sha256(first + last).hexdigest()}


@contextmanager
def source_stream(path, backend="gzip", threads=6):
    """Read the data member in place; never unpack the full archive onto disk."""
    path = Path(path)
    archive = None
    raw = None
    stream = None
    try:
        if path.suffix == ".tar":
            archive = tarfile.open(path, "r:")
            members = [m for m in archive if m.isfile() and
                       (m.name.endswith(".txt.gz") or m.name.endswith(".tsv.gz")
                        or m.name.endswith(".tsv") or
                        (Path(m.name).name.startswith("ebd_") and m.name.endswith(".txt")))]
            if len(members) != 1:
                raise ValueError(f"Expected one EBD data member, found {[m.name for m in members]}")
            member = members[0]
            raw = archive.extractfile(member)
            name, size = member.name, member.size
        else:
            raw = path.open("rb")
            name, size = path.name, path.stat().st_size
        info = {"member": name, "compressed_bytes": size, "backend": backend}
        if name.endswith(".gz"):
            if backend == "rapidgzip":
                import rapidgzip
                stream = rapidgzip.open(raw, parallelization=threads)
                info["rapidgzip_version"] = rapidgzip.__version__
            else:
                stream = gzip.GzipFile(fileobj=raw)
        else:
            stream = raw
        yield stream, raw, info
    finally:
        if stream is not None:
            stream.close()
        if raw is not None:
            raw.close()
        if archive is not None:
            archive.close()


def candidate_lines(stream, names, accelerator="auto", progress=None):
    """A literal prefilter; callers MUST also test the scientific-name field.

    EBD is physical-line, tab-delimited text. Quotes in comment fields are literal,
    not CSV quoting. A species mentioned only in comments must not be selected.
    """
    patterns = [b"\t" + n.encode("utf-8") + b"\t" for n in names]
    rg = shutil.which("rg") if accelerator != "python" else None
    if accelerator == "rg" and not rg:
        raise FileNotFoundError("rg requested but ripgrep is not installed")
    if not rg:
        for line in stream:
            if any(p in line for p in patterns):
                yield line
            if progress:
                progress()
        return
    command = [rg, "--text", "--no-heading", "--no-filename", "--no-line-number",
               "--color", "never", "--fixed-strings"]
    for pattern in patterns:
        command.extend(["-e", pattern.decode("utf-8")])
    # stderr inherits the terminal, avoiding a potentially full, unread stderr pipe.
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    errors = []

    def feed():
        try:
            while True:
                block = stream.read(16 * 1024 * 1024)
                if not block:
                    break
                proc.stdin.write(block)
                if progress:
                    progress()
        except BaseException as exc:
            errors.append(exc)
        finally:
            proc.stdin.close()

    worker = threading.Thread(target=feed, daemon=True)
    worker.start()
    completed = False
    try:
        yield from proc.stdout
        worker.join()
        status = proc.wait()
        if errors:
            raise errors[0]
        if status not in (0, 1):  # rg returns 1 for zero matches.
            raise RuntimeError(f"ripgrep exited with status {status}")
        completed = True
    finally:
        if not completed:
            proc.terminate()
        proc.stdout.close()
        worker.join(timeout=5)
        proc.wait()


def extract(stream, output_dir, species, accelerator="auto", progress=None):
    header = stream.readline().decode("utf-8-sig").rstrip("\r\n").split("\t")
    missing = set(COLUMNS) - set(header)
    if missing:
        raise ValueError(f"EBD header is missing {sorted(missing)}")
    indices = [header.index(c) for c in COLUMNS]
    species_index = header.index("SCIENTIFIC NAME")
    last_index = max(indices)
    lookup = {name.encode(): slug for slug, name in species.items()}
    stats = {slug: {"scientific_name": name, "rows": 0, "X_counts": 0,
                    "blank_counts": 0, "date_min": None, "date_max": None}
             for slug, name in species.items()}
    handles = {}
    writers = {}
    try:
        for slug in species:
            handles[slug] = (Path(output_dir) / f"{slug}.csv").open(
                "x", encoding="utf-8", newline="", buffering=1024 * 1024)
            writers[slug] = csv.writer(handles[slug], lineterminator="\r\n")
            writers[slug].writerow(COLUMNS)
        for line in candidate_lines(stream, species.values(), accelerator,
                                    (lambda: progress(stats)) if progress else None):
            parts = line.rstrip(b"\r\n").split(b"\t", last_index + 1)
            if len(parts) <= species_index:
                raise ValueError("Malformed EBD candidate row: missing scientific-name field")
            slug = lookup.get(parts[species_index])
            if slug is None:  # Subspecies/hybrids/slashes or comment-only matches.
                continue
            if len(parts) <= last_index:
                raise ValueError(f"Malformed EBD row for {slug}: missing selected fields")
            row = [parts[i].decode("utf-8") for i in indices]
            writers[slug].writerow(row)
            s = stats[slug]
            s["rows"] += 1
            s["X_counts"] += row[2] == "X"
            s["blank_counts"] += row[2] == ""
            if row[5]:
                s["date_min"] = min(s["date_min"] or row[5], row[5])
                s["date_max"] = max(s["date_max"] or row[5], row[5])
    finally:
        for f in handles.values():
            f.close()
    return stats


def canonical_row(row):
    """Compare numeric values exactly (decimal arithmetic), not float tolerances."""
    if len(row) != len(COLUMNS):
        raise ValueError(f"Expected six CSV columns, found {len(row)}")
    row = list(row)
    for i in (2, 3, 4):
        try:
            n = Decimal(row[i])
            if n.is_finite():
                # Decimal.normalize uses the ambient precision; format does not.
                text = format(n, "f")
                row[i] = "0" if n == 0 else (text.rstrip("0").rstrip(".") if "." in text else text)
        except InvalidOperation:
            pass  # Preserve X, empty values, and any other nonnumeric tokens.
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"))


def compare_csv(reference, candidate, work_dir):
    """Exact row-multiset comparison: all fields and duplicate multiplicities.

    Row order, line endings and equivalent decimal representations are ignored.
    SQLite keeps memory bounded even when there are millions of observations.
    """
    with tempfile.TemporaryDirectory(prefix="comparison-", dir=work_dir) as tmp:
        db = sqlite3.connect(str(Path(tmp) / "comparison.sqlite"))
        try:
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("PRAGMA synchronous=OFF")
            db.execute("PRAGMA cache_size=-131072")
            db.execute("CREATE TABLE balance (row TEXT PRIMARY KEY, n INTEGER NOT NULL) WITHOUT ROWID")
            counts = []
            sql = "INSERT INTO balance VALUES (?, ?) ON CONFLICT(row) DO UPDATE SET n=n+excluded.n"
            for path, sign in ((reference, 1), (candidate, -1)):
                count = 0
                batch = []
                with Path(path).open(encoding="utf-8-sig", newline="") as f:
                    reader = csv.reader(f)
                    if next(reader) != list(COLUMNS):
                        raise ValueError(f"Unexpected column order in {path}")
                    for row in reader:
                        batch.append((canonical_row(row), sign))
                        count += 1
                        if len(batch) == 20000:
                            db.executemany(sql, batch)
                            batch.clear()
                    db.executemany(sql, batch)
                db.commit()
                counts.append(count)
                print(f"Compared {count:,} rows from {Path(path).name}", flush=True)
            missing, extra = db.execute(
                "SELECT coalesce(sum(max(n,0)),0), coalesce(sum(max(-n,0)),0) FROM balance WHERE n!=0"
            ).fetchone()
            examples = [{"row": json.loads(row), "reference_minus_extracted_count": n}
                        for row, n in db.execute("SELECT row,n FROM balance WHERE n!=0 LIMIT 5")]
        finally:
            db.close()
    return {"matches": missing == extra == 0, "reference_rows": counts[0],
            "extracted_rows": counts[1], "missing_rows": missing, "extra_rows": extra,
            "reference_sha256": sha256(reference), "extracted_sha256": sha256(candidate),
            "comparison": "All six fields, exact numeric values, duplicate multiplicities; ignore row order, line endings and equivalent decimal formatting",
            "difference_examples": examples}


def copy_support_files(source, output_dir):
    if Path(source).suffix != ".tar":
        return []
    copied = []
    with tarfile.open(source, "r:") as archive:
        for member in archive:
            name = Path(member.name).name
            if name in SUPPORT_FILES and member.isfile():
                with (output_dir / name).open("xb") as out:
                    shutil.copyfileobj(archive.extractfile(member), out)
                copied.append(name)
    return copied


def publish_verified(source, reference, output_dir, stage, report,
                     allow_reference_differences=False):
    """Release a completed run after rechecking its recorded input/output hashes.

    An older reference can differ from a faithful species-only extraction. An
    explicit override retains that failed comparison in the published manifest.
    """
    source, reference, output_dir, stage = map(Path, (source, reference, output_dir, stage))
    validation = report["sandhill_validation"]
    if not validation["matches"] and not allow_reference_differences:
        raise ValueError("Reference differs: inspect the audit; use --allow-reference-differences to retain the source-only extracts")
    if source_fingerprint(source) != report["source"]:
        raise ValueError("Source fingerprint changed; cannot reuse this run")
    if sha256(reference) != validation["reference_sha256"]:
        raise ValueError("Reference hash changed; cannot reuse this audit")
    snapshot = stage / "extract_ebird_species_used.py"
    if sha256(snapshot) != report["script_sha256"]:
        raise ValueError("Extraction script snapshot hash changed")
    if set(report["species"]) != set(SPECIES) or list(report["columns"]) != list(COLUMNS):
        raise ValueError("Unexpected species or columns in cached manifest")
    for slug, expected_name in SPECIES.items():
        s = report["species"][slug]
        if s["rows"] <= 0 or s["scientific_name"] != expected_name:
            raise ValueError(f"Missing or wrong species: {slug}")
        if sha256(stage / f"{slug}.csv") != s["sha256"]:
            raise ValueError(f"Output hash changed: {slug}")
    report["support_files"] = copy_support_files(source, stage)
    report["published_with_reference_differences"] = not validation["matches"]
    report["publication_script_sha256"] = sha256(__file__)
    report["published_utc"] = datetime.now(timezone.utc).isoformat()
    report["reference_path"] = str(reference.resolve())
    (stage / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    paths = list(stage.iterdir())
    if any(not p.is_file() or (output_dir / p.name).exists() for p in paths):
        raise FileExistsError("Unexpected staging directory or existing output; refusing to overwrite")
    for path in paths:
        # Hard link then unlink prevents accidental overwriting on a concurrent run.
        os.link(path, output_dir / path.name)
        path.unlink()
    stage.rmdir()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="EBD .tar, .txt.gz, or tab-delimited .txt")
    parser.add_argument("--reference", type=Path, required=True, help="Existing shc.csv (never overwritten)")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--backend", choices=("gzip", "rapidgzip"), default="gzip")
    parser.add_argument("--accelerator", choices=("auto", "rg", "python"), default="auto")
    parser.add_argument("--threads", type=int, default=6, help="rapidgzip threads")
    parser.add_argument("--allow-reference-differences", action="store_true",
                        help="Save species-only extracts with a recorded failed reference comparison")
    parser.add_argument("--resume-stage", type=Path,
                        help="Reuse a completed staging directory after verifying its hashes")
    args = parser.parse_args(argv)
    if args.threads < 1:
        parser.error("--threads must be positive")
    if not args.source.is_file() or not args.reference.is_file():
        parser.error("Source and reference files must exist")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    planned = [f"{s}.csv" for s in SPECIES] + ["manifest.json", "extract_ebird_species_used.py", *SUPPORT_FILES]
    conflicts = [n for n in planned if (args.output_dir / n).exists()]
    if conflicts:
        parser.error(f"Will not overwrite existing files: {conflicts}")
    if args.resume_stage:
        stage = args.resume_stage.resolve()
        if stage.parent != args.output_dir.resolve():
            parser.error("--resume-stage must be a staging directory within --output-dir")
        report = json.loads((stage / "manifest.json").read_text())
        publish_verified(args.source, args.reference, args.output_dir, stage, report,
                         args.allow_reference_differences)
        print(f"Saved verified cached outputs to {args.output_dir}; "
              f"exact Sandhill reference match: {report['sandhill_validation']['matches']}", flush=True)
        return 0
    stage = Path(tempfile.mkdtemp(prefix=".extracting-", dir=args.output_dir))
    shutil.copyfile(__file__, stage / "extract_ebird_species_used.py")
    script_hash = sha256(stage / "extract_ebird_species_used.py")
    print(f"Staging directory: {stage}", flush=True)
    started = time.monotonic()
    fingerprint = source_fingerprint(args.source)
    reference_hash_before = sha256(args.reference)
    last_progress = started
    with source_stream(args.source, args.backend, args.threads) as (stream, raw, info):
        def progress(stats):
            nonlocal last_progress
            now = time.monotonic()
            if now - last_progress >= 20:
                position = raw.tell()
                print(f"{(now-started)/60:.1f} min; compressed position ~"
                      f"{position/info['compressed_bytes']:.1%}; " +
                      ", ".join(f"{s}={v['rows']:,}" for s, v in stats.items()), flush=True)
                last_progress = now
        stats = extract(stream, stage, SPECIES, args.accelerator, progress)
    print("Extraction complete. Checking every Sandhill Crane record...", flush=True)
    validation = compare_csv(args.reference, stage / "sandhill_crane.csv", stage)
    if validation["reference_sha256"] != reference_hash_before:
        raise RuntimeError("Reference file changed while extraction was running")
    if source_fingerprint(args.source) != fingerprint:
        raise RuntimeError("Source file changed while extraction was running")
    report = {"created_utc": datetime.now(timezone.utc).isoformat(), "source": fingerprint,
              "stream": info, "species": stats, "sandhill_validation": validation,
              "columns": COLUMNS, "filters": {"scientific_names": SPECIES,
                  "date": None, "geography": None, "quality": None, "deduplicate": False},
              "preserved": "Original selected field strings, including X counts and source row order",
              "elapsed_seconds": time.monotonic() - started,
              "script_sha256": script_hash, "python": sys.version,
              "accelerator": shutil.which("rg") if args.accelerator != "python" else None}
    for slug, s in stats.items():
        path = stage / f"{slug}.csv"
        s.update(file=path.name, bytes=path.stat().st_size, sha256=sha256(path))
    if (not validation["matches"] and not args.allow_reference_differences) or any(s["rows"] == 0 for s in stats.values()):
        (stage / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"VALIDATION FAILED. Inspect {stage / 'manifest.json'}; files remain staged.", file=sys.stderr)
        return 2
    publish_verified(args.source, args.reference, args.output_dir, stage, report,
                     args.allow_reference_differences)
    print(json.dumps({"output_dir": str(args.output_dir.resolve()),
                      "rows": {s: v["rows"] for s, v in stats.items()},
                      "sandhill_matches": validation["matches"]}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
