-- What the probes share. HOTL_MAP is the link map of the build on the card.
local pinesy = ...
local T = {}
local at = {}
for line in io.lines(os.getenv("HOTL_MAP")) do
    local name, address, rest = line:match("^(_[%w_]+)%s+= %$(%x+) ; addr, %a+, [^,]*, [^,]*, ([^,]*)")
    if name then at[name] = { tonumber(address, 16) & 0xFFFF, rest } end
end
-- main memory is in pages 10, 11 at 0x4000, 4, 5 at 0x8000
local function place(name)
    local e = at["_" .. name]
    if not e then error("not in the map: " .. name) end
    local a, page = e[1]
    local bank, half = e[2]:match("BANK_(%d+)_?(%a?)")
    if bank then
        page = 2 * tonumber(bank) + ((a - 0xC000) >> 13)
    else
        page = ({ [2] = 10, [3] = 11, [4] = 4, [5] = 5 })[a >> 13]
    end
    return 0x40000 + page * 0x2000 + (a & 0x1FFF)
end
function T.bytes(name, n, off) return pinesy.ram_read(place(name) + (off or 0), n or 1) end
function T.get(name, off) return T.bytes(name, 1, off):byte() end
function T.word(name, off) local s = T.bytes(name, 2, off) return s:byte(1) + 256 * s:byte(2) end
function T.page(p, n) return pinesy.ram_read(0x40000 + p * 0x2000, n or 0x2000) end
-- only for what is in main memory, which is always mapped
function T.poke(name, off, v)
    manager.machine.devices[":maincpu"].spaces["program"]:write_u8(at["_" .. name][1] + off, v)
end
function T.now() return manager.machine.time:as_double() end
T.out = os.getenv("PINESY_HARNESS_RUNS") .. "/"
-- keys by their Spectrum names: held until they are let go
local fields = {}
function T.key(port, bit, on)
    local f = fields[port .. bit]
    if not f then
        for _, x in pairs(manager.machine.ioport.ports[port].fields) do
            if x.mask == bit then f = x end
        end
        fields[port .. bit] = f
    end
    if on then f:set_value(1) else f:clear_value() end
end
return T
