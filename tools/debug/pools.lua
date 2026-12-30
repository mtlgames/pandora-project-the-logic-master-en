-- Log sprite pool sizes (02:15), packet arrays (05) and the least free heap seen. Needs --debugger.
-- Combine with warp.lua: --script tools/debug/warp.lua --script tools/debug/pools.lua --var "SCENE='train_04'"
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local function word(a) return byte(a) + 256 * byte(a+1) end
local function show(name, first, count)
  return function()
    local r = PCSX.getRegisters().GPR.n
    local base = word(r.a0+84) + 65536 * word(r.a0+86)
    local values = {}
    for i = 0, count-1 do values[#values+1] = word(r.a1+first+2*i) end
    L.log(string.format("%s bank%d @%04x %s frame %d", name, byte(r.a0+22), r.a1-base,
      table.concat(values, " "), L.frame))
  end
end
L.on_exec(0x801461c0, show("PACKETS", 1, 6))
L.on_exec(0x80159814, show("POOLS", 2, 4))

local least = 99999
L.on_frame(function(n)
  if n < 700 or n % 10 ~= 0 then return end
  local free, run, best = 0, 0, 0
  for i = 0, 0x253f do
    if byte(0x801d409c + i) == 0 then
      free = free + 1; run = run + 1
      if run > best then best = run end
    else run = 0 end
  end
  if best < least then
    least = best
    L.log(string.format("HEAP frame %d: %d bytes free, longest run %d", n, free*128, best*128))
  end
end)
