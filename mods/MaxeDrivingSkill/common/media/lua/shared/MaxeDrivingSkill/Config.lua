-- Driving Skill: settings read by both the client and the server (the same file for everyone in multiplayer).
-- Design and decisions: mods/docs/MaxeDrivingSkill.md in the project repository.

MaxeDrivingSkill = MaxeDrivingSkill or {}

local Config = {}
MaxeDrivingSkill.Config = Config

Config.MOD_ID = "MaxeDrivingSkill"
Config.VERSION = "0.1.0"
-- Name of the skill declared in media/perks.txt.
Config.PERK_NAME = "Driving"

-- Debug log lines on (true) or off (false). Errors are always logged.
Config.debug = true
-- Test only: level used by the effects instead of the driver's real level (nil = real level).
-- XP is never affected.
Config.forceLevel = nil

-- XP, modelled on vanilla Running (server/XpSystem/XpUpdate.lua): one roll per real second while the character
-- drives an engine-running vehicle at minSpeedKmh or more. A successful roll gives points proportional to the
-- speed: pointsAtReference at referenceSpeedKmh, so speed / 20 here (1 point at 20 km/h, 5 at 100 km/h).
-- The game then multiplies the points by 0.25 (no starting points in Driving; Running is exempt from this),
-- by the XP multiplier and by the learning traits. chance = 1: a gain every second, for a smooth curve.
-- At 100 km/h with multiplier 1: 5 x 0.25 = 1.25 XP per second, level 10 (32 775 XP) in about 7 h 17 min.
Config.xp = {
    intervalMs = 1000,
    chance = 1.0,
    minSpeedKmh = 5,
    pointsAtReference = 10,
    referenceSpeedKmh = 200,
}

-- Other driving skill mods: this mod stands down if one of them is active (also in mod.info "incompatible").
Config.knownConflicts = { "DrivingSkill", "B4213DrivingSkill" }

-- Effect columns, in display order.
Config.COLUMNS = { "acceleration", "braking", "maxSpeed", "noise", "collision", "wear", "injury", "zombie" }

-- Effects by Driving level of the driver: multipliers of the vanilla value (1.15 = vanilla x 1.15,
-- 0.80 = vanilla x 0.80). Provisional values for the first tests; level 3 is neutral (all 1.00).
Config.table = {
    [0]  = { acceleration = 0.85, braking = 0.85, maxSpeed = 0.90, noise = 1.20, collision = 1.30, wear = 1.50, injury = 1.30, zombie = 0.80 },
    [1]  = { acceleration = 0.90, braking = 0.90, maxSpeed = 0.93, noise = 1.13, collision = 1.20, wear = 1.33, injury = 1.20, zombie = 0.87 },
    [2]  = { acceleration = 0.95, braking = 0.95, maxSpeed = 0.97, noise = 1.07, collision = 1.10, wear = 1.17, injury = 1.10, zombie = 0.93 },
    [3]  = { acceleration = 1.00, braking = 1.00, maxSpeed = 1.00, noise = 1.00, collision = 1.00, wear = 1.00, injury = 1.00, zombie = 1.00 },
    [4]  = { acceleration = 1.02, braking = 1.02, maxSpeed = 1.01, noise = 0.97, collision = 0.96, wear = 0.93, injury = 0.96, zombie = 1.14 },
    [5]  = { acceleration = 1.04, braking = 1.04, maxSpeed = 1.02, noise = 0.94, collision = 0.92, wear = 0.86, injury = 0.92, zombie = 1.29 },
    [6]  = { acceleration = 1.06, braking = 1.06, maxSpeed = 1.03, noise = 0.91, collision = 0.88, wear = 0.79, injury = 0.88, zombie = 1.43 },
    [7]  = { acceleration = 1.08, braking = 1.08, maxSpeed = 1.04, noise = 0.88, collision = 0.84, wear = 0.72, injury = 0.84, zombie = 1.57 },
    [8]  = { acceleration = 1.10, braking = 1.10, maxSpeed = 1.05, noise = 0.85, collision = 0.80, wear = 0.65, injury = 0.80, zombie = 1.71 },
    [9]  = { acceleration = 1.12, braking = 1.12, maxSpeed = 1.06, noise = 0.82, collision = 0.76, wear = 0.58, injury = 0.76, zombie = 1.86 },
    [10] = { acceleration = 1.15, braking = 1.15, maxSpeed = 1.08, noise = 0.80, collision = 0.70, wear = 0.50, injury = 0.70, zombie = 2.00 },
}

-- Level used by the effects: the forced test level if set, else the given level, kept within 0..10.
-- Read a multiplier with Config.table[Config.effectLevel(level)].acceleration (or another column).
function Config.effectLevel(level)
    if Config.forceLevel ~= nil then
        level = Config.forceLevel
    end
    if level < 0 then return 0 end
    if level > 10 then return 10 end
    return level
end
