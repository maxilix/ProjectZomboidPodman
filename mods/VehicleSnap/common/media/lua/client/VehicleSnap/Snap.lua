-- Vehicle Snap: while the player drives straight, nudges the vehicle onto the nearest of
-- 4, 8 or 16 directions (grid axes, diagonals, oblique roads) with yaw impulses.
--
-- Proportional push, the model proposed by "No more wiggly Vehicle" by STHuman
-- (Steam Workshop 3523472206):
--   impulse = force * mass * error (degrees) * time multiplier,
-- with the error capped at the player's push cap: further off, the push is the one at the cap.
-- No damping term: only the tires slow the rotation down, so a high force can oscillate.
require "VehicleSnap/Options"

-- Steering input at or below this counts as "hands off the wheel".
-- UNVERIFIED: range of getCurrentSteering() assumed to be about -1..1.
local STEERING_DEADZONE = 0.01
-- Sideways lever arm of the impulse, in metres.
local LEVER_ARM = 2.0
-- A longer frame (after a pause, stutter, loading) counts as this many seconds of steering delay.
local MAX_DELAY_STEP = 0.25

-- Seconds the wheel has been at rest, one counter per local player (split screen: players 0 to 3).
-- Reset to 0 by a turn, nil on foot. Each frame adds its own real duration, at most MAX_DELAY_STEP.
-- UNVERIFIED: whether OnPlayerUpdate stops during the pause menu (then the pause does not count).
local quietSeconds = {}

local function clamp(value, low, high)
    if value < low then return low end
    if value > high then return high end
    return value
end

-- Signed shortest rotation from angle `from` to angle `to`, in degrees, in [-180, 180).
local function angleDelta(from, to)
    return (to - from + 180) % 360 - 180
end

-- Allowed directions, in degrees, for each "Directions" choice: axes, diagonals and, with 16,
-- the oblique roads of the map: 2 tiles along an axis for 1 sideways, atan(1/2) = 26.57 degrees
-- from the axis (measured on a screenshot: screen slope 1/6 in the 2:1 isometric view).
-- The 16 directions are not evenly spaced: gaps of 26.57 and 18.43 degrees alternate.
local ROAD_SLOPE = math.deg(math.atan(0.5))
local DIRECTION_ANGLES = { [4] = {}, [8] = {}, [16] = {} }
for quarter = 0, 3 do
    local axis = quarter * 90
    local four, eight, sixteen = DIRECTION_ANGLES[4], DIRECTION_ANGLES[8], DIRECTION_ANGLES[16]
    four[#four + 1] = axis
    eight[#eight + 1] = axis
    eight[#eight + 1] = axis + 45
    sixteen[#sixteen + 1] = axis
    sixteen[#sixteen + 1] = axis + ROAD_SLOPE
    sixteen[#sixteen + 1] = axis + 45
    sixteen[#sixteen + 1] = axis + 90 - ROAD_SLOPE
end

-- Signed shortest rotation from the heading to the nearest of the given directions.
local function gapToNearest(heading, angles)
    local best = angleDelta(heading, angles[1])
    for i = 2, #angles do
        local gap = angleDelta(heading, angles[i])
        if math.abs(gap) < math.abs(best) then best = gap end
    end
    return best
end

-- Heading of the vehicle on the map grid, in degrees from 0 to 360: 0 = facing -z, growing toward +x.
-- Only the grid axes matter here, not which one is north.
local function headingDegrees(vehicle)
    local forward = BaseVehicle.allocVector3f()
    vehicle:getForwardVector(forward)
    local heading = math.deg(math.atan2(forward:x(), -forward:z())) % 360
    BaseVehicle.releaseVector3f(forward)
    return heading
end

-- Pushes sideways at LEVER_ARM from the centre: the torque turns the vehicle around its
-- vertical axis. Positive amount = toward a larger heading (sign observed in No more wiggly Vehicle).
-- UNVERIFIED: frame of addImpulse (world or vehicle) and its small linear side effect.
local function applyYawImpulse(vehicle, amount)
    local impulse = BaseVehicle.allocVector3f()
    local lever = BaseVehicle.allocVector3f()
    impulse:set(0, 0, amount)
    lever:set(LEVER_ARM, 0, 0)
    vehicle:addImpulse(impulse, lever)
    BaseVehicle.releaseVector3f(impulse)
    BaseVehicle.releaseVector3f(lever)
end

-- Counts the time with the wheel at rest; true once the player's delay has passed.
local function steeringDelayPassed(vehicle, index, settings)
    if math.abs(vehicle:getCurrentSteering()) > STEERING_DEADZONE then
        quietSeconds[index] = 0
        return false
    end
    local frameSeconds = getGameTime():getRealworldSecondsSinceLastUpdate()
    local quiet = (quietSeconds[index] or 0) + math.min(frameSeconds, MAX_DELAY_STEP)
    quietSeconds[index] = quiet
    return quiet >= settings.steerDelay
end

-- True when the assist may act this frame (player settings, driving state). The steering
-- delay is checked before, in onPlayerUpdate.
local function shouldSnap(player, vehicle, settings)
    if not settings.enabled then return false end
    if vehicle:getDriver() ~= player or not vehicle:isEngineRunning() then return false end
    local speed = vehicle:getCurrentSpeedKmHour()
    if speed <= 0 or speed < settings.minSpeed then return false end
    if vehicle:isRegulator() then
        return settings.cruiseControl
    end
    -- BaseVehicle:isGasPedalPressed(), not getController():…: CarController is not exposed to Lua.
    -- UNVERIFIED: assumed to cover keyboard and gamepad.
    return vehicle:isGasPedalPressed()
end

local function snap(vehicle, settings)
    local heading = headingDegrees(vehicle)
    local err = gapToNearest(heading, DIRECTION_ANGLES[settings.directions])
    -- Too far from every direction: the player is driving at an angle on purpose.
    -- With Always snap, the angle is math.huge: the assist always acts.
    if math.abs(err) >= settings.angle then return end

    -- A large snap angle widens the capture zone; the push cap keeps the push from growing with it.
    local push = clamp(err, -settings.pushCap, settings.pushCap)
    applyYawImpulse(vehicle, settings.force * vehicle:getMass() * push * getGameTime():getMultiplier())
end

local function onPlayerUpdate(player)
    if not player:isLocalPlayer() then return end
    local index = player:getPlayerNum()
    local vehicle = player:getVehicle()
    if not vehicle then
        -- On foot: the delay starts again from 0 in the next vehicle.
        quietSeconds[index] = nil
        return
    end
    local settings = VehicleSnap.getPlayerSettings()
    -- The delay is counted on every frame in a vehicle, even when the assist may not act (too
    -- slow, no accelerator…), so it never acts right after a turn.
    if steeringDelayPassed(vehicle, index, settings) and shouldSnap(player, vehicle, settings) then
        snap(vehicle, settings)
    end
end

Events.OnPlayerUpdate.Add(onPlayerUpdate)
