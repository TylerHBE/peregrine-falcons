# eBird species datasets for visualizations

These are six-column CSV extracts derived from Cornell Lab of Ornithology's **EBD_relSep-2026**. Each row is a reported taxon observation from an eBird checklist. All available observation dates and locations are retained. The archive already contains accepted eBird records. Extraction adds only an exact `SCIENTIFIC NAME` filter and column selection; it preserves duplicate records and the original selected field strings.

## Download

Download a ZIP below, then extract it to get the CSV. Every ZIP also contains this README, a manifest with CSV SHA-256 hashes, the original eBird citation and terms of use, the metadata PDF, the exact extraction script used, and the complete Sandhill comparison audit. The large datasets are release assets, so cloning this repository downloads the code and documentation without automatically downloading several GB of CSVs.

| Species | Scientific name | CSV records | Date coverage | Download |
|---|---|---:|---|---|
| American White Pelican | *Pelecanus erythrorhynchos* | 2,625,693 | 1858-07-20–2026-09-30 | [CSV bundle](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/american_white_pelican.zip) |
| Anna's Hummingbird | *Calypte anna* | 5,859,027 | 1900-05-01–2026-09-30 | [CSV bundle](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/annas_hummingbird.zip) |
| Tree Swallow | *Tachycineta bicolor* | 10,287,886 | 1848-06-29–2026-09-30 | [CSV bundle](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/tree_swallow.zip) |
| Dark-eyed Junco | *Junco hyemalis* | 18,399,428 | 1802-01-06–2026-09-30 | [CSV bundle](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/dark_eyed_junco.zip) |
| Sandhill Crane (verification extract) | *Antigone canadensis* | 3,016,461 | 1819-04-02–2026-09-30 | [CSV bundle](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/sandhill_crane.zip) |

These dates describe the supplied records. They do not imply consistent historical sampling coverage. The working modeling study uses 2002–2012; the visualization extracts keep the full date range so the visualization author can choose a common period and region.

Check downloaded ZIPs against [SHA256SUMS.txt](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/SHA256SUMS.txt). Uncompressed CSV hashes, record counts, date ranges and `X` counts are in [manifest.json](manifest.json). ZIP sizes and hashes are in [release_assets.json](https://github.com/TylerHBE/peregrine-falcons/releases/download/ebird-species-2026-12-07/release_assets.json).

## Columns and interpretation

| Column | Meaning / units |
|---|---|
| `GLOBAL UNIQUE IDENTIFIER` | eBird observation identifier; retain as a string |
| `SCIENTIFIC NAME` | Scientific name of the parent species, including when a subspecies identification was reported |
| `OBSERVATION COUNT` | Reported individual-bird count, or `X` for presence without a numeric count |
| `LATITUDE` | Signed latitude in decimal degrees |
| `LONGITUDE` | Signed longitude in decimal degrees |
| `OBSERVATION DATE` | Observation date in `YYYY-MM-DD` format, copied from the archive |

Keep `X` counts unknown. A heatmap of sighting records can count rows; a heatmap weighted by reported individual counts needs an explicit rule for unknown counts. Use the same time window, geographic bounds and weighting definition when comparing species. Validate dates and coordinates in the visualization workflow. Reporting volume reflects observer effort and does not directly measure population size. The six-column extracts do not include the effort and shared-checklist fields required for more detailed effort correction.

For a bounded-memory read after extracting a bundle:

```python
import pandas as pd

for chunk in pd.read_csv(
    "tree_swallow.csv",
    dtype={"GLOBAL UNIQUE IDENTIFIER": "string", "OBSERVATION COUNT": "string"},
    chunksize=250_000,
):
    date = pd.to_datetime(chunk["OBSERVATION DATE"], errors="coerce")
    study = chunk.loc[date.between("2002-01-01", "2012-12-31")].copy()
    # Aggregate or plot study rows here. Preserve unknown X counts explicitly.
```

## Sandhill Crane verification

The existing `shc.csv` contains **3,015,541 records**. The new source extract contains **3,016,461 records**. A complete comparison across all six fields found:

- **3,015,540 matching rows**, ignoring row order, line endings and equivalent decimal formatting. Numeric comparisons use exact decimal values, with no rounding tolerance. Duplicate multiplicities are checked.
- **920 additional observation identifiers** in the archive extract.
- **One shared identifier with a different date:** `URN:CornellLabOfOrnithology:EBIRD:OBS399456328` is dated **2015-12-11** in `shc.csv` and **2015-11-13** in the archive. Its other five fields match.
- Every identifier in the existing file occurs in the new extract.

**The new Sandhill file is not an exact match to `shc.csv`.** The reason for these differences is unknown. The published extracts follow the species-only contract and retain the archive's values. The original local `shc.csv` was preserved. The manifest retains `matches: false`; the complete differing rows and identifier summary are in [sandhill_differences.json](provenance/sandhill_differences.json).

Saved CSV headers and physical row totals were checked independently against the extraction manifest. Compression is followed by a complete ZIP readback and SHA-256 comparison of every member, including the uncompressed CSV.

## Reproduce extraction

The current [extraction script](https://github.com/TylerHBE/peregrine-falcons/blob/data/ebird-species/scripts/extract_ebird_species.py) has checked reuse of completed staging directories. The [exact version used for the archive extraction](provenance/extract_ebird_species_used.py) is preserved separately and matches the extraction-script hash in the manifest.

Obtain the full EBD archive directly from [eBird](https://ebird.org/data/download/ebd) under its access terms. Python 3.10+ supports the script; this extraction used Python 3.12. The default `gzip`/Python readers use only the standard library. For faster processing, install optional `rapidgzip` in your Python environment and `ripgrep` (`rg`) on your system.

From the repository root, with the archive and old reference supplied locally:

```sh
python scripts/extract_ebird_species.py \
  --source /path/to/ebd_relSep-2026.tar \
  --reference /path/to/shc.csv \
  --output-dir /path/to/new-species-output \
  --backend rapidgzip --accelerator rg --threads 6 \
  --allow-reference-differences
```

`--allow-reference-differences` deliberately retains the archive's species-only extracts when the old reference differs, while recording the failed comparison. Omit it to stop with a completed staging directory when the reference differs. To reuse that directory after reviewing its audit, run the same command with `--resume-stage` and the directory printed by the script. Source fingerprints, the reference hash, every CSV hash and the saved script snapshot are checked before reuse. The script refuses to overwrite existing final files. It streams the compressed archive without unpacking the full dataset onto disk.

Run the synthetic extraction checks with:

```sh
python -m unittest discover -s tests -p 'test_ebird_extraction.py' -v
```

To rebuild the downloadable ZIPs from already prepared CSVs:

```sh
python scripts/package_ebird_species.py \
  --data-dir /path/to/filtered_species \
  --output-dir /path/to/new-release-assets
```

The packager verifies each input CSV hash, includes supporting metadata and terms, reads every archive member back, and writes an asset index and `SHA256SUMS.txt`. It never reruns the large extraction.

## Source, citation, and terms

**eBird Basic Dataset. Version: EBD_relSep-2026. Cornell Lab of Ornithology, Ithaca, New York. Sep 2026.**

These six-column derived datasets are supplied with the original **[eBird Terms of Use](provenance/terms_of_use.txt)**. Those terms accompany every bundle and govern use and redistribution. Retain the terms, citation and metadata with shared copies. See the original [recommended citation](provenance/recommended_citation.txt) and [EBD metadata PDF](provenance/eBird_Basic_Dataset_Metadata_v1.16.pdf).

The manifest's source fingerprint hashes sampled portions of the large source archive; it is explicitly labeled and is not a full-archive SHA-256. CSV hashes cover the entire file. Local absolute paths have been replaced with filenames in this public copy of the manifest; measurements, hashes and verification results are unchanged.
