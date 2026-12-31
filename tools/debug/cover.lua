-- Live text-coverage hook for Pandora Project: The Logic Master (SLPS-00347).
-- Hooks 02:00 (0x8015810C) and 02:0e (0x801592FC) under PCSX-Redux --debugger and logs
-- `TEXT <hex_id>` lines matching build/strings.tsv for textcover.py and qa_gate.py scope.
--
-- Pass via emu.py:
--   --debugger --script tools/debug/cover.lua
--   --var "COVER_MAP='work/qa/cover/lookup.txt'" --var "COVER_NAMES='work/qa/cover/lookup_names.txt'"

local function u32(v) return v % 0x100000000 end
local function peek(a) return PCSX.getMemPtr()[a % 0x200000] end
local function peek32(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end

-- Simple 32-bit polynomial hash (exact in both 53-bit float and 64-bit int Lua)
local function hash32(addr, len)
  local m = PCSX.getMemPtr()
  local o = addr % 0x200000
  local h = 0
  for i = 0, len - 1 do
    h = (h * 131 + m[o + i]) % 0x100000000
  end
  return h
end

local by_key = {}
if COVER_MAP then
  local f = assert(io.open(COVER_MAP, "r"), "cannot open " .. tostring(COVER_MAP))
  for ln in f:lines() do
    local k, hids = ln:match("^([^\t]+)\t(.+)")
    if k and hids then by_key[k] = hids:gsub("\r$", "") end
  end
  f:close()
end

local by_name = {}
if COVER_NAMES then
  local f = assert(io.open(COVER_NAMES, "r"), "cannot open " .. tostring(COVER_NAMES))
  for ln in f:lines() do
    local hexbytes, hids = ln:match("^([0-9A-Fa-f]+)\t(.+)")
    if hexbytes and hids then
      hexbytes = hexbytes:gsub("\r$", "")
      hids = hids:gsub("\r$", "")
      by_name[hexbytes] = hids
    end
  end
  f:close()
end

local logged = {}
local function log_id(hid)
  if not logged[hid] then
    logged[hid] = true
    L.log("TEXT " .. hid)
  end
end

-- Hook 02:00 sprite-record text draw: r.s3+84 = script base, r.s0 = record start
L.on_exec(0x8015810C, function()
  local r = PCSX.getRegisters().GPR.n
  local s3 = u32(r.s3)
  local base = peek32(s3 + 84)
  if base < 0x80000000 or base >= 0x80200000 then return end
  local s0 = u32(r.s0)
  local rec_off = s0 - base
  if rec_off < 0 or rec_off > 0x10000 then return end
  local h0 = hash32(base, 128)
  local h1 = hash32(s0, 8)
  local key = string.format("%08x:%08x:%04x", h0, h1, rec_off)
  local hids = by_key[key]
  if hids then
    for hid in hids:gmatch("[0-9A-Fa-f]+") do log_id(hid) end
  end
end)

-- Hook 02:0e proportional name draw: r.t5 = NUL-terminated 1-byte SC14 string
L.on_exec(0x801592FC, function()
  local r = PCSX.getRegisters().GPR.n
  local a = u32(r.t5)
  if a < 0x80000000 or a >= 0x80200000 then return end
  local hex = {}
  for i = 0, 31 do
    local b = peek(a + i)
    if b == 0 then break end
    hex[#hex + 1] = string.format("%02x", b)
  end
  if #hex == 0 then return end
  local hids = by_name[table.concat(hex)]
  if hids then
    for hid in hids:gmatch("[0-9A-Fa-f]+") do
      log_id(hid)
    end
  end
end)
