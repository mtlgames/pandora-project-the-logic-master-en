-- Opponent name viewer for Pandora Project: The Logic Master (SLPS-00347).
-- Boots cold to Dock Control 1P (SC03), then cycles batches of (1 dock name + 5 unit names)
-- through the real Formation screen using the game's 02:0e proportional name renderer.
-- Logs `TEXT <hex_id>` for each rendered name (via 0x801592FC) and saves s0000.png..sNNNN.png.
--
-- Input file (--var "NAMES_FILE='path/to/batches.txt'"):
--   One line per screen batch:
--     <dock_hex_id>:<dock_sc14_hex>|<u0_hex_id>:<u0_sc14_hex>|... (up to 6 entries; '-' for empty)

local function u32(v) return v % 0x100000000 end
local function peek(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v % 256 end
local function peek16(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256
end
local function poke16(a, v)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  m[o] = v % 256; m[o + 1] = math.floor(v / 256) % 256
end
local function peek32(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end

local TASK0      = 0x801DEDD0
local T0_PC      = TASK0 + 0x58
local BANKS      = 0x801D8280
local FLAGS_BASE = 0x801D663C
local REGS_BASE  = 0x801D71F0
local DOCK0      = 0x801D8360

local function bflag(bank, idx) return FLAGS_BASE + bank * 64 + idx end
local function breg(bank, idx)  return REGS_BASE  + bank * 128 + idx * 2 end
local function bank_ptr(bank)   return peek32(BANKS + bank * 4) end

if not NAMES_FILE then error("nameview.lua: pass --var \"NAMES_FILE='path/to/batches.txt'\"") end
local batches = {}
local f = assert(io.open(NAMES_FILE, "r"), "cannot open " .. tostring(NAMES_FILE))
for ln in f:lines() do
  ln = ln:gsub("\r$", "")
  if ln ~= "" then
    local row = {}
    local idx = 0
    for item in (ln .. "|"):gmatch("([^|]*)|") do
      idx = idx + 1
      if item == "-" or item == "" then
        row[idx] = false
      else
        local hid, hex = item:match("^([0-9A-Fa-f]+):([0-9A-Fa-f]+)$")
        row[idx] = (hid and hex) and { id = hid, hex = hex } or false
      end
    end
    batches[#batches + 1] = row
  end
end
f:close()

local function write_hex_name(addr, hex)
  local n = math.floor(#hex / 2)
  for i = 0, n - 1 do
    poke(addr + i, tonumber(hex:sub(i * 2 + 1, i * 2 + 2), 16))
  end
  for i = n, 19 do poke(addr + i, 0) end
end

local function init_dock_base()
  poke16(DOCK0 + 0x000, 1)
  for i = 0, 4 do poke16(DOCK0 + 0x016 + i * 2, i) end
  for i = 5, 19 do poke16(DOCK0 + 0x016 + i * 2, 0xFFFF) end
  for i = 0, 4 do poke16(DOCK0 + 0x03E + i * 2, i) end
  poke16(DOCK0 + 0x44C, 9999)
  poke16(DOCK0 + 0x4BC, 0x04C2); poke16(DOCK0 + 0x4BE, 0)
end

local active_batch = nil
local logged = {}
local function log_id(hid)
  if not logged[hid] then
    logged[hid] = true
    L.log("TEXT " .. hid)
  end
end

local function batch_seen(row)
  for k = 1, 6 do
    local entry = row[k]
    if entry and not logged[entry.id] then return false end
  end
  return true
end

-- Confirm every name in the active batch passes through 02:0e (0x801592FC)
L.on_exec(0x801592FC, function()
  if not active_batch then return end
  local r = PCSX.getRegisters().GPR.n
  local a = u32(r.t5)
  if a < 0x80000000 or a >= 0x80200000 then return end
  local hex = {}
  for i = 0, 31 do
    local b = peek(a + i)
    if b == 0 then break end
    hex[#hex + 1] = string.format("%02x", b)
  end
  local s = table.concat(hex)
  for k = 1, 6 do
    local entry = active_batch[k]
    if entry and entry.hex == s then
      log_id(entry.id)
    end
  end
end)

local function load_batch(idx)
  local row = batches[idx]
  active_batch = row
  if row[1] then
    write_hex_name(DOCK0 + 0x002, row[1].hex)
  else
    write_hex_name(DOCK0 + 0x002, "b2a3b0a6b1b4a3") -- PANDORA fallback
  end
  for u = 0, 4 do
    local item = row[u + 2]
    if item then
      poke16(DOCK0 + 0x016 + u * 2, u)
      poke16(DOCK0 + 0x03E + u * 2, u)
      write_hex_name(DOCK0 + 0x2B0 + u * 20, item.hex)
    else
      poke16(DOCK0 + 0x03E + u * 2, 0xFFFF)
      write_hex_name(DOCK0 + 0x2B0 + u * 20, "")
    end
  end
end

local step = 0
local t0 = 0
local cur = 1

L.on_frame(function(n)
  if bank_ptr(0) == 0 then return end
  local pc = peek32(T0_PC)

  if step == 0 then
    if (pc == 0x0F5B or pc == 0x0F5D or pc == 0x165A or pc == 0x1679) and n % 20 == 0 then L.press("start", 6) end
    if pc == 0x1259 and n % 40 == 0 then L.press("cross", 6) end
    if pc == 0x0065 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      init_dock_base()
      load_batch(1)
      poke16(breg(0, 6), 1) -- LOGIC
      L.press("circle", 6)
      step = 1
    end
  elseif step == 1 then
    if pc == 0x0115 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      poke16(breg(0, 9), 2) -- DOCK CONTROL 1P (SC03)
      L.press("circle", 6)
      step = 2
    end
  elseif step == 2 then
    if pc == 0x1316 then
      step = 3; t0 = n
    end
  elseif step == 3 then
    -- Move to FORMATION tab once (right), then open it!
    if n == t0 + 220 then L.press("right", 6)
    elseif n == t0 + 295 then
      L.press("circle", 6)
      step = 4; t0 = n
    end
  elseif step == 4 then
    -- Wait for Formation to render all names in this batch (retry press if menu ignored it)
    local dt = n - t0
    if (dt >= 35 and batch_seen(batches[cur])) or dt >= 180 then
      L.shot(string.format("s%04d.png", cur - 1))
      L.press("cross", 6)
      step = 5; t0 = n
    elseif dt == 60 or dt == 120 then
      L.press("circle", 6)
    end
  elseif step == 5 then
    -- Back on Dock Control 1P top menu: advance to next batch and re-open Formation!
    if n == t0 + 48 then
      cur = cur + 1
      if cur > #batches then
        L.log("NAMEVIEW_DONE " .. tostring(#batches) .. " batches at frame " .. n)
        L.stop()
        return
      end
      load_batch(cur)
      L.press("circle", 6)
      step = 4; t0 = n
    end
  end
end)
