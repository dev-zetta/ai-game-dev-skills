# Headless Ghidra 12.1.2 Commands for SBGame

Local verified toolchain under `SBGame/.tools/`:
- Ghidra 12.1.2: `SBGame/.tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless`
- JDK 21: `SBGame/.tools/jdk-21`
- XDG config: `SBGame/.tools/config`
- Scripts: `SBGame/tools/ghidra/*.java`
- Project directory: `/tmp/sbgame-ghidra-projects` (project name `SBOriginal`; Ghidra rejects path segments starting with `.`)

Target PC 1.01 binaries (never treat dgVoodoo DLLs as original game code):
- `SPEEDBUSTERS.exe` (SHA-256 `0298f726b01bca3858d23fb80ffce8d69215d4079ff7f815126847c710d4648a`)
- `CPA/DLL/menu.dll` (SHA-256 `e02f8f053e762f9e51b9dd4decbdd642d95921e1d1042d3854f09c8acb3ee4aa`)
- `RenderD3D6.dll`
- `Iforce2.dll`

Run all commands from `SBGame/` (or via the `sbgame-oracle` MCP server).

## 1. Import & Inventory a Binary (First Time per `/tmp/sbgame-ghidra-projects`)
```sh
mkdir -p /tmp/sbgame-ghidra-projects
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -import ../SpeedBusters/SPEEDBUSTERS.exe \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportInventory.java /tmp/sbgame-ghidra-inventory \
  -analysisTimeoutPerFile 900 -max-cpu 4
```
(Replace `SPEEDBUSTERS.exe` with `CPA/DLL/menu.dll`, `RenderD3D6.dll`, or `Iforce2.dll` as needed.)

## 2. Decompile Specific Function Addresses
```sh
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process SPEEDBUSTERS.exe -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportDecompile.java /tmp/sbgame-decompile \
    0045D5B0 00440850
```

## 3. Export Byte-Accurate Assembly Listing
```sh
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process SPEEDBUSTERS.exe -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportFunctionListing.java /tmp/sbgame-listings \
    0045D5B0
```

## 4. Find Exact Code/Data Xrefs to Proven Addresses
```sh
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process menu.dll -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript FindAddressReferences.java /tmp/sbgame-xrefs.csv \
    1006A2E4 10068388
```

## 5. Scan Scalar Operands or Regex-Match Decompiled C
```sh
# Scalar offset scan
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process SPEEDBUSTERS.exe -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript FindScalarReferences.java /tmp/sbgame-scalars.csv 0x658 0x660

# Regex filter over decompiled functions
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process SPEEDBUSTERS.exe -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportMatchingDecompile.java /tmp/sbgame-matching \
    '(?=.*0x24)(?=.*\\+ 0x20)'
```

## 6. Export Bounded Constant Table Bytes
```sh
JAVA_HOME="$PWD/.tools/jdk-21" XDG_CONFIG_HOME="$PWD/.tools/config" \
  .tools/ghidra_12.1.2_PUBLIC/support/analyzeHeadless \
  /tmp/sbgame-ghidra-projects SBOriginal \
  -process SPEEDBUSTERS.exe -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportMemoryRange.java /tmp/sbgame-table.bin \
    0052DEA8 0052E047
```
