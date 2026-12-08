# Recorte da V1

Gerado por `tools/v1_report.py` a partir de `catalog/v1-scope.json` (catálogo `ecf269bcb23a07dd`, assets/ `54b66d5c47427a63…`). Não edite à mão.

Três respostas separadas por entrada: **identificada** (a fonte tem um registro com esse nome ou o id fixado existe), **associada** (chave fixada a um `classe:id` verificado) e **utilizável no jogo** (visual licenciado/original desenhado pelo teste do navegador no `index.html`).

Origem das listas: `tools/sprite-map.json` (grupos outfits, monsters, items, ui) e `tests/sprites.test.mjs` (hunts) do idle-v1 em `0b94c12`. O M0 não rotula itens como equipamento/poção/loot: a categoria abaixo é inferida pela ordem do arquivo.

## As 10 criaturas pedidas

| criatura | registro | outfit | identificada | associada | utilizável no jogo | observação |
|---|---|---|---|---|---|---|
| Rat | `creature:21` | `outfit:21` | sim | verificada | sim |  |
| Cave Rat | `creature:56` | `outfit:56` | sim | verificada | sim |  |
| Rotworm | `creature:26` | `outfit:26` | sim | verificada | não | Sem visual escolhido. O M0 desenhou 'worm' para esta hunt; usar esse sprite depende da sua decisão. |
| Carrion Worm | `creature:251` | `outfit:192` | sim | verificada | sim |  |
| Cyclops | `creature:22` | `outfit:22` | sim | verificada | sim |  |
| Cyclops Drone | `creature:391` | `outfit:280` | sim | verificada | não | Sem visual escolhido. O M0 desenhou 'cyclops_brute' para esta hunt; usar esse sprite depende da sua decisão. |
| Dragon | `creature:34` | `outfit:34` | sim | verificada | sim |  |
| Dragon Lord | `creature:39` | `outfit:39` | sim | verificada | sim |  |
| Giant Spider | `creature:38` | `outfit:38` | sim | verificada | sim |  |
| Demon | `creature:35` | `outfit:35` | sim | verificada | sim |  |

## Vocações (4)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `outfit.druid` | - | n/a | não exigida | `-` | sim | Outfits da fonte não têm nome; associar vocação a um outfit seria palpite. Associação não exigida. |
| `outfit.knight` | - | n/a | não exigida | `-` | sim | Outfits da fonte não têm nome; associar vocação a um outfit seria palpite. Associação não exigida. |
| `outfit.paladin` | - | n/a | não exigida | `-` | sim | Outfits da fonte não têm nome; associar vocação a um outfit seria palpite. Associação não exigida. |
| `outfit.sorcerer` | - | n/a | não exigida | `-` | sim | Outfits da fonte não têm nome; associar vocação a um outfit seria palpite. Associação não exigida. |

## Criaturas (13)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `creature.carrion_worm` | carrion worm | sim | verificada | `creature:251 → outfit:192` | sim |  |
| `creature.cave_rat` | cave rat | sim | verificada | `creature:56 → outfit:56` | sim |  |
| `creature.cyclops` | cyclops | sim | verificada | `creature:22 → outfit:22` | sim |  |
| `creature.cyclops_drone` | cyclops drone | sim | verificada | `creature:391 → outfit:280` | não | visual: Sem visual escolhido. O M0 desenhou 'cyclops_brute' para esta hunt; usar esse sprite depende da sua decisão. |
| `creature.demon` | demon | sim | verificada | `creature:35 → outfit:35` | sim |  |
| `creature.dragon` | dragon | sim | verificada | `creature:34 → outfit:34` | sim |  |
| `creature.dragon_hatchling` | dragon hatchling | sim | verificada | `creature:385 → outfit:271` | sim |  |
| `creature.dragon_lord` | dragon lord | sim | verificada | `creature:39 → outfit:39` | sim |  |
| `creature.fire_imp` | fire imp | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `creature.giant_spider` | giant spider | sim | verificada | `creature:38 → outfit:38` | sim |  |
| `creature.poison_spider` | poison spider | sim | verificada | `creature:36 → outfit:36` | sim |  |
| `creature.rat` | rat | sim | verificada | `creature:21 → outfit:21` | sim |  |
| `creature.rotworm` | rotworm | sim | verificada | `creature:26 → outfit:26` | não | visual: Sem visual escolhido. O M0 desenhou 'worm' para esta hunt; usar esse sprite depende da sua decisão. |

## Bosses (6)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `boss.archdemon` | archdemon | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `boss.cyclops_chief` | cyclops chief | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `boss.dragons` | - | n/a | n/a | `-` | não | original or UI asset; no source record expected; visual: O M0 não tem boss próprio para a hunt de dragões (dragon_lord é criatura comum). Depende da sua escolha. |
| `boss.rat_king` | rat king | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `boss.spider_queen` | spider queen | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `boss.worm_mother` | worm mother | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |

## Equipamentos (55)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `item.axe` | axe | sim | verificada | `object:3274` | sim |  |
| `item.battle_axe` | battle axe | sim | verificada | `object:3266` | sim |  |
| `item.blue_robe` | blue robe | sim | verificada | `object:3567` | sim |  |
| `item.bone_amulet` | bone amulet | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.bow` | bow | sim | verificada | `object:3350` | sim |  |
| `item.brass_shield` | brass shield | sim | verificada | `object:3411` | sim |  |
| `item.chain_armor` | chain armor | sim | verificada | `object:3358` | sim |  |
| `item.chain_legs` | chain legs | sim | verificada | `object:3558` | sim |  |
| `item.copper_ring` | copper ring | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.crested_helmet` | crested helmet | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.crossbow` | crossbow | sim | verificada | `object:3349` | sim |  |
| `item.crystal_plate` | crystal plate | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.crystal_shield` | crystal shield | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.dagger` | dagger | sim | verificada | `object:3267` | sim |  |
| `item.dark_blade` | dark blade | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.elven_bow` | elven bow | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.emerald_ring` | emerald ring | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.flame_amulet` | flame amulet | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.gem_ring` | gem ring | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.giant_sword` | giant sword | sim | verificada | `object:3281` | sim |  |
| `item.iron_helmet` | iron helmet | sim | verificada | `object:3353` | sim |  |
| `item.knight_armor` | knight armor | sim | verificada | `object:3370` | sim |  |
| `item.knight_helmet` | knight helmet | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.leaf_shield` | leaf shield | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.leather_armor` | leather armor | sim | verificada | `object:3361` | sim |  |
| `item.leather_boots` | leather boots | sim | verificada | `object:3552` | sim |  |
| `item.leather_cap` | leather cap | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.leather_legs` | leather legs | sim | verificada | `object:3559` | sim |  |
| `item.longsword` | longsword | sim | verificada | `object:3285` | sim |  |
| `item.mace` | mace | sim | verificada | `object:3286` | sim |  |
| `item.mage_legs` | mage legs | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.moon_ring` | moon ring | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.morning_star` | morning star | sim | verificada | `object:3282` | sim |  |
| `item.plate_armor` | plate armor | sim | verificada | `object:3357` | sim |  |
| `item.plate_legs` | plate legs | sim | verificada | `object:3557` | sim |  |
| `item.red_robe` | red robe | sim | verificada | `object:3566` | sim |  |
| `item.rod_frost` | rod frost | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.rod_moss` | rod moss | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.rod_thorn` | rod thorn | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.round_shield` | round shield | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.royal_trident` | royal trident | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.short_sword` | short sword | sim | verificada | `object:3294` | sim |  |
| `item.sky_amulet` | sky amulet | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.spear` | spear | sim | verificada | `object:3277` | sim |  |
| `item.steel_boots` | steel boots | sim | verificada | `object:3554` | sim |  |
| `item.steel_helmet` | steel helmet | sim | verificada | `object:3351` | sim |  |
| `item.steel_shield` | steel shield | sim | verificada | `object:3409` | sim |  |
| `item.swift_boots` | swift boots | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.sword` | sword | sim | verificada | `object:3264` | sim |  |
| `item.target_shield` | target shield | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.wand_flame` | wand flame | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.wand_inferno` | wand inferno | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.wand_spark` | wand spark | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.wizard_hat` | wizard hat | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.wooden_shield` | wooden shield | sim | verificada | `object:3412` | sim |  |

## Poções (6)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `item.great_health_potion` | great health potion | sim | verificada | `object:239` | sim |  |
| `item.great_mana_potion` | great mana potion | sim | verificada | `object:238` | sim |  |
| `item.health_potion` | health potion | sim | verificada | `object:266` | sim |  |
| `item.mana_potion` | mana potion | sim | verificada | `object:268` | sim |  |
| `item.strong_health_potion` | strong health potion | sim | verificada | `object:236` | sim |  |
| `item.strong_mana_potion` | strong mana potion | sim | verificada | `object:237` | sim |  |

## Loot (12)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `item.cheese` | cheese | sim | ambígua | `object:3607, object:31988` | sim | 2 source records share this name; pin one by id |
| `item.demon_horn` | demon horn | sim | verificada | `object:5954` | sim |  |
| `item.dragon_scale` | dragon scale | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |
| `item.gold_coin` | gold coin | sim | verificada | `object:3031` | sim |  |
| `item.ham` | ham | sim | ambígua | `object:3582, object:31980` | sim | 2 source records share this name; pin one by id |
| `item.meat` | meat | sim | verificada | `object:3577` | sim |  |
| `item.platinum_coin` | platinum coin | sim | verificada | `object:3035` | sim |  |
| `item.small_diamond` | small diamond | sim | verificada | `object:3028` | sim |  |
| `item.small_emerald` | small emerald | sim | verificada | `object:3032` | sim |  |
| `item.small_ruby` | small ruby | sim | verificada | `object:3030` | sim |  |
| `item.spider_silk` | spider silk | sim | verificada | `object:5879` | sim |  |
| `item.worm_bait` | worm bait | não | ausente na fonte | `-` | sim | no source record with this name (M0 name, not a source name) |

## Pisos, objetos e UI (16)

| assetKey | nome procurado | identificada | associada | fonte | utilizável no jogo | motivo |
|---|---|---|---|---|---|---|
| `object.boulder` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `tile.floor` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_bag` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_cancel` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_config` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_death` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_hp` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_hunts` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_levelup` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_mana` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_offline` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_ok` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_shop` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_skills` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.icon_stamina` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |
| `ui.slot_frame` | - | n/a | n/a | `-` | sim | original or UI asset; no source record expected |

## Pendências, por dependência

- **Sua escolha visual (decisão de bosses e vocações)** (12): `boss.archdemon`, `boss.cyclops_chief`, `boss.dragons`, `boss.rat_king`, `boss.spider_queen`, `boss.worm_mother`, `creature.cyclops_drone`, `creature.rotworm`, `outfit.druid`, `outfit.knight`, `outfit.paladin`, `outfit.sorcerer`
- **Nome do M0 sem registro na fonte (fica como asset original; associação só com nome novo)** (35): `boss.archdemon`, `boss.cyclops_chief`, `boss.rat_king`, `boss.spider_queen`, `boss.worm_mother`, `creature.fire_imp`, `item.bone_amulet`, `item.copper_ring`, `item.crested_helmet`, `item.crystal_plate`, `item.crystal_shield`, `item.dark_blade`, `item.dragon_scale`, `item.elven_bow`, `item.emerald_ring`, `item.flame_amulet`, `item.gem_ring`, `item.knight_helmet`, `item.leaf_shield`, `item.leather_cap`, `item.mage_legs`, `item.moon_ring`, `item.rod_frost`, `item.rod_moss`, `item.rod_thorn`, `item.round_shield`, `item.royal_trident`, `item.sky_amulet`, `item.swift_boots`, `item.target_shield`, `item.wand_flame`, `item.wand_inferno`, `item.wand_spark`, `item.wizard_hat`, `item.worm_bait`
- **Regra de gameplay sem fonte aprovada (colisão, projéteis, velocidade, empilhamento, interação = desconhecido)** (98): todas as 98 entradas de jogo
- **Escolher o id na fonte (mesmo nome em vários registros)** (2): `item.cheese (object:3607, object:31988)`, `item.ham (object:3582, object:31980)`

## Totais

- entradas: 112
- identificadas na fonte: 56
- associação verificada: 54
- utilizáveis no jogo (renderização validada): 109
- visual pendente: 3
