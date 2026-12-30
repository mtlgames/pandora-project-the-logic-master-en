-- Log each distinct VM text draw at the resolved record, before the count byte.
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local function word(a) return byte(a) + 256 * byte(a+1) end
local seen = {}
L.on_exec(0x8015810c, function()
  local r = PCSX.getRegisters().GPR.n
  local base = word(r.s3+84) + 65536 * word(r.s3+86)
  local line = string.format("DRAW %04x:%04x %d,%d +%d,%d pool%d bank%d",
    r.a1-base, r.s0-base, r.s1, r.s2, r.s4, r.s6, r.s5 == 0 and 3 or 2, byte(r.s3+22))
  if not seen[line] then
    L.log(line .. " frame " .. L.frame)
    seen[line] = true
  end
end)
