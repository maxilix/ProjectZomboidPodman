-- Driving Skill: mutual exclusion with other driving skill mods.
-- Runs when the file loads (mods are already activated then), before any XP or effect code.
-- On a conflict, MaxeDrivingSkill.conflicts lists it and MaxeDrivingSkill.disabled becomes true:
-- every other part of the mod checks that flag and then does nothing.
require "MaxeDrivingSkill/Config"
require "MaxeDrivingSkill/Log"

local Config = MaxeDrivingSkill.Config
local Log = MaxeDrivingSkill.Log

MaxeDrivingSkill.conflicts = {}
MaxeDrivingSkill.disabled = false

local function addConflict(modId, reason)
    table.insert(MaxeDrivingSkill.conflicts, { modId = modId, reason = reason })
    MaxeDrivingSkill.disabled = true
    Log.error("conflict", "mod", modId, "reason", reason, "result", "Driving Skill disabled, no XP and no effect",
        "fix", "deactivate one of the two mods")
end

-- Active mod ids, without the leading backslash that server mod lists use.
local function activeModIds()
    local ids = {}
    local list = getActivatedMods()
    for i = 0, list:size() - 1 do
        local id = string.gsub(list:get(i), "^\\", "")
        ids[#ids + 1] = id
    end
    return ids
end

-- True if the mod's media/perks.txt declares a skill named like ours. getModFileReader looks in the mod's
-- version folder, then in common/: the same file the game's skill loader reads (CustomPerks.init).
local function declaresOurSkill(modId)
    local reader = getModFileReader(modId, "media/perks.txt")
    if reader == nil then
        return false
    end
    local found = false
    local line = reader:readLine()
    while line ~= nil do
        if string.match(line, "^%s*perk%s+([%w_]+)") == Config.PERK_NAME then
            found = true
            break
        end
        line = reader:readLine()
    end
    reader:close()
    return found
end

local known = {}
for _, id in ipairs(Config.knownConflicts) do
    known[id] = true
end

local ids = activeModIds()
for _, id in ipairs(ids) do
    if id ~= Config.MOD_ID then
        if known[id] then
            addConflict(id, "known driving skill mod")
        elseif declaresOurSkill(id) then
            addConflict(id, "its media/perks.txt declares a " .. Config.PERK_NAME .. " skill")
        end
    end
end

if not MaxeDrivingSkill.disabled then
    Log.info("guard-ok", "otherActiveMods", #ids - 1)
end
