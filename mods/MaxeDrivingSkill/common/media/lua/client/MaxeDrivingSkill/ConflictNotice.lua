-- Driving Skill: tells the player, at each game start, that the mod stood down because of another
-- driving skill mod (the details are in the log, see Guard.lua).
require "MaxeDrivingSkill/Guard"
require "ISUI/ISModalDialog"

local WIDTH = 450
local HEIGHT = 150

local function onGameStart()
    local conflicts = MaxeDrivingSkill.conflicts
    if #conflicts == 0 then
        return
    end
    local names = {}
    for _, conflict in ipairs(conflicts) do
        names[#names + 1] = conflict.modId
    end
    local text = getText("IGUI_MaxeDrivingSkill_Conflict", table.concat(names, ", "))
    local x = getCore():getScreenWidth() / 2 - WIDTH / 2
    local y = getCore():getScreenHeight() / 2 - HEIGHT / 2
    local modal = ISModalDialog:new(x, y, WIDTH, HEIGHT, text, false)
    modal:initialise()
    modal:addToUIManager()
end

Events.OnGameStart.Add(onGameStart)
