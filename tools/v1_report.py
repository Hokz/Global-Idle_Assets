#!/usr/bin/env python3
"""Render catalog/v1-scope.json as Markdown (V1 list + pending report).
Usage: python tools/v1_report.py [catalog/v1-scope.json] [--out catalog/V1_SCOPE.md]"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

YES, NO = "sim", "não"
ASSOC = {"verified": "verificada", "ambiguous": "ambígua", "absent": "ausente na fonte", "missing-link": "sem vínculo",
         "drift": "DRIFT", "not-required": "não exigida", "n/a": "n/a", "candidate": "candidata", "removed": "removida"}
VIS = {"retired": "aposentada", "render-validated": "renderização validada", "available": "visual disponível", "pending": "pendente"}
CHECK10 = ["rat", "cave_rat", "rotworm", "carrion_worm", "cyclops", "cyclops_drone", "dragon", "dragon_lord", "giant_spider", "demon"]


def yn(v):
    return YES if v is True else NO if v is False else v


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scope", type=Path, nargs="?", default=Path("catalog/v1-scope.json"))
    ap.add_argument("--out", type=Path, default=Path("catalog/V1_SCOPE.md"))
    a = ap.parse_args(argv)
    doc = json.loads(a.scope.read_text(encoding="utf-8"))
    E = doc["entries"]
    by = {e["assetKey"]: e for e in E}
    L = ["# Recorte da V1", "",
         f"Gerado por `tools/v1_report.py` a partir de `catalog/v1-scope.json` (catálogo `{doc['catalogVersion']}`, "
         f"assets/ `{doc['sourceAssetsTreeSha256'][:16]}…`). Não edite à mão.", "",
         "Três respostas separadas por entrada: **identificada** (a fonte tem um registro com esse nome ou o id fixado existe), "
         "**associada** (chave fixada a um `classe:id` verificado) e **utilizável no jogo** (visual licenciado/original desenhado pelo teste do navegador no `index.html`).", "",
         "Origem das listas: `tools/sprite-map.json` (grupos outfits, monsters, items, ui) e `tests/sprites.test.mjs` (hunts) do idle-v1 em `0b94c12`. "
         "O M0 não rotula itens como equipamento/poção/loot: a categoria abaixo é inferida pela ordem do arquivo.", ""]
    L += ["## As 10 criaturas pedidas", "", "| criatura | registro | outfit | identificada | associada | utilizável no jogo | observação |", "|---|---|---|---|---|---|---|"]
    for k in CHECK10:
        e = by.get(f"creature.{k}")
        if not e:
            L.append(f"| {k} | — | — | — | — | — | não está no ledger |")
            continue
        L.append(f"| {k.replace('_', ' ').title()} | `{e['source'] or '-'}` | `{e['appearance'] or '-'}` | {yn(e['identified'])} | "
                 f"{ASSOC.get(e['association'], e['association'])} | {yn(e['usableInGame'])} | {e.get('visualPendingReason') or ''} |")
    groups = [("Vocações", lambda e: e["kind"] == "outfit"), ("Criaturas", lambda e: e["kind"] == "creature"),
              ("Bosses", lambda e: e["kind"] == "boss"),
              ("Equipamentos", lambda e: e["kind"] == "item" and e.get("m0Category") == "equipment"),
              ("Poções", lambda e: e["kind"] == "item" and e.get("m0Category") == "potion"),
              ("Loot", lambda e: e["kind"] == "item" and e.get("m0Category") == "loot"),
              ("Pisos, objetos e UI", lambda e: e["kind"] in ("tile", "object", "ui"))]
    for title, f in groups:
        rows = [e for e in E if f(e)]
        L += ["", f"## {title} ({len(rows)})", "", "| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |", "|---|---|---|---|---|---|---|"]
        for e in rows:
            src = e["source"] or (", ".join(e["candidates"]) if e["candidates"] else "-")
            if e["appearance"] and e["appearance"] != e["source"]:
                src += f" → {e['appearance']}"
            reason = e.get("reason") or ""
            if e.get("visualPendingReason"):
                reason = (reason + "; " if reason else "") + "visual: " + e["visualPendingReason"]
            L.append(f"| `{e['assetKey']}` | {e['sourceName'] or '-'} | {yn(e['identified'])} | {ASSOC.get(e['association'], e['association'])} | "
                     f"`{src}` | {yn(e['usableInGame'])} | {reason} |")
    # pending report grouped by what it depends on
    dep = defaultdict(list)
    for e in E:
        k = e["assetKey"]
        if e["association"] == "removed":
            continue
        if e.get("visualStatus") == "pending":
            dep["Arte ou escolha visual"].append(k)
        if e["association"] == "ambiguous":
            dep["Escolher o id na fonte (mesmo nome em vários registros)"].append(f"{k} ({', '.join(e['candidates'])})")
        if e["association"] == "absent":
            dep["Nome do M0 sem registro na fonte (fica como asset original; associação só com nome novo)"].append(k)
        if e["association"] in ("missing-link", "drift"):
            dep["Fonte"].append(f"{k}: {e.get('reason')}")
        if e["kind"] != "ui" and e["association"] != "removed":
            dep["Regra de gameplay sem fonte aprovada (colisão, projéteis, velocidade, empilhamento, interação = desconhecido)"].append(k)
    L += ["", "## Pendências, por dependência", ""]
    for d, ks in dep.items():
        L.append(f"- **{d}** ({len(ks)}): " + (", ".join(f"`{x}`" for x in ks) if len(ks) <= 40 else
                                               f"todas as {len(ks)} entradas de jogo"))
    tot = len(E)
    L += ["", "## Totais", "",
          f"- entradas: {tot}",
          f"- identificadas na fonte: {sum(1 for e in E if e['identified'] is True)}",
          f"- associação verificada: {sum(1 for e in E if e['association'] == 'verified')}",
          f"- utilizáveis no jogo (renderização validada): {sum(1 for e in E if e['usableInGame'])}",
          f"- visual pendente: {sum(1 for e in E if e.get('visualStatus') == 'pending')}",
          f"- chaves aposentadas: {sum(1 for e in E if e['association'] == 'removed')}", ""]
    a.out.write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {a.out} ({tot} entries)")


if __name__ == "__main__":
    main()
