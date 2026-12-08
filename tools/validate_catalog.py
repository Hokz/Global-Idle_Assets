#!/usr/bin/env python3
"""Validate the catalog: unit tests, determinism, regression cases, ledger and game bundle.

  python tools/validate_catalog.py                      # clean checkout: unit tests + ledger only
  python tools/validate_catalog.py <source> [--idle-v1 ../idle-v1] [--report validation-report.json]

<source> is a folder, .zip or .rar holding assets/ (e.g. the LFS RubinOT.rar).
With a source it builds the catalog twice into temporary folders and requires
byte-identical output, then checks the regression cases against that output.
Exit code 0 only when every check passes.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import build_catalog as bc  # noqa: E402

KEY_RE = re.compile(r"^(creature|boss|item|tile|object|outfit|effect|ui)\.[a-z0-9_]+$")
REFERENCE_AUDIT = {  # 2026-10-03 audit, for diagnosis only
    "object": 39221, "outfit": 1375, "effect": 179, "missile": 60,
    "spriteSheets": 5334, "spriteReferences": 295960, "creatureRecords": 758, "creatureRecordsAssociated": 757,
}


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=None):
        self.items.append({"check": name, "ok": bool(ok), "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail and not ok else ""))
        return ok

    @property
    def ok(self):
        return all(i["ok"] for i in self.items)


def run_unit_tests(c: Checks):
    suite = unittest.defaultTestLoader.discover(str(REPO / "tests"), top_level_dir=str(REPO / "tests"))
    import io
    res = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(suite)
    c.add(f"unit tests ({res.testsRun})", res.wasSuccessful(),
          [str(t[0]) for t in res.failures + res.errors] or None)


def check_ledger(c: Checks, keys_path: Path):
    doc = json.loads(keys_path.read_text(encoding="utf-8"))
    keys = doc["keys"]
    names = [k["assetKey"] for k in keys]
    c.add("ledger: schema gi.asset-keys v1", doc.get("schema") == "gi.asset-keys" and doc.get("schemaVersion") == 1)
    c.add("ledger: keys are unique", len(names) == len(set(names)), sorted({n for n in names if names.count(n) > 1}) or None)
    bad = [n for n in names if not KEY_RE.match(n)]
    c.add("ledger: keys match the assetKey pattern", not bad, bad or None)
    return keys


def tree(d: Path):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def check_source(c: Checks, source: Path, keys_path: Path, idle_v1: Path | None, keep: Path | None):
    ga = idle_v1 / "assets/catalog/game-assets.json" if idle_v1 else None
    with tempfile.TemporaryDirectory() as t:
        a, b = Path(t) / "a", Path(t) / "b"
        m1, v1 = bc.build(source, a, keys_path, ga, REPO / "manifests/rubinot-2026-10-03.json", quiet=True)
        m2, _ = bc.build(source, b, keys_path, ga, REPO / "manifests/rubinot-2026-10-03.json", quiet=True)
        ta, tb = tree(a), tree(b)
        diff = sorted(k for k in set(ta) | set(tb) if ta.get(k) != tb.get(k))
        c.add("determinism: two builds from the same input are byte-identical", not diff, diff or None)
        c.add("determinism: same catalogVersion", m1["catalogVersion"] == m2["catalogVersion"],
              [m1["catalogVersion"], m2["catalogVersion"]])
        s = m1["stats"]
        ch = m1["sourceChange"]
        same_src = ch.get("sameContent")
        c.add("source: key files identical to the 2026-10-03 audit", same_src, ch)
        ref_now = {**s["appearanceCounts"], "spriteSheets": s["spriteSheets"], "spriteReferences": s["spriteReferences"],
                   "creatureRecords": s["creatureRecords"], "creatureRecordsAssociated": s["creatureRecordsAssociated"]}
        deltas = {k: {"audit": v, "now": ref_now.get(k)} for k, v in REFERENCE_AUDIT.items() if ref_now.get(k) != v}
        # counts are a diagnosis reference: they must match only when the source did not change
        c.add("counts: match the 2026-10-03 audit" + ("" if same_src else " (source changed: informative)"),
              not deltas or not same_src, deltas or None)
        c.add("sprites: 0 unresolved sprite -> sheet references", s["unresolvedSpriteReferences"] == 0, s["unresolvedSpriteReferences"])
        c.add("sprites: every group has patternW*H*D*layers*phases sprite ids", s["groupsWithSpriteCountMismatch"] == 0,
              s["groupsWithSpriteCountMismatch"])
        cre = {r["sourceKey"]: r for r in json.loads((a / "creatures.json").read_text(encoding="utf-8"))}
        for rid, look, name in ((251, 192, "carrion worm"), (391, 280, "cyclops drone")):
            r = cre.get(f"creature:{rid}", {})
            c.add(f"regression: {name} record {rid} -> outfit {look}",
                  r.get("name", "").lower() == name and r.get("association", {}).get("target") == f"outfit:{look}",
                  r.get("association"))
        idx = json.loads((a / "search-index.json").read_text(encoding="utf-8"))["byName"]
        for name in ("butterfly", "horse", "nomad"):
            hits = [h for h in idx.get(name, []) if h.startswith("creature:")]
            looks = {cre[h]["association"].get("target") for h in hits}
            c.add(f"variants: '{name}' keeps every record and search returns all ({len(hits)})", len(hits) >= 2, hits)
        cg = [r for r in cre.values() if r.get("name", "").lower() == "cake golem"]
        c.add("missing link: cake golem recorded with reason and no substitute",
              len(cg) == 1 and cg[0]["association"]["state"] == "missing" and cg[0]["association"]["target"] is None
              and "no substitute" in cg[0]["association"]["reason"], cg[0]["association"] if cg else None)
        drift = [e["assetKey"] for e in v1 if e["association"] == "drift"]
        c.add("ledger: no pinned source id drifted", not drift, drift or None)
        # broken reference detection: inject a key pinned to an id that does not exist
        keys = json.loads(keys_path.read_text(encoding="utf-8"))
        keys["keys"].append({"assetKey": "item.__probe", "kind": "item", "sourceName": "probe", "source": "object:999999999"})
        kp = Path(t) / "probe-keys.json"
        kp.write_text(json.dumps(keys), encoding="utf-8")
        _, vp = bc.build(source, Path(t) / "p", kp, ga, None, quiet=True)
        probe = [e for e in vp if e["assetKey"] == "item.__probe"][0]
        c.add("broken reference: an injected dangling source id is detected", probe["association"] == "drift", probe)
        if keep:
            keep.mkdir(parents=True, exist_ok=True)
            for rel, data in ta.items():
                (keep / rel).parent.mkdir(parents=True, exist_ok=True)
                (keep / rel).write_bytes(data)
        return m1, v1


def check_game(c: Checks, idle_v1: Path, keys):
    ga = json.loads((idle_v1 / "assets/catalog/game-assets.json").read_text(encoding="utf-8"))
    ledger = {k["assetKey"] for k in keys}
    game = set(ga["assets"])
    c.add("game bundle: every game key exists in the ledger", game <= ledger, sorted(game - ledger) or None)
    c.add("game bundle: every ledger key is in the game bundle (V1)", ledger <= game, sorted(ledger - game) or None)
    rc = idle_v1 / "tests/out/render-check.json"
    if rc.is_file():
        r = json.loads(rc.read_text(encoding="utf-8"))
        import hashlib
        h = hashlib.sha256((idle_v1 / "assets/catalog/game-assets.json").read_bytes()).hexdigest()
        c.add("render check: browser self-check passed for this game-assets.json",
              r.get("ok") and r.get("gameAssetsSha256") == h, {"ok": r.get("ok"), "stale": r.get("gameAssetsSha256") != h})
    else:
        c.add("render check: run `node tools/render-check.mjs` in idle-v1 first", False, str(rc))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, nargs="?")
    ap.add_argument("--keys", type=Path, default=REPO / "catalog/asset-keys.json")
    ap.add_argument("--idle-v1", type=Path)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--keep", type=Path, help="also write the validated catalog here")
    a = ap.parse_args(argv)
    c = Checks()
    run_unit_tests(c)
    keys = check_ledger(c, a.keys)
    manifest = None
    if a.source:
        manifest, _ = check_source(c, a.source, a.keys, a.idle_v1, a.keep)
    else:
        print("[SKIP] source checks: no source given (pass a folder, .zip or .rar)")
    if a.idle_v1:
        check_game(c, a.idle_v1, keys)
    report = {"ok": c.ok, "catalogVersion": manifest and manifest["catalogVersion"],
              "source": manifest and manifest["source"], "stats": manifest and manifest["stats"], "checks": c.items}
    if a.report:
        a.report.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n{'OK' if c.ok else 'FAILED'}: {sum(i['ok'] for i in c.items)}/{len(c.items)} checks passed")
    return 0 if c.ok else 1


if __name__ == "__main__":
    sys.exit(main())
