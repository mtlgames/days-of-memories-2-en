# ROM layout and memory map

Verified against `rom/Days of Memories 2 (Japan).nds` (SHA-1 in `rom.sha1`).

## Header and binary info (verified — ndspy inspection)
- Game title: `DOM2`, game code: `YVOJ`, developer code: `H4`
- Cartridge size: **33,554,432 bytes (32.00 MiB)**
- Used ROM size (header `+0x80`): **26,431,524 bytes (25.21 MiB)**
- Unused cart padding: **~6.79 MiB** (`0x1935024..0x2000000`) — free space for NitroFS expansion.
- **ARM9:** uncompressed (`comp_static_end == 0`), loaded at `0x02000000`, size `260,344` bytes (`0x3F8F8`), entry `0x02000800`. **0 overlays.**
- **ARM7:** loaded at `0x02380000`, size `159,160` bytes, entry `0x02380000`.
- `arm9PostData`: `2106c0de a00b0000 00000000` (12 bytes).

## ARM9 moduleParams & autoload (verified — `0x02000BA0`)
| Field | Value | Notes |
|---|---|---|
| `autoload_start` | `0x0203F8E0` | start of autoload table |
| `autoload_end` | `0x0203F8F8` | end of autoload table (2 entries) |
| `autoload_data` | `0x0203F2C0` | raw autoload payload start |
| `bss_start` | `0x0203F2C0` | BSS start |
| `bss_end` | `0x022626C0` | BSS end (also referenced at `0x020050F8` for arena init) |
| `comp_static_end` | `0x00000000` | uncompressed |
| `sdk_ver` | `0x04017530` | NitroSDK 4.1 |
| `magic` | `0xDEC00621` | standard NitroSDK marker |

Autoload entries at `0x0203F8E0`:
- ITCM: `ram=0x01FF8000`, `size=0x5C0`, `bss=0x0`
- DTCM: `ram=0x027E0000`, `size=0x60`, `bss=0x20`

## Free space and expansion options (verified)
- **NitroFS:** ~6.79 MiB of unused padding at the end of the 32 MiB cart; `.sbd` files and Nitro graphics can grow freely when rebuilt via `ndsrom.py` (exact byte-identical saver).
- **ARM9 code/string expansion:** Add a resident autoload block starting at `0x022626C0` and raise the `bss_end` / arena-lo literals at `0x02000BB0` and `0x020050F8` (per `platform-nds.md`). Small unused zero runs also exist in ARM9 (`0x0203DAA4..0x0203DBB4`, 272 B; `0x0203ABAC..0x0203AC68`, 188 B; etc.) — **guess** as free space until tested with write-watch.

## NitroFS filesystem (verified — 2,791 files total)
Extensions: `.sbd` (770), `.ncgr` (529), `.nclr` (511), `.nanr` (428), `.ncer` (428), `.nscr` (123), `.sdat` (1), `.bin` (1).

| Folder | Contents | Notes |
|---|---|---|
| `/` | `DoM2DS.sdat` (740,672 B) | Sound archive |
| `/com` | 266 files | `1212.bin` font, shared title/album/ending/sound/name-entry UI graphics |
| `/4/` | `bg` (45), `chr` (92), `ev` (320), `scr` (320 `.sbd`), `sys` (60) | **Days of Memories ~Kare to Watashi no Atsui Natsu~** (otome; Kyo/Iori/K'/Ash/Terry/Ryo/Rock/Alba; default MC `沙藤 麻琴`, ARM9 `0x0203ED08`/`0x0203ED10`, verified in-game) |
| `/5/` | `bg` (45), `chr` (128), `ev` (384), `scr` (244 `.sbd`), `sys` (60) | **Days of Memories ~Koi wa Good Job!~** (Karen/Athena/Kasumi/Kisara/Ai/King/Mai/Sizuku; default MC `井崎 俊平`, ARM9 `0x02038BD4`, verified in-game) |
| `/6/` | `bg` (48), `chr` (88), `ev` (424), `scr` (206 `.sbd`), `sys` (60) | **Days of Memories ~Junpaku no Tenshi-tachi~** (Ayame/Tsugumi/Elisabeth/Luise/Alice/Momoko/Malin/Ninon; default MC `大崎 涼`, ARM9 `0x0203B94C`/`0x0203B954`, verified in-game) |

- Scenario folder mapping verified by rendering `/4/sys/LOGO.NCGR`, `/5/sys/LOGO.NCGR`, `/6/sys/LOGO.NCGR`, and matching speaker names in `/{4,5,6}/scr/*.sbd`.
- **No prior English patch exists** (web search 2026-12-21: earlier GBAtemp projects for DoM 2/3 stalled or were cancelled).
- **No compression** in ARM9, `/com/1212.bin`, `.sbd`, or Nitro graphics (`NCGR`/`NCLR`/`NSCR`/`NCER`/`NANR`).
