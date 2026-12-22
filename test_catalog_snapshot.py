import unittest
from urllib.parse import urlencode
from catalog_snapshot import BRANDS, HOST, PATH, check_robots, validate_snapshot

URL="https://"+HOST+PATH+"?"+urlencode([(f"brands[{i}]",b) for i,b in enumerate(sorted(BRANDS))])

def fixture(n):
    return {"source_url":URL,"observed_at":"2026-12-22T00:00:00Z","complete":True,"observed_total":n,
            "products":[{"rank":i,"dkp":str(i),"title":"fixture "+str(i),"url":f"https://{HOST}/product/dkp-{i}/"} for i in range(1,n+1)]}

class SnapshotTests(unittest.TestCase):
    def test_published_wildcard(self):
        r=check_robots("User-agent: *\nDisallow: *?*\nAllow: *?x-oss-process=image/*",URL)
        self.assertFalse(r["allowed"]);self.assertEqual(r["matched_rule"],"disallow: *?*")
    def test_missing_policy(self):
        self.assertFalse(check_robots("",URL)["allowed"])
    def test_fresh_range(self):
        r=validate_snapshot(fixture(2518))
        self.assertEqual(len(r["ranges"]),13);self.assertEqual(r["ranges"][0],[1,200]);self.assertEqual(r["ranges"][-1],[2401,2518])
    def test_partial(self):
        d=fixture(50);d["observed_total"]=2518
        with self.assertRaises(ValueError):validate_snapshot(d)
    def test_duplicate(self):
        d=fixture(2);d["products"][1]["dkp"]="1"
        with self.assertRaises(ValueError):validate_snapshot(d)
    def test_scope(self):
        d=fixture(2);d["source_url"]=d["source_url"].rsplit("&",1)[0]
        with self.assertRaises(ValueError):validate_snapshot(d)
    def test_rank_gap(self):
        d=fixture(2);d["products"][1]["rank"]=3
        with self.assertRaises(ValueError):validate_snapshot(d)
    def test_wrong_link(self):
        d=fixture(1);d["products"][0]["url"]="https://www.digikala.com/product/dkp-99/"
        with self.assertRaises(ValueError):validate_snapshot(d)
