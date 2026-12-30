-- Debug warp for Pandora Project: The Logic Master (PS1, SLPS-00347).
-- From a cold boot, auto-advances via RAM checks to a safe screen (Title, Game Select, or Main Hub),
-- initializes player Dock RAM when needed, and warps to any scene, menu, training lesson, battle, or ending.
--
--   python -X utf8 tools/skill.py emu.py "rom/Pandora Project - The Logic Master (Japan).cue" \
--     --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='main_hub'" --frames 1800 --sheet
--
-- Options (--var NAME=1):
--   GOD=1   keep 1P team alive count >= 1 and battle timer > 0 during battles
--   FAST=1  max player money (32000) in Dock[0]
--   NOENC=1 (unused; game has no random encounters)
--
-- scene_states.py regen passes SCENE_FLAG / SCENE_VAL (the RAM byte proving the scene is reached):
-- this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>" whenever that check flips.
-- Addresses are PS1 CPU bus addresses (0x80000000..0x801FFFFF).

local function peek(a)
  return PCSX.getMemPtr()[a % 0x200000]
end
local function poke(a, v)
  PCSX.getMemPtr()[a % 0x200000] = v % 256
end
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

-- Key verified RAM addresses (docs/re/exe-cd.md, docs/re/text.md):
local TASK0       = 0x801DEDD0          -- VM task array base (stride 0x74; task 0 runs SC00.DAT)
local T0_PC       = TASK0 + 0x58        -- u32: SC00 task 0 PC
local BANKS       = 0x801D8280          -- u32[32]: loaded script buffer pointers by bank
local FLAGS_BASE  = 0x801D663C          -- u8[32][64]: per-bank VM flags
local REGS_BASE   = 0x801D71F0          -- s16[32][64]: per-bank VM registers
local GLOBALS     = 0x801D2240          -- s16[]: VM global variables (op 0xC7/0xC8)
local DOCK0       = 0x801D8360          -- 1P Dock struct (0x4C0 bytes)
local DOCK1       = 0x801D8820          -- 2P Dock struct (0x4C0 bytes)
local ALIVE_1P    = 0x801D105C          -- u16: 1P alive unit count in battle (op 0xCF)

local function bflag(bank, idx) return FLAGS_BASE + bank * 64 + idx end
local function breg(bank, idx)  return REGS_BASE  + bank * 128 + idx * 2 end
local function bank_ptr(bank)   return peek32(BANKS + bank * 4) end

local function find_bank_task(bank)
  for i = 0, 63 do
    local a = TASK0 + i * 0x74
    if (peek16(a) % 2) == 1 and peek(a + 0x16) == bank then
      return a
    end
  end
  return nil
end

local function write_name(addr, s)
  for i = 1, #s do
    local c = s:byte(i)
    local b = 0xFE
    if c >= 65 and c <= 90 then b = 0xA3 + (c - 65)
    elseif c >= 97 and c <= 122 then b = 0xBD + (c - 97)
    elseif c >= 48 and c <= 57 then b = 0xD7 + (c - 48)
    end
    poke(addr + i - 1, b)
  end
  poke(addr + #s, 0)
end

-- Populate a valid Dock struct (0x4C0 bytes) for warps that require an active 1P/2P dock.
-- tier: 0=Local, 1=Domestic, 2=World, 3..10=Mission stages 1..8 (see SC15.DAT 0x02C0..0x0445).
local function init_dock(base, tier, dock_name)
  tier = tier or 0
  poke16(base + 0x000, 1)
  write_name(base + 0x002, dock_name or "PANDORA")
  -- 3 starter units (IDs 0, 5, 45)
  poke16(base + 0x016, 0); poke16(base + 0x018, 5); poke16(base + 0x01A, 45)
  for i = 3, 19 do poke16(base + 0x016 + i * 2, 0xFFFF) end
  -- Active battle formation: slots 0, 1, 2
  poke16(base + 0x03E, 0); poke16(base + 0x040, 1); poke16(base + 0x042, 2)
  poke16(base + 0x044, 0xFFFF); poke16(base + 0x046, 0xFFFF)
  for u = 0, 2 do write_name(base + 0x2B0 + u * 20, "UNIT" .. tostring(u + 1)) end
  if TEST_DOCK and base == DOCK0 then
    write_name(base + 2, TEST_DOCK)
    write_name(base + 0x2B0, TEST_UNIT)
  end
  -- Money + sample stats
  poke16(base + 0x44C, 9999)
  poke16(base + 0x44E, 5); poke16(base + 0x450, 4); poke16(base + 0x452, 1)
  -- Event Battle ranking/mission state
  poke16(base + 0x462, tier)
  poke16(base + 0x466, 0xFFFF)
  for i = 0, 19 do
    poke16(base + 0x46A + i * 2, 0xFFFF)
    poke16(base + 0x492 + i * 2, 0xFFFF)
  end
  if tier <= 2 then
    -- Local / Domestic / World: 20 entries (0..18 opponents + 19 player)
    poke16(base + 0x464, 19)
    poke16(base + 0x468, 20)
    for i = 0, 19 do
      poke16(base + 0x46A + i * 2, i)
      poke16(base + 0x492 + i * 2, 105 - i * 5)
    end
  else
    -- Mission stage (tier 3..10): no player row (0x464 = 0xFFFF)
    local counts = { [3]=5, [4]=5, [5]=2, [6]=1, [7]=1, [8]=2, [9]=1, [10]=1 }
    local cnt = counts[tier] or 5
    poke16(base + 0x464, 0xFFFF)
    poke16(base + 0x468, cnt)
    for i = 0, cnt - 1 do
      poke16(base + 0x46A + i * 2, i)
      poke16(base + 0x492 + i * 2, 105 - i * 5)
    end
  end
  -- Magic version word 0x000004C2
  poke16(base + 0x4BC, 0x04C2); poke16(base + 0x4BE, 0)
end

-- PROJECT 1: safe screen = Main Hub idle (SC00 task 0 at 0x0065, flag 5 == 1, reg 0 == 0)
local SAFE_ADDR, SAFE_VAL = bflag(0, 5), 1

-- PROJECT 2: scene definitions
local SCENES = {
  -- Boot & title flow
  title               = { kind = "title" },
  game_select         = { kind = "game_select" },
  main_hub            = { kind = "hub" },

  -- Main Hub direct screens
  sys_dock_util       = { kind = "hub_item", item = 0, wait_pc = 0x1282 },
  unit_shop           = { kind = "hub_item", item = 4, wait_pc = 0x12CF, dock = true, press_after = { {90, "circle"}, {180, "circle"} } },
  record_card         = { kind = "hub_item", item = 5, wait_pc = 0x1375, dock = true, press_after = { {90, "circle"} } },
  debug_menu          = { kind = "hub_flag", flag = 8, wait_pc = 0x12B9 },

  -- Name Entry (SC06 in bank 4 via SC16 -> 1P Dock Utility -> Dock Make)
  name_entry          = { kind = "name_entry" },

  -- LOGIC submenu & screens
  logic_menu          = { kind = "hub_item", item = 1, wait_pc = 0x0115 },
  logic_edit          = { kind = "sc08", sub = "edit" },
  logic_help          = { kind = "sc08", sub = "help" },
  logic_load          = { kind = "sc08", sub = "load" },
  test_fight          = { kind = "sub_item", hub = 1, sub_pc = 0x0115, sub_reg = 9, sub_val = 1, wait_pc = 0x138B, dock = true },
  dock_control_1p     = { kind = "sub_item", hub = 1, sub_pc = 0x0115, sub_reg = 9, sub_val = 2, wait_pc = 0x1316, dock = true },

  -- Training Center (all 9 lessons TRA00..TRA08 in bank 6 via SC08)
  train_00            = { kind = "sc08", sub = "train", lesson = 0 },
  train_01            = { kind = "sc08", sub = "train", lesson = 1 },
  train_02            = { kind = "sc08", sub = "train", lesson = 2 },
  train_03            = { kind = "sc08", sub = "train", lesson = 3 },
  train_04            = { kind = "sc08", sub = "train", lesson = 4 },
  train_05            = { kind = "sc08", sub = "train", lesson = 5 },
  train_06            = { kind = "sc08", sub = "train", lesson = 6 },
  train_07            = { kind = "sc08", sub = "train", lesson = 7 },
  train_08            = { kind = "sc08", sub = "train", lesson = 8 },

  -- EVENT BATTLE submenu & all 4 tiers + Mission briefing (SC17)
  event_menu          = { kind = "hub_item", item = 2, wait_pc = 0x019D },
  event_local         = { kind = "event", tier = 0 },
  event_domestic      = { kind = "event", tier = 1 },
  event_world         = { kind = "event", tier = 2 },
  event_mission       = { kind = "event", tier = 3 },
  event_mission_brief = { kind = "event", tier = 3, open_brief = true },

  -- MATCH BATTLE submenu & screens
  match_menu          = { kind = "hub_item", item = 3, wait_pc = 0x01F4 },
  dock_control_2p     = { kind = "sub_item", hub = 3, sub_pc = 0x01F4, sub_reg = 8, sub_val = 2, wait_pc = 0x1330, dock = true, dock2 = true },
  match_options       = { kind = "sub_item", hub = 3, sub_pc = 0x01F4, sub_reg = 8, sub_val = 3, wait_pc = 0x126C, dock = true, press_after = { {90, "circle"} } },

  -- Battle, Result (SC15), Unit Exchange (SC04), and all 4 Endings + Credits (SC21..SC24)
  battle_live         = { kind = "battle", phase = "live" },
  battle_result       = { kind = "battle", phase = "result" },
  unit_exchange       = { kind = "battle", phase = "exchange" },
  ending_local        = { kind = "battle", phase = "ending", ending = 1 },
  ending_domestic     = { kind = "battle", phase = "ending", ending = 2 },
  ending_world        = { kind = "battle", phase = "ending", ending = 3 },
  ending_mission      = { kind = "battle", phase = "ending", ending = 4 },
}

-- PROJECT 3: trigger helper (confirm current SC00 hub/submenu selection)
local function trigger_confirm()
  L.press("circle", 6)
end

-- PROJECT 4: opt-in cheats, applied every frame
local function cheats()
  if GOD then
    if bank_ptr(30) ~= 0 then
      if peek16(ALIVE_1P) == 0 then poke16(ALIVE_1P, 1) end
      if peek16(GLOBALS + 12 * 2) < 60 then poke16(GLOBALS + 12 * 2, 180) end
    end
  end
  if FAST then
    if peek16(DOCK0) == 1 then poke16(DOCK0 + 0x44C, 32000) end
  end
end

local warped = SCENE == nil or SCENE == ""  -- no SCENE: only cheats and flag check (scene_states.py --sav-cases)
local cfg = not warped and SCENES[SCENE] or nil
if not warped and not cfg then error("warp.lua: no scene " .. tostring(SCENE)) end

local step = 0
local t0 = 0
local last

local follow = {}
local function mark_warped(n)
  if not warped then
    warped = true
    L.log("WARP " .. SCENE .. " frame " .. n)
    -- Optional frame-relative keys and proof shots, e.g. '180:circle 240:@list'.
    for dt,action in string.gmatch(FOLLOW or "", "(%d+):([%w_@]+)") do
      follow[n + tonumber(dt)] = action
    end
  end
end

L.on_frame(function(n)
  cheats()
  local action = follow[n]
  if action then
    if action:sub(1,1) == "@" then
      L.shot(action:sub(2) .. ".png")
    else
      L.press(action, 6)
    end
  end
  if bank_ptr(0) ~= 0 and not warped then
    local pc = peek32(T0_PC)
    local kind = cfg.kind

    -- Skip intro movie (0x0F5B/0x0F5D) and title screen (0x165A/0x1679)
    if kind == "title" then
      if (pc == 0x0F5B or pc == 0x0F5D) and n % 20 == 0 then L.press("start", 6) end
      if pc == 0x1679 then mark_warped(n) end

    elseif kind == "game_select" then
      if (pc == 0x0F5B or pc == 0x0F5D or pc == 0x165A or pc == 0x1679) and n % 20 == 0 then L.press("start", 6) end
      if pc == 0x1259 then mark_warped(n) end

    else
      -- Every other scene enters via New Game -> Main Hub
      if (pc == 0x0F5B or pc == 0x0F5D or pc == 0x165A or pc == 0x1679) and n % 20 == 0 then L.press("start", 6) end
      if pc == 0x1259 and n % 40 == 0 then L.press("cross", 6) end

      local at_hub = (pc == 0x0065 and peek(SAFE_ADDR) == SAFE_VAL and peek16(breg(0, 0)) == 0)

      if kind == "hub" then
        if at_hub then mark_warped(n) end

      elseif kind == "hub_item" then
        if step == 0 and at_hub then
          if cfg.dock then init_dock(DOCK0, 0) end
          poke16(breg(0, 6), cfg.item)
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == cfg.wait_pc then
          if cfg.press_after then
            step = 2; t0 = n
          else
            mark_warped(n)
          end
        elseif step == 2 then
          local last_dt = 0
          for _, p in ipairs(cfg.press_after) do
            if n == t0 + p[1] then L.press(p[2], 6) end
            if p[1] > last_dt then last_dt = p[1] end
          end
          if n >= t0 + last_dt + 90 then mark_warped(n) end
        end

      elseif kind == "hub_flag" then
        if step == 0 and at_hub then
          trigger_confirm()
          step = 1
        elseif step == 1 and peek(bflag(0, 4)) == 1 then
          poke(bflag(0, cfg.flag), 1)
          step = 2
        elseif step == 2 and pc == cfg.wait_pc then
          mark_warped(n)
        end

      elseif kind == "sub_item" then
        if step == 0 and at_hub then
          if cfg.dock then init_dock(DOCK0, 0) end
          if cfg.dock2 then init_dock(DOCK1, 0, "RIVAL") end
          poke16(breg(0, 6), cfg.hub)
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == cfg.sub_pc and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
          poke16(breg(0, cfg.sub_reg), cfg.sub_val)
          trigger_confirm()
          step = 2
        elseif step == 2 and pc == cfg.wait_pc then
          if cfg.press_after then
            step = 3; t0 = n
          else
            mark_warped(n)
          end
        elseif step == 3 then
          local last_dt = 0
          for _, p in ipairs(cfg.press_after) do
            if n == t0 + p[1] then L.press(p[2], 6) end
            if p[1] > last_dt then last_dt = p[1] end
          end
          if n >= t0 + last_dt + 90 then mark_warped(n) end
        end

      elseif kind == "name_entry" then
        if step == 0 and at_hub then
          poke16(breg(0, 6), 0) -- SYS (SC16)
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == 0x1282 then
          step = 2; t0 = n
        elseif step == 2 and n == t0 + 90 then L.press("circle", 6) -- 1p Dock Utility
        elseif step == 2 and n == t0 + 160 then L.press("down", 6)
        elseif step == 2 and n == t0 + 200 then L.press("down", 6)
        elseif step == 2 and n == t0 + 240 then L.press("circle", 6) -- Dock Make
        elseif step == 2 and n == t0 + 330 then L.press("circle", 6) -- Confirm
        elseif step == 2 and n == t0 + 420 then L.press("circle", 6) -- Dismiss prompt -> opens SC06
        elseif step == 2 and bank_ptr(4) ~= 0 then
          mark_warped(n)
        end

      elseif kind == "event" then
        if step == 0 and at_hub then
          init_dock(DOCK0, cfg.tier)
          poke16(breg(0, 6), 2) -- E-BAT
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == 0x019D and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
          poke16(breg(0, 7), 0) -- SC17
          trigger_confirm()
          step = 2
        elseif step == 2 and pc == 0x12E5 then
          if cfg.open_brief then
            step = 3; t0 = n
          else
            mark_warped(n)
          end
        elseif step == 3 and n == t0 + 160 then
          L.press("circle", 6) -- Open Mission 1 briefing!
          step = 4; t0 = n
        elseif step == 4 and n == t0 + 90 then
          mark_warped(n)
        end

      elseif kind == "sc08" then
        if step == 0 and at_hub then
          init_dock(DOCK0, 0)
          poke16(breg(0, 6), 1) -- LOGIC
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == 0x0115 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
          poke16(breg(0, 9), 0) -- LOGIC EDIT (SC08)
          trigger_confirm()
          step = 2
        elseif step == 2 and pc == 0x13D5 and peek(bflag(2, 4)) == 1 then
          step = 3; t0 = n
        elseif step == 3 then
          if cfg.sub == "train" then
            -- Select Training (2nd down -> circle) on top menu
            if n == t0 + 70 then L.press("down", 6)
            elseif n == t0 + 110 then L.press("down", 6)
            elseif n == t0 + 150 then L.press("circle", 6); step = 4; t0 = n
            end
          else
            -- Select 1P Logic (circle) on top menu -> enters action menu (0x25AF)
            if n == t0 + 70 then L.press("circle", 6); step = 4; t0 = n end
          end
        elseif step == 4 then
          if cfg.sub == "train" then
            -- Lesson menu (0..8): move down `lesson` times, then confirm!
            local k = cfg.lesson
            if FOLLOW and n == t0 + 70 then L.shot("list.png") end
            if n == t0 + 80 then
              if k == 0 then L.press("circle", 6); step = 5
              else step = 41; t0 = n end
            end
          elseif cfg.sub == "edit" or cfg.sub == "help" then
            -- Action menu option 0 (New/Edit): press circle!
            if n == t0 + 80 then L.press("circle", 6); step = 5 end
          elseif cfg.sub == "load" then
            -- Action menu option 1 (Load -> SC09 in bank 3): down then circle!
            if n == t0 + 80 then L.press("down", 6)
            elseif n == t0 + 120 then L.press("circle", 6); step = 5
            end
          end
        elseif step == 41 then
          -- Press down `cfg.lesson` times spaced by 18 frames, then circle
          local k = cfg.lesson
          local dt = n - t0
          if dt > 0 and dt <= k * 18 and dt % 18 == 0 then
            L.press("down", 6)
          elseif dt == k * 18 + 30 then
            L.press("circle", 6)
            step = 5
          end
        elseif step == 5 then
          if cfg.sub == "train" and bank_ptr(6) ~= 0 then
            mark_warped(n)
          elseif cfg.sub == "edit" and peek(bflag(2, 3)) == 1 then
            mark_warped(n)
          elseif cfg.sub == "help" and peek(bflag(2, 3)) == 1 then
            -- Inside Logic Editor grid: press circle to open SC07 chip palette, then r2 to open SC20 Help!
            step = 6; t0 = n
          elseif cfg.sub == "load" and bank_ptr(3) ~= 0 then
            mark_warped(n)
          end
        elseif step == 6 then
          if n == t0 + 80 then L.press("circle", 6)
          elseif n == t0 + 150 then L.press("circle", 6)
          elseif n == t0 + 220 then L.press("circle", 6)
          elseif n == t0 + 300 then L.press("r2", 6)
          elseif peek(bflag(5, 0x0C)) == 1 then mark_warped(n)
          end
        end

      elseif kind == "battle" then
        if step == 0 and at_hub then
          init_dock(DOCK0, 0)
          init_dock(DOCK1, 0, "RIVAL")
          poke16(breg(0, 6), 3) -- M-BAT
          trigger_confirm()
          step = 1
        elseif step == 1 and pc == 0x01F4 and peek(bflag(0, 5)) == 1 and peek16(breg(0, 0)) == 0 then
          poke16(breg(0, 8), 0) -- GO (Start Match Battle -> SC10 -> SC01)
          trigger_confirm()
          step = 2
        elseif step == 2 and pc == 0x13B1 then
          if cfg.phase == "live" then
            if bank_ptr(30) ~= 0 then
              step = 3; t0 = n
            end
          else
            local t1 = find_bank_task(1)
            local t1pc = t1 and peek32(t1 + 0x58) or 0
            if t1pc == 0x0078 then
              -- Force instant 1P win!
              poke16(GLOBALS + 11 * 2, (cfg.phase == "exchange") and 1 or 0)
              poke16(GLOBALS + 9 * 2, 0)
              poke(bflag(1, 0x32), 1)
              poke(bflag(1, 0x0D), 1)
              step = 3
            end
          end
        elseif step == 3 then
          if cfg.phase == "live" then
            local t1 = find_bank_task(1)
            local t1pc = t1 and peek32(t1 + 0x58) or 0
            if t1pc == 0x0078 then mark_warped(n) end
          else
            local t1 = find_bank_task(1)
            local t1pc = t1 and peek32(t1 + 0x58) or 0
            if t1pc == 0x09CA then -- SC15 Battle Result
              if cfg.phase == "result" then
                mark_warped(n)
              else
                if cfg.phase == "ending" then poke16(GLOBALS + 15 * 2, cfg.ending) end
                if n % 30 == 0 then L.press("circle", 6) end
              end
            elseif cfg.phase == "exchange" and t1pc == 0x0A08 then -- SC04 Unit Exchange
              mark_warped(n)
            elseif cfg.phase == "ending" and (t1pc == 0x0A5F or t1pc == 0x0A60) then -- SC21..24 Ending
              mark_warped(n)
            end
          end
        end
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
