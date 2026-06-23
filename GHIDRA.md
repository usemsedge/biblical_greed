# Reverse-engineering Polytopia (IL2CPP + Ghidra)

Polytopia is a **Unity IL2CPP** build. The original C# is compiled to native code in `GameAssembly.dylib`. Ghidra alone shows unnamed ARM64 functions; you need **Il2CppDumper** first to recover class and method names.

## What you already have

After running `./run_il2cpp_dump.sh`:

| File | Purpose |
|------|---------|
| `il2cpp_dump/dump.cs` | ~38MB of class/field/method stubs (search here first) |
| `il2cpp_dump/script.json` | Address → symbol map for Ghidra |
| `il2cpp_dump/il2cpp.h` | C struct definitions for IL2CPP types |
| `il2cpp_dump/DummyDll/*.dll` | Empty stub assemblies (signatures only, no bodies) |
| `GameAssembly_arm64.dylib` | arm64 slice of the game logic binary |

Key game assemblies:

- `GameLogicAssembly.dll` — rules, units, cities, combat reactions
- `PolytopiaAssembly.dll` — UI, managers, app glue
- `PolytopiaBackendBase.dll` — online backend / SignalR

## 1. Install Ghidra

Download from [ghidra-sre.org](https://ghidra-sre.org/) or:

```bash
brew install --cask ghidra
```

Launch Ghidra and create a project (e.g. `Polytopia`).

## 2. Import the binary

1. **File → Import File**
2. Choose `reverse_engineering/GameAssembly_arm64.dylib`
3. Format: **Mach-O**, language: **AARCH64:LE:64:v8A** (default)
4. Let analysis run (can take 10–30+ minutes on a 150MB binary)

## 3. Apply IL2CPP symbols (Il2CppDumper Ghidra script)

1. **Window → Script Manager**
2. Click the script folder icon → add `reverse_engineering/tools/Il2CppDumper/`
3. Run **`ghidra_with_struct.py`** (recommended) or `ghidra.py`
4. When prompted, select `reverse_engineering/il2cpp_dump/script.json`
5. When prompted for headers, select `reverse_engineering/il2cpp_dump/il2cpp.h`

This renames functions to things like `Unit$$Attack`, `GameManager$$StartGame`, etc.

## 4. Find game logic

### In `dump.cs` (fastest)

Open `il2cpp_dump/dump.cs` in your editor and search for classes such as:

- `Unit`, `UnitLogic`, `GameManager`
- `*Reaction` (e.g. `KillUnitReaction`, `CaptureCityReaction`)
- `LocalGameData`, `RemoteGameData`

Each method stub includes an **RVA/offset** comment Ghidra uses after import.

### In Ghidra

1. **Search → For Strings** — look for gameplay terms
2. **Search → Program Text** — search symbol names from `dump.cs`
3. Open a renamed function → **Decompiler** window shows pseudocode

Example flow: find `KillUnitReaction$$Execute` in dump.cs → note address → jump to it in Ghidra.

## 5. Optional: browse stubs in a .NET decompiler

Open `il2cpp_dump/DummyDll/GameLogicAssembly.dll` in **ILSpy** or **dnSpyEx**. You get class hierarchy and method signatures, but **method bodies are empty** (IL2CPP). Use Ghidra for actual implementation.

## 6. Native plugins (secondary)

These are regular native code (no IL2CPP). Import directly into Ghidra if needed:

- `Polytopia.app/Contents/PlugIns/libEOSSDK-Mac-Shipping.dylib` — Epic Online Services
- `Polytopia.app/Contents/PlugIns/libsteam_api.dylib` — Steam API
- `Polytopia.app/Contents/Frameworks/UnityPlayer.dylib` — Unity engine (huge)

## Re-run after game updates

```bash
cd reverse_engineering
chmod +x run_il2cpp_dump.sh
./run_il2cpp_dump.sh
```

Then re-import or re-run the Ghidra script on a fresh Ghidra project.

## Legal note

Reverse engineering may be restricted by the EULA / local law. Use this only for personal research, modding where permitted, or interoperability — not for piracy or cheating in online play.
