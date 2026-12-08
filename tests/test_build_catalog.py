"""Runs on a clean checkout: synthetic sources only (tests/fixture.py)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE))

import build_catalog as bc  # noqa: E402
import inspect_asset as ia  # noqa: E402
from fixture import KEYS, build_source, zip_source  # noqa: E402


def tree_bytes(d: Path):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        cls.src = build_source(t / "src")
        cls.zip = zip_source(cls.src, t / "src.zip")
        cls.keys = t / "keys.json"
        cls.keys.write_text(json.dumps(KEYS), encoding="utf-8")
        cls.out = t / "out"
        cls.manifest, cls.v1 = bc.build(cls.zip, cls.out, cls.keys, None, None, quiet=True)
        cls.creatures = {c["sourceKey"]: c for c in json.loads((cls.out / "creatures.json").read_text())}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def load(self, cls_name):
        return {r["sourceKey"]: r for r in json.loads((self.out / "appearances" / f"{cls_name}.json").read_text())}

    def test_counts_and_unnamed_records_kept(self):
        s = self.manifest["stats"]
        self.assertEqual(s["appearanceCounts"], {"object": 4, "outfit": 2, "effect": 1, "missile": 1})
        objs = self.load("object")
        self.assertIsNone(objs["object:103"]["name"])  # unnamed record preserved
        self.assertEqual(s["unresolvedSpriteReferences"], 0)
        self.assertEqual(s["groupsWithSpriteCountMismatch"], 0)
        self.assertEqual(s["orphanSheetFiles"], 1)
        self.assertEqual(len(self.manifest["unknownTopLevelFields"]), 1)

    def test_group_values_and_sprite_order_preserved(self):
        o7 = self.load("outfit")["outfit:7"]
        g0, g1 = o7["frameGroups"]
        self.assertEqual((g0["spriteInfo"]["patternWidth"], g0["spriteInfo"]["layers"], g0["spriteInfo"]["phases"]), (4, 2, 1))
        self.assertEqual(g0["spriteInfo"]["spriteIds"], list(range(10, 18)))
        self.assertEqual(g1["spriteInfo"]["phases"], 2)
        self.assertEqual(len(g1["spriteInfo"]["animation"]["phases"]), 2)
        self.assertEqual(g1["spriteInfo"]["spriteIds"], list(range(18, 26)))
        self.assertEqual(g0["spriteInfo"]["boundingBoxes"][1], {"x": 1, "y": 0, "width": 32, "height": 32})
        obj = self.load("object")["object:100"]
        self.assertEqual(obj["sourceFlags"]["36"], {"1": 6, "2": 100})

    def test_creature_link_uses_outfit_not_record_id(self):
        c = self.creatures["creature:50"]
        self.assertEqual(c["recordId"], 50)
        self.assertEqual(c["association"]["target"], "outfit:7")

    def test_missing_link_is_recorded_without_substitute(self):
        c = self.creatures["creature:60"]
        self.assertEqual(c["association"]["state"], "missing")
        self.assertIsNone(c["association"]["target"])
        self.assertIn("field 4=101", c["association"]["reason"])
        self.assertIn("no substitute", c["association"]["reason"])

    def test_same_name_variants_kept_and_search_returns_all(self):
        variants = json.loads((self.out / "variants.json").read_text())["creatureNamesWithMultipleRecords"]
        self.assertEqual(variants["dup"], [51, 52])
        cat = ia.Catalog(self.out, self.keys, None)
        self.assertEqual([r for _, r in cat.search("dup")], ["creature:51", "creature:52"])
        self.assertEqual([r for _, r in cat.search("cheese")], ["object:101", "object:102"])
        self.assertEqual([r for _, r in cat.search("7")], ["outfit:7"])
        self.assertEqual(cat.search("item.sword")[0], ("assetKey", "item.sword"))

    def test_v1_scope_states(self):
        by = {e["assetKey"]: e for e in self.v1}
        self.assertEqual(by["creature.worm_thing"]["association"], "verified")
        self.assertEqual(by["creature.worm_thing"]["appearance"], "outfit:7")
        self.assertEqual(by["creature.dup"]["association"], "ambiguous")
        self.assertEqual(by["creature.cake_thing"]["association"], "missing-link")
        self.assertEqual(by["item.cheese"]["association"], "ambiguous")
        self.assertEqual(by["item.unknown_blade"]["association"], "absent")
        self.assertFalse(by["item.unknown_blade"]["identified"])
        self.assertEqual(by["tile.grass"]["association"], "n/a")

    def test_same_input_same_bytes_and_zip_equals_folder(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a", Path(t) / "b"
            bc.build(self.zip, a, self.keys, None, None, quiet=True)
            bc.build(self.src, b, self.keys, None, None, quiet=True)
            ta, tb = tree_bytes(a), tree_bytes(b)
            mf_a, mf_b = json.loads(ta.pop("manifest.json")), json.loads(tb.pop("manifest.json"))
            self.assertEqual(ta, tb)  # every catalog file identical
            self.assertEqual(mf_a["catalogVersion"], mf_b["catalogVersion"])
            self.assertEqual(ta, {k: v for k, v in tree_bytes(self.out).items() if k != "manifest.json"})

    def test_regeneration_detects_drift_of_pinned_ids(self):
        with tempfile.TemporaryDirectory() as t:
            src = build_source(Path(t) / "s", rename_sword="rusty sword", extra_object=True)
            _, v1 = bc.build(src, Path(t) / "o", self.keys, None, None, quiet=True)
            by = {e["assetKey"]: e for e in v1}
            self.assertEqual(by["item.sword"]["association"], "drift")
            self.assertIn("rusty sword", by["item.sword"]["reason"])
            keys = json.loads(json.dumps(KEYS))
            keys["keys"].append({"assetKey": "item.ghost", "kind": "item", "sourceName": "ghost", "source": "object:999999"})
            kp = Path(t) / "k.json"
            kp.write_text(json.dumps(keys))
            _, v1 = bc.build(src, Path(t) / "o2", kp, None, None, quiet=True)
            ghost = [e for e in v1 if e["assetKey"] == "item.ghost"][0]
            self.assertEqual(ghost["association"], "drift")
            self.assertIn("no longer exists", ghost["reason"])
            # unchanged records keep their pins
            self.assertEqual({e["assetKey"]: e for e in v1}["creature.worm_thing"]["association"], "verified")

    def test_source_change_is_reported(self):
        prev = {"sourcePackageSha256": "x", "keyFiles": {"assets/catalog-content.json": {"sha256": "0" * 64}, "assets.json": {"sha256": "1"}},
                "appearances": {"objects": 5}}
        r = bc.compare_previous(prev, {"assets/catalog-content.json": {"sha256": "f" * 64}}, {"object": 4}, {"spriteSheets": 2})
        self.assertFalse(r["sameContent"])
        self.assertEqual(r["keyFilesOutsideThisInput"], ["assets.json"])
        self.assertEqual(r["countsChanged"]["object"], {"before": 5, "now": 4})


if __name__ == "__main__":
    unittest.main()
