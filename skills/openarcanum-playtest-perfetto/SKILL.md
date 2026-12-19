---
name: openarcanum-playtest-perfetto
description: >-
  Interactively playtest OpenArcanum live on WebGPU (create custom heroes across all 8 races, 18 backgrounds, and the Starting Equipment Shop, walk around, talk to NPCs,
  advance quests, open building doors with roof cutaways, barter with merchants,
  loot corpses and chests, equip items, examine quest clues and books, fight monsters in Real-Time or Turn-Based AP combat with ranged Firearms/Bows, Called Shots, and Backstab,
  use stealth and thievery skills (Prowl, Pick Locks, Pick Pocket, Spot & Disarm Traps), spend Fate Points across all 12 powers, rest and camp with danger checks,
  learn and cast spells across all 16 Magick Colleges on live world targets,
  learn and craft across all 8 Technological Disciplines and Found Schematics,
  allocate all 16 skills and train Apprentice/Expert/Master tiers with NPC trainers,
  complete the 12 Ancient Pagan Gods altar chain culminating in Velorien,
  traverse elven and dark-elf treetop cities and multi-level dungeons,
  plot dotted overland trails and resolve random road/wilderness encounters, book Steam Rail and Commercial Passenger Ship fast-travel tickets (with +45 Magick-Aptitude locomotive bans), inspect Local Town Map fog-of-war landmarks and pin custom Map Notes, summon magickal creatures and deploy/fold mechanical Automatons & Arachnids while managing clickable top-bar Maintained Spells, sustain and treat crippling Injuries, Scars & Venom with the Medical Heal skill, auto-unlock doors/safes from the Keyring and inspect earned retail Reputations, apply 7 Auto-Level Schemes on the Character Sheet, experience live Day/Night WebGPU lighting and 07:00-20:00 shopkeeper hours, manage Multiplayer Co-op Party dialogue votes & camp ready-checks and the 5-bus WebAudio mixer, compare matched 800x600 UI screens side-by-side against original Wine Arcanum.exe 1.0.7.4, record synchronized in-engine Gameplay Video (.mp4) + 3-lane MicroProfiler (.trace.json / .recording.json) captures, repair worn gear and use Blacksmith/Wise Woman/Healer/Innkeeper services and tavern Gambling wagers, transfer and equip weapons & armor on companion Paperdolls and inspect companion Character Sheets,
  travel overland across sparse mountain/ocean/wastes streamed world sectors, sail ships across ocean routes, recruit companions across Dernholm, Black Root, Ashbury, Tarant, T'sen-Ang, the Temple of the Derian-Ka, and the Void exile islands, save and restore full campaign slots, banish into the Void and complete the Kerghan endgame epilogue, drive HUD modals, and visually
  inspect screenshots) and record or query Google Perfetto traces via
  PerfettoSQL (trace_processor_shell) using the openarcanum-playtest MCP server or CLI.
license: MIT
---

# OpenArcanum Live Interactive Playtest & Perfetto Profiling

Use this skill whenever you need to **play OpenArcanum interactively** (walking around maps, talking through `.dlg` trees, completing quests, looting corpses/chests, picking up ground items, opening HUD modals, and visually inspecting live WebGPU screenshots) or **profile WebGPU / Dawn / Vulkan / V8 / Blink / MicroProfiler traces with Google Perfetto**.

Never rely on headless unit or smoke assertions alone for gameplay, HUD, dialogue, inventory, or renderer changes — always capture and **visually inspect** live WebGPU PNG frames and pair parity checks with `arcanum-oracle-audit`.

## Prerequisites & Local Tooling

All binaries, traces, and screenshots remain inside ignored `OpenArcanum/local-data/` and `OpenArcanum/local-tmp/`:

1. **Perfetto Trace Processor (`v59.1`)**:
   - Installed locally at `OpenArcanum/local-data/tools/perfetto/trace_processor_shell` via:
     ```sh
     cd OpenArcanum
     node scripts/with-local-tmp.mts python3 scripts/playtest/install-perfetto.py
     ```
2. **Built Engine, Desktop Harness & UI**:
   - Ensure `dist/` and `dist-electron/` are up to date (`npm run build:desktop && npm run build:ui`).
3. **MCP Server & CLI**:
   - MCP server: `openarcanum-playtest` (`OpenArcanum/scripts/playtest/playtest-mcp-server.mts`)
   - Direct CLI (always wrapped in `with-local-tmp.mts`, running heavy Electron jobs sequentially):
     `node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts <subcommand> ...`

## Interactive Live Gameplay Workflow

1. **Launch a persistent WebGPU session & start a Pregen or Custom Hero** (supports all 8 races, 12 race/gender pairs, 18 eligible backgrounds, portrait matching, and the Starting Equipment Shop):
   ```sh
   cd OpenArcanum
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts launch
   # Pregen hero:
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts start-game --mode pregen --pregen-index 0
   # Or Custom Hero + Starting Equipment Shop (add --pause-at-chargen to screenshot chargen first):
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts start-game \
     --mode custom --hero-name "Silas Vance" --race "Human" --gender "Male" \
     --background "Bandit" --shop-items "Revolver,Bullets (20),Lockpicks"
   ```
2. **Inspect live game state (`status`)**:
   - Returns `phase`, `renderer` (`webgpu` + GPU adapter), `mapId`, `activeWindow`, `activeBottomDrum` (`dialogPanel`, `spellsPanel`, `schematicsPanel`, `inventoryPanel`), `hero` (`tile`, `hp`, `fatigue`, `gold`, `level`, `xp`, `unspentPoints`, `aptitude`, `backgroundId`, `fatePoints`, `queuedFateAction`, `prowling`, `charisma`, `attributes`, `skills` with `ranks` and `training`, `knownSpells`, `maintainedSpells`, `disciplines`, `knownSchematics`, `blessings`, `completedAltars`), `combat` (`mode`, `inTurnBasedCombat`, `round`, `ap`, `maxAp`, `calledShot`), `calendar` (`day`, `hour`, `minute`), `activeDialogue` (with clickable `options`, including Troika `Q:<questId>` dynamic `[npc 300]` quest-line macros, `T:<idx1>,<idx2>` dynamic Apprentice trainer expansions, and `@PCNAME@` substitution), `openLoot`, `openBarter` (merchant gold, buy `offers`, and `sellOffers`), `inventory`, `equipped`, `quests`, `recruitedFollowers`, `discoveredAreas`, `currentArea`, `storyState` (`0..24`), `saveSlots` (persisted full campaign save slots with map, location label, story state, hero level, and timestamp), `epilogue` (`completed`, `endingId`, `title`), `kills`, `xpEarned`, `nearbyEntities` (NPCs, corpses, chests, `Portal` doors with `portalOpen`, interactive `Scenery`/`Portal` sub-map transitions with `subMapTarget` and `subMapLabel`, Ancient Pagan Gods altars, interactive quest scenery like `The Dragon Pool` `b5b59aa0`, and ground items with resolved retail names and tile distances), and `diagnostics` (`errors`, `failedRequests`, `localServerState`, `localServerDiagnostics`).
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts status
   ```
3. **Play the game step-by-step**:
   - **Talk & advance quests**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --index 0
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 63CD9DA0
     ```
   - **Walk anywhere on the map** (tile coordinates):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts walk --x 82586 --y 92964
     ```
   - **Open/close building doors & gates (`Portal`) and walk indoors** (triggers connected-component `RoofLayer` roof cutaways):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target e27b1a317a071b4126e2206d4fa03a1
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts walk --x 84155 --y 90228
     ```
   - **Traverse multi-level sub-map dungeons, royal palaces, mansions, dwarven strongholds, temples, tombs, mage sanctuaries, Vendigroth vaults, Void exile islands & elven/dark-elf treetop cities (`Trap Door`, `Ladder`, `Grand Stairs`, `Mine Entrance`, `Dernholm Castle Entrance`, `Dernholm Pits`, `Castle Caladon Entrance`, `Ashbury Haunted Castle`, `Temple of the Derian-Ka`, `Dungeon of the Dragon Pool`, `Vollinger's Basement`, `Dwarven Stairs`, `Wheel Clan Hidden Entrance`, `Secret Stone Passage`, `Qintarra Guard` `-7` entry, `Queen's Chambers Door`, `T'sen-Ang Tree Lift`, `M'in Gorad's Sanctum`, `First Panarii Temple Entrance`, `Catacomb Stairs`, `Mannox's Stone Vault`, `Tulla Sanctum Entrance`, `Simeon Tor's Sanctum Door`, `Vendigroth Subterranean Entrance`, `Vendigroth Deep Vault Stairs`, `Void Arrival Teleporter`, `Void Exile Teleporters` for `Gorgoth`, `Kraka-tur` & `The Bane of Kree`, `Arronax's Prison Entrance`, `Cave of Kryggird's Falchion Entrance`, `Kerghan's Castle Gate`, `Kerghan's Sanctum Teleporter`)** (dynamically loads and streams matched `3x3` sector windows across both `AuthorityServer` and `ClientEngine` for `PSchuylers Lev 1..3-fixed`, `Bates Mansion Lev 1..2`, `Dernholm-Castle`, `Dernholm Pits`, `Caladon-Castle Main Floor`, `Ashbury Haunted Castle`, `Temple of the Derian Ka`, `Dungeon of the Dragon Pool`, `Vollingers Basement`, the 36-sector 3-level `BMC` Black Mountain Clan mines, the sparse 12×12 multi-tier `Wheel Clan` dwarven city, the 12-sector streamed `Qintarra` treetop city + `Qintarra-Queens Chambers`, `Stillwater Giants Cave`, the `T'sen-Ang` Dark Elf treetop walkways + M'in Gorad's Sanctum, `Caladon-Panarrii Temple` + Nasrudin's Crypt & K'an Hua's wing, `Mannox's Hole` beneath Roseborough, `Tulla Interior` + Simeon Tor's northern sanctum, the 64×64 5-level `Vendigroth Underground` down to the Bottom Vault (`The Vendigroth Device`), and the 33×33 `Void` islands — including Gorgoth's, Kraka-tur's, and The Bane of Kree's exile islands + `VOID - Arronax's Interior`, `Void - Cave Of Kriggyrd's Falchion`, and `VOID-Kerghans Castle` Inner Throne Sanctum — preserving `78x39` suspension-bridge `Facade` anchors (`ElfBridge1` / `DarkElf-Bridge1`), dual-ambient `LightLayer` targets, story-heartbeat NPC unhiding/hiding (`Myrth`, `Raven`, `M'in Gorad`, `Alexander`, `Hadrian`, `Gunther Willhelm`, `Edward Teach`, `Ship Builder`, `Pelojian`, `Nasrudin` at Ring of Brodgar, `Torian Kel` skeleton-to-warrior Dragon's Blood revival, `Sebastian`, `Franklin Payne`, `Worthless Mutt` rescue, `Arronax`'s magickal shell, `Kryggird's Falchion` altar), and departed floor-tile `Sprite` eviction):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target c0d77f6cacdf
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 1ee452ff7e59
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target d87a83022af8
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 55c2ddb9e517
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 10528b16e724
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 995b2fd2caa6
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 4f4cbc942e7f
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target ae43f9d2ed8a
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 96cd69a77646
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 9fc9ed9364da
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target ed6e98d2d5e4
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target c2f688ff825b
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 13c1320e
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 90f1db7c2aeb
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 6bb874b6
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 3E9554C7
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 88889bce
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 546aa826
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 62fa3366
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 707ba1a90444
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target fc50a527
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 70569ebd
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 79041b21
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 9e4198b75dcb
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 06cd41f7577c
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 4f54b2b27fe4
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 0dc2c0e377af
     ```
   - **Barter with shopkeepers (`barterWin`)** (opened via `"What do you have for sale?"` in dialogue):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "for sale"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts barter --action buy --item "Large Spring"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts barter --action sell --item "Thermometer"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts barter --action close
     ```
   - **Loot corpses & chests or pick up ground items** (by entity name or `sourcePath` substring):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target "Preston Radcliffe"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts loot --action take-all
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts loot --action close
     ```
   - **Equip gear onto the Paperdoll, examine quest documents, check 7-band Encumbrance, drop/pick up ground items (`TOO_HEAVY` capacity enforcement), adjust Social Reaction/Alignment/Loyalty, or drink Potions & Tech Tonics**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts item --item "Rusty Dagger"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts item --item "Passport"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts consumable --stone 2100
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ground-item --action drop --item "Heavy Iron Ballast" --weight 2100
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ground-item --action pickup --item "Heavy Iron Ballast"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts social --npc "Ristezze" --fine-attire
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts social --npc "Virgil" --alignment-delta -45
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts consumable --item "Fatigue Restorer"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts consumable --item "Potion of Haste"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts parity-suite --out-dir oracle-scorecard
     ```
   - **Fight hostile animals/monsters in Real-Time or Turn-Based AP Combat, fire ranged Firearms/Bows with Ammo, aim Called Shots (`head`/`arms`/`legs`), Backstab, Critical Hits/Misses, & Running Fatigue / Unconscious Knockout**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --combat-mode turn-based
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --target "Ailing Wolf" --called-shot head
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --target "Ailing Wolf" --critical self-hit
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --target "Ailing Wolf" --critical knockdown
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --end-turn
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts attack --combat-mode realtime
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts stamina --gait run --amount 40
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts stamina --recover --amount 20
     ```
   - **Use Stealth & Thievery skills on live `.oamod` world entities (`thievery` / `playtest_thievery`)** (`prowl`, `lockpick` on doors/chests, `pickpocket` on NPCs, `spot-traps`, `disarm-trap`):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts thievery --action prowl --enabled true
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts thievery --action lockpick --target CF01DFA8
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts thievery --action pickpocket --target "Ristezze"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts thievery --action spot-traps
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts thievery --action disarm-trap
     ```
   - **Award & spend Fate Points (`fateWin` / `playtest_fate`) and Rest / Make Camp (`restWin` / `playtest_rest`)**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts fate --action award --deed "deed:shrouded-hills-hero"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window fate
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts fate --action queue --power critical-hit
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window rest
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts rest --kind until-morning
     ```
   - **Learn & cast spells across all 16 Magick Colleges (`spell` / `playtest_spell`)** (offensive world-target arcane damage, corpse & XP generation, party healing/resurrection, `Unlocking Cantrip` on `Portal` doors & `Container` chests, `Divine Magic` item identification, and `Teleport` overland materialization):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window character --college necromancy_black
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action learn --spell "Harm"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window none --drum spells
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action cast --spell "Harm" --target "Ailing Wolf"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action cast --spell "Unlocking Cantrip" --target CF01DFA8
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action cast --spell "Teleport" --destination "Tarant"
     ```
   - **Learn Technological Disciplines, Found Schematics & assemble crafted items (`craft` / `playtest_craft`)** (consumes real `.oamod` world/merchant ingredients from `inventoryWin` across 56 learned degrees + Found Schematics):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts craft --action learn-degree --discipline herbology
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window schematics --discipline herbology
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts craft --action craft --schematic "Healing Salve"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts craft --action learn-schematic --schematic "Pyrotechnic Axe"
     ```
   - **Allocate all 16 skills & train Apprentice / Expert / Master tiers with NPC trainers** (supports Troika `.dlg` `T:`, `at`, `et`, `mt`, `tr`, and `rp` opcodes):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --allocate-skill firearms
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target "Doc Roberts"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "Apprentice"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "Firearms"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "Expert"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window character --skill-category tech
     ```
   - **Complete the 12 Ancient Pagan Gods Blessing Chain culminating in `Velorien` the All-Father** (Good Circle: `Ter'el` `88B593E2` at Falcon's Ache, `Makaal` `A5B9F34F` at The Bedokaan Village, `Alberich` `A65BCF96` in Wheel Clan, `Geshtianna` `6D0A7B65` in Stillwater → `Halcyon` `1A94315C` in Vooriden; Evil Circle: `Torg` `EAA5D98F` at Torg's Altar, `Bolo` `ECA3AB47` at Bolo's Altar, `Kerlin` `0364ED87` at Kerlin's Altar, `Shakar` `383308E0` in Kree → `Moorindal` `7F85471E` in Temple of the Derian Ka; Neutral Circle: `Kai'tan` `286EC296` at Gorgoth Pass / Altar of Kai'tan → `Altar of Velorien` `7787ec313459` in `Vendigroth Underground` Level 4 Sunken City Plaza `[1998, 1701]`, granting `+100 HP`, `+100 FT`, `+4 DX`, `+30% DR/MR`, and `+3 Melee/Firearms/Dodge/Persuasion/Pick-Pocket`):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "The Bedokaan Village"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target A5B9F34F
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 7787ec313459
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window records --book-tab BlessCurse
     ```
   - **Travel overland, sail across ocean routes & cross into the Void through the Endgame Epilogue (`ss = 0 → 24`)** (pre-streaming client & authority sectors across Crash Site → Shrouded Hills → Tarant → The Black Mountain Mines → Ashbury Docks ↔ Isle of Despair Penal Colony → Wheel Clan → Stillwater → Hardin's Pass → Qintarra → Falcon's Ache → Roseborough → T'sen-Ang → Caladon → Black Root Docks ↔ Isle of Thanatos (`Boat Landing on Thanatos`, `Land Bridge`, `Nasrudin's Resting Place`) → Gateway to the Wastes → Tulla → Vendigroth Ruins → Ring of Brodgar → The Void (`Arronax`, `Kryggird's Falchion`, `Kerghan the Terrible`), and awaiting async negative dialogue script targets such as Captain Edward Teach's `-15`/`-18` ocean voyages, Qintarra Guard's `-7` treetop entry, the Player Ship Wheel's `-5`/`-7`/`-9`/`-11`/`-13` sea routes, Nasrudin's `-2` Ring of Brodgar Void banishment, Arronax's `-22` party recruitment, and Kerghan's `-81` Vendigroth Device / `-71` final combat confrontation & Endgame Epilogue):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Tarant"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "The Black Mountain Mines"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Ashbury"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 1E7AA4DE
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "Isle of Despair"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Wheel Clan"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Stillwater"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Qintarra"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Roseborough"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "T'sen-Ang"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Caladon"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Black Root"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts interact --target 9020DC6E
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts dialogue --text "Thanatos"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Tulla"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Vendigroth Ruins"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Ring of Brodgar"
     ```
   - **Plot Dotted Overland Trails, Resolve Overland Random Encounters, & Inspect Local Town Map + Custom Map Notes (`travel` / `map` / `playtest_map`)**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Tarant" --plot-only
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --destination "Tarant" --trigger-encounter --encounter-kind molochean
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --resolve-encounter fight
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts map --mode local --add-note "Ristezze's Curios" --note-text "Check crash wreckage clues & Wise Woman outside."
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window records --book-tab Note
     ```
   - **Book Steam Rail & Commercial Passenger Ship Fast-Travel Tickets (`travel --fast-travel`)** (enforces original *Arcanum*'s `+45` Magick-Aptitude Steam Train boarding ban while permitting commercial passenger ships across Tarant, Black Root, Ashbury, Caladon, and Isle of Despair):
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --fast-travel "train:tarant-ashbury"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts travel --fast-travel "caladon" --transit-kind ship
     ```
   - **Summon Magickal Creatures, Cancel Maintained Spells (`IntTop` `splslt1..5`), & Deploy/Fold Mechanical Automatons & Arachnids**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action cast --spell "Orcish Champion"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action deploy-construct --item "Steam Automaton"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts spell --action cancel-maintained --spell "Orcish Champion"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action dismiss-ally --item "Automaton"
     ```
   - **Treat Crippling Injuries, Battle Scars & Venom (`Heal` skill / Logbook `EgoInjure`), Auto-Unlock via Keyring (`Keys`), & Apply Auto-Level Schemes / Check Nighttime Shop Hours**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action inflict-injury --injury crippled-arm --poison 25
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window records --book-tab EgoInjure
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action medical-heal
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window character --auto-level elemental-mage --grant-xp 3500
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts rest --kind until-evening
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --open-barter "Ristezze"
     ```
   - **Repair Worn Weapons & Armor, Pay for NPC Services (`Identify`, `Repair`, `Heal`, `Inn Bed`), & Gamble at Dice (`service` / `playtest_service`)**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action repair-skill --item "Revolver" --pre-wear 14
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action gamble --wager 100 --for-item --npc "Tavern Gambler"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action identify --npc "Wise Woman"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action merchant-repair --npc "Lloyd Gurloes"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action heal --npc "Doc Roberts"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts service --action inn-bed --npc "Shrouded Hills Innkeeper"
     ```
   - **Inspect Companion `PDoll` Inventory & Character Sheets, Transfer Items, & Equip Follower Gear (`follower` / `playtest_follower`)**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts follower --action inspect-inventory --follower "Virgil"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts follower --action equip --follower "Virgil" --item "Balanced Sword"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts follower --action inspect-sheet --follower "Virgil"
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts follower --action hero
     ```
   - **Allocate Character Points & Skills, switch bottom drums / Logbook tabs, save/load/delete full campaign save slots (`saveLoadWin`), or open HUD modals / send keys & clicks**:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --allocate charisma
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --allocate-skill persuasion
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --drum spells
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window records --book-tab BlessCurse
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window saves --save-slot void-exiles-legion
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --load-slot void-exiles-legion
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --delete-slot void-exiles-legion
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window inventory
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window records
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window overland
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts ui --window none
     ```
4. **Capture & visually inspect live WebGPU screenshots**:
   - Always open and visually inspect captured PNGs after UI or gameplay actions:
     ```sh
     node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts screenshot --out-dir 2026-12-16-playtest --name step-1.png
     ```
5. **Always stop the session when finished** (and prune bulky intermediate captures):
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts stop
   ```

## Synchronized In-Engine Gameplay Video (`.mp4`) + 3-Lane MicroProfiler Capture

Record live WebGPU + `#gui` gameplay video directly through a zero-temp-file `ffmpeg` H.264 stream **time-synchronized with all 3 MicroProfiler lanes (`renderer`, `authority`, `host`)** (also available live in-game via the bottom Dev Toolbar `● REC` toggle):

1. **Record a bounded Gameplay Video + 3-Lane MicroProfiler session**:
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts record-start \
     --out-dir 2026-12-18-video-profile --name shrouded-hills-run --fps 10 --max-duration 30
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts walk --x 84160 --y 90225
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts record-stop
   ```
2. **Correlate MicroProfiler worst frame/tick spikes directly to `.mp4` video timecodes & extract spike keyframes**:
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts record-analyze \
     --recording local-data/research/2026-12-18-video-profile/shrouded-hills-run.recording.json \
     --extract-spikes
   ```

## Side-by-Side `800×600` Visual Parity Verification Against Original `Arcanum.exe`

Capture OpenArcanum in native `800×600` parity framing (`IntTop` `0..44` + `Modal` `44..444` + `IntBottom` `444..600`) and generate a 3-panel `[Original Wine Arcanum.exe 800×600 | OpenArcanum WebGPU 800×600 | Pixel Diff Heatmap & UI Chrome Match %]` triptych:

```sh
node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts parity-compare \
  --screen character --out-dir 2026-12-18-oracle-parity
node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts parity-compare \
  --screen inventory --out-dir 2026-12-18-oracle-parity
```
Always visually inspect the generated `*-parity-triptych.png` files and run `oracle.py stop` + `oracle.py verify-source` after any live Wine Oracle session.

## Google Perfetto Recording & PerfettoSQL Analysis

Query **both** live Electron `contentTracing` captures (`.pftrace.json` covering WebGPU, Dawn/Vulkan GPU, V8 JS/GC, Blink, and Viz compositor) and OpenArcanum's 3-lane MicroProfiler exports (`.trace.json`):

1. **Record a bounded live Perfetto trace during gameplay** (keep recordings short to conserve SSD space):
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts perfetto-start
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts walk --x 82586 --y 92964
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts perfetto-stop --out-dir 2026-12-16-perfetto --name crash-site-walk
   ```
2. **Analyze with built-in PerfettoSQL presets** (`top_slices`, `long_slices`, `webgpu_gpu`, `v8_js`, `process_threads`):
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts perfetto-query \
     --trace local-data/research/2026-12-16-perfetto/crash-site-walk.pftrace.json \
     --preset webgpu_gpu
   ```
3. **Run custom PerfettoSQL queries**:
   ```sh
   node scripts/with-local-tmp.mts node scripts/playtest/playtest.mts perfetto-query \
     --trace local-data/research/2026-12-16-perfetto/crash-site-walk.pftrace.json \
     --sql "SELECT name, COUNT(*) AS n, ROUND(MAX(dur)/1e6, 2) AS max_ms FROM slice GROUP BY name ORDER BY SUM(dur) DESC LIMIT 15"
   ```
