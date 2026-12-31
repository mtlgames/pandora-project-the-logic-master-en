-- Stress-save menu tour for Pandora Project: The Logic Master (SLPS-00347).
-- Boots cold with --sav work/saves/stress_<case>.mcd, loads the dock from the memory card
-- (never overwrites DOCK0), and tours Load -> Hub -> Record Card -> Unit Shop ->
-- Dock Control 1P (unit list, unit info, formation) -> Event Battle (table + detail/versus).
--
-- Optional: --var "STRESS_TIER=3" for Mission (opens briefing instead of Versus).

local function peek(a) return PCSX.getMemPtr()[a % 0x200000] end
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

local stage = "boot"
local t0 = 0
local sub = 0
local shot_load = false

L.on_frame(function(n)
  if bank_ptr(0) == 0 then return end
  local pc = peek32(T0_PC)
  local at_hub = (pc == 0x0065 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0)

  if stage == "boot" then
    -- Skip intro/title with start, then Continue on Game Select (0x1259) with circle
    if (pc == 0x0F5B or pc == 0x0F5D or pc == 0x165A or pc == 0x1679) and n % 20 == 0 then
      L.press("start", 6)
    elseif pc == 0x1259 and n % 60 == 0 then
      if not shot_load then
        L.shot("game_select.png")
        shot_load = true
      end
      L.press("circle", 6)
    elseif pc ~= 0x1259 and pc ~= 0x0065 and peek16(DOCK0) == 0 and n % 90 == 0 then
      -- Confirm memory card load prompt
      L.shot("card_load.png")
      L.press("circle", 6)
    elseif at_hub and peek16(DOCK0) == 1 then
      L.log("STRESS_LOADED frame " .. n)
      stage = "hub"; t0 = n
    end

  elseif stage == "hub" then
    if n == t0 + 40 then
      L.shot("hub.png")
      poke16(breg(0, 6), 5) -- Record Card
      L.press("circle", 6)
      stage = "record"; sub = 0
    end

  elseif stage == "record" then
    if sub == 0 and pc == 0x1375 then
      sub = 1; t0 = n
    elseif sub == 1 then
      if n == t0 + 90 then L.press("circle", 6)
      elseif n == t0 + 210 then L.press("circle", 6)
      elseif n == t0 + 310 then L.press("circle", 6)
      elseif n == t0 + 400 then
        L.shot("record.png")
        L.press("cross", 6)
        sub = 2; t0 = n
      end
    elseif sub == 2 then
      if at_hub then
        stage = "shop"; sub = 0; t0 = n
      elseif (n - t0) % 60 == 0 then
        L.press("cross", 6)
      end
    end

  elseif stage == "shop" then
    if sub == 0 and at_hub and n >= t0 + 30 then
      poke16(breg(0, 6), 4) -- Unit Shop
      L.press("circle", 6)
      sub = 1
    elseif sub == 1 and pc == 0x12CF then
      sub = 2; t0 = n
    elseif sub == 2 then
      if n == t0 + 90 then L.press("circle", 6)
      elseif n == t0 + 180 then L.press("circle", 6)
      elseif n == t0 + 270 then
        L.shot("shop_menu.png")
        L.press("cross", 6)
      elseif n == t0 + 340 then L.press("down", 6)
      elseif n == t0 + 390 then L.press("down", 6)
      elseif n == t0 + 440 then L.press("circle", 6)
      elseif n == t0 + 530 then
        L.shot("shop_list.png")
        L.press("cross", 6)
        sub = 3; t0 = n
      end
    elseif sub == 3 then
      if at_hub then
        stage = "dock"; sub = 0; t0 = n
      elseif (n - t0) % 60 == 0 then
        L.press("cross", 6)
      end
    end

  elseif stage == "dock" then
    if sub == 0 and at_hub and n >= t0 + 30 then
      poke16(breg(0, 6), 1) -- LOGIC
      L.press("circle", 6)
      sub = 1
    elseif sub == 1 and pc == 0x0115 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      poke16(breg(0, 9), 2) -- Dock Control 1P
      L.press("circle", 6)
      sub = 2
    elseif sub == 2 and pc == 0x1316 then
      sub = 3; t0 = n
    elseif sub == 3 then
      if n == t0 + 180 then L.press("circle", 6)
      elseif n == t0 + 260 then
        L.shot("dock_units.png")
        L.press("triangle", 6)
      elseif n == t0 + 340 then
        L.shot("dock_info.png")
        L.press("cross", 6)
      elseif n == t0 + 410 then L.press("cross", 6)
      elseif n == t0 + 480 then L.press("right", 6)
      elseif n == t0 + 540 then L.press("circle", 6)
      elseif n == t0 + 620 then
        L.shot("formation.png")
        L.press("cross", 6)
      elseif n == t0 + 700 then L.press("right", 6)
      elseif n == t0 + 740 then L.press("right", 6)
      elseif n == t0 + 780 then L.press("right", 6)
      elseif n == t0 + 820 then
        L.press("circle", 6) -- EXIT Dock Control
        sub = 4; t0 = n
      end
    elseif sub == 4 then
      if at_hub then
        stage = "event"; sub = 0; t0 = n
      elseif (n - t0) % 90 == 0 then
        L.press("cross", 6)
      end
    end

  elseif stage == "event" then
    if sub == 0 and at_hub and n >= t0 + 30 then
      poke16(breg(0, 6), 2) -- E-BAT
      L.press("circle", 6)
      sub = 1
    elseif sub == 1 and pc == 0x019D and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
      poke16(breg(0, 7), 0) -- SC17
      L.press("circle", 6)
      sub = 2
    elseif sub == 2 and pc == 0x12E5 then
      sub = 3; t0 = n
    elseif sub == 3 then
      if n == t0 + 220 then
        L.shot("event_table.png")
        if STRESS_TIER and STRESS_TIER >= 3 then
          L.press("circle", 6) -- Mission briefing
        else
          L.press("up", 6)
        end
      elseif n == t0 + 300 then
        if STRESS_TIER and STRESS_TIER >= 3 then
          L.shot("event_detail.png")
          L.log("STRESS_DONE frame " .. n)
          L.stop()
          return
        else
          L.press("circle", 6)
        end
      elseif n == t0 + 380 then
        L.press("circle", 6)
      elseif n == t0 + 600 then
        L.shot("event_detail.png")
        L.log("STRESS_DONE frame " .. n)
        L.stop()
        return
      end
    end
  end
end)
