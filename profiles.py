CONSOLE_PROFILES = {
    "PlayStation Family (PS1 / PSP / Vita / PS2 / PS3 / PS4 / PS5)": {
        "detect": r"ps2_image\.bin|ps2_ee\.c|SLUS_|SCUS_|SLES_|EBOOT\.BIN|sce_|cell|libkernel|ps2_recomp|ps3|ps4|ps5|vita",
        "mod_regex": r"(?:cdrom0?:[^\x00-\x1F\"<>|]{3,55}|disc0:[^\x00-\x1F\"<>|]{3,55}|app0:[^\x00-\x1F\"<>|]{3,55}|[A-Za-z0-9_]{2,20}\.(?:IRX|NBM|PRX|SPRX|SELF|ERX)|(?:lib|sce|cell)[A-Za-z0-9_]{2,28})",
        "checks": [
            ("Disc / UMD / GameCard / Blu-ray Drive & Laser Read", r"sceCdRead|sceUmd|sceIoOpen|cellFsOpen|sceKernelOpen|ps2_master_on_iso|ps2_iso_read"),
            ("Spindle Status, Media Type & FileIO", r"sceCdStatus|DiskReady|0x007E24A0|ps2_iso_file"),
            ("Graphics Pipeline (GS/VU1, GE, GXM, RSX, GNM/AGC)", r"gif_dma|vu1|sceGe|sceGxm|cellGcm|sceGnm|sceAgc"),
            ("Audio Engine (SPU, LIBSD, ATRAC, AudioOut)", r"libsdr|534E4446|PS2RNA|sceAudio|cellAudio|sceSd|spu2|ps2_audio"),
            ("Input & Haptics (DualShock, DualSense, Vita Touch)", r"libpad2|sceCtrl|cellPad|scePad"),
            ("Storage & Saves (MemCard, SaveData)", r"libmc2|sceUtilitySavedata|cellSaveData|sceSaveData|sceMc|mc0:|MemoryCard"),
            ("Networking, RPCN & re-psn (DEV9, SMAP, EENET, sceNp)", r"eenet|dev9|smap|netcnf|sceNet|sceNp|rpcn|re-psn"),
            ("Kernel, SIF RPC & Threading", r"SIF_RPC|sceSifBindRpc|sceKernelCreateThread|sys_ppu_thread"),
        ],
    },
    "Xbox Family (Original Xbox / Xbox 360 / Xbox One / Series X|S)": {
        "detect": r"xenon|vmx128|insignia|xex|Xam|XInput|VdSwap|KeWaitForSingleObject|d3d12|winrt|xbox",
        "mod_regex": r"(?:Xam[A-Za-z0-9_]{2,32}|XInput[A-Za-z0-9_]{2,28}|Vd[A-Za-z0-9_]{2,28}|Ke[A-Za-z0-9_]{2,28}|Nt[A-Za-z0-9_]{2,28}|XNet[A-Za-z0-9_]{2,28}|[A-Za-z0-9_]{2,20}\.xex)",
        "checks": [
            ("GPU Command Processor & Shaders (NV2A, Xenos, D3D11/12)", r"VdSwap|D3D|xenos|nv2a|spirv|dxil|vmx128"),
            ("Audio Hardware (MCPX, XMA, XAudio2)", r"XMA|XAudio|DirectSound"),
            ("Controllers & Profile Storage (XInput, XamContent)", r"XInput|XamContent"),
            ("Xbox Kernel, Threads & Virtual Memory (Ke / Nt)", r"KeWait|NtAllocateVirtualMemory|ExCreateThread"),
            ("Disc Drive, ISO / XDVDFS / STFS Filesystem", r"NtOpenFile|NtReadFile|stfs|xdvdfs"),
            ("Xbox Live, System Link & Insignia Networking", r"XNet|WSAStartup|insignia|XOnline"),
        ],
    },
    "Nintendo Family (NES / SNES / GB / GBA / N64 / DS / 3DS / GC / Wii / Wii U / Switch 1-2)": {
        "detect": r"n64recomp|ultramodern|gekko|ppc_gx|gx_|GXBegin|DVDRead|main\.dol|osRecvMesg|gx2|nn::|amiibo|pretendo|wiimmfi|\.z64|\.nds|\.3ds|\.rpx|\.nro|pica200|hle3ds|3ds_svc|3ds_mem|gsp::Gpu|fs:USER|hid:USER|dsp::DSP|apt:U|libctru|ctru|citra|azahar|ncch|exefs|romfs|shbin|dvle|dvlb|arm11|3ds_recomp|\b3ds\b",
        "mod_regex": r"(?:os[A-Z][A-Za-z0-9_]{2,28}|GX[A-Z][A-Za-z0-9_]{2,28}|DVD[A-Z][A-Za-z0-9_]{2,28}|AX[A-Z][A-Za-z0-9_]{2,28}|PAD[A-Z][A-Za-z0-9_]{2,28}|WPAD[A-Z][A-Za-z0-9_]{2,28}|nn::[a-z0-9_:]+)",
        "checks": [
            ("2D/3D GPU Pipeline (PPU, RDP/RSP, GX, PICA200, GX2, NVN)", r"gSP|gDP|F3DEX|GXBegin|GX2|nvn|ultramodern|rt64|pica200|gsp::Gpu|PicaVertex"),
            ("Cartridge / GameCard / Optical Disc & Save Media", r"osPi|DVDRead|DVDOpen|fs::|fs:USER|osEeprom|osFlash|CARDMount|romfs"),
            ("Audio DSP / AI / AX / NDSP / Audren", r"osAi|AXInit|AIInit|ndsp|audren|dsp::DSP|hle3ds_audio"),
            ("Controllers, Touch, Motion & Amiibo NFC", r"osCont|PADRead|WPAD|hid::|hid:USER|nfp|amiibo"),
            ("Video Interface & Framebuffer Scanout (VI)", r"osVi|VIConfigure|vi::|pica200_dx11_present|screen_id"),
            ("Online Services, Pretendo & Wiimmfi Networking", r"SOInit|EXI|pretendo|wiimmfi|nifm|socket|soc:U|http:C|frd:u|hle3ds_net"),
        ],
    },
    "Sega Family (SMS / GG / Genesis / Sega CD / 32X / Saturn / Dreamcast)": {
        "detect": r"1ST_READ\.BIN|gdrom|syMalloc|njInit|pvr_|sh4_|sh2_|vdp1|vdp2|scsp|aica|vmu|dreamcast|saturn|segacd|32x|genesis",
        "mod_regex": r"(?:gdFs[A-Za-z0-9_]{2,28}|nj[A-Z][A-Za-z0-9_]{2,28}|sy[A-Z][A-Za-z0-9_]{2,28}|pvr_[a-z0-9_]+|CDC_[A-Za-z0-9_]+|GFS_[A-Za-z0-9_]+)",
        "checks": [
            ("CD-ROM / GD-ROM Drive & Laser Read (GDFS / CDC / GFS)", r"gdFs|gdrom|CDC_|GFS_|segacd"),
            ("Video Hardware (VDP, VDP1/VDP2, PowerVR2 Tile Accelerator)", r"pvr_|njInit|vdp1|vdp2|vdp_"),
            ("Sound Hardware (YM2612, SCSP, AICA ARM7, ADX)", r"aica|scsp|ym2612|sdDrv|CRI"),
            ("Controllers, Maple Bus, VMU & PuruPuru", r"maple|vmu|pdGetPeripheral|SMPC"),
            ("Dreamcast Live, Modem & Broadband Adapter", r"ppp|bba|socket|dreamcast.?live"),
        ],
    },
    "Arcade & Legacy PC (Win95/98/DOS / CPS-1/2/3 / Neo Geo / NAOMI / Model 2-3 / 3DO / Jaguar)": {
        "detect": r"ddraw|dinput|dsound|dosbox|cps1|cps2|cps3|neogeo|naomi|model2|model3|3do|jaguar|glide|opengl32",
        "mod_regex": r"(?:DirectDraw[A-Za-z0-9_]*|DirectInput[A-Za-z0-9_]*|DirectSound[A-Za-z0-9_]*|gr[A-Z][A-Za-z0-9_]{2,24}|[A-Za-z0-9_]{2,20}\.(?:dll|ovl|rom|ic[0-9]+))",
        "checks": [
            ("2D/3D Rasterizer (DirectDraw, Glide, PowerVR, Real3D, Tom/Jerry)", r"DirectDraw|ddraw|glide|naomi|model2|model3|3do|jaguar"),
            ("Arcade ROM / GD-ROM / CD-ROM & NVSRAM / EEPROM", r"nvram|eeprom|gdrom|CreateFile|ReadFile"),
            ("Sound Chips (QSound, YM2610, AICA, DirectSound, SoundBlaster)", r"DirectSound|dsound|qsound|ym2610|aica|sb16"),
            ("Input Bridge (DirectInput, JVS I/O, XInput / DualSense)", r"DirectInput|dinput|XInput|DualSense|jvs"),
            ("Legacy Win32 / DOS Interrupt & Timer Shims", r"GetTickCount|timeGetTime|int21|QueryPerformanceCounter"),
        ],
    },
}


