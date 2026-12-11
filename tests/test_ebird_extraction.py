"""Small adversarial EBD fixtures; no raw archive is needed for these checks."""
import csv
from contextlib import redirect_stderr, redirect_stdout
import gzip
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "extraction", Path(__file__).parents[1] / "scripts/extract_ebird_species.py")
extraction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extraction)


def fixture():
    header = ["GLOBAL UNIQUE IDENTIFIER", "COMMENT", "SCIENTIFIC NAME",
              "OBSERVATION COUNT", "LATITUDE", "LONGITUDE", "OBSERVATION DATE", "LAST"]
    rows = [
        ['id1', 'literal "quote", comma', 'Antigone canadensis', 'X', '32.3085715', '-64.7531605', '1993-10-15', ''],
        ['id2', '', 'Antigone canadensis', '0', '0', '0', '2026-09-30', ''],
        ['id1', '', 'Antigone canadensis', 'X', '32.3085715', '-64.7531605', '1993-10-15', ''],
        ['id3', '', 'Antigone canadensis x Grus grus', '1', '1', '1', '2010-01-01', ''],
        ['id4', 'Antigone canadensis', 'Other bird', '1', '1', '1', '2010-01-01', ''],
    ]
    return ('\t'.join(header) + '\n' + '\n'.join('\t'.join(r) for r in rows) + '\n').encode()


def all_species_fixture():
    content = fixture()
    for slug, name in list(extraction.SPECIES.items())[1:]:
        content += ('\t'.join([slug, '', name, 'X', '1.0000001', '-2.5', '2000-01-01', '']) + '\n').encode()
    return content


class ExtractionTests(unittest.TestCase):
    def test_cli_publishes_all_five_only_after_validation_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'ebd.txt'
            content = all_species_fixture()
            source.write_bytes(content)
            extraction.extract(io.BytesIO(content), root,
                               {'reference': 'Antigone canadensis'}, 'python')
            reference = root / 'reference.csv'
            original_hash = extraction.sha256(reference)
            out = root / 'out'
            args = ['--source', str(source), '--reference', str(reference),
                    '--output-dir', str(out), '--accelerator', 'python']
            with redirect_stdout(io.StringIO()):
                self.assertEqual(extraction.main(args), 0)
            self.assertEqual(extraction.sha256(reference), original_hash)
            self.assertTrue((out / 'manifest.json').is_file())
            self.assertEqual(len(list(out.glob('*.csv'))), 5)
            self.assertEqual(list(out.glob('.extracting-*')), [])
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                extraction.main(args)
            self.assertEqual(extraction.sha256(reference), original_hash)

    def test_cli_mismatch_keeps_staging_and_does_not_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'ebd.txt'
            content = all_species_fixture()
            source.write_bytes(content)
            extraction.extract(io.BytesIO(content), root,
                               {'reference': 'Antigone canadensis'}, 'python')
            reference = root / 'reference.csv'
            reference.write_bytes(reference.read_bytes().replace(b'id1', b'changed_id'))
            out = root / 'out'
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                status = extraction.main(['--source', str(source), '--reference', str(reference),
                    '--output-dir', str(out), '--accelerator', 'python'])
            self.assertEqual(status, 2)
            self.assertEqual(list(out.glob('*.csv')), [])
            staged = list(out.glob('.extracting-*'))
            self.assertEqual(len(staged), 1)
            self.assertTrue((staged[0] / 'manifest.json').is_file())
            args = ['--source', str(source), '--reference', str(reference),
                    '--output-dir', str(out), '--resume-stage', str(staged[0]),
                    '--allow-reference-differences']
            with redirect_stdout(io.StringIO()):
                self.assertEqual(extraction.main(args), 0)
            report = json.loads((out / 'manifest.json').read_text())
            self.assertFalse(report['sandhill_validation']['matches'])
            self.assertTrue(report['published_with_reference_differences'])
            self.assertEqual(len(list(out.glob('*.csv'))), 5)

    def test_reuse_rejects_changed_output_and_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'ebd.txt'
            source.write_bytes(all_species_fixture())
            extraction.extract(io.BytesIO(all_species_fixture()), root,
                               {'reference': 'Antigone canadensis'}, 'python')
            reference = root / 'reference.csv'
            reference.write_bytes(reference.read_bytes().replace(b'id1', b'changed_id'))
            out = root / 'out'
            args = ['--source', str(source), '--reference', str(reference),
                    '--output-dir', str(out), '--accelerator', 'python']
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(extraction.main(args), 2)
            stage = next(out.glob('.extracting-*'))
            with (stage / 'tree_swallow.csv').open('ab') as f:
                f.write(b'tampered\n')
            with self.assertRaisesRegex(ValueError, 'Output hash changed'):
                extraction.main(args + ['--resume-stage', str(stage), '--allow-reference-differences'])
            self.assertEqual(list(out.glob('*.csv')), [])

    def test_exact_species_and_preserved_x_precision_duplicates_and_all_dates(self):
        for accelerator in ('python', 'auto'):
            with self.subTest(accelerator=accelerator), tempfile.TemporaryDirectory() as tmp:
                stats = extraction.extract(io.BytesIO(fixture()), tmp,
                    {'sandhill_crane': 'Antigone canadensis'}, accelerator)
                self.assertEqual(stats['sandhill_crane']['rows'], 3)
                self.assertEqual(stats['sandhill_crane']['X_counts'], 2)
                with (Path(tmp) / 'sandhill_crane.csv').open(newline='') as f:
                    rows = list(csv.reader(f))
                self.assertEqual(rows[0], list(extraction.COLUMNS))
                self.assertEqual(rows[1], ['id1', 'Antigone canadensis', 'X',
                                          '32.3085715', '-64.7531605', '1993-10-15'])
                self.assertEqual(rows[1], rows[3])
                self.assertEqual(rows[2][-1], '2026-09-30')

    def test_tar_gzip_and_plain_read_identically_and_no_unpack(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plain = root / 'ebd_test.txt'
            plain.write_bytes(fixture())
            gz = root / 'ebd_test.txt.gz'
            gz.write_bytes(gzip.compress(fixture()))
            tar = root / 'ebd.tar'
            with tarfile.open(tar, 'w') as archive:
                archive.add(gz, arcname='ebd_test.txt.gz')
            for path in (plain, gz, tar):
                with extraction.source_stream(path) as (stream, _, info):
                    self.assertEqual(stream.read(), fixture())
            self.assertEqual(len(list(root.iterdir())), 3)

    def test_missing_header_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'missing'):
                extraction.extract(io.BytesIO(b'SCIENTIFIC NAME\n'), tmp, {})

    def test_compare_all_fields_order_duplicates_and_numeric_formatting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = ['id1', 'Antigone canadensis', 'X', '32.300000000000000000001', '-64.0', '1993-10-15']
            row2 = ['id2', 'Antigone canadensis', '2', '0', '0', '2010-01-01']
            def write(path, rows):
                with path.open('w', newline='') as f:
                    w = csv.writer(f); w.writerow(extraction.COLUMNS); w.writerows(rows)
            a, b = root / 'a.csv', root / 'b.csv'
            write(a, [row, row2, row])
            formatted = row.copy(); formatted[4] = '-64.000'
            write(b, [formatted, row, row2])
            self.assertTrue(extraction.compare_csv(a, b, root)['matches'])
            write(b, [row, row2])
            report = extraction.compare_csv(a, b, root)
            self.assertFalse(report['matches']); self.assertEqual(report['missing_rows'], 1)
            wrong = row.copy(); wrong[3] = '32.300000000000000000002'
            write(b, [row, row2, wrong])
            report = extraction.compare_csv(a, b, root)
            self.assertEqual((report['missing_rows'], report['extra_rows']), (1, 1))


if __name__ == '__main__':
    unittest.main()
