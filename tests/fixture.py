"""Synthetic client-shaped source for tests. Every value here is invented:
no client data is stored in this repository."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 127
        n >>= 7
        out.append(b | (128 if n else 0))
        if not n:
            return bytes(out)


def fv(field: int, n: int) -> bytes:
    return varint(field << 3) + varint(n)


def fb(field: int, b: bytes) -> bytes:
    return varint(field << 3 | 2) + varint(len(b)) + b


def sprite_info(pw, ph, pd, layers, ids, phases=0, bsq=32):
    body = fv(1, pw) + fv(2, ph) + fv(3, pd) + fv(4, layers)
    for i in ids:
        body += fv(5, i)
    if phases:
        anim = fv(1, 0) + fv(2, 1) + fv(4, 0)
        for _ in range(phases):
            anim += fb(6, fv(1, 100) + fv(2, 100))
        body += fb(6, anim)
    body += fv(7, bsq) + fv(8, 0)
    for d in range(pw):
        body += fb(9, fv(1, d) + fv(2, 0) + fv(3, 32) + fv(4, 32))
    return body


def appearance(aid, groups, name=None, flags=b""):
    body = fv(1, aid)
    for cat, gid, info in groups:
        body += fb(2, fv(1, cat) + fv(2, gid) + fb(3, info))
    if flags:
        body += fb(3, flags)
    if name is not None:
        body += fb(4, name.encode())
    return body


def creature(rid, name, look=None, only_field4=None):
    outfit = b""
    if look is not None:
        outfit = fv(1, look) + fb(2, fv(1, 0) + fv(2, 0) + fv(3, 0) + fv(4, 0)) + fv(3, 0)
    if only_field4 is not None:
        outfit = fv(4, only_field4)
    return fv(1, rid) + fb(2, name.encode()) + fb(3, outfit)


def build_source(root: Path, *, rename_sword: str | None = None, extra_object: bool = False) -> Path:
    """Writes <root>/assets/... and returns root."""
    a = root / "assets"
    a.mkdir(parents=True, exist_ok=True)
    apps = b""
    apps += fb(1, appearance(100, [(0, 0, sprite_info(1, 1, 1, 1, [1]))], rename_sword or "sword", flags=fv(18, 1) + fb(36, fv(1, 6) + fv(2, 100))))
    apps += fb(1, appearance(101, [(0, 0, sprite_info(1, 1, 1, 1, [2]))], "cheese"))
    apps += fb(1, appearance(102, [(0, 0, sprite_info(1, 1, 1, 1, [3]))], "cheese"))
    apps += fb(1, appearance(103, [(0, 0, sprite_info(2, 2, 1, 1, [4, 5, 6, 7], bsq=64))]))  # unnamed, 2x2
    if extra_object:
        apps += fb(1, appearance(104, [(0, 0, sprite_info(1, 1, 1, 1, [8]))], "new thing"))
    # outfit 7: idle + moving groups, 4 directions x 2 layers x 2 phases = 16 ids
    ids7 = list(range(10, 26))
    apps += fb(2, appearance(7, [(0, 0, sprite_info(4, 1, 1, 2, ids7[:8])),
                                (1, 1, sprite_info(4, 1, 1, 1, ids7[8:16], phases=2))]))
    apps += fb(2, appearance(8, [(0, 0, sprite_info(4, 1, 1, 1, [30, 31, 32, 33]))]))
    apps += fb(3, appearance(1, [(2, 0, sprite_info(1, 1, 1, 1, [40]))]))
    apps += fb(4, appearance(1, [(2, 0, sprite_info(3, 3, 1, 1, list(range(41, 50))))]))
    apps += fb(5, fv(1, 9))  # an unknown top-level field, to be preserved
    app_name = "appearances-test.dat"
    (a / app_name).write_bytes(apps)
    static = b""
    static += fb(1, creature(50, "worm thing", look=7))      # record id 50 -> outfit 7
    static += fb(1, creature(51, "dup", look=8))
    static += fb(1, creature(52, "dup", look=8))
    static += fb(1, creature(60, "cake thing", only_field4=101))
    static += fb(4, creature(900, "big boss", look=7))
    st_name = "staticdata-test.dat"
    (a / st_name).write_bytes(static)
    sheets = [
        {"type": "sprite", "file": "sprites-a.bmp.lzma", "spritetype": 0, "firstspriteid": 1, "lastspriteid": 9, "area": 64},
        {"type": "sprite", "file": "sprites-b.bmp.lzma", "spritetype": 0, "firstspriteid": 10, "lastspriteid": 49, "area": 64},
    ]
    for s in sheets:
        (a / s["file"]).write_bytes(b"not real image data " + s["file"].encode())
    (a / "sprites-orphan.bmp.lzma").write_bytes(b"orphan")
    rows = [{"type": "appearances", "file": app_name}, {"type": "staticdata", "file": st_name}] + sheets
    (a / "catalog-content.json").write_text(json.dumps(rows), encoding="utf-8")
    return root


def zip_source(root: Path, dest: Path) -> Path:
    with zipfile.ZipFile(dest, "w") as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(root).as_posix())
    return dest


KEYS = {
    "schema": "gi.asset-keys", "schemaVersion": 1,
    "keys": [
        {"assetKey": "creature.worm_thing", "kind": "creature", "sourceName": "worm thing", "source": "creature:50"},
        {"assetKey": "creature.dup", "kind": "creature", "sourceName": "dup", "source": None},
        {"assetKey": "creature.cake_thing", "kind": "creature", "sourceName": "cake thing", "source": "creature:60"},
        {"assetKey": "item.sword", "kind": "item", "sourceName": "sword", "source": "object:100"},
        {"assetKey": "item.cheese", "kind": "item", "sourceName": "cheese", "source": None},
        {"assetKey": "item.unknown_blade", "kind": "item", "sourceName": "unknown blade", "source": None},
        {"assetKey": "tile.grass", "kind": "tile", "sourceName": None, "source": None},
    ],
}
