-- Vehicle Snap: player options (Options > Mods), built with the vanilla PZAPI.ModOptions.
-- No server option: a server that runs the mod lets each player choose.
require "PZAPI/ModOptions"
require "OptionScreens/MainOptions"

VehicleSnap = VehicleSnap or {}

-- Items of the "Directions" combo box, in display order. 16 is the last one (see showAlwaysSnapValues).
local DIRECTION_COUNTS = { 4, 8, 16 }
local DEFAULT_DIRECTIONS = 16

-- Menu, in display order. Names and items are translation keys; every option has a tooltip key
-- "<name>_tooltip" (sliders and combo items: set by setTooltips below).
-- addTickBox(id, name, default, tooltip); addSlider(id, name, min, max, step, default).
local options = PZAPI.ModOptions:create("VehicleSnap", "UI_VehicleSnap_Title")
local enabled = options:addTickBox("Enabled", "UI_VehicleSnap_Enabled", true, "UI_VehicleSnap_Enabled_tooltip")
local cruiseControl = options:addTickBox("CruiseControl", "UI_VehicleSnap_CruiseControl", true, "UI_VehicleSnap_CruiseControl_tooltip")
local force = options:addSlider("Force", "UI_VehicleSnap_Force", 0.1, 3.0, 0.1, 1.0)
local pushCap = options:addSlider("PushCap", "UI_VehicleSnap_PushCap", 0.5, 5.0, 0.5, 3.5)
local minSpeed = options:addSlider("MinSpeed", "UI_VehicleSnap_MinSpeed", 0, 120, 1, 20)
local steerDelay = options:addSlider("SteerDelay", "UI_VehicleSnap_SteerDelay", 0, 2.0, 0.05, 0.25)
local alwaysSnap = options:addTickBox("AlwaysSnap", "UI_VehicleSnap_AlwaysSnap", false, "UI_VehicleSnap_AlwaysSnap_tooltip")
local angle = options:addSlider("Angle", "UI_VehicleSnap_Angle", 0.5, 15.0, 0.5, 5.0)
local directions = options:addComboBox("Directions", "UI_VehicleSnap_Directions")
for _, count in ipairs(DIRECTION_COUNTS) do
    directions:addItem("UI_VehicleSnap_Directions" .. count, count == DEFAULT_DIRECTIONS)
end

-- The vanilla screen ignores the tooltip of sliders and combo boxes; the widgets can show one:
-- - a slider shows `toolTipText` over its arrow buttons (the game's own sliders show the Shift
--   hint there: kept on a second line);
-- - a closed combo box shows, on mouse over, the tooltip mapped to the selected item's text.
-- The widgets only exist once the screen is built: called from MainOptions:toUI below.
local SLIDER_TOOLTIPS = {
    { force, "UI_VehicleSnap_Force_tooltip" },
    { pushCap, "UI_VehicleSnap_PushCap_tooltip" },
    { minSpeed, "UI_VehicleSnap_MinSpeed_tooltip" },
    { steerDelay, "UI_VehicleSnap_SteerDelay_tooltip" },
    { angle, "UI_VehicleSnap_Angle_tooltip" },
}

local function setTooltips()
    for _, entry in ipairs(SLIDER_TOOLTIPS) do
        local slider, key = entry[1], entry[2]
        if slider.element then
            slider.element.toolTipText = getText(key) .. " <LINE> " .. getText("UI_Radio_IncreaseStepSize")
        end
    end
    if directions.element then
        local map = {}
        for _, count in ipairs(DIRECTION_COUNTS) do
            local item = "UI_VehicleSnap_Directions" .. count
            map[getText(item)] = getText(item .. "_tooltip")
        end
        directions.element:setToolTipMap(map)
    end
end

-- Always snap overrides the angle and the directions: grey them out while it is checked.
local function updateEnabled(always)
    angle:setEnabled(not always)
    directions:setEnabled(not always)
end

-- Shows the values Always snap uses: widest angle, 16 directions. Only the widgets change
-- (`element` is nil until the screen is built): Apply saves them, leaving without Apply drops them.
local function showAlwaysSnapValues()
    if angle.element then
        -- Also updates the value label and tells the screen there is something to apply.
        angle.element:setCurrentValue(angle.max)
    end
    if directions.element then
        directions.element.selected = #DIRECTION_COUNTS
    end
end

-- Called by the options screen as soon as the box is clicked, before Apply.
alwaysSnap.onChange = function(_, selected)
    -- A greyed-out slider ignores setCurrentValue: set the values first, then grey out.
    if selected then
        showAlwaysSnapValues()
    end
    updateEnabled(selected)
end

-- Each time the options screen opens, it shows the saved values again (a click without Apply is
-- dropped) without calling onChange: grey out from the saved value. This also covers the first
-- opening, after the values are loaded. Values are not forced here: opening the screen must not
-- count as a change to apply. The tooltips are set here too: the screen exists by now.
local vanillaToUI = MainOptions.toUI
function MainOptions:toUI()
    vanillaToUI(self)
    updateEnabled(alwaysSnap:getValue())
    setTooltips()
end

-- Current player settings, as used by the assist. Values change when the player clicks Apply.
-- The same table is refilled on each call: this runs every frame, so avoid garbage.
local settings = {}

function VehicleSnap.getPlayerSettings()
    settings.enabled = enabled:getValue()
    settings.cruiseControl = cruiseControl:getValue()
    settings.force = force:getValue()
    settings.pushCap = pushCap:getValue()
    settings.minSpeed = minSpeed:getValue()
    settings.steerDelay = steerDelay:getValue()
    if alwaysSnap:getValue() then
        -- No gap is too large: the assist acts at every heading, toward the nearest of 16.
        settings.angle = math.huge
        settings.directions = 16
    else
        settings.angle = angle:getValue()
        settings.directions = DIRECTION_COUNTS[directions:getValue()] or DEFAULT_DIRECTIONS
    end
    return settings
end
