#!/usr/bin/env bash
# Extract IL2CPP metadata from Polytopia for Ghidra / dnSpy-style browsing.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="$ROOT/reverse_engineering/tools/Il2CppDumper"
OUT="$ROOT/reverse_engineering/il2cpp_dump"
GAME_SRC="$ROOT/Polytopia.app/Contents/Frameworks/GameAssembly.dylib"
META="$ROOT/Polytopia.app/Contents/Resources/Data/il2cpp_data/Metadata/global-metadata.dat"
THIN="$ROOT/reverse_engineering/GameAssembly_arm64.dylib"

export PATH="${HOME}/.dotnet:${PATH}"

if ! command -v dotnet >/dev/null; then
  echo "Install .NET 6+ first, e.g.:"
  echo "  curl -sSL https://dot.net/v1/dotnet-install.sh | bash /dev/stdin --channel 6.0"
  exit 1
fi

if [[ ! -f "$TOOLS/Il2CppDumper.dll" ]]; then
  echo "Il2CppDumper not found at $TOOLS"
  echo "Download Il2CppDumper-net6 zip from https://github.com/Perfare/Il2CppDumper/releases"
  exit 1
fi

mkdir -p "$OUT"
lipo -thin arm64 -output "$THIN" "$GAME_SRC"

# Il2CppDumper writes next to Il2CppDumper.dll; move results into OUT afterward.
rm -f "$TOOLS"/{dump.cs,script.json,il2cpp.h,stringliteral.json}
rm -rf "$TOOLS/DummyDll"

dotnet "$TOOLS/Il2CppDumper.dll" "$THIN" "$META"

for f in dump.cs script.json il2cpp.h stringliteral.json; do
  mv -f "$TOOLS/$f" "$OUT/"
done
mv -f "$TOOLS/DummyDll" "$OUT/"

echo
echo "Done. Outputs:"
echo "  $OUT/dump.cs          # class/method stubs (browse in any editor)"
echo "  $OUT/script.json      # Ghidra name/signature script input"
echo "  $OUT/il2cpp.h         # Ghidra struct types"
echo "  $OUT/DummyDll/        # stub assemblies (PolytopiaAssembly.dll, GameLogicAssembly.dll, ...)"
echo "  $THIN                 # arm64 GameAssembly for Ghidra import"
