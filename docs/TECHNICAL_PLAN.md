# DeckShooter: Technical Implementation Plan

*Version 0.1, 2026-12-16. Working title "DeckShooter". Renaming is cheap now and expensive once the C++ module exists.*

A single-player FPS built on **Low Poly Shooter Pack v6.0** (Infima Games), with **Steam Deck as the primary target**: 1280×800, a stable 40 FPS, Vulkan on SteamOS.

---

## 0. Status

| Item | State |
|---|---|
| Repository | Empty: no commits, no `.uproject`, no content. |
| Unreal Engine in the cloud session | Not installed. No GPU. **Nothing can be compiled, run, cooked or packaged here.** |
| LPSP v6.0 | Not in the repo. Everything known about it comes from the Fab listing and the official docs (see Sources). |
| Code written | None, on purpose. All gameplay work depends on inspecting the real LPSP Blueprints first (section 1.3). |

**This document is the Phase 1 output that can be produced without the project.** Phase 1 finishes after the project exists and has been inspected (section 7).

---

## 1. Phase 1 findings

### 1.1 Environment

- The cloud session is a Linux container with 4 cores and no GPU. Unreal Engine can't be installed here: the Linux editor needs an Epic account, and a source build takes hours and about 100 GB.
- Building, testing and packaging must happen on **your development PC**. That PC can be connected to this session (section 6.1).

### 1.2 What LPSP v6.0 provides (documented)

| System | What exists | Source |
|---|---|---|
| Project type | A **complete project**, not a plugin. It is created with Fab "Create Project" and can't be imported into an existing project. | Quick Start |
| Engine | The Quick Start uses **UE 5.6**. Fab shows no version range. | Quick Start, Fab |
| Code | **Blueprint-only** as far as the docs show (BP_, BPAC_, BPI_, WBP_, BTTask_ assets, no C++ module). | Docs overview |
| Content root | `/InfimaGames/LowPolyShooterPack/` with Art, Audio, Core (AI, Characters, Damageables, GameModes, Weapons, Health, Interaction, Inventory, Notifies, Props, Surfaces, VFX, Input), Data, Maps, Usable. Also `/InfimaGames/AnimatedLowPolyWeapons/` and `/InfimaGames/Utilities/`. | Project structure |
| Demo map | `L_LPSP_Playground` (uses baked lighting: "lighting needs to be rebuilt" is a known issue). | Project structure, Quick Start |
| Weapons | 18 weapons: AR, pistol, shotgun, SMG, sniper, rocket launcher. Base class `BP_LPSP_WEP`. Attachment slots for scope, laser, grip, muzzle, ironsights and magazine. Skins and loadout save. | Fab, BP_LPSP_WEP |
| Weapon config | Data tables: `DT_LPSP_WEP_Info`, `DT_LPSP_WEP_Settings` (**Fire Rate in RPM**, **Fire Mode: Semi / Automatic / Burst Hold / Safe**, Burst Count, Recoil Properties), `DT_LPSP_WEP_Settings_Animation` ("Lag" sway per character state), `_Magazines`, `_Presets_01`, `DT_LPSP_Inventory`. | Fire-rate guide, FAQ |
| Projectiles and explosives | `BP_LPSP_Projectile` handles movement, bounces, explosions and replication. Damage is set through a "Utility Explosion Component". Grenades are projectiles. | BP_LPSP_Projectile, FAQ |
| Health | `BPAC_LPSP_Health`: max health, regeneration, point and radial damage paths, ragdoll, death, then destroy. **No armor.** | BPAC_LPSP_Health |
| Input | **Enhanced Input** since v3.1. `IMC_LPSP_Default`. **No gamepad mapping documented.** Prompt icons for Xbox, PS5 and Switch are in `Utilities`. | Input guide, structure |
| AI | Behavior-tree tasks Chase, Attack (with grenade and melee), Crouch, Get Patrol Points, Set Running, Set Aiming. Service Check Chase Target. EQS contexts. Spawner, spawn points, interest points. Blackboard keys `Chase_Target` and `Wants_To_Run`. | AI docs |
| Game modes | `BP_LPSP_GM_Spawn_Multiplayer` and the `BPI_LPSP_GM` interface. Respawn logic is undocumented. | Game modes docs |
| UI | `WBP_LPSP_Crosshair`, `_Healthbar`, `_Interface`, `_Spawn` and loadout widgets (multiplayer-oriented). | Widgets docs |
| Multiplayer | "Fully replicated". How far that goes is undocumented. | Fab |
| Camera | First- and third-person toggle. The weapon viewmodel FOV is driven by `MPC_FOV`. | Fab, FAQ |

### 1.3 Unknowns that need the real project

Each of these determines whether we reuse, extend or add. They get resolved by the Phase 1 inspection script (section 7, Phase 1).

| # | Question | Why it matters |
|---|---|---|
| U1 | Which engine versions does Fab offer for v6.0? | The engine version is frozen for the whole project. |
| U2 | Character class hierarchy: player (`BP_LPSP_PCH_Player`) and AI character names and parents. | We build child Blueprints and attach C++ components. |
| U3 | The full `IA_*` list. Are there any gamepad mappings? | Gamepad work could be anywhere from a full build to a remap. |
| U4 | Where do damage, magazine size and reload duration live? Reload is probably montage-driven. | This decides whether the "weapon config" requirement needs any new fields. |
| U5 | Does the AI use `AIPerception`? With sight only, or hearing too? | Investigate-sounds behaviour. |
| U6 | The blackboard asset, and how AI applies damage to the player. The FAQ says to copy damageable logic into your character. | Can the player take damage out of the box? |
| U7 | Is the grenade count limited? | The HUD needs a grenade count. |
| U8 | Replication patterns. Do any single-player paths depend on multiplayer-only logic? | Spawn and respawn flow. |
| U9 | How many Blueprints use Event Tick, and what do they cost? | **The biggest CPU risk on Zen 2.** |
| U10 | Material features used: World Position Offset FOV trick, custom depth, translucency. | Deck render config compatibility. |
| U11 | Sound class and mix setup. | Volume settings. |
| U12 | Which environment meshes ship (Playground props vs a modular kit)? | Level-design feasibility (risk R7). |

---

## 2. Blockers and risks

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| **R1** | **The GitHub repo is public.** LPSP is a paid Fab asset, and pushing it here is redistribution. Git history and forks keep it even after a delete. | Licence breach | **Make the repo private before the first content commit.** The alternative is to keep `Content/InfimaGames` out of git, but then our edits to LPSP assets aren't versioned. |
| R2 | No engine in the cloud session, so code can't be compiled or tested here. | Blind code violates the "test everything" rule. | Connect your PC to this session (section 6.1), or run Claude Code locally in the project. |
| R3 | LPSP is Blueprint-heavy and replicated, and the Deck's Zen 2 is usually game-thread-bound. | 40 FPS may fail with many AI. | Profile the unmodified LPSP on the Deck in Phase 1. Move only *profiled* hot paths to C++. Keep AI activity bounded (section 4.6). |
| R4 | Editing LPSP's `UserDefinedStruct`s is a known source of Blueprint corruption. Edits to LPSP assets also make future LPSP updates hard to merge. | Asset breakage, upgrade pain | Never add fields to LPSP structs. Use **sidecar C++ row structs** keyed by the same row name. Prefer child Blueprints and components over editing LPSP originals. |
| R5 | World Partition has limited baked-lighting support. | Conflicts with "baked lighting + streaming". | Use **classic persistent levels with streamed sublevels**, not World Partition. Mission maps are compact, so this is the better fit anyway. |
| R6 | A 40 FPS cap on a 60 Hz panel judders, because 40 does not divide 60. | Bad frame pacing | Section 5.3: the display must run at 40 or 80 Hz. The SteamOS limiter does this. |
| R7 | **LPSP is a weapons, character and AI pack, not an environment kit.** | "Multiple combat environments" need art. | Decide in Phase 1, after U12. Recommended: a style-matched low-poly modular kit from Fab (art, not a plugin). Fallback: build a kit in-editor (Modeling Tools or Geometry Script) with flat palette materials. |
| R8 | On the Deck, gyro and trackpads arrive as **mouse input** through Steam Input. | Glyphs flicker between keyboard and gamepad. Aim feel suffers. | The input-device switch ignores mouse *movement* and only reacts to keyboard and mouse *button* presses. Mouse delta is accepted alongside the gamepad. |
| R9 | Native Linux UE builds get less testing than Windows builds. | Platform-specific bugs | Native Linux Vulkan is primary. A Win64 build under Proton is kept as a comparison and escape hatch in Phase 5. |
| R10 | Vulkan PSO compilation stutter. | Hitches on first use of each effect | PSO precaching plus a bundled PSO cache recorded from playtests. Steam's Vulkan shader pre-caching also helps for Steam-distributed builds. |
| R11 | Git LFS quota. LPSP plus our content is likely several GB. | Pushes blocked, or cost | Check the GitHub LFS quota before the first push. Alternatives if it's too small: Azure DevOps (generous LFS), Diversion, or Perforce. |
| R12 | Changing the engine version mid-project. | LPSP or Blueprint breakage | Freeze the engine version after Phase 1. Upgrades only as a deliberate, tested task. |

---

## 3. Gap analysis

**Reuse** = LPSP as-is. **Extend** = small additions next to LPSP (child Blueprints, components, data). **New** = our own C++ and Blueprints.

| Requirement | LPSP v6.0 | Action |
|---|---|---|
| Walk, sprint, crouch, jump (plus lean, stamina) | Yes | **Reuse.** Add gamepad bindings. |
| Mouse aiming | Yes | **Reuse.** |
| Controller aiming | Not documented | **New:** gamepad IMC, look modifier (sensitivity, deadzone, curve, acceleration), aim assist. |
| Fire, reload, ADS, weapon switching | Yes | **Reuse.** |
| Fire modes | Semi / Auto / Burst / Safe | **Reuse.** |
| Recoil, sway, bob | Recoil in `DT_LPSP_WEP_Settings`, sway ("Lag") per state | **Reuse** and tune. |
| Camera shake | Not documented | Verify. **Extend** with camera-shake assets if missing. |
| AR, SMG, shotgun, pistol, sniper, explosive | 18 weapons incl. rocket launchers | **Reuse.** Assign categories and balance. |
| Data-driven weapon config | Data tables | **Reuse.** Add a sidecar `FDSWeaponBalanceRow` only for fields LPSP lacks (U4). No parallel weapon system. |
| Health | `BPAC_LPSP_Health` | **Reuse.** |
| Armor | No | **New:** `UDSArmorComponent`, which absorbs damage before LPSP health. |
| Death and respawn | Death → ragdoll → destroy; multiplayer spawn game mode | **New:** single-player game mode with checkpoint respawn. |
| Weapon pickup and inventory | Yes | **Reuse.** |
| Ammo, health and armor pickups | Not documented | **New:** `ADSPickupBase` with Blueprint children. Uses LPSP's Interaction system if it fits (U2). |
| Grenades and grenade count | Throw yes, count unknown | Verify (U7). **Extend** with a limited grenade inventory. |
| AI patrol, chase, attack | Yes | **Reuse.** |
| AI detect player | "Perception" mentioned, details unknown | Verify (U5). Standardise on `AIPerception` sight. |
| AI investigate sounds | Not documented | **New:** hearing sense, noise events from shots, explosions and sprinting, and an investigate branch reusing LPSP interest points. |
| AI take cover | Not documented | **New:** designer-placed cover points and a cheap EQS query. |
| AI reload | Not documented | Verify. **New** BT task if missing. |
| AI react to damage | Unknown | **New:** damage sense, then a hit reaction and a turn toward the attacker. |
| AI death | Ragdoll | **Reuse.** |
| Difficulty levels | No | **New:** `UDSEnemyDifficulty` data assets. |
| No AI processing far away | No | **New:** encounter volumes and significance tiers. |
| HUD | Crosshair, health bar, interface | **Extend:** armor, weapon, ammo, grenades, prompts, objectives. |
| Menus and settings | Multiplayer spawn and loadout UI only | **New:** CommonUI menu stack. |
| Missions, objectives, checkpoints, save | Loadout save only | **New:** C++ systems. |
| Glyphs | Xbox, PS5 and Switch icon sets | **Reuse** the Xbox set (same ABXY labels as the Deck). **Extend** with a Deck-styled set. |

---

## 4. Architecture

### 4.1 Principles

1. **LPSP stays the gameplay layer.** We don't rewrite it. We don't reparent LPSP classes to C++ unless Phase 1 shows a concrete need.
2. **C++ comes in through composition**: components, subsystems, game mode, settings, AI tasks, interfaces and function libraries, all `BlueprintCallable` or `BlueprintAssignable`.
3. **Child Blueprints over edits.** For example, `BP_DS_Player` is a child of LPSP's player character. Edits to LPSP originals are allowed only when no child or override works, and each one is logged in `docs/LPSP_MODIFICATIONS.md` for future LPSP updates.
4. **Data over code.** Mission, difficulty, graphics-preset and balance values live in data assets or tables. No recompile is needed to tune.
5. **Only first-party engine plugins**: CommonUI, CommonInput, EnhancedInput, SignificanceManager, GameplayTags, and optionally Geometry Script. No third-party plugins.

### 4.2 Layers

```
┌──────────────────────────────────────────────────────────────┐
│ Content (Blueprints, UMG, levels): BP_DS_*, WBP_DS_*, L_*    │
│   child BPs of LPSP classes, menus/HUD, mission maps         │
├──────────────────────────────────────────────────────────────┤
│ DeckShooter C++ module (Source/DeckShooter)                  │
│   Core | Missions | Save | Combat | AI | Input | UI          │
├──────────────────────────────────────────────────────────────┤
│ LPSP v6.0 (Blueprint): character, weapons, data tables,      │
│   health, inventory, interaction, AI BT tasks, VFX, audio    │
├──────────────────────────────────────────────────────────────┤
│ Unreal Engine (frozen version), first-party plugins only     │
└──────────────────────────────────────────────────────────────┘
```

### 4.3 C++ module layout (proposed)

```
Source/DeckShooter/
  Core/      UDSGameInstance, UDSGameUserSettings, UDSPlatformSubsystem (Deck detection, first-run preset),
             UDSGraphicsPresetData (data asset: per-preset scalability levels + extra cvars)
  Missions/  UDSMissionDefinition (PrimaryDataAsset), UDSMissionSubsystem (GameInstanceSubsystem),
             ADSMissionDirector (per map: ordered objectives), UDSObjective (EditInlineNew base) +
             Reach / Eliminate / Interact / Survive / Collect, ADSCheckpoint, ADSGameMode
  Save/      UDSSaveGame (profile + checkpoint snapshot, versioned), UDSSaveSubsystem (async save/load)
  Combat/    UDSArmorComponent, ADSPickupBase, FDSWeaponBalanceRow (only if U4 requires it),
             UDSFeedbackLibrary (camera shake + force feedback, respects settings)
  AI/        UDSEnemyDifficulty, ADSEncounterVolume, ADSCoverPoint, UEnvQueryGenerator_DSCoverPoints,
             UDSAISignificanceComponent, BT tasks/services as needed (e.g. UBTTask_DSReload)
  Input/     UDSInputModifier_Look (sensitivity, invert, deadzone, response curve, acceleration),
             UDSAimAssistComponent (gamepad: slowdown + light magnetism)
  UI/        UDSUIManagerSubsystem (CommonUI layer stack), small C++ widget bases only where logic needs it
Tests in Source/DeckShooter/Private/Tests (Automation Framework)
```

The AI items are provisional. Their final shape depends on U5 and U6: if LPSP's blackboard and controller can be extended, we add tasks to its tree and don't build a new one.

### 4.4 Weapons

- **LPSP's data tables are the weapon configuration system.** A new weapon = duplicate a weapon Blueprint, add rows to Settings, Magazines, Presets and Inventory, then configure the pickup. This is the documented LPSP workflow and needs no gameplay code.
- If damage, magazine size or reload time aren't table-driven (U4), add `DT_DS_WeaponBalance` (C++ row struct, keyed by LPSP's row name). It's read by a small component on `BP_DS_` weapon children. Reload "duration" is most likely a montage play rate, not a raw number.
- Each weapon fire reports an `AISense_Hearing` noise event (loudness by weapon class; suppressor attachment → lower).

### 4.5 Player

- `BP_DS_Player` (child of LPSP's player) adds `UDSArmorComponent`, `UDSAimAssistComponent` and feedback hooks.
- Damage path: incoming damage → armor absorbs (configurable ratio, armor depletes) → remainder goes to LPSP health → death notifies `ADSGameMode` → checkpoint respawn.
- FOV setting: change the **world** camera FOV only. The viewmodel FOV stays on LPSP's `MPC_FOV`, so weapons don't distort.
- Third-person toggle and time-scale keys (LPSP debug features) are removed from shipping input. They stay available in development builds.

### 4.6 AI

| Behaviour | Implementation |
|---|---|
| Patrol | LPSP Get Patrol Points + patrol routes placed per encounter. |
| Detect | `AIPerception` sight with per-difficulty radius, FOV and reaction delay. |
| Investigate | Hearing sense (shots, explosions, sprint footsteps, impacts) → blackboard `NoiseLocation` → go there, search with a timeout, return to patrol. Reuses LPSP interest-point logic where possible. |
| Chase and attack | LPSP Chase and Attack (fire, grenade, melee). Difficulty scales spread, burst length and reaction. |
| Cover | Designer-placed `ADSCoverPoint` markers. A custom EQS generator only iterates registered points near the AI, which is far cheaper than runtime cover generation. Scoring: one visibility trace to the player, distance, occupancy. |
| Reload | BT task when the magazine is empty or the AI is in cover with a low magazine. Uses LPSP's reload animation. |
| Damage reaction | Damage sense → face the attacker, a short stagger montage if available, and a chance to seek cover. |
| Death | LPSP ragdoll. |
| Difficulty | `UDSEnemyDifficulty` assets (Recruit / Regular / Veteran): health multiplier, accuracy, reaction time, perception radius, cover chance, grenade chance. Selected per mission start. |

**Processing budget** (initial targets, validated in Phase 1 and 5):

- **Encounter volumes:** enemies in an encounter only spawn or wake when the player approaches. Before that they don't exist or are dormant: BT stopped, no ticking, perception off.
- **Significance tiers** (distance + on-screen):
  - Tier 0, combat: full rate.
  - Tier 1, alerted but far: BT services at 0.5 s, perception at a reduced rate, animation update-rate optimisation on.
  - Tier 2, dormant: no BT, no tick, NavWalking movement, `OnlyTickPoseWhenRendered`.
- Sight traces are time-sliced (`AISense_Sight` `MaxTracesPerTick`).
- Starting caps: **at most 12 active enemies, at most 6 in combat at once.**

### 4.7 Missions, checkpoints and save

- `UDSMissionDefinition` holds: id (gameplay tag), name, description, thumbnail (soft reference), map (soft reference), unlock requirement, and par time. It's registered with the Asset Manager, so the mission list loads without loading the maps.
- `ADSMissionDirector` (one per map) holds an ordered list of instanced `UDSObjective` objects. It drives the HUD tracker and fires mission-complete.
- `ADSCheckpoint` trigger takes a snapshot of: mission id, checkpoint id, objective index, completed encounter ids, health, armor, inventory, ammo per weapon, and grenades. On death the game reloads that state; completed encounters stay dead.
- `UDSSaveGame` (versioned) holds the profile (unlocked missions, difficulty, best times) and one checkpoint snapshot. **Continue** resumes that snapshot. Saving is async, so there's no hitch on the Deck's storage.
- **No text entry anywhere** (slots are auto-named), so the on-screen keyboard is never needed.

### 4.8 UI (CommonUI)

- **CommonUI is required.** It gives correct gamepad focus and navigation, back-button handling, an input-routing layer stack, and platform glyphs through CommonInput controller data.
- Layers: Game (HUD) → GameMenu (pause) → Menu (main, mission select, settings, controls) → Modal (confirm dialogs).
- Screens: Main Menu (Play / Continue / Missions / Settings / Controls / Exit), Mission Select, Settings (Graphics / Display / Controls / Audio / Accessibility tabs), Controls (diagram with live glyphs), Pause, Game Over (Retry Checkpoint / Restart / Quit), Mission Complete (stats, Next / Menu).
- HUD: crosshair (LPSP), health (LPSP) + armor, weapon name, ammo `mag / reserve`, grenade count, interaction prompt with glyph, objective tracker, hit marker, damage direction indicator.
- **Glyphs:** default to the Xbox set, which has the same A/B/X/Y layout and labels as the Deck. Switch to a Deck-styled set when `UDSPlatformSubsystem` detects the Deck (Steam sets `SteamDeck=1` in the environment; verify on hardware). Glyphs only switch to keyboard and mouse on a **key or button press**, never on mouse movement (R8).
- Everything is authored at 1280×800 first, with a DPI scale rule for higher resolutions. Text legibility is verified on the 7" panel, which is a Deck Verified criterion.

### 4.9 Controls (Steam Deck / gamepad)

Your mapping is used as-is. Additions (marked ➕) cover LPSP actions you didn't assign.

| Input | Action |
|---|---|
| Left stick | Move |
| Right stick | Look |
| L2 / LT | Aim (ADS) |
| R2 / RT | Fire |
| A | Jump |
| B | Crouch (UI: back) |
| X | Reload · ➕ *hold* = interact / pick up |
| Y | Next weapon |
| L1 / LB | Sprint |
| R1 / RB | Grenade |
| Start | Pause |
| ➕ L3 | Sprint (alternative; many players expect it) |
| ➕ R3 | Melee (LPSP knife) |
| ➕ D-pad up | Laser / flashlight toggle |
| ➕ D-pad down | Cycle fire mode |
| ➕ D-pad left | Previous weapon |
| ➕ D-pad right | Show objectives |
| ➕ View / Select | Objectives / mission info |
| Gyro, trackpads | Work through Steam Input as mouse input (R8) |

- Remapping uses Enhanced Input player-mappable keys.
- No action requires a keyboard or mouse. Every menu works with the D-pad or stick plus A and B.
- Back buttons (L4/L5/R4/R5) are left to the player's Steam Input config.

### 4.10 Settings (`UDSGameUserSettings`, saved in GameUserSettings.ini)

| Group | Settings |
|---|---|
| Graphics | Preset (Low / Medium / High / Custom), resolution (PC; the Deck defaults to 1280×800 fullscreen), frame-rate cap (30 / 40 / 60 / Unlimited on PC), VSync, FOV (70–110, world only) |
| Controls | Mouse sensitivity, controller sensitivity X and Y, ADS sensitivity multiplier, invert Y, response curve, aim acceleration (Off / Low / Medium / High), inner and outer deadzone per stick, aim assist (On / Off; ➕ recommended, see section 8) |
| Feedback | Vibration on/off and strength |
| Audio | Master, Music, SFX, UI (sound classes and mix) |
| Accessibility | Subtitles on/off and size (for VO or barks, if added) |

Deadzone, curve and acceleration are applied in `UDSInputModifier_Look`, which reads the settings live. Stock `DeadZone` modifiers hold fixed per-asset values, so they can't do this.

---

## 5. Steam Deck rendering and performance

### 5.1 Project-wide render configuration (starting point)

```ini
; DefaultEngine.ini  [/Script/Engine.RendererSettings]
r.DynamicGlobalIlluminationMethod=0   ; no Lumen GI
r.ReflectionMethod=0                  ; reflection captures only (SSR per preset if affordable)
r.Shadow.Virtual.Enable=0             ; no Virtual Shadow Maps
r.Nanite.ProjectEnabled=False
r.AllowStaticLighting=True            ; baked lightmaps
r.GenerateMeshDistanceFields=False    ; saves memory and build time
r.RayTracing=False
r.DefaultFeature.AutoExposure=False   ; fixed exposure: cheaper and consistent
r.DefaultFeature.MotionBlur=False
r.PSOPrecaching=1
r.ShaderPipelineCache.Enabled=1       ; bundled PSO cache

; [/Script/LinuxTargetPlatform.LinuxTargetSettings]
+TargetedRHIs=SF_VULKAN_SM5
```

- **Deferred vs forward shading:** forward shading with MSAA can be cheaper and crisper for flat-shaded low-poly art with few lights. It's an **A/B test in Phase 1** (LPSP materials and decals may assume deferred), not a guess.
- **Lighting:** environments use baked static lighting. A stationary sun uses cascaded shadow maps (CSM) only for dynamic objects near the player. There are no dynamic shadow-casting point lights. Muzzle-flash lights cast no shadows and are disabled on Low.

### 5.2 Graphics presets (initial values, tuned by profiling)

| Setting | Low | Medium | High |
|---|---|---|---|
| Output resolution | 1280×800 | 1280×800 | 1280×800 |
| Internal resolution | 100% (dynamic resolution floor 75% if needed) | 100% | 100% |
| Anti-aliasing | FXAA | TAA | TAA (TSR only if profiling allows) |
| Dynamic shadows | 1 cascade, 1024, about 20 m | 2 cascades, 1024, about 35 m | 2–3 cascades, 2048, about 50 m |
| SSAO | Off | Half resolution | Full |
| Effects | Reduced particle counts, no particle lights | Standard | Standard + extra smoke and debris |
| Post-processing | Bloom low, no SSR | Bloom | Bloom + SSR (if affordable) |
| View distance and culling | Short (cull distance volumes) | Medium | Long |
| Textures | Medium | High | High |

- Presets are a `UDSGraphicsPresetData` asset: `sg.*` levels plus extra cvars. Tuning doesn't need code.
- First launch on the Deck selects **Medium + 40 FPS**.

### 5.3 Frame-rate cap and frame pacing

- An in-game cap of 30 / 40 / 60 is provided (`t.MaxFPS` / `SetFrameRateLimit` plus VSync).
- **40 FPS is only smooth when the display refreshes at 40 or 80 Hz.** On a 60 Hz panel a 40 FPS cap alternates 1- and 2-refresh frames and judders.
  - On the Deck the SteamOS Quick Access Menu frame limiter changes the panel refresh rate, so it gives correct pacing.
  - The Controls/Graphics screen explains this in one line, and the in-game cap stays for PC and docked use.
  - Pacing is verified with the Deck performance overlay's frame-time graph.

### 5.4 Budgets (40 FPS = 25.0 ms per frame)

| Metric | Target |
|---|---|
| Game thread | ≤ 18 ms (headroom for spikes and GC) |
| Render thread | ≤ 15 ms |
| GPU at 800p, Medium | ≤ 20 ms |
| 99th-percentile frame time in gameplay | ≤ 30 ms |
| Hitches outside loading | none > 50 ms in the scripted benchmark run |
| Active / in-combat AI | ≤ 12 / ≤ 6 |
| Mission load time (internal SSD) | ≤ 10 s |
| Memory | Baseline measured in Phase 1; initial target ≤ 4 GB CPU-side |

### 5.5 Stutter, loading and memory

- PSO precaching, plus a recorded bundled PSO cache from playtests of every mission, shipped in `Build/Linux/PipelineCaches`.
- Garbage collection tuned (incremental where available). No spawn or destroy churn for projectiles, VFX and decals: pooling, where LPSP allows it.
- Soft references in mission and UI data. A loading screen during map travel. IoStore and pak defaults with Oodle.
- Texture streaming pool sized per preset. Low-poly palette textures are small, so this mostly caps VFX textures.

### 5.6 Level construction rules

- Persistent level + streamed sublevels per section, with streaming triggered by volumes ahead of the player. **No World Partition** (R5).
- Modular kit pieces as instanced meshes (ISM or HISM, or Packed Level Actors) to cut draw calls. Cull distance volumes. Per-mesh max draw distance for small props.
- Precomputed visibility volumes (evaluated in Phase 5) reduce occlusion-query cost on the CPU.
- Navmesh per sublevel, encounter volumes, cover points, patrol routes, and checkpoints at every encounter boundary.

---

## 6. Development workflow

### 6.1 Who does what

| Work | Claude (cloud session) | You |
|---|---|---|
| C++, config, Python editor scripts, docs | Writes them | Reviews |
| Compile, automation tests, cook, package | **On your PC**, through a folder you share with this session (Claude desktop app → Settings → Claude Code → Remote Control), or in a Claude Code session running on your PC | Keeps the PC online |
| Data tables, input mappings, actor placement, level blockout | Scripted through Unreal's Python API | Visual review |
| Blueprint graph wiring, UMG layout polish, art pass | Exact step-by-step instructions (Python can't reliably author Blueprint graphs) | Executes in the editor |
| Playtesting and game feel (recoil, aim assist, AI fairness) | **Can't do it** | Plays and reports |
| Steam Deck runs | Analyses logs, CSV captures and Insights traces | Runs the builds on the Deck |

Without a connected PC, the fallback is that you run builds and paste logs. It works but is slow, and every compile error costs a round trip.

### 6.2 Testing

- **Automation tests** run headless with `UnrealEditor-Cmd … -ExecCmds="Automation RunTests DeckShooter;Quit" -unattended -nullrhi`. They cover:
  - armor and damage maths
  - save/load round trip and save versioning
  - settings serialisation and apply
  - mission state machine
  - look-modifier maths
- **Functional tests** (test maps, `AFunctionalTest`) cover:
  - fire rate matches configured RPM
  - time-to-kill per weapon and difficulty
  - each pickup's effect
  - checkpoint respawn restores the snapshot
  - AI hears a shot and investigates within N seconds
  - AI uses cover and reloads
- **Gym map** `L_DS_Gym`: every mechanic and AI behaviour can be triggered on demand. Used for manual checks and Deck profiling.

### 6.3 Profiling and Deck deployment

- Builds are pushed to the Deck in developer mode with Valve's **SteamOS Devkit Client**, or copied over and added as a non-Steam game.
- `-csvprofile` captures go to PerfReportTool (ships with the engine). Unreal Insights traces stream from the Deck to your PC (`-tracehost=<PC-IP> -trace=default,gpu,memory`). The Deck's own overlay is used for quick checks.
- A **scripted benchmark route** per mission (fixed path plus a staged fight) makes runs comparable between builds.
- **Linux packaging:**
  - From Windows: Epic's Linux cross-compile toolchain matching the engine version.
  - From a Linux PC: natively.
  - A Win64 build under Proton is kept for comparison (R9).

---

## 7. Roadmap and exit criteria

### Phase 0: Setup (you)
1. **Make the GitHub repo private** (R1).
2. Install the engine version Fab offers for LPSP v6.0 (newest available; the docs use 5.6). Create the project from LPSP named `DeckShooter`, and confirm `L_LPSP_Playground` plays.
3. Install Git LFS and clone this repo. Move the project so the `.uproject` sits at the repo root, then commit. The `.gitignore` and `.gitattributes` are already here. Check the LFS quota (R11).
4. Share the project folder with this session, or start a local Claude Code session in it (section 6.1).
5. On Windows: install the Linux cross-compile toolchain. On the Deck: enable developer mode and pair the SteamOS Devkit Client.

**Exit:** the project opens and plays. Claude can run `UnrealEditor-Cmd` and the build tool against it.

### Phase 1: Inspection and Deck baseline
1. Run an editor Python script that dumps to `docs/inspection/*.json`:
   - every Blueprint under `/InfimaGames` with its parent, components, variables, interfaces, dispatchers and Tick usage
   - all data table rows
   - IMC and IA mappings
   - behavior trees and blackboard keys
   - the AI controller's perception config
   - project render settings and enabled plugins
2. Write `docs/ARCHITECTURE.md` (the LPSP system map) and resolve U1–U12.
3. Package an unmodified Linux Development build and a Deck-config build (section 5.1) of the Playground. Profile both on the Deck. Run the deferred-vs-forward A/B test. Verify gamepad, rumble and Deck detection on hardware.

**Exit:** architecture map, Deck baseline numbers, a final reuse/extend/new list, and the engine version frozen.

### Phase 2: Core gameplay
1. C++ module, build pipeline, automation-test harness.
2. Input: gamepad IMC, look modifier, aim assist, debug-binding cleanup.
3. Player: `BP_DS_Player`, armor, FOV hook, camera shake, force feedback, death → game mode.
4. Weapons: audit all 18, assign categories, balance pass, grenade count, noise events.
5. Pickups: ammo, health, armor, grenades. Weapon pickups reuse LPSP.
6. AI: perception, investigate, cover, reload, damage reaction, difficulty assets, encounter volumes, significance.

**Exit:** the gym map exercises every mechanic and behaviour, the automated tests pass, and the gym holds ≥ 40 FPS on the Deck (Medium) with 8 active enemies.

### Phase 3: Game systems
Single-player game mode, checkpoints, mission subsystem, save, CommonUI menus (all screens in 4.8), settings (4.10), and the HUD.

**Exit:** the full loop works **with only a gamepad connected**: main menu → mission → death → checkpoint → completion → save → Continue. Save, load and settings tests pass.

### Phase 4: Levels (3 missions for v1)
| Mission | Concept | Focus |
|---|---|---|
| M1 | Compound infiltration | Linear and teaches mechanics. Patrols and investigate behaviour. 8–10 enemies. |
| M2 | Industrial yard | Semi-open arenas, cover combat, flanking. 20–25 enemies in 5 encounters. |
| M3 | Assault and defend | Vertical layout, explosive weapons, a survive-the-timer objective. |

Each mission gets baked lighting, streamed sections, a navmesh, checkpoints at encounter boundaries, and pickups placed for pacing. The environment-art decision (R7) is made before this phase.

**Exit:** every mission is playable start to finish on the Deck (Medium) within the section 5.4 budgets.

### Phase 5: Optimization
Profile every mission on the Deck. Cut game-thread cost (Blueprint Tick, AI, animation), draw calls (instancing, culling), GPU cost (shadows, post-processing, overdraw from VFX) and memory. Record and bundle the PSO cache. Compare against the Proton build.

**Exit:** Low and Medium meet the budgets in all missions. High reaches 40 FPS, or its cost is documented. No hitches > 50 ms in benchmark runs.

### Phase 6: Final build
Linux Shipping package, then a Deck test matrix:
- cold boot to gameplay
- every setting applied and persisted
- 30/40/60 caps with matching refresh rates
- suspend and resume
- gamepad-only full playthrough
- docked external display
- microSD install load times

Then a self-check against Valve's Deck Verified categories (Input, Seamlessness, Display, System Support).

**Exit:** all checks pass on real Deck hardware. **Only then is the game called Steam Deck compatible.**

---

## 8. Decisions needed now

1. **Make the repo private** before any LPSP content is pushed. *(Required.)*
2. **Engine version:** the newest Fab offers for LPSP v6.0, frozen after Phase 1.
3. **Name:** keep `DeckShooter` for the project and module?
4. **Build access:** share the project folder with this session (recommended) or paste logs manually.
5. **Development PC OS:** Windows (cross-compile toolchain) or Linux (native)?
6. **Environment art:** a style-matched low-poly modular kit (recommended) or an in-editor-built kit.
7. **v1 scope:** 3 missions (recommended) and 3 difficulties.
8. **Aim assist:** add it (recommended). Controller FPS aiming without slowdown or magnetism feels poor on sticks, and the spec only asks for acceleration.
9. **Steamworks:** not needed for v1 (Deck detection uses the environment variable). Only needed for achievements, cloud saves or Steam Input action sets.

---

## Sources

- Fab listing, Low Poly Shooter Pack v6.0: https://www.fab.com/listings/90ba076a-dc9a-4782-9ac8-dc2ed4f06405
- LPSP docs home: https://docs.infimagames.com/product/low-poly-shooter-pack
- Quick Start Guide: https://docs.infimagames.com/product/low-poly-shooter-pack/getting-started/quick-start-guide
- Project Structure: https://docs.infimagames.com/product/low-poly-shooter-pack/getting-started/project-structure-overview
- Documentation overview (weapons, health, AI, widgets, game modes): https://docs.infimagames.com/product/low-poly-shooter-pack/documentation/overview
- Inputs guide: https://docs.infimagames.com/product/low-poly-shooter-pack/guides-and-faq/overview/player-character/how-to-modify-the-inputs
- Fire rate and fire mode guide: https://docs.infimagames.com/product/low-poly-shooter-pack/guides-and-faq/overview/weapons/how-to-modify-weapon-fire-rate-and-fire-mode
- FAQ: https://docs.infimagames.com/product/low-poly-shooter-pack/guides-and-faq/faq
