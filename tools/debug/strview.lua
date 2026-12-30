-- String viewer for Pandora Project: The Logic Master (SLPS-00347).
-- Hooks 02:00 text renderer at 0x8015810C (requires emu.py --debugger) and cycles any list of packed
-- binary strings (from tools/debug/strview.py) through TRA00's full-size in-game dialogue box.
--
-- Driven by tools/debug/strview.py, or directly via emu.py --debugger --script tools/debug/strview.lua
--   --var "VIEW_BIN='work/qa/strview/strings.bin'" --var "VIEW_IDS='work/qa/strview/ids.txt'"
-- Can boot cold (auto-warps to train_00) or resume from --state-in work/states/train_00.sstate.

local ffi = require("ffi")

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
local function poke32(a, v)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  m[o] = v % 256
  m[o + 1] = math.floor(v / 256) % 256
  m[o + 2] = math.floor(v / 65536) % 256
  m[o + 3] = math.floor(v / 16777216) % 256
end

local TASK0      = 0x801DEDD0
local T0_PC      = TASK0 + 0x58
local BANKS      = 0x801D8280
local FLAGS_BASE = 0x801D663C
local REGS_BASE  = 0x801D71F0
local DOCK0      = 0x801D8360
local BUF_ADDR   = 0x80120000  -- 96 KB unused upper heap during TRA00 (0x80120000..0x80137FFF)

local function bflag(bank, idx) return FLAGS_BASE + bank * 64 + idx end
local function breg(bank, idx)  return REGS_BASE  + bank * 128 + idx * 2 end
local function bank_ptr(bank)   return peek32(BANKS + bank * 4) end

local function find_bank_task(bank, min_pc, max_pc)
  local ntasks = peek16(0x8019D550)
  if ntasks <= 0 or ntasks > 1024 then ntasks = 800 end
  for i = 0, ntasks - 1 do
    local a = TASK0 + i * 0x74
    if (peek16(a) % 2) == 1 and peek(a + 0x16) == bank then
      local pc = peek32(a + 0x58)
      if not min_pc or (pc >= min_pc and pc <= max_pc) then
        return a
      end
    end
  end
  return nil
end

-- Load packed strings.bin + ids.txt at script load
if not VIEW_BIN then error("strview.lua: pass --var \"VIEW_BIN='path/to/strings.bin'\"") end
local f = assert(io.open(VIEW_BIN, "rb"), "cannot open " .. tostring(VIEW_BIN))
local blob = f:read("*a"); f:close()
local function r32(s, off)
  local b0, b1, b2, b3 = s:byte(off + 1, off + 4)
  return b0 + b1 * 256 + b2 * 65536 + b3 * 16777216
end
local count = r32(blob, 0)
local offsets = {}
for i = 0, count - 1 do offsets[i] = r32(blob, 4 + i * 4) end

local ids = {}
if VIEW_IDS then
  local fi = assert(io.open(VIEW_IDS, "r"), "cannot open " .. tostring(VIEW_IDS))
  local k = 0
  for ln in fi:lines() do ids[k] = ln:gsub("\r$", ""); k = k + 1 end
  fi:close()
end

local copied = false
local active = false
local cur = 0
local logged_cur = -1
local shot_frame = -1
local next_press_frame = -1

-- Hook 02:00 text renderer right after string pointer $s0 is computed and before pool selection:
--   8015810C: beqz $s5, 0x80158130
--   80158110: addiu $s0, $s0, 1
-- Must register at script load on PCSX-Redux!
L.on_exec(0x8015810C, function()
  if not active then return end
  local regs = PCSX.getRegisters()
  -- Only intercept Pool 2 ($s5 ~= 0) draws owned by bank 6 (TRA00's dialogue box; ignore SC08 footer in bank 2)
  if regs.GPR.n.s5 == 0 or peek(regs.GPR.n.s3 + 0x16) ~= 6 then return end
  if cur >= 0 and cur < count then
    local ptr = BUF_ADDR + offsets[cur]
    regs.GPR.n.s0 = ptr
    regs.GPR.n.s5 = 1 -- Pool 2 (300 glyphs)
    if logged_cur ~= cur then
      logged_cur = cur
      local label = ids[cur] or string.format("%04X", cur)
      L.log("TEXT " .. label)
      shot_frame = L.frame + 6
      next_press_frame = L.frame + 10
    end
  end
end)

local warp_step = 0
local t0 = 0

local function ensure_blob_in_ram()
  if copied then return end
  if #blob > 0x18000 then error("strview.lua: strings.bin exceeds 96 KB scratch buffer") end
  ffi.copy(PCSX.getMemPtr() + (BUF_ADDR % 0x200000), blob, #blob)
  copied = true
  L.log(string.format("STRVIEW loaded %d strings (%d B) at %08X", count, #blob, BUF_ADDR))
end

L.on_frame(function(n)
  -- If booted cold (no --state-in), auto-warp to train_00 (TRA00 in bank 6)
  if not active then
    if bank_ptr(6) ~= 0 then
      ensure_blob_in_ram()
      -- Find the TRA00 main task waiting on SELECT/CIRCLE inside 0x0239..0x0250 (there are child UI tasks in bank 6 too!)
      local t6 = find_bank_task(6, 0x0239, 0x0250)
      if t6 then
        active = true
        cur = 0
        logged_cur = -1
        -- Pin loop counter at task6+0x3C = 0 and reg[0x0A] = -1 so next loop draws page 0 (full box)
        poke16(t6 + 0x3C, 0)
        poke16(breg(6, 0x0A), 0xFFFF)
        L.press("circle", 6)
        L.log("STRVIEW_START frame " .. n)
      end
      return
    end
    -- Cold-boot navigation to train_00
    if bank_ptr(0) == 0 then return end
    local pc = peek32(T0_PC)
    if (pc == 0x0F5B or pc == 0x0F5D or pc == 0x165A or pc == 0x1679) and n % 20 == 0 then L.press("start", 6) end
    if pc == 0x1259 and n % 40 == 0 then L.press("cross", 6) end
    if warp_step == 0 and pc == 0x0065 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      poke16(DOCK0, 1); poke16(DOCK0 + 0x4BC, 0x04C2)
      poke16(breg(0, 6), 1); L.press("circle", 6); warp_step = 1
    elseif warp_step == 1 and pc == 0x0115 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      poke16(breg(0, 9), 0); L.press("circle", 6); warp_step = 2
    elseif warp_step == 2 and pc == 0x13D5 and peek(bflag(2, 4)) == 1 then
      warp_step = 3; t0 = n
    elseif warp_step == 3 then
      if n == t0 + 70 then L.press("down", 6)
      elseif n == t0 + 110 then L.press("down", 6)
      elseif n == t0 + 150 then L.press("circle", 6); warp_step = 4; t0 = n
      end
    elseif warp_step == 4 and n == t0 + 80 then
      L.press("circle", 6); warp_step = 5
    end
    return
  end

  -- Active viewing loop: capture shot once rendered, then advance TRA00 box loop for the next string
  if shot_frame > 0 and n == shot_frame then
    L.shot(string.format("s%04d.png", cur))
    shot_frame = -1
  end
  if next_press_frame > 0 and n == next_press_frame then
    next_press_frame = -1
    cur = cur + 1
    if cur >= count then
      L.log("STRVIEW_DONE " .. tostring(count) .. " strings at frame " .. n)
      L.stop()
      return
    end
    local t6 = find_bank_task(6, 0x0239, 0x0250)
    if t6 then
      poke16(t6 + 0x3C, 0)          -- keep TRA00 inside 0x0019..0x0029 box loop forever
      poke16(breg(6, 0x0A), 0xFFFF) -- next iteration increments to 0 -> draws full-size box 0x0286!
    end
    L.press("circle", 6)
  end
end)
