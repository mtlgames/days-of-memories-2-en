-- Debug warp & string viewer for Days of Memories 2 (NDS, YVOJ).
-- From a cold boot, reaches any scenario, menu, overlay, ending, or arbitrary string id.
--
-- Usage:
--   emu.py build/dom2_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='s4_album'" --frames 900 --sheet
--   scene_states.py regen tools/debug/scenes.tsv --rom build/dom2_en.nds --warp tools/debug/warp.lua --out work/states --jobs 3
--
-- Options (--var NAME=VAL):
--   SCENE='<name>'         Scene key from SCENES below.
--   SCENE_FLAG=0x...       RAM byte address checked against SCENE_VAL (set by scene_states.py regen).
--   SCENE_VAL=0x...        Expected byte value at SCENE_FLAG (logs SCENE_OK / SCENE_FAIL on flip).
--   UNLOCK=1               Unlock all endings, BGM, and album CGs in RAM for all 3 scenarios.
--   FAST=1                 Opt-in fast text / unlock helper.
--   VIEW_TEXT='...'        String-viewer mode: replace the next shown dialogue string in the game's own box.
--   VIEW_HEX='...'         Same as VIEW_TEXT, raw hex bytes (for Shift-JIS / control codes).
--   VIEW_SBD='Kyo_X01'     Override the .sbd script filename loaded by 0x0202F1C4 (use --debugger to guarantee hook).
--   VIEW_END=1             With s*_ending_play, pick ending index 1..N (default 1).
--
-- Lua 5.1 safe (DeSmuME). Note: single-shot hooks can miss under JIT; use --debugger for VIEW_SBD / VIEW_TEXT / VIEW_HEX.

local function peek(a) return memory.readbyte(a) end
local function peek32(a) return memory.readdword(a) end
local function poke(a, v) memory.writebyte(a, v) end
local function poke16(a, v) memory.writeword(a, v) end
local function poke32(a, v) memory.writedword(a, v) end

local function write_str(addr, s)
  for i = 1, #s do poke(addr + i - 1, s:byte(i)) end
  poke(addr + #s, 0)
end

local function from_hex(h)
  local out = {}
  for b in h:gmatch("%x%x") do out[#out + 1] = tonumber(b, 16) end
  return out
end

local function write_bytes(addr, bytes)
  for i = 1, #bytes do poke(addr + i - 1, bytes[i]) end
  poke(addr + #bytes, 0)
end

-- Verified ARM9 addresses (docs/re/rom-layout.md, text-engine.md):
local G_SAVE_PTR      = 0x0203F10C  -- ptr to 0x48-byte global save header ("DOM2" + 3x0x14 + CRC32)
local CTX_ADDR        = 0x022494E0  -- static scenario context struct (r4 in 0x0201A8A0)
local SCEN_SAVE_PTR   = 0x022494DC  -- ptr to active scenario's 0x14-byte save block
local PC_LAUNCHER_LP  = 0x02021300  -- inside launcher() idle loop (fires every frame)
local PC_SBD_LOAD_FMT = 0x0202F20C  -- right after sprintf("%d\\scr\\%s.sbd") with path at sp+4
local PC_MSG_FORMAT   = 0x0202F2DC  -- format_and_show_msg(iface, dst_buf, src_str)
local PC_MSG_DONE     = 0x0202F4E8  -- right after formatted message is written to dst_buf
local PC_STR_VIEW_OK  = 0x0202F4F4  -- copy_expand(iface, dst_buf, src_str)

-- Scenario FSM states (CTX_ADDR + 0x00):
local ST_TITLE    = 0x00
local ST_TITLE_IN = 0x01
local ST_NAME     = 0x05
local ST_NAME_IN  = 0x06
local ST_MAP      = 0x09
local ST_MAP_IN   = 0x0B
local ST_SCRIPT   = 0x0E
local ST_EXTRA    = 0x10
local ST_ENDINGS  = 0x14
local ST_SOUND    = 0x16

-- Sub-screen modes ([ctx+0x54] + 0x08):
--   1=title, 2=name, 3=config, 5=dlg_hud, 6=map, 7=dlg_wait, 9=log, 10=extra, 12=album/end_list, 13/14=cg_view

-- Touch coordinates (bottom screen 256x192):
local LAUNCHER_BTN = {
  [0] = { x = 128, y = 62 },   -- Scenario 4 (top center)
  [1] = { x = 64,  y = 140 },  -- Scenario 5 (bottom left)
  [2] = { x = 192, y = 140 },  -- Scenario 6 (bottom right)
}

local function unlock_scenario(s)
  local gs = peek32(G_SAVE_PTR)
  if gs == 0 then return end
  local base = gs + 8 + s * 0x14
  poke32(base + 0x04, 0xFFFFFFFF)  -- endings + cleared (bit 31) + flags (28..30)
  poke32(base + 0x08, 0xFFFFFFFF)  -- BGM / sound tracks
  poke32(base + 0x0C, 0xFFFFFFFF)  -- album CGs 0..31
  poke32(base + 0x10, 0xFFFFFFFF)  -- album CGs 32..63
end

local function seed_save_slot(slot, day, loc, tslot, subid)
  local base = CTX_ADDR + 0x25C + slot * 0x160
  local hdr = 1 + (26 * 4) + (12 * 512) + (21 * 8192) + (12 * 262144)
  poke32(base + 0x00, hdr)
  write_str(base + 0x04, "Shun")
  write_str(base + 0x0C, "Kyo")
  poke16(base + 0x1A, 0x0005)
  poke32(base + 0x1C, ((day or 1) * 0x01000000) + ((loc or 0) * 0x10000) + ((tslot or 0) * 0x100) + (subid or 0))
end

-- Scene definitions.
-- kind:
--   "raw"     : top-level boot screens (snk_logo, title, launcher)
--   "fsm"     : enter scenario, poke CTX_ADDR+0x00 = state (title, name, extra, album, endings, sound)
--   "play"    : enter scenario -> New Game -> Name confirm -> script runs cleanly with win_01 + fades initialized!
--               optional overlay: "log", "config", "save", "load", "map", "ending" (via endings menu!)
local SCENES = {
  -- Top-level app screens
  snk_logo       = { kind = "raw", tag = "snk" },
  title          = { kind = "raw", tag = "title" },
  launcher       = { kind = "raw", tag = "launcher" },

  -- Scenario 4: Kare to Watashi no Atsui Natsu (scen 0)
  s4_title       = { kind = "fsm",  scen = 0, state = ST_TITLE,   unlock = true, seed_slot = 1 },
  s4_name        = { kind = "fsm",  scen = 0, state = ST_NAME,    unlock = true },
  s4_extra       = { kind = "fsm",  scen = 0, state = ST_EXTRA,   unlock = true },
  s4_album       = { kind = "fsm",  scen = 0, state = ST_EXTRA,   unlock = true, album_tap = true },
  s4_endings     = { kind = "fsm",  scen = 0, state = ST_ENDINGS, unlock = true },
  s4_sound       = { kind = "fsm",  scen = 0, state = ST_SOUND,   unlock = true },
  s4_dialogue    = { kind = "play", scen = 0 },
  s4_map         = { kind = "play", scen = 0, overlay = "map" },
  s4_log         = { kind = "play", scen = 0, overlay = "log" },
  s4_config      = { kind = "play", scen = 0, overlay = "config" },
  s4_save        = { kind = "play", scen = 0, overlay = "save" },
  s4_load        = { kind = "fsm",  scen = 0, state = ST_TITLE,   unlock = true, seed_slot = 1, title_tap = "load" },
  s4_ending_play = { kind = "fsm",  scen = 0, state = ST_ENDINGS, unlock = true, endings_tap = 1 },
  s4_choice      = { kind = "play", scen = 0, sbd = "OP_0701_2", mash_a = true },
  s4_strview     = { kind = "play", scen = 0, strview = true, mash_a = true },
  s4_debug_sbd   = { kind = "play", scen = 0, sbd = "OP_0701_1" },

  -- Scenario 5: Koi wa Good Job! (scen 1)
  s5_title       = { kind = "fsm",  scen = 1, state = ST_TITLE,   unlock = true, seed_slot = 1 },
  s5_name        = { kind = "fsm",  scen = 1, state = ST_NAME,    unlock = true },
  s5_extra       = { kind = "fsm",  scen = 1, state = ST_EXTRA,   unlock = true },
  s5_album       = { kind = "fsm",  scen = 1, state = ST_EXTRA,   unlock = true, album_tap = true },
  s5_endings     = { kind = "fsm",  scen = 1, state = ST_ENDINGS, unlock = true },
  s5_sound       = { kind = "fsm",  scen = 1, state = ST_SOUND,   unlock = true },
  s5_dialogue    = { kind = "play", scen = 1 },
  s5_map         = { kind = "play", scen = 1, overlay = "map" },
  s5_config      = { kind = "play", scen = 1, overlay = "config" },
  s5_load        = { kind = "fsm",  scen = 1, state = ST_TITLE,   unlock = true, seed_slot = 1, title_tap = "load" },
  s5_ending_play = { kind = "fsm",  scen = 1, state = ST_ENDINGS, unlock = true, endings_tap = 1 },

  -- Scenario 6: Junpaku no Tenshi-tachi (scen 2)
  s6_title       = { kind = "fsm",  scen = 2, state = ST_TITLE,   unlock = true, seed_slot = 1 },
  s6_name        = { kind = "fsm",  scen = 2, state = ST_NAME,    unlock = true },
  s6_extra       = { kind = "fsm",  scen = 2, state = ST_EXTRA,   unlock = true },
  s6_album       = { kind = "fsm",  scen = 2, state = ST_EXTRA,   unlock = true, album_tap = true },
  s6_endings     = { kind = "fsm",  scen = 2, state = ST_ENDINGS, unlock = true },
  s6_sound       = { kind = "fsm",  scen = 2, state = ST_SOUND,   unlock = true },
  s6_dialogue    = { kind = "play", scen = 2 },
  s6_choice      = { kind = "play", scen = 2, sbd = "Luise_L06", to_choice = true },
  s6_map         = { kind = "play", scen = 2, overlay = "map" },
  s6_config      = { kind = "play", scen = 2, overlay = "config" },
  s6_load        = { kind = "fsm",  scen = 2, state = ST_TITLE,   unlock = true, seed_slot = 1, title_tap = "load" },
  s6_ending_play = { kind = "fsm",  scen = 2, state = ST_ENDINGS, unlock = true, endings_tap = 1 },
}

local cfg = (SCENE and SCENE ~= "") and SCENES[SCENE] or nil
if SCENE and SCENE ~= "" and not cfg then
  error("warp.lua: no scene " .. tostring(SCENE))
end

local frame_now = 0
local in_launcher = false
local launcher_f = nil
local applied_fsm = false
local title_f = nil
local dlg_f = nil
local end_f = nil
local load_f = nil
local map_done = false
local sbd_done = false
local strview_done = false
local last_ok = nil
local choice_f = nil

-- Choice box opened (0x02024A44): stop mashing A
L.on_exec(0x02024A44, function() choice_f = choice_f or frame_now end)

-- Track launcher idle loop (fires every frame in launcher)
L.on_exec(PC_LAUNCHER_LP, function()
  if not in_launcher then launcher_f = frame_now end
  in_launcher = true
  if UNLOCK then
    unlock_scenario(0); unlock_scenario(1); unlock_scenario(2)
  elseif cfg and cfg.unlock and cfg.scen then
    unlock_scenario(cfg.scen)
  end
end)

-- Optional .sbd filename override (VIEW_SBD or cfg.sbd) right after sprintf("%d\\scr\\%s.sbd", ...)
local target_sbd = VIEW_SBD or (cfg and cfg.sbd) or nil
if target_sbd then
  L.on_exec(PC_SBD_LOAD_FMT, function()
    if sbd_done then return end
    local scen_num = (cfg and cfg.scen or 0) + 4
    local sp = memory.getregister("arm9.r13")
    local path = string.format("%d\\scr\\%s.sbd", scen_num, target_sbd)
    write_str(sp + 4, path)
    sbd_done = true
    L.log("SBD_OVERRIDE " .. path .. " frame " .. frame_now)
  end)
end

-- String viewer hook: capture dst_buf (r1) on entry to 0x0202F2DC and overwrite it at 0x0202F4E8!
-- Handles both narration and speaker-matched lines. (Run with --debugger so hooks always fire.)
local sv_active = (VIEW_TEXT ~= nil) or (VIEW_HEX ~= nil) or (cfg and cfg.strview)
local sv_dst = nil
if sv_active then
  L.on_exec(PC_MSG_FORMAT, function()
    sv_dst = memory.getregister("arm9.r1")
  end)
  L.on_exec(PC_MSG_DONE, function()
    if not sv_dst or sv_dst == 0 then return end
    if VIEW_HEX then
      local b = from_hex(VIEW_HEX)
      write_bytes(sv_dst, b)
      L.log("STRVIEW hex len=" .. #b .. " dst=0x" .. string.format("%08X", sv_dst) .. " frame " .. frame_now)
    else
      local txt = VIEW_TEXT or "[STRVIEW OK] Hello from DoM2 string viewer!\nSecond line fits cleanly."
      write_str(sv_dst, txt)
      L.log("STRVIEW text len=" .. #txt .. " dst=0x" .. string.format("%08X", sv_dst) .. " frame " .. frame_now)
    end
  end)
end

-- Drive clean menu/title transitions in L.on_before (works identically under JIT and --debugger).
L.on_before(function()
  if not cfg then return end
  local pad = {}
  local touch = { touch = false }

  local in_scen = (peek32(SCEN_SAVE_PTR) ~= 0)
  if cfg.kind == "raw" then
    if cfg.tag == "launcher" and not in_launcher and frame_now >= 120 then
      if frame_now % 40 < 8 then touch = { x = 128, y = 150, touch = true } end
    end
  elseif not in_scen then
    if not in_launcher and frame_now >= 120 then
      if frame_now % 40 < 8 then touch = { x = 128, y = 150, touch = true } end
    elseif in_launcher then
      local dt = frame_now - (launcher_f or frame_now)
      if dt >= 45 and (dt - 45) % 45 < 8 then
        local b = LAUNCHER_BTN[cfg.scen]
        touch = { x = b.x, y = b.y, touch = true }
      end
    end
  elseif cfg.kind == "play" then
    local st = peek(CTX_ADDR)
    if st == ST_TITLE_IN then
      if not title_f then title_f = frame_now end
      local dt = frame_now - title_f
      if (dt >= 45 and dt < 53) or (dt >= 90 and dt < 98) then
        touch = { x = 128, y = 50, touch = true }
      end
    elseif st == ST_NAME_IN then
      if frame_now % 70 >= 10 and frame_now % 70 < 18 then
        touch = { x = 35, y = 180, touch = true }
      end
    elseif st == ST_SCRIPT and not NO_KEYS then
      if not dlg_f then dlg_f = frame_now end
      local dt = frame_now - dlg_f
      if cfg.overlay == "log" then
        -- the game ignores X/START until the line is printed: ~150 frames for three full English lines
        if dt >= 170 and dt < 178 then pad.X = true end
      elseif cfg.overlay == "config" then
        if dt >= 170 and dt < 178 then pad.start = true end
      elseif cfg.overlay == "save" then
        if dt >= 170 and dt < 178 then pad.start = true end
        if dt >= 240 and dt < 248 then touch = { x = 128, y = 42, touch = true } end
      elseif cfg.mash_a or cfg.to_choice then
        if dt >= 80 and (dt - 80) % 24 < 8 and not choice_f and (cfg.to_choice or dt < 88) then pad.A = true end
      end
    end
  elseif cfg.kind == "fsm" and applied_fsm then
    local st = peek(CTX_ADDR)
    if cfg.title_tap == "load" and st == ST_TITLE_IN then
      if not load_f then load_f = frame_now end
      local dt = frame_now - load_f
      if (dt >= 50 and dt < 58) or (dt >= 100 and dt < 108) then
        touch = { x = 128, y = 121, touch = true }
      end
    elseif cfg.album_tap and st == 0x11 then
      -- The album only shows its profile text when it is opened from the Extra menu
      if not end_f then end_f = frame_now end
      local dt = frame_now - end_f
      if (dt >= 45 and dt < 53) or (dt >= 105 and dt < 113) then
        touch = { x = 180, y = 28, touch = true }
      end
    elseif cfg.endings_tap and st == 0x15 then
      if not end_f then end_f = frame_now end
      local dt = frame_now - end_f
      -- Tap first ending row (x=128, y=108 on bottom screen) twice to launch end_01
      if (dt >= 55 and dt < 63) or (dt >= 105 and dt < 113) then
        touch = { x = 128, y = 108, touch = true }
      end
    end
  end

  if not LIVE then
    joypad.set(pad)
    stylus.set(touch)
  end
end)

L.on_frame(function(n)
  frame_now = n
  local in_scen = (peek32(SCEN_SAVE_PTR) ~= 0) and (peek32(CTX_ADDR + 0x54) ~= 0)

  if cfg and cfg.kind == "fsm" and not applied_fsm and in_scen then
    if cfg.unlock or UNLOCK then unlock_scenario(cfg.scen) end
    if cfg.seed_slot then seed_save_slot(cfg.seed_slot, 1, 0, 0, 0) end
    poke32(CTX_ADDR + 0x00, cfg.state)
    applied_fsm = true
    L.log("WARP " .. SCENE .. " state=0x" .. string.format("%02X", cfg.state) .. " frame " .. n)
  end

  if cfg and cfg.kind == "fsm" and cfg.title_tap == "load" and applied_fsm and not load_f then
    if peek(CTX_ADDR) == ST_TITLE_IN then
      seed_save_slot(1, 2, 0, 0, 0)
      if STRESS then  -- every slot, widest names, other days, places and heroes
        for i = 1, 9 do
          seed_save_slot(i, 1, 0, 0, 0)
          local base = CTX_ADDR + 0x25C + i * 0x160
          write_str(base + 0x04, "WWWWWWW")
          write_str(base + 0x0C, "WWWWWWW")
          -- the row shows hero (+0x4A) when the day (+0x4C) is 0 or past 0x1A; +0x4E = time slot
          poke16(base + 0x4A, (i - 1) % ({ [0] = 9, 8, 3 })[cfg.scen])
          poke16(base + 0x4C, 27 + (i - 1) % 5)
          poke16(base + 0x4E, (i - 1) % 5)
        end
      end
      local sub = peek32(CTX_ADDR + 0x54)
      poke32(sub, peek32(sub) + 2)  -- enable Load Game button
      load_f = n
      L.log("WARP " .. SCENE .. " load_btn enabled frame " .. n)
    end
  end

  if cfg and cfg.kind == "play" and cfg.overlay == "map" and dlg_f and not map_done then
    if n - dlg_f >= 60 then
      -- Enable map flag (ctx+0x28=1) and trigger map screen cleanly once win_01 is initialized
      poke32(CTX_ADDR + 0x28, 1)
      poke32(CTX_ADDR + 0x00, ST_MAP)
      map_done = true
      L.log("WARP " .. SCENE .. " map state=0x09 frame " .. n)
    end
  end

  if cfg and cfg.kind == "play" and dlg_f and n == dlg_f then
    L.log("WARP " .. SCENE .. " script running frame " .. n)
  end

  if FAST and in_scen then
    -- Set fastest text speed if applicable
  end

  -- Check SCENE_FLAG / SCENE_VAL (set by scene_states.py regen)
  if SCENE_FLAG then
    local ok = false
    if cfg == nil or cfg.kind == "raw" then
      ok = (peek(SCENE_FLAG) == SCENE_VAL)
    elseif cfg.kind == "fsm" then
      ok = applied_fsm and (peek(SCENE_FLAG) == SCENE_VAL)
    else
      ok = (dlg_f ~= nil) and (peek(SCENE_FLAG) == SCENE_VAL)
    end
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
