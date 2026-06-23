# Polytopia RE — Complete Session Reference

**Purpose:** Everything needed to reproduce this reverse-engineering session from a fresh machine or new chat. Read this file first.

**Game:** The Battle of Polytopia (Epic macOS). Unity **IL2CPP** — no recoverable C# source; logic is native ARM64 in `GameAssembly.dylib` plus `global-metadata.dat`.

**Versions (from `buildsummary.txt` at time of session):**

| Field | Value |
|-------|-------|
| Semantic version | 2.15.1.15081 |
| Game version | 116 |
| Game Logic Data version | 25 |
| Bundle ID (Epic) | `com.midjiwan.polytopia.epic` |
| Backend | `https://polytopia-prod.net/` |

**Il2CppDumper run:** v6.7.46, Metadata/Il2Cpp version **31**.

### Already done on this install (skip if outputs exist)

These were produced in the original session and are checked into / present under the game folder:

- `reverse_engineering/il2cpp_dump/` — full dump (dump.cs, script.json, il2cpp.h, DummyDll/)
- `reverse_engineering/GameAssembly_arm64.dylib` — arm64 slice for Ghidra/xref tools
- `reverse_engineering/run_il2cpp_dump.sh` — re-run after game patches
- `reverse_engineering/GHIDRA.md` — Ghidra import guide
- `reverse_engineering/xref_lookup.py`, `xref_callers.py`, `xref_callees.py` — ARM64 xref helpers
- `polytopia_extracted/` — sprites/textures from `extract_polytopia_assets.py` (cosmetic only)

**Not done on this machine:** Ghidra was not installed/verified; no end-to-end decompilation session was run locally. Everything below still works via `dump.cs` + Python xrefs without Ghidra.

### For new Cursor / agent sessions

1. Read this file.
2. If dump is missing or game updated → `./reverse_engineering/run_il2cpp_dump.sh`.
3. Search `dump.cs` using Part C line anchors (re-verify after updates).
4. Use `xref_*.py` for caller/callee graphs; use Ghidra only when you need decompiled bodies.

---

## Part A — From zero to “this point” (checklist)

Do these in order. After completion you have: IL2CPP dump, Ghidra-ready binary, searchable `dump.cs`, and the knowledge below.

### Step 1: Confirm install layout & IL2CPP

Workspace root = Epic game folder containing `Polytopia.app/`. Required files:

```
Polytopia.app/Contents/Frameworks/GameAssembly.dylib          (~152MB universal: arm64 + x86_64)
Polytopia.app/Contents/Resources/Data/il2cpp_data/Metadata/global-metadata.dat  (~15MB)
Polytopia.app/Contents/Resources/Data/ScriptingAssemblies.json
Polytopia.app/Contents/MacOS/Polytopia                           (Unity player executable)
```

**How to tell it's IL2CPP (not Mono):**

- `il2cpp_data/Metadata/global-metadata.dat` exists under `Resources/Data/`
- `ScriptingAssemblies.json` lists `GameLogicAssembly.dll`, `PolytopiaAssembly.dll`, etc., but those DLLs are **not** on disk as managed assemblies — only inside the IL2CPP metadata
- No `Managed/` folder with real game DLLs; game code is in `GameAssembly.dylib`

**Always thin to arm64** before Il2CppDumper or Ghidra — the universal dylib triggers an interactive platform prompt and can hang headless runs:

```bash
file Polytopia.app/Contents/Frameworks/GameAssembly.dylib
# expect: Mach-O universal binary with 2 architectures: [x86_64] [arm64]
```

### Step 2: Install .NET 6 runtime (for Il2CppDumper)

Homebrew cask may need sudo. Portable install worked in session:

```bash
curl -sSL https://dot.net/v1/dotnet-install.sh | bash /dev/stdin --channel 6.0
export PATH="$HOME/.dotnet:$PATH"
dotnet --version   # expect 6.x
```

### Step 3: Install Il2CppDumper (first time only)

```bash
cd reverse_engineering/tools
curl -sL -o Il2CppDumper.zip \
  "https://github.com/Perfare/Il2CppDumper/releases/download/v6.7.46/Il2CppDumper-net6-v6.7.46.zip"
unzip -o Il2CppDumper.zip -d Il2CppDumper
```

Edit `Il2CppDumper/config.json` — set `"RequireAnyKey": false` for non-interactive runs.

### Step 4: Run IL2CPP dump

```bash
cd reverse_engineering
chmod +x run_il2cpp_dump.sh
./run_il2cpp_dump.sh
```

**Manual equivalent:**

```bash
ROOT="$(pwd)"   # game install dir
lipo -thin arm64 -output reverse_engineering/GameAssembly_arm64.dylib \
  Polytopia.app/Contents/Frameworks/GameAssembly.dylib

export PATH="$HOME/.dotnet:$PATH"
dotnet reverse_engineering/tools/Il2CppDumper/Il2CppDumper.dll \
  reverse_engineering/GameAssembly_arm64.dylib \
  Polytopia.app/Contents/Resources/Data/il2cpp_data/Metadata/global-metadata.dat
# Then move dump.cs, script.json, il2cpp.h, stringliteral.json, DummyDll/ to il2cpp_dump/
```

**Success looks like:** `Metadata Version: 31`, `Il2Cpp Version: 31`, `Dumping... Done!`

**Pitfalls:**

| Problem | Fix |
|---------|-----|
| `Select Platform: 1.64bit 2.64bit` hang | Use `lipo -thin arm64` slice, not universal dylib |
| `Cannot read keys... Console.Read` | `RequireAnyKey: false` in config.json |
| Output not in `il2cpp_dump/` | Dumper writes beside `Il2CppDumper.dll`; `run_il2cpp_dump.sh` moves files |
| `dotnet not found` | Install per Step 2, add to PATH |
| `brew install --cask dotnet-runtime` needs sudo | Use portable `dotnet-install.sh` to `~/.dotnet` instead |
| Homebrew Ghidra needs sudo | Download zip from ghidra-sre.org |

### Step 5: Verify dump outputs

```
reverse_engineering/il2cpp_dump/
  dump.cs              ~38MB
  script.json          ~107MB
  il2cpp.h             ~104MB
  stringliteral.json   ~2MB
  DummyDll/            GameLogicAssembly.dll, PolytopiaAssembly.dll, PolytopiaBackendBase.dll, ...
reverse_engineering/GameAssembly_arm64.dylib
```

Quick sanity check:

```bash
rg "^public class GameState" reverse_engineering/il2cpp_dump/dump.cs
rg "^public class MapRenderer" reverse_engineering/il2cpp_dump/dump.cs
ls reverse_engineering/il2cpp_dump/DummyDll/ | grep -iE "polytopia|gamelogic"
```

### Step 6: Install Ghidra (optional but needed for implementation RE)

```bash
brew install --cask ghidra
# or download from https://ghidra-sre.org/
```

1. New project → Import `reverse_engineering/GameAssembly_arm64.dylib`
2. Format: **Mach-O**, language **AARCH64:LE:64:v8A**
3. Analyze (10–30+ minutes)
4. Script Manager → add `reverse_engineering/tools/Il2CppDumper/`
5. Run **`ghidra_with_struct.py`** → pick `il2cpp_dump/script.json` + `il2cpp_dump/il2cpp.h`
6. Functions rename to `ClassName$$MethodName`; open Decompiler on any RVA from `dump.cs`

See also `reverse_engineering/GHIDRA.md`.

**Optional .NET stub browser:** Open `il2cpp_dump/DummyDll/GameLogicAssembly.dll` in ILSpy or dnSpyEx — signatures only, empty bodies.

### Step 7: Optional — extract visual assets (not logic)

```bash
pip install UnityPy   # if needed
python3 extract_polytopia_assets.py
# → polytopia_extracted/sprites|textures|audio/
```

Sprites are **cosmetic**; board state at runtime comes from `GameState.Map`, not PNG files.

### Step 8: You are now at “this point”

You can: search `dump.cs` for types; jump to RVAs in Ghidra; run Python xref scripts below; trace map state vs rendering using Parts C–E.

---

## Part B — Paths & repo files

| What | Path |
|------|------|
| App bundle | `Polytopia.app/` |
| Universal binary | `Polytopia.app/Contents/Frameworks/GameAssembly.dylib` |
| **arm64 slice (always use for dump/Ghidra)** | `reverse_engineering/GameAssembly_arm64.dylib` |
| IL2CPP metadata | `Polytopia.app/Contents/Resources/Data/il2cpp_data/Metadata/global-metadata.dat` |
| Assembly manifest | `Polytopia.app/Contents/Resources/Data/ScriptingAssemblies.json` |
| Il2CppDumper | `reverse_engineering/tools/Il2CppDumper/` |
| Dump outputs | `reverse_engineering/il2cpp_dump/` |
| Dump script | `reverse_engineering/run_il2cpp_dump.sh` |
| Xref lookup | `reverse_engineering/xref_lookup.py` |
| Xref callers | `reverse_engineering/xref_callers.py` |
| Xref callees | `reverse_engineering/xref_callees.py` |
| Ghidra guide | `reverse_engineering/GHIDRA.md` |
| Asset extractor | `extract_polytopia_assets.py` |
| Extracted assets | `polytopia_extracted/` |
| Build metadata | `buildsummary.txt` |

### Game assemblies (`ScriptingAssemblies.json`)

These are the logical C# assemblies compiled into IL2CPP. Bodies live in `GameAssembly.dylib`; browse signatures in `DummyDll/` or `dump.cs`.

| Assembly | Role |
|----------|------|
| **GameLogicAssembly.dll** | Simulation: `GameState`, combat, commands, map data, serialization |
| **PolytopiaAssembly.dll** | Client: UI, `MapRenderer`, `GameManager`, reactions, rendering |
| **PolytopiaBackendBase.dll** | Online: SignalR, `GameViewModel`, server sync |
| I2Localization.dll | Localization |
| Unity.* / DOTween / Newtonsoft.Json | Engine & third-party |

Full manifest: `Polytopia.app/Contents/Resources/Data/ScriptingAssemblies.json` (~180 entries).

### Native binaries (import to Ghidra separately if needed)

| Library | Path |
|---------|------|
| Game logic (IL2CPP) | `GameAssembly.dylib` → use arm64 slice |
| Unity engine | `Polytopia.app/Contents/Frameworks/UnityPlayer.dylib` (huge; skip usually) |
| Epic Online Services | `Polytopia.app/Contents/PlugIns/libEOSSDK-Mac-Shipping.dylib` |
| Steam API | `Polytopia.app/Contents/PlugIns/libsteam_api.dylib` |

### Which tool for which job

| Goal | Tool |
|------|------|
| Class/method/field names, RVAs | `dump.cs` (grep) or `DummyDll/*.dll` in ILSpy/dnSpyEx |
| Method **bodies** / control flow | Ghidra + `GameAssembly_arm64.dylib` after Il2CppDumper script |
| String literals | `stringliteral.json` or Ghidra Search → Strings |
| Sprites/textures/audio | `extract_polytopia_assets.py` |
| Online API shapes | `PolytopiaBackendBase.dll` stubs + Ghidra on networking code |

**IL2CPP reality:** DummyDll and `dump.cs` show signatures and field layouts; **implementations are only in native code**.

---

## Part C — Searching & cross-referencing (repeatable)

### C.1 Search `dump.cs` with ripgrep

```bash
cd reverse_engineering/il2cpp_dump

# Core simulation
rg "^public class (GameState|MapData|TileData|UnitState|PlayerState)" dump.cs
rg "^public class (CommandBase|ActionBase)" dump.cs

# Rendering
rg "^public class (MapRenderer|Tile|CityRenderer|PolytopiaSpriteRenderer)" dump.cs

# Session / persistence
rg "^public class (ClientBase|LocalGameData|GameManager)" dump.cs

# By behavior
rg "Serialize\(BinaryWriter" dump.cs | head
rg "ImprovementState|CommandStack|ActionStack" dump.cs | head
```

**Reading stubs:**

- `// Image N: GameLogicAssembly.dll` — which logical DLL
- `// RVA: 0x2D4F6C0 Offset: ... VA: 0x2D4F6C0` — address for Ghidra (after symbol import)
- `public int currency; // 0x9C` — field offset in managed layout

### C.2 `dump.cs` line anchors (Game v116 — will drift on updates)

| Symbol | ~Line in dump.cs |
|--------|------------------|
| `MapRenderer` | 371960 |
| `ClientBase` | 370515 |
| `ClientActionManager` | 370046 |
| `MapExtensions.ToPosition` | 416010 |
| `Tile` (game, not Unity Tilemap) | 418476 |
| `TerrainRenderer` | 418396 |
| `City` / `CityRenderer` | 416962 / 417058 |
| `PrefabManager` | 386004 |
| `GameManager` | 379483 |
| `MapData` | 774333 |
| `TileData` | 774607 |
| `CommandType` enum | 773700 |
| `GameState` | 776002 |
| `ImprovementState` | 776587 |
| `PlayerState` | 776687 |
| `UnitState` | 776856 |
| `IBinarySerializable` | 779448 |
| `GameLogicData` | 783236 |
| `WorldCoordinates` | 780054 |

### C.3 Resolve address ↔ symbol

```bash
python3 reverse_engineering/xref_lookup.py 0x2D4F6C0 0x2CDC5DC
# 0x2d4f6c0 -> MapRenderer$$RenderMap
```

Uses `script.json` — finds the greatest method address ≤ target (IL2CPP symbol table is sorted by RVA).

### C.4 Find **callers** of a function (ARM64 BL scan)

```bash
python3 reverse_engineering/xref_callers.py 0x2D4F6C0   # MapRenderer$$RenderMap
python3 reverse_engineering/xref_callers.py 0x2D500E0   # MapRenderer$$Refresh
python3 reverse_engineering/xref_callers.py 0x2CDC5DC   # Tile$$Render
```

Algorithm: scan first 72MB of `GameAssembly_arm64.dylib` for ARM64 `BL` (`opcode >> 26 == 0b100101`); decode 26-bit signed PC-relative offset; map call site to enclosing symbol via `script.json`.

### C.5 Find **callees** inside a function

```bash
python3 reverse_engineering/xref_callees.py 0x2D4F6C0              # RenderMap → next symbol
python3 reverse_engineering/xref_callees.py 0x2D4F6C0 0x2D500E0    # explicit range
python3 reverse_engineering/xref_callees.py 0x2CDC5DC 0x2CDE0FC    # Tile$$Render
```

Counts BL targets within `[start, end)`. End defaults to the next method in `script.json`.

### C.6 Callee helper (inline reference)

```python
def callees(func_start: int, func_end: int, methods, data):
    names = {}
    for off in range(func_start, min(func_end, len(data) - 4), 4):
        insn = struct.unpack_from("<I", data, off)[0]
        if (insn >> 26) != 0b100101:
            continue
        imm = insn & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        dest = off + (imm << 2)
        n = sym(dest, methods)
        names[n] = names.get(n, 0) + 1
    return names

def sym(addr, methods):
    m = [x for x in methods if x["Address"] <= addr]
    return m[-1]["Name"] if m else f"?@{addr:#x}"

# Example: MapRenderer$$RenderMap = 0x2D4F6C0 .. 0x2D500E0
# Example: Tile$$Render = 0x2CDC5DC .. 0x2CDE0FC
# Prefer: python3 reverse_engineering/xref_callees.py <start> [end]
```

### C.7 Useful log strings (`stringliteral.json` / Ghidra)

| String | Implies |
|--------|---------|
| `{0} Render map ({1}x{2}) tilecount {3}` | Inside `MapRenderer.RenderMap` |
| `{0} Refreshing map...` | Inside `MapRenderer.Refresh` |
| `State not initialized properly, exiting game (gamestate {0}, maprenderer {1}` | Startup guard |
| `[GameLogicData] Loaded database: {0}` | Rules JSON load |

### C.8 Ghidra quick reference

- **Navigate:** Go to `dump.cs` RVA (e.g. `2D4F6C0`) after Il2CppDumper script
- **Search:** Program Text → `MapRenderer$$`, `Tile$$`, `GameState$$`
- **Strings:** Search → For Strings → cross-reference
- **Decompiler:** Window → Decompile at cursor

Symbols are mangled as `Namespace.Class$$Method` (Il2CppDumper convention).

---

## Part D — Game state & map data (simulation layer)

### D.1 Core principle

```mermaid
flowchart TB
    subgraph static ["Static (read-only during match)"]
        GLD["GameLogicData\n(JSON in Unity TextAssets)"]
        GLD --> units["UnitData, TechData, TribeData..."]
    end

    subgraph runtime ["Runtime (mutable)"]
        GS["GameState"]
        GS --> Map["MapData → TileData[]"]
        GS --> PS["List PlayerState"]
        GS --> CS["CommandStack"]
        GS --> AS["ActionStack"]
        Map --> Tile["TileData\n(unit, improvement, resource, owner)"]
    end

    subgraph session ["Session / persistence wrappers"]
        CB["ClientBase\ninitial + current + target GameState"]
        LGD["LocalGameData / HotseatGameData"]
        Server["GameDataViewModel\nbyte[] SerializedGameState"]
    end

    static -.->|"lookup rules"| runtime
    runtime --> session
    session -->|"OnStateUpdated"| views["MapRenderer / Tile views"]
```

| Layer | Authoritative? | Types |
|-------|----------------|-------|
| Simulation | **Yes** | `GameState`, `MapData`, `TileData`, `UnitState`, `PlayerState` |
| Static rules | Read-only at runtime | `GameLogicData` (JSON via `PolytopiaDataHolder`) |
| Views | **No** — synced from sim | `MapRenderer`, `Tile`, `Unit`, `Building`, `City` Unity objects |

Access at runtime: `GameManager.GameState`, `ClientBase.currentGameState`.

### D.2 `GameState` fields (GameLogicAssembly)

```
Version, Seed
CurrentTurn, CurrentPlayerIndex, CurrentUnitId
CurrentState: Lobby | Started | FinalTurn | Ended
Settings: GameSettings
Map: MapData
PlayerStates: List<PlayerState>
CurrentCommand: ushort (index into command log)
CommandStack: List<CommandBase>
ActionStack: List<ActionBase>
pendingCommandTriggers
randomHash: XXHash
GameLogicData (via property; static rules lookup)
```

Methods of note: `TryGetUnit`, `TryGetPlayer`, `EndPlayerTurn`, `GetCommandStack`/`LoadCommandStack`, `Serialize`/`Deserialize`.

**`GameState.State` enum:** Unknown=0, Lobby=1, Started=2, FinalTurn=3, Ended=4.

### D.2b `ClientBase` session fields (PolytopiaAssembly)

Holds multiple copies of simulation state for sync/replay:

```
initialGameState      // 0x30
currentGameState      // 0x38
targetGameState       // 0x40
lastTurnGameState     // 0x78
lastSeenCommand(s)    // 0x60 / 0x80
ActionManager         // ClientActionManager
```

Key methods: `OnStateUpdated` (0x2C28044, calls `RenderMap` on full resync), `UpdateGameState`, `ApplyTargetState`.

### D.3 `MapData`

```
ushort width, height
TileData[] tiles     // flat; index = WorldCoordinates.ToIndex(width)
WorldContinent[] continents
```

### D.4 `TileData` (per-cell simulation)

| Field | Role |
|-------|------|
| `coordinates` | Grid x,y |
| `terrain`, `climate`, `altitude` | Terrain type |
| `effects` | Flood, swamp, tentacle, algae |
| `owner`, `capitalOf` | Territory |
| `rulingCityCoordinates` | Which city rules this tile |
| `explorers` | Per-player fog-of-war |
| `improvement` | `ImprovementState` — **city/building lives here** |
| `resource` | `ResourceState` |
| `unit` | `UnitState` (unit on this tile) |
| `hasRoad`, `hasRoute`, `hadRoute` | Transport |
| `shorelines` | Coast data for rendering |
| `upgradeTech`, `availablePopulation` | City/production |

**No separate city array.** City = `ImprovementState` on a tile; borders/territory use `owner` + `rulingCityCoordinates`.

### D.5 `ImprovementState` (city/building state)

`type`, `level`, `population`, `production`, `borderSize`, `name`, `rewards`, `effects`, `connectedToCapitalOfPlayer`, `founded`, `xp`, etc.

### D.6 `UnitState`

`id`, `owner`, `coordinates`, `home`, `health`, `moved`, `attacked`, `effects` (Frozen, Poisoned, …), `leader`/`follower` (multi-tile units), `UnitData` ref.

### D.7 `PlayerState`

`currency`, `score`, `tribe`, `skinType`, `availableTech`, `tasks`, `relations`, `messages`, `aggressions`, `knownPlayers`, `aiState`, resign/wipe indices, etc.

### D.8 `GameLogicData` (static, versioned)

Dictionaries: `units`, `tribes`, `terrains`, `resources`, `tech`, `improvements`, `tasks`, `skinData`, `diplomacyData`.

Loaded: `PolytopiaDataHolder.gameLogicDatas[]` → `PolytopiaDataManager.LoadGameLogicData(version)`. Constant `GAME_LOGIC_DATA_VERSION = 25` in dump.

### D.9 Command / action / reaction pipeline

```
Player input
  → CommandBase (Move, Attack, Research, EndTurn, …)
  → ActionManager.ExecuteCommand
  → ActionBase stack mutates GameState (KillUnit, CaptureCity, Explore, …)
  → ClientActionManager runs ReactionBase queue (animations)
  → MapRenderer.Refresh / UpdateTileReaction → views updated
```

**CommandType** (subset): None, Build, Attack, Move, Capture, Research, Train, EndTurn, HealOthers, Promote, Resign, Disband, CityReward, … (see dump.cs ~773700).

### D.10 Persistence

| Wrapper | Contents |
|---------|----------|
| `ClientBase` | `initialGameState`, `currentGameState`, `targetGameState`, `lastTurnGameState`, `lastSeenCommand(s)` |
| `LocalGameData` | `initialGameState`, `currentGameState`, `lastSeenCommand` |
| `HotseatGameData` | + `lastTurnGameState`, `lastSeenCommands[]` per player |
| `GameDataViewModel` | `InitialGameStateData`, `CurrentGameStateData` as `byte[]` (online) |

Format: `IBinarySerializable` + `BinaryWriter`/`BinaryReader` + version int (`SerializationHelpers.ReadVersion`).

Local files: `SyncedLocalGameDataManageriOS` writes `byte[]` to `Application.persistentDataPath`, iCloud sync. Names like single-player, pass-and-play prefix, weekly challenge prefix.

### D.11 Key RVAs — simulation (v116)

| Symbol | RVA |
|--------|-----|
| `GameState$$Serialize` | 0x7E72EC |
| `GameState$$Deserialize` | 0x7E7730 |
| `MapData$$Serialize` | 0x7D62B8 |
| `ClientBase$$OnStateUpdated` | 0x2C28044 |
| `ClientBase$$UpdateGameState` | 0x2C30FE0 |
| `ClientBase$$ApplyTargetState` | 0x2C30CC4 |
| `GameManager$$get_GameState` | 0x2D9FEF4 |

---

## Part E — Board rendering (view layer)

### E.1 Not Unity Tilemap

Custom **isometric sprite stack**: one `Tile` MonoBehaviour per grid cell, parented under `LevelManager.TileHolder`. Units under `LevelManager.UnitHolder`. Driven by `MapRenderer` reading `GameManager.GameState.Map`.

### E.2 Pipeline diagram

```
GameState.Map (TileData[])
        │
        ▼
MapRenderer.RenderMap()     ← full build (match start, state resync)
MapRenderer.Refresh()       ← incremental (during play)
        │
        ▼
Per cell: Tile GameObject
        │
        ▼
Tile.Render()
  ├─ RenderTerrain          → TerrainRenderer.UpdateGraphics, SkinVisualsRenderer.SkinTile
  ├─ RenderShorelines       → ShoreLineContainer (N/S/E/W)
  ├─ RenderResource         → PrefabManager → Resource.UpdateObject
  ├─ RenderImprovement      → Building/City → CityRenderer.RefreshCity
  ├─ RenderUnit             → Unit.CreateUnit (PrefabManager)
  ├─ RenderBorder           → BorderContainer
  ├─ TransportContainer.Render
  ├─ TentacleContainer.Render
  ├─ fog (IsHidden, fogOfWarRenderer)
  └─ BatchSprites           → combined mesh; PolytopiaSpriteRendererManager
```

### E.3 `MapRenderer` constants

| Constant | Value |
|----------|-------|
| `TILE_WIDTH` | 0.9622 |
| `TILE_HEIGHT` | 0.576 |
| `TILE_WIDTH_HALF` | 0.4811 |
| `TILE_HEIGHT_HALF` | 0.288 |
| `TILE_VERTICAL_OFFSET` | -0.223 |
| `DEPTH_INCREASE_PER_ROW` | 100 |

**Sort offsets** (added to row depth `y * 100`):

| Offset | Layer |
|--------|--------|
| 0 | Borders back |
| 1 | Terrain |
| 2 | Transport / world object |
| 3 | Terrain features |
| 4 | Resource outline |
| 5 | Resources |
| 6 | Houses |
| 97 | Walls |
| 98 | Buildings |
| 99 | Borders front |

### E.4 `RenderMap` steps (binary-verified callees, RVA 0x2D4F6C0–0x2D500E0)

Named BL targets from `xref_callees.py` (v116):

| Callee | Role |
|--------|------|
| `MapRenderer$$ClearUnits` | Destroy old unit views |
| `Tile$$DestroyInstance` | Tear down prior `Tile` GameObjects |
| `GameManager$$get_GameState` | Read authoritative map |
| `UnityEngine.Object$$Instantiate` | Spawn `tilePrefab` per cell |
| `LevelManager$$get_TileHolder` | Parent transform for tiles |
| `MapExtensions$$ToPosition` | Grid → world Vector3 |
| `Tile$$set_Depth` | Isometric sort depth |
| `Tile$$SetMaterial` / `SetMaterialPropertyBlock` | Shared terrain material |
| `Tile$$Render` | Draw all layers for cell |
| `ClientInteraction$$UpdateAfterMapRefresh` | Input/highlight sync after rebuild |

Logical sequence:

1. `ClearUnits` / destroy old `Tile` instances
2. `Object.Instantiate(tilePrefab)` per `TileData`
3. Parent → `LevelManager.TileHolder`
4. `MapExtensions.ToPosition(coordinates)` → world `Vector3`
5. `Tile.Depth = MapRenderer.GetDepthForTile(map, coordinates)`
6. `Tile.SetMaterial` / `SetMaterialPropertyBlock` (shared `tileMaterial`, `MeshCache`)
7. **`Tile.Render()`** each cell
8. `ClientInteraction.UpdateAfterMapRefresh()`

### E.5 `Refresh` steps (RVA 0x2D500E0)

1. `GameManager.get_GameState`
2. Re-render changed/dirty tiles → `Tile.Render()`
3. `RefreshUnitPositions()`
4. `Tile.Unbatch()` → … → `Tile.BatchSprites()`
5. `PolytopiaSpriteRendererManager.Update()`
6. `RefreshIfNeeded` called from reaction completion when `shouldRefresh` flag set

`LateUpdate`: batching pass (`Unbatch`/`BatchSprites`, sprite manager).

### E.6 `Tile` child components (scene prefab)

| Component | Draws |
|-----------|--------|
| `TerrainRenderer` | Base terrain/water/ice |
| `mountainRenderer`, `forestRenderer`, `algaeRenderer` | Features |
| `fogOfWarRenderer` | Unexplored |
| `ShoreLineContainer` | Coast sprites |
| `BorderContainer` | Territory borders (front/back lists) |
| `TransportContainer` | Roads/routes |
| `TentacleContainer` | Special tile VFX |
| `overlayRenderer` | Walk/attack/kill/disembark overlays |
| `combinedMeshFilter` + `combinedMeshRenderer` | Batched layer |
| `SkinVisualsReference` | Skin variant hooks |

View-side refs: `TileData data`, `UnitState`, `Building improvement`, `Resource`, `Unit unit`.

### E.7 Coordinates

| Op | API |
|----|-----|
| Grid | `WorldCoordinates(int x, int y)` |
| Flat index | `coords.ToIndex(mapWidth)` / `FromIndex(i, width)` |
| World position | `MapExtensions.ToPosition(coords)` → `Vector2` |
| Screen → grid | `MapExtensions.ScreenToWorldCoordinates` |
| Depth | `MapRenderer.GetDepthForTile(map, coords)` |

### E.8 Sprite pipeline

| Type | Role |
|------|------|
| `PolytopiaSpriteRenderer` | Custom mesh renderer (replaces SpriteRenderer for game art); sorting order, tint, outline, batch flag |
| `PolytopiaSpriteRendererManager` | `AddDirty` / `Update()` flush |
| `SpriteAtlasManager` | Atlas → sprite lookup |
| `SkinVisualsRenderer` | `SkinTile`, `SkinUnit`, `SkinImprovement` |
| `SkinVisualsTransientData` | Built per render: `SetupForTile`, `SetupForUnit` (tribe/skin/climate) |
| `UIUtils.GetTerrainSprite` | Terrain sprite pick |
| `PrefabManager` | Static tables: units, improvements, resources, weapons, GFX |

### E.9 World object hierarchy

```
WorldObject
├── Unit (+ UnitLogic, UnitStatusDisplay, SkinVisualsReference)
├── Building
│   └── City (+ CityRenderer, CityStatusDisplay)
└── Resource
```

`WorldObject.UpdateObject(SkinVisualsTransientData)` applies sprites. **Cities:** `CityRenderer.RefreshCity` builds procedural `CityPlot` stacks (houses, wall, workshop) — not one sprite.

### E.10 Play loop → render (end-to-end)

```
1. GameManager.LoadLevel / OnGameReady
2. ClientBase session with GameState
3. GameManager.OnGameReady → MapRenderer.RenderMap (initial board)
4. Player command → ClientActionManager.ExecuteCommand
5. Actions mutate GameState
6. Reactions animate (AttackReaction, MoveReaction, …)
7. ClientActionManager.Update → MapRenderer.Refresh
8. Single-tile: UpdateTileReaction → TileExtensions.GetInstance → Tile.Render
9. CameraController pans/zooms ortho camera (does not draw board)
```

### E.11 Render triggers — full caller tables (session xrefs)

**`MapRenderer$$RenderMap` (0x2D4F6C0):**

| Caller function | When |
|-----------------|------|
| `GameManager$$OnGameReady` | Match ready |
| `ClientBase$$OnStateUpdated` | Full state resync |
| `Timeline.<>c__DisplayClass64_0$$<SimulateToCommand>b__0` | Replay scrub |
| `MapRenderer.<CalculateDistanceProbability>d__62$$MoveNext` | Dev map gen |
| `MapRenderer.<FindMapWithPrerequisite>d__63$$MoveNext` | Dev map gen |
| `PassPlayerReaction.<>c__DisplayClass3_0$$<ShowOverlay>b__3` | Edge case |

**`MapRenderer$$Refresh` (0x2D500E0):**

| Caller function | When |
|-----------------|------|
| `ClientActionManager$$Update` | During action processing |
| `StartMatchReaction$$Execute` | Match start animation |
| `StartTurnReaction$$Execute` | Turn start |
| `ReplayInterface$$OnAutoClicked` / `OnPlayerClicked` | Replay UI |
| `ChipMunkManager$$Toggle` | Debug |

**`MapRenderer$$RefreshIfNeeded`:** `ClientActionManager` reaction callback (`ExecuteReaction`).

**`Tile$$Render` (0x2CDC5DC):** called from `RenderMap`, `Refresh`, `UpdateTileReaction$$Execute`, and many `*Reaction` classes.

**`UpdateTileReaction$$Execute` (0x2B00D28) callees:** `GameState` → `MapDataExtensions.GetTile` → `TileExtensions.GetInstance` → `Tile.Render` (if not hidden).

### E.11b Verified callee samples (v116)

**`Tile$$Render` (0x2CDC5DC–0x2CDE0FC)** — top named callees:

| Callee | Role |
|--------|------|
| `SkinVisualsTransientData$$SetupForTile` | Skin/climate context |
| `MapDataExtensions$$GetTile` | Read `TileData` from sim |
| `Tile$$RenderTerrain` / `RenderShorelines` / etc. | Layer draws (via internal calls) |
| `PrefabManager$$GetPrefab` / `HavePrefab` | Unit/building/resource prefabs |
| `TransportContainer$$SetVisible` | Roads/routes visibility |
| `GameManager$$get_GameState` / `get_LocalPlayer` | Fog-of-war, ownership |
| `PolytopiaSpriteRenderer$$set_Color` | Tint/outline |

Re-run: `python3 reverse_engineering/xref_callees.py 0x2CDC5DC 0x2CDE0FC`

### E.12 Key RVAs — rendering (v116)

| Symbol | RVA |
|--------|-----|
| `MapRenderer$$RenderMap` | 0x2D4F6C0 |
| `MapRenderer$$Refresh` | 0x2D500E0 |
| `MapRenderer$$RefreshIfNeeded` | 0x2D50820 |
| `MapRenderer$$GetDepthForTile` | 0x2D507A4 |
| `MapRenderer$$GetTileInstance` | 0x2D50A9C |
| `Tile$$Render` | 0x2CDC5DC |
| `Tile$$RenderTerrain` | 0x2CDC828 |
| `Tile$$RenderShorelines` | 0x2CDEB78 |
| `Tile$$RenderImprovement` | 0x2CDCF60 |
| `Tile$$RenderUnit` | 0x2CDD620 |
| `Tile$$BatchSprites` | 0x2CDE3CC |
| `TerrainRenderer$$UpdateGraphics` | 0x2CDBD9C |
| `SkinVisualsRenderer$$SkinTile` | 0x2D9DF94 |
| `CityRenderer$$RefreshCity` | 0x2CCC13C |
| `MapExtensions$$ToPosition` | 0x2CC11AC |
| `GameManager$$OnGameReady` | 0x2DBB9EC (calls RenderMap at 0x2DBBE18) |
| `UpdateTileReaction$$Execute` | 0x2B00D28 |

---

## Part F — Suggested next investigations

1. `CityRenderer$$RefreshCity` — procedural city layout
2. `Tile$$BatchSprites` / `PolytopiaSpriteRenderer` — draw-call batching
3. `GameState$$Deserialize` — save file byte layout
4. `MapRenderer$$GenerateMap` — initial `TileData[]` creation (procedural gen)
5. `CommandBase` subclasses — full command validation chain

---

## Part G — `dump.cs` field excerpts (v116 anchors)

Use these to confirm you have the right build. Line numbers drift after re-dump.

**`GameState` (~776002):** `Version` 0x10, `Seed` 0x14, `CurrentTurn` 0x18, `CurrentPlayerIndex` 0x1C, `CurrentState` 0x24, `Settings` 0x28, `Map` 0x30, `PlayerStates` 0x38, `CommandStack` 0x48, `ActionStack` 0x50, `randomHash` 0x68.

**`TileData` (~774607):** `coordinates` 0x10, `terrain` 0x18, `owner` 0x34, `capitalOf` 0x35, `explorers` 0x38, `rulingCityCoordinates` 0x48, `improvement` 0x50, `resource` 0x58, `unit` 0x60, `hasRoad` 0x68.

**`MapRenderer` constants (~371960):** `TILE_WIDTH=0.9622`, `TILE_HEIGHT=0.576`, `TILE_VERTICAL_OFFSET=-0.223`, `DEPTH_INCREASE_PER_ROW=100`, sort offsets 0–99 as in Part E.3.

**Stub reading example:**

```
// RVA: 0x2D4F6C0 Offset: 0x2D4F6C0 VA: 0x2D4F6C0
public void RenderMap() { }
```

Jump to `0x2D4F6C0` in Ghidra after running `ghidra_with_struct.py`.

---

## Part H — After game updates

```bash
./reverse_engineering/run_il2cpp_dump.sh
```

Re-run Ghidra Il2CppDumper script (or new project). **All RVAs and dump.cs line numbers will change** — re-run xref scripts.

---

## Part I — Legal

Reverse engineering may be restricted by EULA / local law. Personal research, modding where permitted, interoperability only — not piracy or online cheating.

---

*Consolidated session: IL2CppDumper v6.7.46, Metadata/Il2Cpp v31, Game v116. Includes zero-to-dump checklist, Ghidra, dump.cs/script.json search, xref_lookup/callers/callees Python tools, full map state model, MapRenderer/Tile render pipeline with verified callers/callees.*
