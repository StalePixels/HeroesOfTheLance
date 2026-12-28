-- Goes through the intro and plays. HOTL_PLAN is a Lua table of steps:
-- { seconds after the game began, "keys held", poke function or nil }.
local T = loadfile(os.getenv("HOTL_TEST") .. "/lib.lua")(...)
local K = { P = { ":LINE5", 1 }, O = { ":LINE5", 2 }, Q = { ":LINE2", 1 }, A = { ":LINE1", 1 }, K = { ":LINE6", 4 },
            E = { ":LINE6", 1 }, S = { ":LINE7", 1 }, ["1"] = { ":LINE3", 1 } }
for i = 1, 5 do K[tostring(i)] = { ":LINE3", 1 << (i - 1) } end
for i, d in ipairs({ "0", "9", "8", "7", "6" }) do K[d] = { ":LINE4", 1 << (i - 1) } end
local held = ""
local function hold(keys)
    for c in held:gmatch(".") do T.key(K[c][1], K[c][2], false) end
    for c in keys:gmatch(".") do T.key(K[c][1], K[c][2], true) end
    held = keys
end
local plan = load("return " .. (os.getenv("HOTL_PLAN") or "{}"))()
local log = io.open(T.out .. "play.txt", "w")
-- puts the front hero at a column of this room, with the view round him
function T.stand(x)
    local w = T.get("room_w")
    local s = x < 16 and 0 or w - x < 16 and w - 32 or x - 16
    T.poke("man", 0, x) T.poke("scroll_x", 0, s) T.poke("man_col", 0, x - s)
end
local state, since, began, step, last, e0 = "title", 0, nil, 1, -1, 0
local function line(t)
    log:write(string.format("%.2f room %d x %d scroll %d frame %d set %d foe %d,%d,%d fight %d jump %d shot %d,%d health %d order %d event %d passes %d drawn %d late %d ended %d keys %s\n",
        t - began, T.get("room"), T.get("man"), T.get("scroll_x"), T.get("man", 3), T.get("man_set"), T.get("foe_on"), T.get("foe"), T.get("foe_health"),
        T.get("fight"), T.get("jump"), T.get("shot_on"), T.get("shot"), T.word("heroes", 43 * (T.get("order") - 1) + 3), T.get("order"), T.get("event"), T.word("passes"), T.word("drawn"), T.word("late"), T.get("ended"), held))
    log:flush()
end
local function step_intro(t)
    -- a key for a tenth of a second, then half a second for the program
    if state == "title" and T.get("sound_on") == 1 then state, since = "press", t end
    if state == "press" and t > since + 0.5 then hold("P") state, since = "credits", t end
    if state == "credits" and t > since + 0.1 then hold("") end
    if state == "credits" and t > since + 1.5 then hold("1") state, since = "ask", t end
    if state == "ask" and t > since + 0.6 then hold("") end
    if state == "ask" and t > since + 3 then
        local a = T.get("answer")
        state, since, plan.digits = "type", t, { tostring(a >> 4), tostring(a & 15), "E" }
        print(string.format("harness: expect answer %02x MATCH", a))
    end
    if state == "type" then
        local n = math.floor((t - since) / 0.4) + 1
        if n > 3 then hold("") state = "wait"
        elseif (t - since) % 0.4 < 0.2 then hold(plan.digits[n])
        else hold("") end
    end
    if T.get("playing") == 1 then began = t hold("") print(string.format("harness: expect playing at %.1f s MATCH", t)) end
end
-- bit 2 of NextReg 5: 60 Hz. It leaves the register that the program has selected.
local function sixty()
    local io_ = manager.machine.devices[":maincpu"].spaces["io"]
    local was = io_:read_u8(0x243B)
    io_:write_u8(0x243B, 5)
    io_:write_u8(0x253B, io_:read_u8(0x253B) | 4)
    io_:write_u8(0x243B, was)
end
local hz60 = os.getenv("HOTL_HZ") == "60"
play_sub = emu.add_machine_frame_notifier(function()
    local t = T.now()
    if t < 8 then return end
    if hz60 then hz60 = false sixty() end
    if not began then step_intro(t) return end
    while plan[step] and t - began >= plan[step][1] do
        hold(plan[step][2])
        if plan[step][3] then plan[step][3](T) end
        step = step + 1
    end
    local p = T.word("passes")
    local e = T.get("ended")
    if p ~= last or e ~= e0 then last, e0 = p, e line(t) end
end)
