#!/usr/bin/env python3
"""Build Global Idle's searchable reference catalog from a client asset tree.

Input is development-reference material (a folder, a .zip or a .rar that holds
`assets/`). Output is metadata only: no pixels are decoded and no client image
is copied. Unknown source fields are preserved, never guessed into gameplay
semantics. The output is deterministic: same input bytes -> same output bytes.

Usage:
  python tools/build_catalog.py <source> [--out indexes/generated]
      [--keys catalog/asset-keys.json] [--game-assets ../idle-v1/assets/catalog/game-assets.json]
      [--v1-out catalog]

Legacy outputs of the 2026-10-03 pass (appearances.json, sprite-sheets.json,
minimap-sectors.json, source-files.json, summary.json) are still written.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

GENERATOR = "gi-build-catalog"
GENERATOR_VERSION = "2.0.0"
SCHEMA_ID = "gi.catalog"
SCHEMA_VERSION = 2  # 1 = 2026-10-03 summary-only pass

KIND = {1: "object", 2: "outfit", 3: "effect", 4: "missile"}
CLASSES = ("object", "outfit", "effect", "missile")

# ---------------------------------------------------------------- wire format


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def read_varint(data: bytes, i: int):
    v = s = 0
    while True:
        b = data[i]
        i += 1
        v |= (b & 127) << s
        if b < 128:
            return v, i
        s += 7
        if s > 70:
            raise ValueError("invalid varint")


def wire_fields(data: bytes):
    i = 0
    while i < len(data):
        key, i = read_varint(data, i)
        field = key >> 3
        wt = key & 7
        if wt == 0:
            value, i = read_varint(data, i)
        elif wt == 1:
            value = data[i : i + 8]
            i += 8
        elif wt == 2:
            n, i = read_varint(data, i)
            value = data[i : i + n]
            if len(value) != n:
                raise ValueError("truncated length-delimited field")
            i += n
        elif wt == 5:
            value = data[i : i + 4]
            i += 4
        else:
            raise ValueError(f"unsupported wire type {wt} at field {field}")
        yield field, wt, value


def one_varint(fields, num, default=None):
    for f, w, v in fields:
        if f == num and w == 0:
            return v
    return default


def generic_decode(blob: bytes, depth: int = 0):
    """Lossless-enough view of an unknown message: varints as ints, nested
    messages as dicts when they parse cleanly, other bytes as hex.
    Repeated fields become lists. Keys are field numbers as strings."""
    try:
        fields = list(wire_fields(blob))
    except (ValueError, IndexError):
        return {"hex": blob.hex()}
    out: dict = {}
    for f, w, v in fields:
        if w == 0:
            val = v
        elif w == 2:
            val = None
            if depth < 4 and v:
                try:
                    list(wire_fields(v))
                    val = generic_decode(v, depth + 1)
                except (ValueError, IndexError):
                    val = None
            if val is None:
                try:
                    txt = v.decode("utf-8")
                    val = {"utf8": txt} if txt.isprintable() else {"hex": v.hex()}
                except UnicodeDecodeError:
                    val = {"hex": v.hex()}
        else:
            val = {"hex": v.hex(), "wireType": w}
        k = str(f)
        if k in out:
            if not isinstance(out[k], list) or not out.get("__rep_" + k):
                out[k] = [out[k]]
                out["__rep_" + k] = True
            out[k].append(val)
        else:
            out[k] = val
    return {k: v for k, v in out.items() if not k.startswith("__rep_")}


# ---------------------------------------------------------------- source input


class Source:
    """A client asset tree, from a folder, a .zip or a .rar (extracted with
    bsdtar/tar/7z to a temporary folder). `root` holds `assets/`."""

    def __init__(self, path: Path):
        self.path = path.resolve()
        self._tmp = None
        self.package = None
        if self.path.is_dir():
            self.root = self._find_root(self.path)
        elif self.path.suffix.lower() == ".zip":
            self.package = self._package_info()
            self._tmp = tempfile.mkdtemp(prefix="gi-src-")
            with zipfile.ZipFile(self.path) as z:
                for info in z.infolist():
                    name = info.filename
                    if name.startswith("/") or ".." in Path(name).parts:
                        raise ValueError(f"unsafe path in zip: {name}")
                z.extractall(self._tmp)
            self.root = self._find_root(Path(self._tmp))
        elif self.path.suffix.lower() == ".rar":
            self.package = self._package_info()
            self._tmp = tempfile.mkdtemp(prefix="gi-src-")
            self._extract_rar(Path(self._tmp))
            self.root = self._find_root(Path(self._tmp))
        else:
            raise ValueError(f"unsupported source: {path}")

    def _package_info(self):
        return {"file": self.path.name, "bytes": self.path.stat().st_size, "sha256": sha256(self.path)}

    def _extract_rar(self, dest: Path):
        tries = [["bsdtar", "-xf", str(self.path), "-C", str(dest)],
                 ["tar", "-xf", str(self.path), "-C", str(dest)],
                 ["7z", "x", "-y", f"-o{dest}", str(self.path)],
                 ["unar", "-q", "-f", "-o", str(dest), str(self.path)]]
        for cmd in tries:
            if shutil.which(cmd[0]) is None:
                continue
            r = subprocess.run(cmd, capture_output=True)
            if r.returncode == 0 and any(dest.rglob("catalog-content.json")):
                return
        raise RuntimeError("could not extract .rar: install bsdtar (Windows: tar.exe), 7z or unar")

    @staticmethod
    def _find_root(base: Path) -> Path:
        if (base / "assets" / "catalog-content.json").is_file():
            return base
        hits = sorted(p.parent.parent for p in base.rglob("assets/catalog-content.json"))
        if not hits:
            raise FileNotFoundError(f"no assets/catalog-content.json under {base}")
        return hits[0]

    def close(self):
        if self._tmp:
            shutil.rmtree(self._tmp, ignore_errors=True)


# ---------------------------------------------------------------- parsers


def parse_catalog_content(path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    sprite = [r for r in rows if r.get("type") == "sprite"]
    sprite.sort(key=lambda r: int(r["firstspriteid"]))
    starts = [int(r["firstspriteid"]) for r in sprite]
    return rows, sprite, starts


def sheet_index_for(sprite_id: int, sprite, starts):
    j = bisect.bisect_right(starts, sprite_id) - 1
    if j < 0 or sprite_id > int(sprite[j]["lastspriteid"]):
        return None
    return j


def sheet_for(sprite_id: int, sprite, starts):  # kept for the v1 API
    j = sheet_index_for(sprite_id, sprite, starts)
    if j is None:
        return None
    r = sprite[j]
    return {"file": r["file"], "spriteType": r.get("spritetype"), "firstSpriteId": r["firstspriteid"],
            "lastSpriteId": r["lastspriteid"], "area": r.get("area")}


KNOWN_SPRITE_INFO = {1, 2, 3, 4, 5, 6, 7, 8, 9}
KNOWN_ANIMATION = {1, 2, 3, 4, 5, 6}


def parse_animation(blob: bytes):
    fs = list(wire_fields(blob))
    phases = []
    unknown = {}
    for f, w, v in fs:
        if f == 6 and w == 2:
            pf = list(wire_fields(v))
            phases.append({"durationMin": one_varint(pf, 1), "durationMax": one_varint(pf, 2)})
        elif f not in KNOWN_ANIMATION:
            unknown[str(f)] = v if w == 0 else v.hex()
    rec = {
        "defaultStartPhase": one_varint(fs, 1),
        "synchronized": one_varint(fs, 2),
        "randomStartPhase": one_varint(fs, 3),
        "loopType": one_varint(fs, 4),
        "loopCount": one_varint(fs, 5),
        "phases": phases,
    }
    if unknown:
        rec["unknownFields"] = unknown
    return rec


def parse_sprite_info(blob: bytes, sprite, starts, unresolved: list):
    fs = list(wire_fields(blob))
    first = lambda n: next((v for f, w, v in fs if f == n and w == 0), None)
    ids = [v for f, w, v in fs if f == 5 and w == 0]
    anim = None
    for f, w, v in fs:
        if f == 6 and w == 2:
            anim = parse_animation(v)
    boxes = []
    for f, w, v in fs:
        if f == 9 and w == 2:
            bf = list(wire_fields(v))
            boxes.append({"x": one_varint(bf, 1), "y": one_varint(bf, 2),
                          "width": one_varint(bf, 3), "height": one_varint(bf, 4)})
    pw, ph, pd, ly = (first(1), first(2), first(3), first(4))
    phases = len(anim["phases"]) if anim and anim["phases"] else 1
    expected = (pw or 1) * (ph or 1) * (pd or 1) * (ly or 1) * phases
    sheets = []
    for sid in ids:
        j = sheet_index_for(sid, sprite, starts)
        if j is None:
            unresolved.append(sid)
        sheets.append(j)
    unknown = {str(f): (v if w == 0 else v.hex()) for f, w, v in fs if f not in KNOWN_SPRITE_INFO}
    rec = {
        "patternWidth": pw,
        "patternHeight": ph,
        "patternDepth": pd,
        "layers": ly,
        "phases": phases,
        "spriteIds": ids,
        "spriteCountMatchesDimensions": expected == len(ids),
        "boundingSquare": first(7),
        "isOpaque": first(8),
        "boundingBoxes": boxes,
        "animation": anim,
        "sheetIndexes": sorted({j for j in sheets if j is not None}),
    }
    if unknown:
        rec["unknownFields"] = unknown
    return rec


def parse_appearances(path: Path, sprite, starts):
    data = path.read_bytes()
    out = {c: [] for c in CLASSES}
    unknown_top = []
    unresolved: list = []
    for tf, tw, msg in wire_fields(data):
        if tf not in KIND or tw != 2:
            unknown_top.append({"field": tf, "wireType": tw,
                                "bytes": len(msg) if isinstance(msg, (bytes, bytearray)) else None,
                                "sha256": sha256_bytes(msg) if isinstance(msg, (bytes, bytearray)) else None,
                                "value": msg if tw == 0 else None})
            continue
        af = list(wire_fields(msg))
        aid = one_varint(af, 1)
        name = None
        for f, w, v in af:
            if f == 4 and w == 2:
                try:
                    name = v.decode("utf-8")
                except UnicodeDecodeError:
                    name = None
                break
        groups = []
        for f, w, g in af:
            if f != 2 or w != 2:
                continue
            gf = list(wire_fields(g))
            info = None
            for sf, sw, sv in gf:
                if sf == 3 and sw == 2:
                    info = parse_sprite_info(sv, sprite, starts, unresolved)
                    break
            grp = {"index": len(groups), "sourceCategory": one_varint(gf, 1),
                   "frameGroupId": one_varint(gf, 2), "spriteInfo": info}
            groups.append(grp)
        flags = None
        for f, w, v in af:
            if f == 3 and w == 2:
                flags = generic_decode(v)
        unknown = {str(f): (v if w == 0 else {"hex": v.hex()}) for f, w, v in af if f not in (1, 2, 3, 4)}
        rec = {
            "sourceKey": f"{KIND[tf]}:{aid}",
            "class": KIND[tf],
            "appearanceId": aid,
            "name": name,
            "frameGroups": groups,
            "sourceFlags": flags,
        }
        if unknown:
            rec["unknownFields"] = unknown
        out[KIND[tf]].append(rec)
    for c in CLASSES:
        out[c].sort(key=lambda r: r["appearanceId"])
    return out, unknown_top, unresolved


def _decode_outfit(blob: bytes):
    of = list(wire_fields(blob))
    colors = None
    for f, w, v in of:
        if f == 2 and w == 2:
            cf = list(wire_fields(v))
            colors = {"head": one_varint(cf, 1), "body": one_varint(cf, 2),
                      "legs": one_varint(cf, 3), "feet": one_varint(cf, 4)}
    rec = {"lookType": one_varint(of, 1), "colors": colors, "addons": one_varint(of, 3)}
    extra = {str(f): (v if w == 0 else {"hex": v.hex()}) for f, w, v in of if f not in (1, 2, 3)}
    if extra:
        rec["unknownFields"] = extra
    return rec


def parse_staticdata(path: Path, appearance_index: dict):
    """Creature records (field 1) and boss records (field 4). The record id is
    the creature id; the outfit link (outfit.lookType) points to an outfit
    appearanceId. They are different numbers."""
    creatures = []
    for tf, tw, msg in wire_fields(path.read_bytes()):
        if tf not in (1, 4) or tw != 2:
            continue
        fs = list(wire_fields(msg))
        rid = one_varint(fs, 1)
        name = next((v.decode("utf-8") for f, w, v in fs if f == 2 and w == 2), None)
        outfit_blob = next((v for f, w, v in fs if f == 3 and w == 2), None)
        outfit = _decode_outfit(outfit_blob) if outfit_blob is not None else None
        extra = {str(f): (v if w == 0 else {"hex": v.hex()}) for f, w, v in fs if f not in (1, 2, 3)}
        look = outfit.get("lookType") if outfit else None
        if look is not None and f"outfit:{look}" in appearance_index:
            assoc = {"state": "verified", "target": f"outfit:{look}",
                     "evidence": "staticdata creature.outfit.lookType -> outfit appearanceId (exists)"}
        elif look is not None:
            assoc = {"state": "missing", "target": None,
                     "reason": f"outfit.lookType={look} has no outfit appearance in this source"}
        else:
            other = (outfit or {}).get("unknownFields", {})
            reason = "the outfit message has no lookType (field 1)"
            if other:
                parts = []
                for k, v in sorted(other.items()):
                    hint = ""
                    if isinstance(v, int) and f"object:{v}" in appearance_index:
                        nm = appearance_index[f"object:{v}"].get("name")
                        hint = f" (an object appearance {v} exists" + (f", named '{nm}'" if nm else "") + ")"
                    parts.append(f"field {k}={v}{hint}")
                reason += "; it carries only " + ", ".join(parts) + \
                    ". The meaning of that field is not verified, so no substitute is chosen."
            assoc = {"state": "missing", "target": None, "reason": reason}
        rec = {
            "sourceKey": f"{'creature' if tf == 1 else 'boss'}:{rid}",
            "class": "creature" if tf == 1 else "boss",
            "recordId": rid,
            "name": name,
            "outfit": outfit,
            "association": assoc,
        }
        if extra:
            rec["unknownFields"] = extra
        creatures.append(rec)
    creatures.sort(key=lambda r: (r["class"], r["recordId"]))
    return creatures


MM = re.compile(r"Minimap_(Color|WaypointCost)_(-?\d+)_(-?\d+)_(-?\d+)\.png$", re.I)


def minimap_index(root: Path):
    out = []
    for p in sorted((root / "minimap").glob("*.png")):
        m = MM.match(p.name)
        if m:
            out.append({"kind": m.group(1), "x": int(m.group(2)), "y": int(m.group(3)),
                        "z": int(m.group(4)), "file": p.name})
    return out


# ---------------------------------------------------------------- search


def norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower().replace("_", " "))


def build_search_index(appearances, creatures, keys):
    by_name = defaultdict(list)
    for c in CLASSES:
        for r in appearances[c]:
            if r["name"]:
                by_name[norm(r["name"])].append(r["sourceKey"])
    for r in creatures:
        if r["name"]:
            by_name[norm(r["name"])].append(r["sourceKey"])
    return {"byName": {k: sorted(v, key=sort_source_key) for k, v in sorted(by_name.items())}}


def sort_source_key(k: str):
    cls, _, n = k.partition(":")
    return (cls, int(n) if n.isdigit() else 0)


# ---------------------------------------------------------------- output


def dump(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def dump_pretty(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write(out: Path, rel: str, data: bytes, files: dict):
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    files[rel] = {"bytes": len(data), "sha256": sha256_bytes(data)}


def source_inventory(root: Path):
    """Inventory of every source file except characterdata/ (player-local state,
    excluded from cataloguing; only counted). Returns (inventory, hashes)."""
    inv = []
    tree_all = hashlib.sha256()
    tree_assets = hashlib.sha256()
    skipped = 0
    for p in sorted((x for x in root.rglob("*") if x.is_file()), key=lambda x: x.relative_to(root).as_posix()):
        rel = p.relative_to(root).as_posix()
        if rel.startswith("characterdata/"):
            skipped += 1
            continue
        h = sha256(p)
        inv.append({"path": rel, "bytes": p.stat().st_size, "sha256": h})
        line = f"{rel}\0{h}\n".encode()
        tree_all.update(line)
        if rel.startswith("assets/"):
            tree_assets.update(line)
    return inv, {"assetsTreeSha256": tree_assets.hexdigest(), "fullTreeSha256": tree_all.hexdigest(),
                 "characterdataFilesSkipped": skipped}


def build(source_path: Path, out: Path, keys_path: Path | None = None, game_assets_path: Path | None = None,
          previous_manifest: Path | None = None, quiet: bool = False, render_check: Path | None = None):
    src = Source(source_path)
    try:
        return _build(src, out, keys_path, game_assets_path, previous_manifest, quiet, render_check)
    finally:
        src.close()


def _build(src: Source, out: Path, keys_path, game_assets_path, previous_manifest, quiet, render_check=None):
    root = src.root
    assets = root / "assets"
    cat_path = assets / "catalog-content.json"
    rows, sprite, starts = parse_catalog_content(cat_path)
    by_type = {r["type"]: r["file"] for r in rows if r.get("type") != "sprite"}
    app_path = assets / by_type["appearances"]
    static_path = assets / by_type["staticdata"] if "staticdata" in by_type else None

    appearances, unknown_top, unresolved = parse_appearances(app_path, sprite, starts)
    index = {r["sourceKey"]: r for c in CLASSES for r in appearances[c]}
    creatures = parse_staticdata(static_path, index) if static_path and static_path.is_file() else []

    inv, trees = source_inventory(root)
    inv_by_path = {r["path"]: r for r in inv}

    sheets = []
    for i, r in enumerate(sprite):
        rel = f"assets/{r['file']}"
        present = inv_by_path.get(rel)
        sheets.append({"index": i, "file": r["file"], "spriteType": r.get("spritetype"),
                       "firstSpriteId": int(r["firstspriteid"]), "lastSpriteId": int(r["lastspriteid"]),
                       "area": r.get("area"), "present": present is not None,
                       "sha256": present["sha256"] if present else None})
    referenced = {f"assets/{r['file']}" for r in rows}
    orphan_sheet_files = sorted(p for p in inv_by_path if p.startswith("assets/sprites-") and p not in referenced)

    keys = json.loads(keys_path.read_text(encoding="utf-8"))["keys"] if keys_path and keys_path.is_file() else []

    counts = {c: len(appearances[c]) for c in CLASSES}
    group_count = sum(len(r["frameGroups"]) for c in CLASSES for r in appearances[c])
    refs = sum(len(g["spriteInfo"]["spriteIds"]) for c in CLASSES for r in appearances[c]
               for g in r["frameGroups"] if g["spriteInfo"])
    mismatched = [r["sourceKey"] for c in CLASSES for r in appearances[c] for g in r["frameGroups"]
                  if g["spriteInfo"] and not g["spriteInfo"]["spriteCountMatchesDimensions"]]
    cre = [c for c in creatures if c["class"] == "creature"]
    boss = [c for c in creatures if c["class"] == "boss"]
    named = sum(1 for c in CLASSES for r in appearances[c] if r["name"])

    name_counts = Counter(norm(c["name"]) for c in cre)
    same_name = {n: sorted(c["recordId"] for c in cre if norm(c["name"]) == n)
                 for n, k in name_counts.items() if k > 1}

    key_files = {}
    for t in ("appearances", "staticdata", "staticmapdata", "map"):
        if t in by_type:
            rel = f"assets/{by_type[t]}"
            if rel in inv_by_path:
                key_files[rel] = {"bytes": inv_by_path[rel]["bytes"], "sha256": inv_by_path[rel]["sha256"]}
    if "assets.json" in inv_by_path:  # package-level index, present in the .rar, absent from the zip
        key_files["assets.json"] = {"bytes": inv_by_path["assets.json"]["bytes"], "sha256": inv_by_path["assets.json"]["sha256"]}
    key_files["assets/catalog-content.json"] = {"bytes": inv_by_path["assets/catalog-content.json"]["bytes"],
                                                "sha256": inv_by_path["assets/catalog-content.json"]["sha256"]}

    stats = {
        "appearanceCounts": counts,
        "frameGroups": group_count,
        "namedAppearances": named,
        "spriteSheets": len(sprite),
        "spriteSheetsPresent": sum(1 for s in sheets if s["present"]),
        "orphanSheetFiles": len(orphan_sheet_files),
        "spriteReferences": refs,
        "unresolvedSpriteReferences": len(unresolved),
        "groupsWithSpriteCountMismatch": len(mismatched),
        "creatureRecords": len(cre),
        "creatureRecordsAssociated": sum(1 for c in cre if c["association"]["state"] == "verified"),
        "bossRecords": len(boss),
        "bossRecordsAssociated": sum(1 for c in boss if c["association"]["state"] == "verified"),
        "creatureNamesWithVariants": len(same_name),
        "unknownTopLevelFields": len(unknown_top),
        "sourceFiles": len(inv),
    }

    manifest_prev = None
    if previous_manifest and previous_manifest.is_file():
        manifest_prev = json.loads(previous_manifest.read_text(encoding="utf-8"))
    source_change = compare_previous(manifest_prev, key_files, counts, stats)

    out.mkdir(parents=True, exist_ok=True)
    files: dict = {}
    for c in CLASSES:
        write(out, f"appearances/{c}.json", dump(appearances[c]), files)
    write(out, "sheets.json", dump(sheets), files)
    write(out, "creatures.json", dump(creatures), files)
    write(out, "search-index.json", dump(build_search_index(appearances, creatures, keys)), files)
    # assetKey -> source comes from the ledger, not from the source: kept apart so
    # that catalogVersion depends on the source alone
    write(out, "asset-key-index.json", dump({k["assetKey"]: k.get("source") for k in sorted(keys, key=lambda k: k["assetKey"])}), files)
    write(out, "source-files.json", dump(inv), files)
    write(out, "variants.json", dump_pretty({"creatureNamesWithMultipleRecords": dict(sorted(same_name.items()))}), files)
    write(out, "orphan-sheet-files.json", dump(orphan_sheet_files), files)

    # legacy v1 outputs, same names as the 2026-10-03 pass
    legacy = [dict(r, frameGroups=[{"sourceCategory": g["sourceCategory"], "frameGroupId": g["frameGroupId"],
                                    "spriteInfo": g["spriteInfo"]} for g in r["frameGroups"]])
              for c in CLASSES for r in appearances[c]]
    write(out, "legacy/appearances.json", dump(legacy), files)
    write(out, "legacy/sprite-sheets.json", dump(sprite), files)
    write(out, "legacy/minimap-sectors.json", dump(minimap_index(root)), files)

    # catalogVersion covers the semantic catalog only (not the file inventory or
    # legacy outputs), so the same assets/ tree gives the same version whatever
    # package it came in.
    semantic = {k: v for k, v in files.items()
                if not k.startswith("legacy/") and k not in ("source-files.json", "asset-key-index.json")}
    content_hash = hashlib.sha256("".join(f"{k}\0{v['sha256']}\n" for k, v in sorted(semantic.items())).encode()).hexdigest()
    manifest = {
        "schema": SCHEMA_ID,
        "schemaVersion": SCHEMA_VERSION,
        "generator": {"name": GENERATOR, "version": GENERATOR_VERSION},
        "catalogVersion": content_hash[:16],
        "source": {
            "package": src.package,
            **trees,
            "keyFiles": dict(sorted(key_files.items())),
            "referenceOnly": True,
        },
        "sourceChange": source_change,
        "stats": stats,
        "unknownTopLevelFields": unknown_top,
        "files": dict(sorted(files.items())),
        "policy": {
            "gameplayAuthority": "none: visual/reference metadata only",
            "unknownFields": "preserved, never mapped to gameplay",
            "distribution": "never copy client pixels or this catalog into idle-v1 or any public build",
        },
    }
    (out / "manifest.json").write_bytes(dump_pretty(manifest))

    v1 = None
    if keys:
        v1 = build_v1_scope(keys, index, creatures, game_assets_path, render_check)
    if not quiet:
        print(json.dumps({"catalogVersion": manifest["catalogVersion"], "stats": stats,
                          "sourceChange": source_change}, indent=2))
    return manifest, v1


def compare_previous(prev, key_files, counts, stats):
    if not prev:
        return {"comparedWith": None}
    diffs = []
    prev_keys = prev.get("keyFiles", {})
    not_in_input = []
    for rel, info in sorted(prev_keys.items()):
        now = key_files.get(rel)
        if not now and not rel.startswith("assets/"):
            not_in_input.append(rel)
        elif not now:
            diffs.append(f"{rel}: absent now")
        elif now["sha256"] != info.get("sha256"):
            diffs.append(f"{rel}: sha256 {info.get('sha256')[:12]} -> {now['sha256'][:12]}")
    prev_counts = {"object": prev.get("appearances", {}).get("objects"),
                   "outfit": prev.get("appearances", {}).get("outfits"),
                   "effect": prev.get("appearances", {}).get("effects"),
                   "missile": prev.get("appearances", {}).get("missiles")}
    count_diffs = {k: {"before": v, "now": counts.get(k)} for k, v in prev_counts.items() if v != counts.get(k)}
    sheets_prev = prev.get("catalogContent", {}).get("spriteSheets")
    if sheets_prev is not None and sheets_prev != stats["spriteSheets"]:
        count_diffs["spriteSheets"] = {"before": sheets_prev, "now": stats["spriteSheets"]}
    return {
        "comparedWith": prev.get("sourcePackageSha256"),
        "keyFilesChanged": diffs,
        "keyFilesOutsideThisInput": not_in_input,
        "countsChanged": count_diffs,
        "sameContent": not diffs and not count_diffs,
    }


# ---------------------------------------------------------------- V1 scope


def build_v1_scope(keys, index, creatures, game_assets_path, render_check_path=None):
    """One line per V1 assetKey, with three separate answers:
    identified (the source has a record by that name or the pinned id exists),
    association (verified / ambiguous / absent / missing-link / drift / not-required / n/a),
    usableInGame (the game bundle has a visual and the browser self-check drew it)."""
    game = {}
    if game_assets_path and Path(game_assets_path).is_file():
        game = json.loads(Path(game_assets_path).read_text(encoding="utf-8")).get("assets", {})
    validated = set()
    rc = Path(render_check_path) if render_check_path else (
        Path(game_assets_path).parent.parent.parent / "tests" / "out" / "render-check.json" if game_assets_path else None)
    if rc and rc.is_file():
        validated = set(json.loads(rc.read_text(encoding="utf-8")).get("renderValidated", []))
    cre_by_key = {c["sourceKey"]: c for c in creatures}
    names = {"object": defaultdict(list), "creature": defaultdict(list)}
    for k, r in index.items():
        if r["class"] == "object" and r["name"]:
            names["object"][norm(r["name"])].append(k)
    for c in creatures:
        names["creature"][norm(c["name"])].append(c["sourceKey"])
    out = []
    for k in keys:
        src = k.get("source")
        lookup = k.get("sourceName")
        space = "creature" if k["kind"] in ("creature", "boss") else "object" if k["kind"] == "item" else None
        cands = sorted(names[space].get(norm(lookup), []), key=sort_source_key) if (space and lookup) else []
        entry = {"assetKey": k["assetKey"], "kind": k["kind"], "m0Id": k.get("m0Id"),
                 "m0Origin": k.get("m0Origin"), "m0Category": k.get("m0Category"),
                 "sourceName": lookup, "candidates": cands, "source": src, "appearance": None}
        reason = None
        if k.get("removed"):
            entry.update(identified="n/a", association="removed", reason=f"retired; replacedBy={k.get('replacedBy')}",
                         visualStatus="retired", usableInGame=False)
            out.append(entry)
            continue
        if src:
            rec = cre_by_key.get(src) or index.get(src)
            if rec is None:
                assoc, reason = "drift", f"pinned {src} no longer exists in this source"
            elif lookup and norm(rec.get("name")) != norm(lookup):
                assoc, reason = "drift", f"pinned {src} is now named '{rec.get('name')}', expected '{lookup}'"
            elif src in cre_by_key and rec["association"]["state"] != "verified":
                assoc, reason = "missing-link", rec["association"]["reason"]
            else:
                assoc = "verified"
                entry["appearance"] = rec["association"]["target"] if src in cre_by_key else src
            identified = rec is not None
        elif lookup and len(cands) > 1:
            identified, assoc = True, "ambiguous"
            reason = f"{len(cands)} source records share this name; pin one by id"
        elif lookup and len(cands) == 1:
            identified, assoc = True, "candidate"
            reason = "unique name match, not pinned in asset-keys.json yet"
        elif lookup:
            identified, assoc = False, "absent"
            reason = "no source record with this name (M0 name, not a source name)"
        elif k["kind"] == "outfit":
            identified, assoc = "n/a", "not-required"
            reason = k.get("note")
        else:
            identified, assoc = "n/a", "n/a"
            reason = "original or UI asset; no source record expected"
        entry["identified"] = identified
        entry["association"] = assoc
        if reason:
            entry["reason"] = reason
        g = game.get(k["assetKey"])
        vs = (g or {}).get("visualStatus", "missing-from-game-bundle" if game else "unknown")
        if g and vs == "available" and k["assetKey"] in validated:
            vs = "render-validated"
        entry["visualStatus"] = vs
        entry["usableInGame"] = vs == "render-validated"
        if g and g.get("pendingReason"):
            entry["visualPendingReason"] = g["pendingReason"]
        out.append(entry)
    return out


# ---------------------------------------------------------------- cli


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, help="folder, .zip or .rar holding assets/")
    ap.add_argument("--out", type=Path, default=Path("indexes/generated"))
    ap.add_argument("--keys", type=Path, default=Path("catalog/asset-keys.json"))
    ap.add_argument("--game-assets", type=Path, default=None,
                    help="idle-v1 assets/catalog/game-assets.json, to report what the game can use")
    ap.add_argument("--previous", type=Path, default=Path("manifests/rubinot-2026-10-03.json"))
    ap.add_argument("--render-check", type=Path, default=None,
                    help="idle-v1 tests/out/render-check.json (default: next to --game-assets)")
    ap.add_argument("--v1-out", type=Path, default=None, help="write v1-scope.json here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    manifest, v1 = build(a.source, a.out, a.keys, a.game_assets, a.previous, a.quiet, a.render_check)
    if v1 is not None:
        dest = a.v1_out or a.out
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "v1-scope.json").write_bytes(dump_pretty({
            "schema": "gi.v1-scope", "schemaVersion": 1, "catalogVersion": manifest["catalogVersion"],
            "sourceAssetsTreeSha256": manifest["source"]["assetsTreeSha256"], "entries": v1}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
