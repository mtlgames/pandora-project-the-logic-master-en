-- Log name drawing: VM string register, position, spacing and text length (02:0e), and strcpy into registers.
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local function word(a) return byte(a) + 256 * byte(a+1) end
local seen = {}
local function once(line)
  if not seen[line] then seen[line] = true; L.log(line .. " frame " .. L.frame) end
end
local function text(a)
  local n, out = 0, ""
  while byte(a+n) ~= 0 and n < 40 do out = out .. string.format("%02x", byte(a+n)); n = n + 1 end
  return n, out
end
L.on_exec(0x801592fc, function()
  local r = PCSX.getRegisters().GPR.n
  local n, s = text(r.t5)
  once(string.format("NAME bank%d reg%d %d,%d +%d len%d %s", byte(r.s2+22), r.s4, r.s1, r.s3, r.s5, n, s))
end)
L.on_exec(0x80166a14, function()
  local r = PCSX.getRegisters().GPR.n
  local d = r.a0 % 0x200000 - 0x1d6ef0
  if d < 0 or d >= 0x300 then return end
  local n, s = text(r.a1)
  once(string.format("COPY reg%d from %08x len%d %s ra %08x", d/16, r.a1, n, s, r.ra))
end)
