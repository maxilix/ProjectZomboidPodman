-- Driving Skill: startup report in the log, to check that the game loaded the mod as intended:
-- version and settings, the skill as the game registered it, the XP multiplier options, the effect table.
require "MaxeDrivingSkill/Config"
require "MaxeDrivingSkill/Log"

local Config = MaxeDrivingSkill.Config
local Log = MaxeDrivingSkill.Log

-- The skill as registered from media/perks.txt (Perks is the game's table of skills, custom ones included).
local function logSkill()
    local perk = Perks[Config.PERK_NAME]
    if perk == nil then
        Log.error("skill-missing", "name", Config.PERK_NAME, "hint", "media/perks.txt was not loaded")
        return
    end
    local parent = perk:getParent()
    Log.info("skill", "id", perk:getId(), "name", perk:getName(),
        "parent", parent and parent:getId() or "nil", "passive", perk:isPassiv(), "custom", perk:isCustom(),
        "xp1", perk:getXp1(), "xp5", perk:getXp5(), "xp10", perk:getXp10())
end

-- XP multipliers (ours comes from media/sandbox-options.txt) and the crash damage option used later.
-- The game multiplies each XP gain by the global multiplier when the global toggle is on, else by
-- MultiplierConfig.<skill> (IsoGameCharacter$XP.AddXP, 42.23.0): effectiveXpMultiplier is the one in use.
local function logSandbox()
    local multipliers = SandboxVars.MultiplierConfig or {}
    local effective = multipliers.Driving
    if multipliers.GlobalToggle then
        effective = multipliers.Global
    end
    Log.info("sandbox", "drivingMultiplier", multipliers.Driving, "globalToggle", multipliers.GlobalToggle,
        "globalMultiplier", multipliers.Global, "effectiveXpMultiplier", effective,
        "playerDamageFromCrash", SandboxVars.PlayerDamageFromCrash)
end

-- One line per level; also reports a missing level or a value that is not a number.
local function logTable()
    for level = 0, 10 do
        local row = Config.table[level]
        if row == nil then
            Log.error("table-missing-level", "level", level)
        else
            local cells = {}
            for _, column in ipairs(Config.COLUMNS) do
                local value = row[column]
                if type(value) ~= "number" then
                    Log.error("table-bad-value", "level", level, "column", column, "value", value)
                end
                cells[#cells + 1] = column .. ":" .. tostring(value)
            end
            Log.debug("table", "level", level, "values", table.concat(cells, ","))
        end
    end
end

local function onGameStart()
    Log.info("boot", "version", Config.VERSION, "debug", Config.debug, "forceLevel", Config.forceLevel)
    logSkill()
    logSandbox()
    logTable()
end

-- UNVERIFIED: OnGameStart on a dedicated server; enough for the single player tests, revisit for multiplayer.
Events.OnGameStart.Add(onGameStart)
