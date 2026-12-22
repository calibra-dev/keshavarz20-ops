import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from PIL import Image
from pack_batches import plan, archive_name, package, REQUIRED, is_multipack


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"; self.source.mkdir()
        self.manifest = self.base / "manifest.json"
        self.rows = []

    def fixture(self, i, title=None, facts=None, image=True):
        name = f"محصول {i}"
        folder = self.source / name; folder.mkdir()
        data = {"dkp": str(i), "name_fa": title or name, "gallery_image_count": 2,
                "missing_fields": ["مشخصات مستقل", "عکس گالری"], "brand": "fixture"}
        if facts is not None:
            data["source_page_facts_unverified"] = facts
        (folder / "product.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        if image:
            Image.new("RGB", (4, 4), "white").save(folder / "main.jpg")
        for extra in ("gallery-01.jpg", "information.txt", "quality-report.json",
                      "seo-draft.json", "source.txt", "short-description.txt", "specifications.csv"):
            (folder / extra).write_text("extra", encoding="utf-8")
        self.rows.append({"dkp": str(i), "folder": name})
        self.manifest.write_text(json.dumps(self.rows, ensure_ascii=False), encoding="utf-8")
        return folder

    def test_2518(self):
        p = plan(2518)
        self.assertEqual(len(p), 13)
        self.assertEqual(p[-1], (2401, 2518))
        self.assertEqual(sum(b-a+1 for a,b in p), 2518)
        self.assertTrue(all(b-a+1 <= 200 for a,b in p))
        self.assertEqual(archive_name(201,400), "۲۰۱-۴۰۰.zip")

    def test_limit(self):
        with self.assertRaises(ValueError):
            plan(2518, 201)

    def test_actual_zip(self):
        for i in range(1, 202):
            self.fixture(i)
        out = self.base / "out"
        package(self.source, self.manifest, out)
        for start, end in [(1, 200), (201, 201)]:
            with ZipFile(out / archive_name(start, end)) as z:
                expected = {f"محصول {i}/{f}" for i in range(start, end + 1) for f in REQUIRED}
                self.assertEqual(set(z.namelist()), expected)
                self.assertEqual(len(z.namelist()), len(expected))
                self.assertIsNone(z.testzip())
                for i in range(start, end + 1):
                    d = json.loads(z.read(f"محصول {i}/product.json"))
                    self.assertEqual(d["gallery_image_count"], 0)
                    self.assertEqual(d["missing_fields"], ["مشخصات مستقل"])
                    self.assertEqual(d["brand"], "fixture")
                    self.assertEqual(z.read(f"محصول {i}/main.jpg"), (self.source / f"محصول {i}/main.jpg").read_bytes())

    def test_multipacks_are_removed(self):
        self.fixture(1, "روغن موتور حجم 4 لیتر")
        self.fixture(2, "روغن موتور بسته ۲ عددی", image=False)
        self.fixture(3, "مجموعه ٣ عددی", image=False)
        self.fixture(4, "کالا", {"specs": [["تعداد در بسته‌بندی", "۲ عدد"]]}, image=False)
        self.fixture(5, "محصول بسته یک عددی")
        self.fixture(6, "پک دو عددی", image=False)
        self.fixture(7, "ضدیخ 50 به 50 حجم 1.8 لیتر")
        out = self.base / "out"
        package(self.source, self.manifest, out)
        with ZipFile(out / archive_name(1, 3)) as z:
            self.assertEqual(set(z.namelist()), {f"محصول {i}/{f}" for i in (1, 5, 7) for f in REQUIRED})

    def test_duplicate_rejected(self):
        self.fixture(1)
        self.rows.append(self.rows[0])
        self.manifest.write_text(json.dumps(self.rows), encoding="utf-8")
        out = self.base / "out"
        with self.assertRaises(ValueError):
            package(self.source, self.manifest, out)
        self.assertFalse(out.exists())

    def test_missing_main_rejected(self):
        self.fixture(1, image=False)
        out = self.base / "out"
        with self.assertRaises(ValueError):
            package(self.source, self.manifest, out)
        self.assertFalse(out.exists())

    def test_invalid_main_rejected(self):
        folder = self.fixture(1)
        (folder / "main.jpg").write_bytes(b"not an image")
        out = self.base / "out"
        with self.assertRaises((ValueError, OSError)):
            package(self.source, self.manifest, out)
        self.assertFalse(out.exists())

    def test_empty_after_filter_rejected(self):
        self.fixture(1, "بسته 2 عددی", image=False)
        with self.assertRaises(ValueError):
            package(self.source, self.manifest, self.base / "out")

    def test_size_override(self):
        for i in range(1, 4):
            self.fixture(i)
        files = package(self.source, self.manifest, self.base / "out", size=2)
        self.assertEqual({p.name for p in files}, {archive_name(1,2), archive_name(3,3)})


if __name__ == "__main__":
    unittest.main()
