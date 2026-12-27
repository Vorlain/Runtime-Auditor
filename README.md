# Runtime Auditor

A standalone, multi-console Windows GUI diagnostic scanner and hardware verification tool for static recompilation runtime implementations.

## Overview
**Runtime Auditor** inspects native C/C++ console runtime implementations across **PlayStation**, **Xbox**, **Nintendo**, **Sega**, and **Arcade / Legacy PC** architectures—helping developers pinpoint stubbed drivers, deactivated code paths, missing syscalls/MMIO handlers, mismatched format strings, out-of-order dispatch tables, and broken render/audio pipelines before or during game integration.

## Supported Console Families
* **PlayStation**: PS1, PSP, PS Vita, PS2, PS3 (`RPCN` + `re-psn`), PS4, PS5
* **Xbox**: Original Xbox (`Insignia`), Xbox 360 (`Xenon` + `VMX128`), Xbox One, Xbox Series X|S
* **Nintendo**: NES, SNES, GB/GBC, GBA, N64, DS, 3DS, GameCube, Wii, Wii U, Switch, Switch 2 (`Amiibo NFC` + `Pretendo` / `Wiimmfi`)
* **Sega**: Master System, Game Gear, Genesis, Sega CD, 32X, Saturn, Dreamcast (`Dreamcast Live` + `VMU`)
* **Arcade & Legacy PC**: Win95/98/DOS (`DirectDraw` / `DirectInput` + `XInput` / `DualSense` bridge), CPS-1/2/3, Neo Geo, NAOMI, Model 2/3, 3DO, Atari Jaguar

## Key Features
1. **Recursive Runtime Discovery**: Scans directories and subdirectories for native C/C++ console runtime implementations (`*_Runtime`, `MasterRuntimes/consoles/*`, `hal`, `hle`, `kernel`) while filtering out game-specific recomp projects, third-party vendor libraries, and Windows wrappers/mods.
2. **Driver & Hardware Subsystem Coverage**: Audits disc/cartridge laser and spindle I/O, graphics pipelines, audio DSPs, controllers, memory cards, and networking services (`IMPLEMENTED`, `PARTIAL / STUB`, or `MISSING`).
3. **Deactivated & Stubbed Code Scanner**: Flags `#if 0` disabled blocks, commented-out driver initialization calls, `TODO` / `FIXME` / `STUB` / `UNIMPLEMENTED` markers, and defined-but-unwired functions.
4. **Bus, MMIO, RPC & Syscall Mapping**: Inventories handled hardware register addresses, syscall numbers, RPC service/function IDs, and IRQ handlers.
5. **Mismatched & Out-of-Order Code Checks**: Detects out-of-order or duplicate `switch`/`case` dispatch values, mismatched `printf`/`snprintf` format specifiers vs. argument counts, and unbalanced `{}` or `#if`/`#endif` blocks.
6. **Live Runtime Hardware Verification Probes**:
   * **Test 3D Render**: Compiles and links a native C++ probe directly against the selected runtime's render pipeline and renders a 36-frame 3D rotating triangle viewport, flagging a `[FAULT]` if compilation, linking, or framebuffer output fails.
   * **Test 3s Audio Chimes**: Compiles and links a native C++ audio probe directly against the selected runtime's sound driver to synthesize and play a 3-second 44.1 kHz harmonic chime sequence, flagging a `[FAULT]` if the sound driver fails.

## Quick Start
* **Standalone Executable**: Download `RuntimeAuditor.exe` from the [Releases](../../releases) page and run it directly—no Python installation required.
* **From Source**:
  ```bash
  python runtime_auditor.py
  ```
* **Build Standalone `.exe`**: Run `build_exe.bat` (requires `pyinstaller`).

## Verification Test Fixture
Includes `test_fixtures/FaultyTest_Runtime` with deliberate render, audio, driver, syscall, format-mismatch, and out-of-order case faults to verify all diagnostic tabs and hardware probes.

## License
MIT License — see [LICENSE](LICENSE).
