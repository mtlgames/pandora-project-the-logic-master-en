-- Log name drawing on the English disc: VM string register, position, spacing and text length (02:0e), and strcpy
-- into registers. With --debugger, also every write to the registers' buffer by PC (a write from any other code would
-- mean the reserved heap blocks are not free) and the 12 reserved entries of the heap's block map.
local BUFFER, STRIDE, SIZE = 0x139a00, 32, 48 * 32
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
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
  local d = r.a0 % 0x200000 - BUFFER
  if d < 0 or d >= SIZE then return end
  local n, s = text(r.a1)
  once(string.format("COPY reg%d from %08x len%d %s ra %08x", math.floor(d / STRIDE), r.a1, n, s, r.ra))
end)
if PCSX.settings then  -- write watchpoints need --debugger
  pcall(L.on_write, 0x80139a00, 0x80139fff, function()
    local r = PCSX.getRegisters()
    once(string.format("WRITE pc %08x ra %08x", r.pc, r.GPR.n.ra))
  end)
end
L.on_frame(function(n)
  if n < 700 or n % 30 ~= 0 then return end
  local used = 0
  for i = 0x2534, 0x253f do if byte(0x801d409c + i) == 1 then used = used + 1 end end
  once("RESERVED heap entries " .. used .. " of 12")
end)
