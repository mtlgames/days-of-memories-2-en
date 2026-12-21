-- Menu tour (tools/menutour.py): with warp.lua and its SCENE in front, runs STEPS once SCENE_FLAG holds and shoots after
-- each: "x,y" taps the bottom screen, a name presses that key, "-" only waits. Shots m<nn>.png; m00 is the screen as opened.
local steps, first, n = {}, nil, 0
for s in STEPS:gmatch("%S+") do steps[#steps + 1] = s end
local GAP = GAP or 60
local seen = {}

L.on_exec(0x02011E6C, function()  -- draw_string(font, ctx, str, align)
  local p, s = memory.getregister("arm9.r2"), {}
  for i = 0, 254 do
    local b = memory.readbyte(p + i)
    if b == 0 then break end
    s[#s + 1] = string.format("%02X", b)
  end
  s = table.concat(s)
  if not seen[s] then seen[s] = true L.log("STR " .. s) end
end)

L.on_before(function()
  if not first then return end
  local t = n - first
  local step = steps[math.floor(t / GAP)]
  if t % GAP >= 6 or not step then return end
  local x, y = step:match("^(%d+),(%d+)$")
  if x then
    stylus.set({ x = tonumber(x), y = tonumber(y), touch = true })
  elseif step ~= "-" then
    joypad.set({ [step] = true })
  end
end)

L.on_frame(function(frame)
  n = frame
  if not first then
    if memory.readbyte(SCENE_FLAG) == SCENE_VAL and frame >= START then first = frame end
    return
  end
  local t = n - first
  if t % GAP == GAP - 1 then
    gui.savepng(OUT .. string.format("m%02d.png", math.floor(t / GAP)))
    if t >= (#steps + 1) * GAP - 1 then L.log("END f" .. n) L.stop() end
  end
end)
