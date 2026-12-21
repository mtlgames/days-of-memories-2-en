-- Text tour (tools/tour.py): with warp.lua SCENE='s?_dialogue', NO_KEYS=1 in front, pages through a script made only of
-- message and choice calls. One shot per call, p<VM pc>.png, then "TEXT <pc> f<frame>" in the log. Stops at the end op.
local CTX = 0x022494E0
local WAIT_TAP = 7  -- UI submode once a line is fully typed
local CHOICE_WAIT = 50  -- a choice box never gets there: shoot it after this many frames
local n, last, at, shot, ready = 0, nil, 0, nil, 0

local function submode() return memory.readdword(memory.readdword(CTX + 0x54) + 8) end

L.on_before(function()
  if not last then return end
  if not shot then
    local t = n - at
    local press = PRESS or 5  -- a line that ends on this very frame is skipped: tour.py tries again with another
    if t >= press and t < press + 3 and submode() ~= WAIT_TAP then joypad.set({ A = true }) end  -- finish the typewriter
    return
  end
  local t = n - shot
  if t % 60 < 30 then
    if t % 15 < 3 then joypad.set({ A = true }) end
  elseif t % 10 < 5 then  -- a choice box takes a tap on an option; the options sit at different heights
    stylus.set({ x = 128, y = 48 + 12 * (math.floor(t / 10) % 6), touch = true })
  end
end)

L.on_frame(function(frame)
  n = frame
  if memory.readbyte(CTX) ~= 0x0E then
    if last then L.log("END f" .. n) L.stop() end
    return
  end
  local p = memory.readdword(CTX + 0x78)
  if p < 5 then return end
  if p ~= last then last, at, shot, ready = p, n, nil, 0 end
  if shot then return end
  ready = submode() == WAIT_TAP and ready + 1 or 0
  if ready >= 3 or n - at >= CHOICE_WAIT and ready == 0 and n - at >= 8 then
    gui.savepng(OUT .. string.format("p%05X.png", p))  -- not L.shot: its redraw doubles the time of a run
    L.log(string.format("TEXT %X f%d", p, n))
    shot = n
  end
end)
