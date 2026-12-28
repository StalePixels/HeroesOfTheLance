-- At the title: the pages with the finished pictures, to a file.
local T = loadfile(os.getenv("HOTL_TEST") .. "/lib.lua")(...)
local done
compose_sub = emu.add_machine_frame_notifier(function()
    if done or T.now() < 10 or T.get("sound_on") ~= 1 then return end
    done = true
    local f = io.open(T.out .. "pages.bin", "wb")
    f:write(T.page(44))
    for p = 96, 144 do f:write(T.page(p)) end
    f:close()
    print(string.format("harness: expect composed at %.1f s, result %d %s", T.now(), T.get("file_result"), T.get("file_result") == 0 and "MATCH" or "DIFFERENT"))
end)
