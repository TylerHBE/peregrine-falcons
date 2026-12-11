import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location(
    "packaging", Path(__file__).parents[1] / "scripts/package_ebird_species.py")
packaging = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packaging)


def fixture(root):
    data, docs = root / "input", root / "docs"
    data.mkdir(); (docs / "provenance").mkdir(parents=True)
    (docs / "README.md").write_text("Fixture documentation\n")
    (docs / "provenance/terms_of_use.txt").write_text("Fixture terms\n")
    manifest = {"species": {}}
    for slug in packaging.SLUGS:
        content = b"a,b\r\n1,X\r\n"
        (data / f"{slug}.csv").write_bytes(content)
        manifest["species"][slug] = {"sha256": hashlib.sha256(content).hexdigest(),
                                     "bytes": len(content), "rows": 1}
    (docs / "manifest.json").write_text(json.dumps(manifest))
    return data, docs


class PackageTests(unittest.TestCase):
    def test_bundles_retain_exact_csv_terms_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); data, docs = fixture(root)
            out = root / "out"
            assets = packaging.build(data, out, docs)
            self.assertEqual(len(assets), 5)
            for asset in assets:
                path = out / asset["name"]
                self.assertEqual(packaging.digest(path), asset["sha256"])
                with zipfile.ZipFile(path) as archive:
                    self.assertEqual(archive.read(asset["csv_file"]),
                                     (data / asset["csv_file"]).read_bytes())
                    self.assertEqual(archive.read("provenance/terms_of_use.txt"), b"Fixture terms\n")
            self.assertEqual(len((out / "SHA256SUMS.txt").read_text().splitlines()), 5)
            with self.assertRaises(FileExistsError):
                packaging.build(data, out, docs)

    def test_changed_source_csv_is_not_released(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); data, docs = fixture(root)
            (data / f"{packaging.SLUGS[0]}.csv").write_text("changed\n")
            with self.assertRaisesRegex(ValueError, "Source CSV differs"):
                packaging.build(data, root / "out", docs)
            self.assertEqual(list((root / "out").glob("*.zip")), [])


if __name__ == "__main__":
    unittest.main()
