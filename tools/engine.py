"""ARM9 engine patches: VWF, word-wrap, a wider message log, ASCII name entry, and a resident block for hooks + text.

Described in docs/re/engine-patches.md. Each patched word is checked against the original instruction first.
"""
import struct

from keystone import KS_ARCH_ARM, KS_MODE_ARM, Ks

BASE = 0x02000000
BLOCK = 0x022626C0        # old main-arena start (= bss_end); the resident block lives here
ARENA_LO = 0x020050F8     # literal returned by OS_GetInitArenaLo(OS_ARENA_MAIN)
MODULE_PARAMS = 0x02000BA0

# Message log ring (docs/re/engine-patches.md): 100 x 256 B text and 100 x 32 B speaker, after the old struct.
LOG_TEXT, LOG_NAME, UI_CTX_SIZE = 0x3C00, 0xA000, 0xAC80
DIALOGUE_W = 212          # px from x=10; the page icon starts at x=224 on line 3
LOG_W = 220               # px from x=6; the scroll bar starts at x=231

# Name keyboard: 10 x 5 cells per page, drawn full-width, typed as ASCII. A blank cell can't be pressed.
KEYS = ("ABCDEFGHIJ" "KLMNOPQRST" "UVWXYZ-'. " "0123456789" "          ",
        "abcdefghij" "klmnopqrst" "uvwxyz-'. " "0123456789" "          ")
KEY_ASCII = 102           # offset of a page's ASCII copy after its 50 Shift-JIS cells + NUL + pad
NAME_LEN = 7              # the save and state fields are 8 bytes

_ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)


def asm(src: str, addr: int) -> bytes:
    code, _ = _ks.asm(src, addr)
    return bytes(code)


# r2/r5 = char pointer, r3 = the byte (signed), r6 = canvas {w +4, cur_x +8, cur_y +0xA}, r7 = font.
# Leaves the advance in r4 and goes on at the engine's own overflow check, or takes its newline path.
HOOK_CHAR = """
    and r0, r3, #0xff
    ldr r1, w_ptr
    ldrb r4, [r1, r0]
    cmp r0, #0x20
    bne not_space
    ldrsh r8, [r6, #8]
    add r8, r8, r4
    add ip, r2, #1
    mov r3, #0
    b measure
not_space:              @ a letter right after an ellipsis or dash may start a new line too
    orr r0, r0, #0x20
    cmp r0, #0x61
    blo keep
    cmp r0, #0x7a
    bhi keep
    ldrsh r8, [r6, #8]
    cmp r8, #0
    beq keep
    ldrb r0, [r2, #-1]
    cmp r0, #0xa1
    cmpne r0, #0xa2
    bne keep
    mov ip, r2
    mov r3, #1
measure:
    ldrb r0, [ip], #1
    cmp r0, #0x20
    bls measured
    cmp r0, #0x23
    beq measured
    cmp r0, #0x81
    blo m_half
    cmp r0, #0x9f
    bls m_full
    cmp r0, #0xe0
    blo m_half
    cmp r0, #0xfd
    bhs m_half
m_full:
    add ip, ip, #1
    add r8, r8, #12
    b measure
m_half:
    ldrb r0, [r1, r0]
    add r8, r8, r0
    b measure
measured:
    ldrsh r0, [r6, #4]
    cmp r8, r0
    ble keep
    sub r5, r5, r3
    b #0x020121e4
keep:
    b #0x020122ac
w_ptr:
    .word {widths}
"""

# draw_string: r2 = text (kept), r4 = cur_x, r5 = 1 centre / 2 right, r6 = canvas. Pixel width of the first line.
HOOK_ALIGN = """
    mov r1, #0
    mov ip, r2
    ldr r3, w_ptr
a_loop:
    ldrb r0, [ip], #1
    cmp r0, #0
    cmpne r0, #0xa
    beq a_done
    cmp r0, #0x24
    bne a_plain
    ldrb r0, [ip]
    cmp r0, #0x63
    addeq ip, ip, #2
    beq a_loop
    add ip, ip, #1
    mov r0, #0xfe
a_plain:
    cmp r0, #0x81
    blo a_half
    cmp r0, #0x9f
    bls a_full
    cmp r0, #0xe0
    blo a_half
    cmp r0, #0xfd
    bhs a_half
a_full:
    add ip, ip, #1
    add r1, r1, #12
    b a_loop
a_half:
    ldrb r0, [r3, r0]
    add r1, r1, r0
    b a_loop
a_done:
    cmp r5, #1
    asreq r1, r1, #1
    sub r1, r4, r1
    strh r1, [r6, #8]
    b #0x02011f58
w_ptr:
    .word {widths}
"""

# Key pressed: sb = UI context {field +0xC, selected key +0x10, cursor +0x174, char name[2][8] +0x178, page +0x190},
# r0 = scroll offset, r1 = key number (2 = first cell).
HOOK_KEY = """
    add r0, r0, r1
    sub r0, r0, #2
    ldr r2, [sb, #0x190]
    add r2, r2, #{key_ascii}
    ldrb r0, [r2, r0]
    ldr r5, [sb, #0xc]
    add r6, sb, #0x178
    add r5, r6, r5, lsl #3
    ldr r3, [sb, #0x174]
    ldrb r1, [r5, r3]!
    strb r0, [r5]
    cmp r1, #0
    strbeq r1, [r5, #1]
    cmp r3, #{name_last}
    addlt r3, r3, #1
    strlt r3, [sb, #0x174]
    movge r0, #0x34
    strge r0, [sb, #0x10]
    b #0x02027a6c
"""

# Backspace: delete the letter under the cursor, or the one before it when the cursor is past the end.
HOOK_DEL = """
    ldr r2, [sb, #0xc]
    add r2, sb, r2, lsl #3
    add r2, r2, #0x178
    ldr r1, [sb, #0x174]
    ldrb r0, [r2, r1]
    cmp r0, #0
    subeq r1, r1, #1
    streq r1, [sb, #0x174]
    add r2, r2, r1
d_loop:
    ldrb r0, [r2, #1]
    strb r0, [r2], #1
    cmp r0, #0
    bne d_loop
    b #0x020278d8
"""

# The scenario setup copies its default name inline with the Japanese length; r1 = scenario state. Copy 8 + 8 instead.
HOOK_NAME = """
    push {{r2, r3}}
    ldr r2, n_ptr
    ldr r3, [r2]
    str r3, [r1, #0x14]
    ldr r3, [r2, #4]
    str r3, [r1, #0x18]
    ldr r3, [r2, #8]
    str r3, [r1, #0x1c]
    ldr r3, [r2, #12]
    str r3, [r1, #0x20]
    pop {{r2, r3}}
    b #{back}
n_ptr:
    .word {names}
"""
NAME_SITES = {"4": 0x0202F968, "5": 0x0202CDC8, "6": 0x0202D9B0}  # last inline name byte

# (address, original instruction, new instruction)
SITES = [
    # VWF advance + word wrap in draw_char; pixel-exact centre/right alignment in draw_string
    (0x02012234, "ldrsh r0, [r7, #6]", "b #{hook_char}"),
    (0x02011E94, "mov r0, r2", "b #{hook_align}"),
    # blit_glyph: draw 8 columns of a half-width glyph (byte 0 of each row), not 6
    (0x02012664, "lsr r4, r6, #1", "mov r4, #8"),
    # typewriter: twice as many letters per frame (slow 1, normal 2, fast = all)
    (0x0201DAB4, "mov r4, #1", "mov r4, #2"),
    (0x0201DAD4, "subeq r4, r4, #2", "subeq r4, r4, #3"),
    (0x0201DAE4, "and r4, r0, #1", "mov r4, #1"),
    # dialogue canvas width
    (0x0201A70C, "mov r0, #0xcc", f"mov r0, #{DIALOGUE_W}"),
    # message log: bigger ring at the end of the UI context
    (0x0202823C, "add r2, r0, #0x1a0", f"add r2, r0, #{LOG_TEXT}"),
    (0x02028240, "lsl r1, lr, #7", "lsl r1, lr, #8"),
    (0x02028248, "add r3, r2, lr, lsl #7", "add r3, r2, lr, lsl #8"),
    (0x02028294, "add r0, r0, #0x1a0", f"add r0, r0, #{LOG_TEXT}"),
    (0x02028298, "add r0, r0, r1, lsl #7", "add r0, r0, r1, lsl #8"),
    (0x020282AC, "add r0, r0, #0x3a0", f"add r0, r0, #{LOG_NAME}"),
    (0x020282B0, "add r2, r0, #0x3000", "mov r2, r0"),
    (0x020282B4, "add r0, r1, r1, lsl #4", "lsl r0, r1, #5"),
    (0x020289F4, "add fp, sl, #0x1a0", f"add fp, sl, #{LOG_TEXT}"),
    (0x02028A10, "add r0, sl, #0x3a0", f"add r0, sl, #{LOG_NAME}"),
    (0x02028A14, "add r6, r0, #0x3000", "mov r6, r0"),
    (0x02028A50, "add r0, r1, r1, lsl #4", "lsl r0, r1, #5"),
    (0x02028A58, "add r8, fp, r1, lsl #7", "add r8, fp, r1, lsl #8"),
    # message log canvas: wider than the dialogue box, so it never needs more lines
    (0x020289BC, "mov r6, #0xa", "mov r6, #6"),
    (0x020289D4, "mov lr, #0xcc", f"mov lr, #{LOG_W}"),
    (0x020289E8, "add r4, r6, #0xcc", f"add r4, r6, #{LOG_W}"),
    # name entry: 7 one-byte letters instead of 3 two-byte ones
    (0x020248EC, "add r0, r1, r2, lsl #1", "add r0, r1, r2"),
    (0x02024910, "add r0, r1, r2, lsl #1", "add r0, r1, r2"),
    (0x02024928, "cmp r2, #2", f"cmp r2, #{NAME_LEN - 1}"),
    (0x0202492C, "movgt r0, #2", f"movgt r0, #{NAME_LEN - 1}"),
    (0x02027824, "add r0, r0, r1, lsl #1", "add r0, r0, r1"),
    (0x0202784C, "add r0, r0, r1, lsl #1", "add r0, r0, r1"),
    (0x02027860, "cmp r1, #2", f"cmp r1, #{NAME_LEN - 1}"),
    (0x02027864, "movgt r0, #2", f"movgt r0, #{NAME_LEN - 1}"),
    (0x02027888, "ldr r1, [sb, #0x174]", "b #{hook_del}"),
    (0x02027988, "bne #0x0202799c", "b #0x0202799c"),   # page 0 types letters, no kanji pages
    (0x020279A4, "bne #0x020279fc", "mov r0, r0"),
    (0x020279A8, "add r0, r0, r1", "b #{hook_key}"),
    (0x02027218, "mov r1, #0x69", "mov r1, #0x49"),
    (0x02027220, "mov r3, #0xa4", "mov r3, #0xba"),
    (0x0202723C, "mov r6, #0x69", "mov r6, #0x4c"),
    (0x02027FCC, "mov r7, #0x68", "mov r7, #0x48"),
    (0x02028048, "cmp r6, #3", f"cmp r6, #{NAME_LEN}"),
    (0x0201C170, "mov r3, #0x92", "mov r3, #0xa8"),     # clear a 7-letter name on the top screen
    (0x0201C220, "mov r3, #0x48", "mov r3, #0x6b"),     # clear "Family name" / "Given name"
    # save slots: given name first; half-width date and time moved right to make room for two 7-letter names
    (0x02029F00, "add r1, r6, #4", "add r1, r6, #0xc"),
    (0x02029F18, "add r1, r6, #0xc", "add r1, r6, #4"),
    (0x02029F84, "mov r0, #0x74", "mov r0, #0xa8"),
    (0x02029FF0, "mov r0, #0xba", "mov r0, #0xd6"),
    (0x0202A0E4, "mov r0, #0x68", "mov r0, #0x98"),
    (0x0202A264, "mov r0, #0x2c", "mov r0, #0x14"),     # story label aligned with name, clear of the date
    (0x020306A8, "strb r3, [r0, r2, lsl #1]", "strb r3, [r0, r2]"),
    (0x020306C8, "add r1, r5, #0x4f", "add r1, r5, #0x30"),
    (0x020306CC, "add r1, r1, #0x8200", "mov r1, r1"),
    (0x020306DC, "add r5, r0, r2, lsl #1", "add r5, r0, r2"),
    (0x020306E8, "strb r6, [r5, #1]", "strb r6, [r5]"),
    (0x020306F0, "strb ip, [r0, r2, lsl #1]", "mov r0, r0"),
    # default names
    (NAME_SITES["4"], "strb fp, [r1, #0x20]", "b #{hook_name4}"),
    (NAME_SITES["5"], "strb r2, [r1, #0x20]", "b #{hook_name5}"),
    (NAME_SITES["6"], "strb ip, [r1, #0x1e]", "b #{hook_name6}"),
]
# (address, original word, new value or symbol)
WORDS = [(0x02023C54, 0x3A78, UI_CTX_SIZE), (0x020271EC, 0x0224A550, "key_pages")]


def r32(buf, va):
    return struct.unpack_from("<I", buf, va - BASE)[0]


def w32(buf, va, val):
    struct.pack_into("<I", buf, va - BASE, val)


def key_page(cells: str) -> bytes:
    full = "".join("\u3000" if c == " " else {"'": "\u2019", "-": "\uff0d"}.get(c, chr(ord(c) + 0xFEE0)) for c in cells)
    page = full.encode("cp932").ljust(KEY_ASCII, b"\0") + cells.encode("ascii")
    return page + bytes(-len(page) % 4)


def hook_blob(widths: bytes, names: dict[str, tuple[bytes, bytes]]) -> tuple[bytes, dict[str, int]]:
    """Start of the block: width table, name keyboard, default names {scenario: (family, given)}, hooks + addresses."""
    blob, syms = bytes(widths), {}

    def add(name, data):
        nonlocal blob
        syms[name] = BLOCK + len(blob)
        blob += data

    pages = [key_page(k) for k in KEYS]
    add("key_pages", struct.pack("<II", *(BLOCK + len(blob) + 8 + i * len(pages[0]) for i in range(2))) + b"".join(pages))
    for scen, (fam, giv) in names.items():
        if max(len(fam), len(giv)) > NAME_LEN:
            raise ValueError(f"default name over {NAME_LEN} bytes: {fam} {giv}")
        add(f"names{scen}", fam.ljust(8, b"\0") + giv.ljust(8, b"\0"))
    hooks = [("hook_char", HOOK_CHAR, {}), ("hook_align", HOOK_ALIGN, {}), ("hook_key", HOOK_KEY, {}),
             ("hook_del", HOOK_DEL, {})]
    hooks += [(f"hook_name{s}", HOOK_NAME, {"back": hex(va + 4), "names": hex(syms[f"names{s}"])})
              for s, va in NAME_SITES.items()]
    for name, src, args in hooks:
        add(name, asm(src.format(widths=hex(BLOCK), key_ascii=KEY_ASCII, name_last=NAME_LEN - 1, **args),
                      BLOCK + len(blob)))
    return blob, syms


def patch_code(arm9: bytearray, syms: dict[str, int]) -> None:
    for va, old, src in SITES:
        want, have = asm(old, va), bytes(arm9[va - BASE:va - BASE + 4])
        if have != want:
            raise ValueError(f"{va:#x}: {have.hex()}, expected {want.hex()} ({old})")
        new = asm(src.format(**{k: hex(v) for k, v in syms.items()}), va)
        if len(new) != 4:
            raise ValueError(f"{va:#x}: {src!r} is {len(new)} bytes")
        arm9[va - BASE:va - BASE + 4] = new
    for va, old, new in WORDS:
        if r32(arm9, va) != old:
            raise ValueError(f"{va:#x}: {r32(arm9, va):#x}, expected {old:#x}")
        w32(arm9, va, syms.get(new, new))


def add_block(arm9: bytearray, block: bytes) -> bytearray:
    """Append `block` as a third autoload entry at BLOCK and move the main arena start past it."""
    block = block + bytes(-len(block) % 0x20)
    table, table_end = r32(arm9, MODULE_PARAMS), r32(arm9, MODULE_PARAMS + 4)
    if table_end - BASE != len(arm9) or r32(arm9, ARENA_LO) != BLOCK:
        raise ValueError("unexpected autoload table or arena literal")
    entries = bytes(arm9[table - BASE:])
    out = bytearray(arm9[:table - BASE]) + block
    new_table = BASE + len(out)
    out += entries + struct.pack("<III", BLOCK, len(block), 0)
    w32(out, MODULE_PARAMS, new_table)
    w32(out, MODULE_PARAMS + 4, BASE + len(out))
    w32(out, ARENA_LO, BLOCK + len(block))
    return out
