# Asset contract (catalog schema 2)

Shared by the game (`Hokz/idle-v1`), the future Assets Editor and the future Map Editor.

## Three identities, kept apart

| identity | example | lives in | changes when |
|---|---|---|---|
| **assetKey** (game identity) | `creature.carrion_worm` | `catalog/asset-keys.json` (ledger) and idle-v1 `assets/catalog/game-assets.json` | never. Keys are not reused or renamed; a key is retired with `removed: true` (+ `replacedBy`). |
| **source** (reference identity) | `creature:251`, `outfit:192`, `object:3031` | ledger only (`source`), resolved against the generated catalog | only by an explicit ledger edit. Pinned by `class:id`, never by name. |
| **visual** (physical location) | `{ "pack": "dawnlike", "sprite": "carrion_worm" }` | idle-v1 `game-assets.json` + the pack manifest | freely: moving a PNG or a pack folder edits only the pack manifest or the pack entry. |

Saved maps and saves store **assetKeys only** (plus `variant` and `facing`). They never store a file name, atlas coordinate or client id.

Source identity is the pair *class + id*. `appearanceId` alone is not unique (an object and an outfit can share a number). Creature records have their own record id, which differs from the outfit they use (Carrion Worm: record 251 → `outfit:192`; Cyclops Drone: record 391 → `outfit:280`).

## Files

| file | format | where | committed? |
|---|---|---|---|
| full catalog | `gi.catalog` schema 2 | `indexes/generated/` (output of `tools/build_catalog.py`) | **no** while this repository is public: it is a detailed extract of client metadata. Regenerate it from the source, or take the zip attached to the delivery. |
| ledger | `gi.asset-keys` 1 | `catalog/asset-keys.json` | yes |
| V1 list | `gi.v1-scope` 1 | `catalog/v1-scope.json` (generated) | yes |
| game bundle | `gi.game-assets` 1.0 | idle-v1 `assets/catalog/game-assets.json` | yes (V1 entries only, no source ids) |
| pack manifests | DawnLike: idle-v1 `assets/sprites/sprites.json`; original: `assets/packs/gi-original/pack.json` (`gi.pack` 1.0) | idle-v1 | yes |
| map | `gi.map` 1.0 | idle-v1 `assets/maps/*.json` | yes |

### Full catalog (`indexes/generated/`)

- `manifest.json`: schema, generator version, `catalogVersion` (hash of the semantic files), source identity (package hash, `assetsTreeSha256`, `fullTreeSha256`, hashes of the key files), comparison with the previous manifest (`sourceChange`), stats, unknown top-level fields, hash of every output file.
- `appearances/{object,outfit,effect,missile}.json`: one record per appearance, sorted by id. Unnamed records are kept (`name: null`).
- `creatures.json`: creature (staticdata field 1) and boss (field 4) records with the outfit link and its association state.
- `sheets.json`: every sprite sheet range from `catalog-content.json`, with presence and sha256 of the file.
- `search-index.json`: normalised name → every matching `class:id` (ambiguity is never collapsed).
- `asset-key-index.json`: assetKey → source, copied from the ledger (not part of `catalogVersion`, which depends on the source alone).
- `variants.json`: creature names shared by several records (Butterfly, Horse, Nomad).
- `orphan-sheet-files.json`, `source-files.json`, `legacy/*` (the 2026-10-03 output names).

Appearance record:

```json
{
  "sourceKey": "outfit:192", "class": "outfit", "appearanceId": 192, "name": null,
  "frameGroups": [{
    "index": 0, "sourceCategory": 0, "frameGroupId": 0,
    "spriteInfo": {
      "patternWidth": 4, "patternHeight": 1, "patternDepth": 1, "layers": 1, "phases": 1,
      "spriteIds": [ "... in source order ..." ],
      "spriteCountMatchesDimensions": true,
      "boundingSquare": 43, "isOpaque": 0,
      "boundingBoxes": [{ "x": 0, "y": 0, "width": 0, "height": 0 }],
      "animation": null,
      "sheetIndexes": [ "... indexes into sheets.json ..." ]
    }
  }],
  "sourceFlags": { "<field number>": "<raw value>" }
}
```

### What is verified, and what is not

- **Verified on all 42,182 groups:** `len(spriteIds) == patternWidth × patternHeight × patternDepth × layers × phases`, where `phases` is the number of animation phase entries (1 without animation). Every sprite id falls inside a sheet range (0 unresolved).
- **Not verified, so not documented as fact:** the order of indexes inside `spriteIds` (which index is which direction, layer, pattern or phase), the unit of `boundingSquare` and `boundingBoxes`, the meaning of `sourceCategory` (observed values: objects/effects/missiles always 2; outfits 0 or 1) and of `spriteType` on sheets (observed 0, 1, 2, 3). These need pixel decoding of client sheets, which this pipeline does not do. They are preserved as observed.
- `sourceFlags` keeps the raw flag message by field number. No flag is translated into gameplay.

### Ledger (`catalog/asset-keys.json`)

```json
{ "assetKey": "creature.carrion_worm", "kind": "creature",
  "m0Id": "carrion_worm", "m0Origin": ["idle-v1@0b94c12 tools/sprite-map.json groups.monsters.carrion_worm"],
  "sourceName": "carrion worm", "source": "creature:251",
  "evidence": "nome exato e único entre registros creature/boss da fonte" }
```

`source` is set only with evidence (a unique exact name in the right class). Same-name records (Butterfly, Horse, Nomad, cheese, ham, …) are never pinned automatically: the key must name the id.

### Game bundle (`gi.game-assets` 1.0, idle-v1)

```json
{ "format": "gi.game-assets", "version": "1.0",
  "packs": { "dawnlike": { "manifest": "../sprites/sprites.json", "provenance": { "origin": "…", "license": "CC-BY-SA-3.0", "permission": "…" } } },
  "assets": {
    "creature.rat": { "kind": "creature", "name": "Rat", "visualStatus": "available",
      "visual": { "pack": "dawnlike", "sprite": "rat", "facing": "west" },
      "world": { "collision": "unknown", "blocksProjectiles": "unknown", "speed": "unknown", "stackable": "unknown", "interaction": "unknown", "rulesSource": null } },
    "tile.floor": { "…": "…", "variants": { "grass": { "visual": { "pack": "dawnlike", "sprite": "grass" } }, "sand": { "…": "…" } } },
    "creature.rotworm": { "visual": null, "visualStatus": "pending", "pendingReason": "…" }
  } }
```

`visual.origin` (pixel of the image that sits on the anchor tile's top-left corner; default: bottom-right cell) and `visual.facing` (native horizontal facing; the renderer mirrors for the opposite one) override the pack defaults.

## States

Each V1 line answers separately (see `catalog/v1-scope.json`):

| state | meaning | where it is decided |
|---|---|---|
| **catalogado** | the source record is in the full catalog | `build_catalog.py` |
| **associação verificada** (`association: verified`) | the assetKey is pinned to a `class:id` that exists, has the expected name and (for creatures) a verified outfit link | ledger + build |
| other association states | `ambiguous` (several records, pick by id), `absent` (no record with that name), `missing-link` (record without outfit link, e.g. Cake Golem), `drift` (a pinned id vanished or changed name after regeneration), `not-required`, `n/a` | build |
| **visual disponível** (`visualStatus: available`) | the game bundle has a visual from a licensed/original pack | idle-v1 `game-assets.json` |
| **renderização validada** (`render-validated`) | the browser self-check on `index.html` drew it at native size and scale 3, pixel-identical to the reference blit | idle-v1 `tools/render-check.mjs` |
| **pendente** | any of the above missing; the reason is in `reason` / `pendingReason` | |

A key can exist in the ledger without art.

## Reader rules (game and editors)

| situation | game | editor |
|---|---|---|
| unknown assetKey | draws a "chave?" placeholder, keeps running | lists it as broken (`unknown-key`), keeps the original value when saving |
| key retired (`removed: true`) | placeholder | broken (`removed`) + `replacedBy` hint; value kept |
| variant no longer exists | placeholder | broken (`variant-removed`); value kept |
| visual pending | "pendente" placeholder | listed as `visual-pending`, not broken |
| sprite/PNG missing | "sem png" placeholder | broken (`sprite-missing`) |
| other **major** version of `gi.game-assets` or `gi.map` | refuses to load (`IncompatibleVersionError` / `MapVersionError`) | same; the file is not rewritten |
| newer **minor** version | loads; unknown fields are ignored and written back unchanged | same |

Unknown fields in a map (top level or per placement) are preserved on save. Saving an unchanged map gives the same bytes.

## World rules

Visual metadata never becomes gameplay. Collision, projectile blocking, speed, stacking and interaction are `"unknown"` with `rulesSource: null` on every entry until an approved rules source exists. Client flags stay in `sourceFlags`, untranslated.

## Regeneration safety

- `catalogVersion` changes only when the semantic catalog changes; the same `assets/` tree gives the same version from a folder, a zip or a rar.
- Maps reference assetKeys, so a new catalog version cannot move a map entry to another record. If a pinned `source` disappears or changes name, the V1 list reports `drift` and `validate_catalog.py` fails.
