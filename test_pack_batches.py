import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from PIL import Image
from pack_batches import plan, archive_name, package, REQUIRED, is_multipack, image_filename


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
                expected = {f"محصول {i}/{f}" for i in range(start, end + 1) for f in ("product.json", f"محصول {i}.jpg")}
                self.assertEqual(set(z.namelist()), expected)
                self.assertEqual(len(z.namelist()), len(expected))
                self.assertIsNone(z.testzip())
                for i in range(start, end + 1):
                    d = json.loads(z.read(f"محصول {i}/product.json"))
                    self.assertEqual(d["gallery_image_count"], 0)
                    self.assertEqual(d["missing_fields"], ["مشخصات مستقل"])
                    self.assertEqual(d["brand"], "fixture")
                    self.assertEqual(d["main_image_filename"], f"محصول {i}.jpg")
                    self.assertEqual(z.read(f"محصول {i}/محصول {i}.jpg"), (self.source / f"محصول {i}/main.jpg").read_bytes())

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
            expected = {"محصول 1/product.json", "محصول 1/روغن موتور حجم 4 لیتر.jpg",
                        "محصول 5/product.json", "محصول 5/محصول بسته یک عددی.jpg",
                        "محصول 7/product.json", "محصول 7/ضدیخ 50 به 50 حجم 1.8 لیتر.jpg"}
            self.assertEqual(set(z.namelist()), expected)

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



    def ranked_fixture(self, i, title=None, image=True):
        folder = self.fixture(i, title, image=image)
        data = json.loads((folder/"product.json").read_text())
        data.update(rank=i, introduction="Fixture introduction", introduction_status="source_summary",
                    specifications=[{"title":"مشخصات","rows":[{"name":"حجم","value":"1 لیتر"}]}],
                    specifications_status="source_table", specification_row_count=1,
                    source_url="https://example.test/source", nested={"source_url":"https://example.test/item", "note":"source https://example.test/other"})
        (folder/"product.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.rows[-1].update(rank=i, title=title or f"محصول {i}")
        self.manifest.write_text(json.dumps(self.rows, ensure_ascii=False), encoding="utf-8")
        return folder

    def test_ranked_boundaries_and_no_urls(self):
        for i in range(51, 255):
            self.ranked_fixture(i, "بسته 2 عددی" if i in (51, 100, 250, 252) else None,
                                image=i not in (51, 100, 250, 252))
        out = self.base/"out"
        files = package(self.source,self.manifest,out,200,51,254)
        self.assertEqual({p.name for p in files},{archive_name(51,250),archive_name(251,254)})
        for a,b,excluded in [(51,250,{51,100,250}),(251,254,{252})]:
            with ZipFile(out/archive_name(a,b)) as z:
                ranks = set()
                for n in z.namelist():
                    if n.endswith("/product.json"):
                        d=json.loads(z.read(n))
                        ranks.add(d["rank"])
                        self.assertNotIn("https://",json.dumps(d))
                        self.assertNotIn("source_url",d)
                        self.assertEqual(d["specification_row_count"],1)
                        self.assertEqual(d["main_image_filename"],f"محصول {d['rank']}.jpg")
                        self.assertIn(n.rsplit("/",1)[0]+"/"+d["main_image_filename"],z.namelist())
                self.assertEqual(ranks,set(range(a,b+1))-excluded)
                self.assertEqual(len(z.namelist()),2*len(ranks))

    def test_filename_exact_title_and_safe_characters(self):
        title = "روغن موتور بهران 25W SL"
        self.assertEqual(image_filename(title), title + ".jpg")
        self.assertEqual(image_filename("فیلتر FW68/80"), "فیلتر FW68-80.jpg")
        self.assertEqual(image_filename("CON"), "_CON.jpg")
        long_name = image_filename("روغن " * 200)
        self.assertLessEqual(len(long_name.encode("utf-8")), 255)
        self.assertTrue(long_name.endswith(".jpg"))
        self.fixture(1, title)
        out = self.base / "out"
        package(self.source,self.manifest,out)
        with ZipFile(out / archive_name(1,1)) as z:
            self.assertEqual(set(z.namelist()), {"محصول 1/product.json","محصول 1/"+title+".jpg"})
            d = json.loads(z.read("محصول 1/product.json"))
            self.assertEqual(d["main_image_filename"], title+".jpg")
            self.assertEqual(d["name_fa"], title)
            self.assertEqual(z.read("محصول 1/"+title+".jpg"),(self.source/"محصول 1"/"main.jpg").read_bytes())

    def test_ranked_gap_is_rejected(self):
        self.ranked_fixture(51)
        self.ranked_fixture(53)
        with self.assertRaises(ValueError):
            package(self.source,self.manifest,self.base/"out",200,51,53)
        self.assertFalse((self.base/"out").exists())

    def test_ranked_missing_details_rejected(self):
        folder=self.ranked_fixture(51)
        d=json.loads((folder/"product.json").read_text())
        del d["specifications"]
        (folder/"product.json").write_text(json.dumps(d),encoding="utf-8")
        with self.assertRaises(ValueError):
            package(self.source,self.manifest,self.base/"out",200,51,51)
        self.assertFalse((self.base/"out").exists())


if __name__ == "__main__":
    unittest.main()
