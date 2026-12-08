# Global Idle — Asset Reference

Development-reference repository for Global Idle source assets, catalogs, manifests and map/HUD references.

> PRIVATE DEVELOPMENT REFERENCE — NOT FOR DISTRIBUTION

This repository is intentionally separate from `Hokz/Global-Idle`. It must never become a production/release input for the game.

## Intended structure

- `catalog/` — normalized, searchable semantic catalogs.
- `indexes/` — machine-readable lookup indexes.
- `manifests/` — source-package hashes, provenance and ingestion metadata.
- `docs/` — catalog schema and ingestion notes.
- `raw/` — reserved for approved binary/LFS source-reference material.

Raw client-derived material must not be copied into the distributable Global Idle repository.

## Catalog (schema 2)

Contract: [`docs/ASSET_CONTRACT.md`](docs/ASSET_CONTRACT.md). V1 list: [`catalog/V1_SCOPE.md`](catalog/V1_SCOPE.md).

Requires Python 3.10+ (stdlib only). The source is a folder, `.zip` or `.rar` holding `assets/`;
the LFS file `RubinOT.rar` works directly (`git lfs pull`; `.rar` needs `bsdtar`, `tar.exe` on Windows 10+, `7z` or `unar`).

```bash
# regenerate (full catalog -> indexes/generated/, V1 list -> catalog/)
python tools/build_catalog.py RubinOT.rar --game-assets ../idle-v1/assets/catalog/game-assets.json --v1-out catalog
python tools/v1_report.py

# validate (unit tests, two builds byte-identical, regression cases, ledger, broken-ref detection, game bundle)
python tools/validate_catalog.py RubinOT.rar --idle-v1 ../idle-v1 --report validation-report.json
python tools/validate_catalog.py            # clean checkout without a source: unit tests + ledger

# Assets Editor core (search / inspect / preview)
python tools/inspect_asset.py search "carrion worm"
python tools/inspect_asset.py show creature.carrion_worm --idle-v1 ../idle-v1
python tools/inspect_asset.py preview object.boulder --scale 6 --out boulder.png --idle-v1 ../idle-v1
```

The idle-v1 render check (`node tools/render-check.mjs` in idle-v1) must run before validating with `--idle-v1`.
