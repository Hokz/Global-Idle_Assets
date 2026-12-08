# Catalog v2 validation — 2026-12-08

Generator `gi-build-catalog` 2.0.0, schema 2. `catalogVersion` **ecf269bcb23a07dd**.

## Inputs processed

| input | sha256 | result |
|---|---|---|
| `RubinOT.rar` (Git LFS object in this repo, 132,455,273 bytes) | `1c5d48832e750cbb800ef1c96cbe7728f64b5c8f2ff6697e4d83ca385b269ead` | 21/21 checks |
| `idle-assets.zip` (project upload, only `assets/` at the root, 121,692,142 bytes) | `6e3796d96abce2f388aebb4589e7438d414455d5342967de321619e2dc2c6a8f` | 21/21 checks |

Both hold the same `assets/` tree, byte for byte (`assetsTreeSha256` `54b66d5c47427a63ac238b8897c7f8518e70377aa04017e6e4c18c3f33447720`), and give the same `catalogVersion`.
The rar also carries `assets.json`, `minimap/`, `storeimages/`, `conf/` and `characterdata/` (398 player-local files, skipped).

Compared with the 2026-10-03 manifest (`RubinOT(2).rar`, `f5ceaaae…`): the package differs (different archive), but every key file has the same sha256 (`assets.json`, `catalog-content.json`, `appearances-57c46b9a….dat`), so **the source content did not change** and the counts match.

## Counts

| | 2026-10-03 audit | now |
|---|---:|---:|
| objects | 39,221 | 39,221 |
| outfits | 1,375 | 1,375 |
| effects | 179 | 179 |
| missiles | 60 | 60 |
| sprite sheets | 5,334 | 5,334 (all present) |
| sprite references | 295,960 | 295,960 (0 unresolved) |
| creature records associated | 757 / 758 | 757 / 758 (Cake Golem: no outfit link) |
| boss records associated | — | 397 / 406 |
| frame groups | — | 42,182 (0 with a sprite-count mismatch) |
| named appearances | 8,482 | 8,482 |
| sheet files not referenced by catalog-content | — | 607 |

## Checks (RubinOT.rar, with idle-v1 `catalog/asset-contract`)

- PASS — unit tests (9)
- PASS — ledger: schema gi.asset-keys v1
- PASS — ledger: keys are unique
- PASS — ledger: keys match the assetKey pattern
- PASS — determinism: two builds from the same input are byte-identical
- PASS — determinism: same catalogVersion
- PASS — source: key files identical to the 2026-10-03 audit
- PASS — counts: match the 2026-10-03 audit
- PASS — sprites: 0 unresolved sprite -> sheet references
- PASS — sprites: every group has patternW*H*D*layers*phases sprite ids
- PASS — regression: carrion worm record 251 -> outfit 192
- PASS — regression: cyclops drone record 391 -> outfit 280
- PASS — variants: 'butterfly' keeps every record and search returns all (3)
- PASS — variants: 'horse' keeps every record and search returns all (3)
- PASS — variants: 'nomad' keeps every record and search returns all (3)
- PASS — missing link: cake golem recorded with reason and no substitute
- PASS — ledger: no pinned source id drifted
- PASS — broken reference: an injected dangling source id is detected
- PASS — game bundle: every game key exists in the ledger
- PASS — game bundle: every ledger key is in the game bundle (V1)
- PASS — render check: browser self-check passed for this game-assets.json

Without a source (`python tools/validate_catalog.py` on a clean checkout): 4/4 (unit tests + ledger).
