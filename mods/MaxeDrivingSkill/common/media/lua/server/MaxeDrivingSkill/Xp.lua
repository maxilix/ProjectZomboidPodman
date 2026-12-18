-- Driving Skill: XP, modelled on vanilla Running (server/XpSystem/XpUpdate.lua, onPlayerMove): player:isRandXp
-- allows one roll per real second with Config.xp.chance of success, then addXp gives points proportional to the
-- speed (see Config.xp), which the game multiplies further. Condition: the character drives a vehicle whose
-- engine runs, at Config.xp.minSpeedKmh or more. Runs on the server and in single player, like Running's XP.
if isClient() then return end

require "MaxeDrivingSkill/Config"
require "MaxeDrivingSkill/Log"
require "MaxeDrivingSkill/Guard"

local Config = MaxeDrivingSkill.Config
local Log = MaxeDrivingSkill.Log

-- Real time between two "drive" snapshot lines in the log.
local SNAPSHOT_MS = 1000

-- Driving players only: key -> { nextSnapshotMs = time of the next snapshot line }.
local states = {}

-- Stable key of a player: online id on a server, local player number (0 to 3) in single player.
local function playerKey(player)
    if isServer() then
        return player:getOnlineID()
    end
    return player:getPlayerNum()
end

-- Calls fn for each player whose XP this side handles: the online players on a server, the local players
-- in single player (split screen included).
local function forEachPlayer(fn)
    if isServer() then
        local list = getOnlinePlayers()
        for i = 0, list:size() - 1 do
            fn(list:get(i))
        end
    else
        for i = 0, getNumActivePlayers() - 1 do
            local player = getSpecificPlayer(i)
            if player ~= nil then
                fn(player)
            end
        end
    end
end

local function update(player)
    local key = playerKey(player)
    local vehicle = player:getVehicle()
    local driving = vehicle ~= nil and vehicle:isDriver(player) and not player:isDead()
    local state = states[key]

    if not driving then
        if state ~= nil then
            states[key] = nil
            Log.debug("drive-stop", "player", key, "xp", player:getXp():getXP(Perks.Driving),
                "level", player:getPerkLevel(Perks.Driving))
        end
        return
    end

    local now = getTimestampMs()
    if state == nil then
        state = { nextSnapshotMs = now }
        states[key] = state
        Log.debug("drive-start", "player", key, "vehicle", vehicle:getScriptName(), "vehicleId", vehicle:getId(),
            "xp", player:getXp():getXP(Perks.Driving), "level", player:getPerkLevel(Perks.Driving))
    end

    -- Reverse gives a negative speed: XP counts either way.
    local speed = math.abs(vehicle:getCurrentSpeedKmHour())
    local engine = vehicle:isEngineRunning()
    local eligible = engine and speed >= Config.xp.minSpeedKmh

    if now >= state.nextSnapshotMs then
        state.nextSnapshotMs = now + SNAPSHOT_MS
        Log.debug("drive", "player", key, "speedKmh", speed, "engine", engine, "eligible", eligible,
            "xp", player:getXp():getXP(Perks.Driving), "level", player:getPerkLevel(Perks.Driving))
    end

    if eligible and player:isRandXp(Config.xp.intervalMs, Config.xp.chance, Perks.Driving) then
        local points = speed * Config.xp.pointsAtReference / Config.xp.referenceSpeedKmh
        local before = player:getXp():getXP(Perks.Driving)
        addXp(player, Perks.Driving, points)
        local after = player:getXp():getXP(Perks.Driving)
        Log.info("xp-gain", "player", key, "speedKmh", speed, "points", points, "before", before, "after", after,
            "gained", after - before, "level", player:getPerkLevel(Perks.Driving))
    end
end

local function onTick()
    if MaxeDrivingSkill.disabled then
        return
    end
    forEachPlayer(update)
end

Events.OnTick.Add(onTick)
