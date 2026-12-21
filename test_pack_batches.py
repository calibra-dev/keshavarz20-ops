import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pack_batches import plan, archive_name, package, REQUIRED

class BatchTests(unittest.TestCase):
    def test_2518(self):
        p=plan(2518)
        self.assertEqual(len(p),13)
        self.assertEqual(p[-1],(2401,2518))
        self.assertEqual(sum(b-a+1 for a,b in p),2518)
        self.assertTrue(all(b-a+1<=200 for a,b in p))
        self.assertEqual(archive_name(201,400),"۲۰۱-۴۰۰.zip")
    def test_limit(self):
        with self.assertRaises(ValueError): plan(2518,201)
    def test_actual_zip(self):
        with TemporaryDirectory() as d:
            base=Path(d); source=base/"source"; source.mkdir()
            rows=[]
            for i in range(1,202):
                name=f"محصول {i}"
                folder=source/name; folder.mkdir()
                rows.append({"dkp":str(i),"folder":name})
                for field in REQUIRED:
                    (folder/field).write_text(json.dumps({"dkp":str(i),"name":name},ensure_ascii=False) if field=="product.json" else "test fixture",encoding="utf-8")
            manifest=base/"manifest.json"
            manifest.write_text(json.dumps(rows,ensure_ascii=False),encoding="utf-8")
            out=base/"out"
            package(source,manifest,out)
            for start,end in [(1,200),(201,201)]:
                with ZipFile(out/archive_name(start,end)) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(len(json.loads(z.read("manifest.json"))),end-start+1)
            rows.append(rows[0]); manifest.write_text(json.dumps(rows),encoding="utf-8")
            with self.assertRaises(ValueError): package(source,manifest,base/"duplicate")
            self.assertFalse((base/"duplicate").exists())

if __name__=="__main__": unittest.main()
