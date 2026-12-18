-- Driving Skill: log lines, one per event, easy to filter in console.txt:
--   [MaxeDrivingSkill] <solo|client|server> <DEBUG|INFO|WARN|ERROR> <event> key=value key=value ...
-- Key/value pairs are given as a flat list ("speed", 42, "level", 3) so that their order is kept.
require "MaxeDrivingSkill/Config"

local Config = MaxeDrivingSkill.Config

local Log = {}
MaxeDrivingSkill.Log = Log

-- Where this code runs: single player, multiplayer client or server.
local function side()
    if isServer() then return "server" end
    if isClient() then return "client" end
    return "solo"
end

-- Whole numbers as they are, other numbers with 3 decimals, everything else through tostring.
local function formatValue(value)
    if type(value) == "number" and value ~= math.floor(value) then
        return string.format("%.3f", value)
    end
    return tostring(value)
end

local function write(level, event, ...)
    local parts = { "[" .. Config.MOD_ID .. "]", side(), level, event }
    local count = select("#", ...)
    for i = 1, count, 2 do
        local key = select(i, ...)
        local value = select(i + 1, ...)
        parts[#parts + 1] = tostring(key) .. "=" .. formatValue(value)
    end
    print(table.concat(parts, " "))
end

-- Detailed trace, only when Config.debug is true.
function Log.debug(event, ...)
    if Config.debug then
        write("DEBUG", event, ...)
    end
end

-- Notable event, only when Config.debug is true.
function Log.info(event, ...)
    if Config.debug then
        write("INFO", event, ...)
    end
end

-- Unexpected but harmless: always logged.
function Log.warn(event, ...)
    write("WARN", event, ...)
end

-- Something is wrong: always logged.
function Log.error(event, ...)
    write("ERROR", event, ...)
end
