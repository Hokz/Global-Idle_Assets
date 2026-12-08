#!/usr/bin/env python3
"""Assets Editor core, as a command line tool.

  search  <query> [--class object|outfit|effect|missile|creature|boss]
          name (exact, case-insensitive), "class:id", a bare id, or an assetKey.
          An ambiguous query prints every match.
  show    <ref> [--json]
          identity, same-name variants, frame groups (dimensions, layers,
          phases, sprite ids in source order, bounding data), sheets, linked
          assetKeys, visual status and pending items.
  preview <assetKey> [--variant V] [--scale 4] --out file.png
          draws the game visual (licensed or original packs from idle-v1 only)
          at native size and scaled, pixelated, over a checkerboard so
          transparency is visible. Client sprites are never decoded.

Common options: --catalog indexes/generated  --keys catalog/asset-keys.json
                --idle-v1 ../idle-v1
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pngio import read_png, write_png  # noqa: E402

CLASSES = ("object", "outfit", "effect", "missile")


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower().replace("_", " "))


class Catalog:
    def __init__(self, cat_dir: Path, keys_path: Path | None, idle_v1: Path | None):
        self.dir = cat_dir
        self.manifest = json.loads((cat_dir / "manifest.json").read_text(encoding="utf-8"))
        self.records = {}
        for c in CLASSES:
            for r in json.loads((cat_dir / "appearances" / f"{c}.json").read_text(encoding="utf-8")):
                self.records[r["sourceKey"]] = r
        for r in json.loads((cat_dir / "creatures.json").read_text(encoding="utf-8")):
            self.records[r["sourceKey"]] = r
        self.sheets = json.loads((cat_dir / "sheets.json").read_text(encoding="utf-8"))
        self.by_name = json.loads((cat_dir / "search-index.json").read_text(encoding="utf-8"))["byName"]
        self.keys = {}
        if keys_path and keys_path.is_file():
            for k in json.loads(keys_path.read_text(encoding="utf-8"))["keys"]:
                self.keys[k["assetKey"]] = k
        self.game = None
        self.idle_v1 = idle_v1
        if idle_v1:
            ga = idle_v1 / "assets" / "catalog" / "game-assets.json"
            if ga.is_file():
                self.game = json.loads(ga.read_text(encoding="utf-8"))

    # ------------------------------------------------------------ search
    def search(self, q: str, cls: str | None = None):
        q = q.strip()
        hits = []
        if q in self.keys:
            hits.append(("assetKey", q))
        m = re.fullmatch(r"([a-z]+):(\d+)", q)
        if m and q in self.records:
            hits.append(("sourceKey", q))
        if q.isdigit():
            for c in (*CLASSES, "creature", "boss"):
                if f"{c}:{q}" in self.records:
                    hits.append(("id", f"{c}:{q}"))
        for sk in self.by_name.get(norm(q), []):
            hits.append(("name", sk))
        if cls:
            hits = [h for h in hits if h[0] == "assetKey" or h[1].split(":")[0] == cls]
        seen, out = set(), []
        for h in hits:
            if h[1] not in seen:
                seen.add(h[1])
                out.append(h)
        return out

    def asset_keys_for(self, source_key):
        return sorted(k for k, v in self.keys.items() if v.get("source") == source_key)

    # ------------------------------------------------------------ show
    def describe(self, ref: str):
        if ref in self.keys:
            k = self.keys[ref]
            d = {"assetKey": ref, "ledger": k, "game": self._game_entry(ref)}
            if k.get("source") and k["source"] in self.records:
                d["source"] = self.describe(k["source"])
            pend = []
            if not k.get("source"):
                pend.append("association: no pinned source id")
            if not d["game"] or d["game"].get("visualStatus") == "pending":
                pend.append("visual: pending" + (f" ({d['game'].get('pendingReason')})" if d["game"] else " (not in game bundle)"))
            world = (d["game"] or {}).get("world") or {}
            unknown = sorted(f for f, v in world.items() if f != "rulesSource" and v == "unknown")
            if unknown:
                pend.append("world rules unknown (no approved source): " + ", ".join(unknown))
            d["pending"] = pend
            return d
        r = self.records.get(ref)
        if r is None:
            raise KeyError(ref)
        d = {"sourceKey": ref, "class": r["class"], "name": r.get("name"),
             "assetKeys": self.asset_keys_for(ref)}
        same = [sk for sk in self.by_name.get(norm(r.get("name")), []) if sk != ref and sk.split(":")[0] == ref.split(":")[0]]
        d["sameNameVariants"] = same
        if r["class"] in ("creature", "boss"):
            d["recordId"] = r["recordId"]
            d["outfit"] = r["outfit"]
            d["association"] = r["association"]
            tgt = r["association"].get("target")
            if tgt:
                d["appearance"] = self.describe(tgt)
            return d
        d["appearanceId"] = r["appearanceId"]
        groups = []
        for g in r["frameGroups"]:
            si = g["spriteInfo"] or {}
            groups.append({
                "index": g["index"], "sourceCategory": g["sourceCategory"], "frameGroupId": g["frameGroupId"],
                "pattern": {"width": si.get("patternWidth"), "height": si.get("patternHeight"), "depth": si.get("patternDepth")},
                "layers": si.get("layers"), "phases": si.get("phases"),
                "spriteCount": len(si.get("spriteIds", [])),
                "spriteCountMatchesDimensions": si.get("spriteCountMatchesDimensions"),
                "spriteIds": si.get("spriteIds"),
                "boundingSquare": si.get("boundingSquare"), "boundingBoxes": si.get("boundingBoxes"),
                "animation": si.get("animation"),
                "sheets": [{k: self.sheets[i][k] for k in ("file", "spriteType", "firstSpriteId", "lastSpriteId", "present")}
                           for i in si.get("sheetIndexes", [])],
            })
        d["frameGroups"] = groups
        d["sourceFlags"] = r.get("sourceFlags")
        d["pending"] = ["visual: client art is reference only; a game visual needs an assetKey with an original/licensed sprite"] \
            if not d["assetKeys"] else []
        return d

    def _game_entry(self, key):
        if not self.game:
            return None
        return self.game["assets"].get(key)

    # ------------------------------------------------------------ preview
    def preview(self, key, variant, scale, out: Path, checker=8):
        if not self.game:
            raise SystemExit("preview needs --idle-v1 pointing at an idle-v1 checkout")
        e = self.game["assets"].get(key)
        if e is None:
            raise SystemExit(f"{key}: not in the game bundle")
        vis = e.get("visual")
        if variant:
            v = (e.get("variants") or {}).get(variant)
            if v is None:
                raise SystemExit(f"{key}#{variant}: variant not found")
            vis = v.get("visual")
        if not vis:
            raise SystemExit(f"{key}: visual pending ({e.get('pendingReason')})")
        pack = self.game["packs"][vis["pack"]]
        ga_dir = self.idle_v1 / "assets" / "catalog"
        man_path = (ga_dir / pack["manifest"]).resolve()
        man = json.loads(man_path.read_text(encoding="utf-8"))
        sp = man["sprites"][vis["sprite"]]
        png = (man_path.parent / sp["file"]).resolve()
        if self.idle_v1.resolve() not in png.parents:
            raise SystemExit("refusing to read art outside idle-v1 packs")
        w, h, px = read_png(png.read_bytes())
        fw, fh, frames = sp["width"], sp["height"], sp.get("frames", 1)
        assert (w, h) == (fw * frames, fh), f"{png.name}: {w}x{h} != {fw * frames}x{fh}"
        pad = 4
        W = pad + w + pad + w * scale + pad
        H = pad + max(h, h * scale) + pad
        img = bytearray(W * H * 4)
        for y in range(H):
            for x in range(W):
                c = 0x9a if ((x // checker) + (y // checker)) % 2 else 0x6a
                img[(y * W + x) * 4:(y * W + x) * 4 + 4] = bytes((c, c, c, 255))

        def put(dx, dy, s):
            for y in range(h * s):
                for x in range(w * s):
                    o = ((y // s) * w + (x // s)) * 4
                    a = px[o + 3]
                    if not a:
                        continue
                    d = ((dy + y) * W + dx + x) * 4
                    for c in range(3):
                        img[d + c] = (px[o + c] * a + img[d + c] * (255 - a)) // 255
        put(pad, pad, 1)
        put(pad + w + pad, pad, scale)
        out.write_bytes(write_png(W, H, bytes(img)))
        transparent = sum(1 for i in range(3, len(px), 4) if px[i] == 0)
        return {"assetKey": key, "variant": variant, "pack": vis["pack"], "license": pack["provenance"]["license"],
                "file": str(png.relative_to(self.idle_v1.resolve())).replace("\\", "/"),
                "native": {"width": fw, "height": fh, "frames": frames}, "scale": scale,
                "transparentPixels": transparent, "out": str(out)}


def summarize(d, indent=""):
    lines = []
    if "assetKey" in d and "ledger" in d:
        k = d["ledger"]
        g = d.get("game") or {}
        lines += [f"{indent}assetKey   {d['assetKey']}  ({k['kind']})",
                  f"{indent}source     {k.get('source') or '-'}  name={k.get('sourceName')!r}",
                  f"{indent}visual     {g.get('visualStatus', 'not in game bundle')}"
                  + (f"  {g['visual']['pack']}/{g['visual']['sprite']}" if g.get("visual") else ""),
                  ]
        if g.get("variants"):
            lines.append(f"{indent}variants   {', '.join(g['variants'])}")
        for p in d.get("pending", []):
            lines.append(f"{indent}PENDING    {p}")
        if "source" in d:
            lines.append(f"{indent}-- source record")
            lines += summarize(d["source"], indent + "  ")
        return lines
    lines.append(f"{indent}{d['sourceKey']}  name={d.get('name')!r}  assetKeys={d.get('assetKeys') or '-'}")
    if d.get("sameNameVariants"):
        lines.append(f"{indent}same name  {', '.join(d['sameNameVariants'])}  (select by id)")
    if "association" in d:
        a = d["association"]
        lines.append(f"{indent}recordId {d['recordId']}  outfit.lookType={(d.get('outfit') or {}).get('lookType')}  association={a['state']}"
                     + (f" -> {a['target']}" if a.get("target") else f"  ({a.get('reason')})"))
        if "appearance" in d:
            lines += summarize(d["appearance"], indent + "  ")
        return lines
    for g in d.get("frameGroups", []):
        p = g["pattern"]
        ids = g["spriteIds"] or []
        lines.append(f"{indent}group {g['index']} category={g['sourceCategory']} id={g['frameGroupId']} "
                     f"pattern={p['width']}x{p['height']}x{p['depth']} layers={g['layers']} phases={g['phases']} "
                     f"sprites={g['spriteCount']} (dims ok={g['spriteCountMatchesDimensions']}) "
                     f"boundingSquare={g['boundingSquare']} boxes={len(g['boundingBoxes'] or [])}")
        lines.append(f"{indent}  spriteIds[0:8] {ids[:8]}{' ...' if len(ids) > 8 else ''}")
        for s in g["sheets"][:3]:
            lines.append(f"{indent}  sheet {s['file'][:40]}… type={s['spriteType']} ids {s['firstSpriteId']}-{s['lastSpriteId']}")
    for p in d.get("pending", []):
        lines.append(f"{indent}PENDING    {p}")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["search", "show", "preview"])
    ap.add_argument("query")
    ap.add_argument("--class", dest="cls")
    ap.add_argument("--variant")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--out", type=Path, default=Path("preview.png"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--catalog", type=Path, default=Path("indexes/generated"))
    ap.add_argument("--keys", type=Path, default=Path("catalog/asset-keys.json"))
    ap.add_argument("--idle-v1", type=Path, default=None)
    a = ap.parse_args(argv)
    cat = Catalog(a.catalog, a.keys, a.idle_v1)
    if a.cmd == "search":
        hits = cat.search(a.query, a.cls)
        if a.json:
            print(json.dumps([{"matchedBy": m, "ref": r} for m, r in hits], indent=1))
        else:
            if not hits:
                print("no match")
            for m, r in hits:
                rec = cat.records.get(r, {})
                print(f"{r:24} by {m:9} name={rec.get('name')!r}")
            if len(hits) > 1:
                print(f"{len(hits)} matches: ambiguous, select one by id")
        return 0 if hits else 1
    if a.cmd == "show":
        hits = cat.search(a.query, a.cls)
        if len(hits) != 1:
            for m, r in hits:
                print(f"{r:24} by {m}")
            print("no match" if not hits else f"{len(hits)} matches: ambiguous, pass one of the refs above")
            return 1
        d = cat.describe(hits[0][1])
        print(json.dumps(d, indent=1, ensure_ascii=False) if a.json else "\n".join(summarize(d)))
        return 0
    if a.cmd == "preview":
        info = cat.preview(a.query, a.variant, a.scale, a.out)
        print(json.dumps(info, indent=1))
        return 0


if __name__ == "__main__":
    sys.exit(main())
