-- Display real plain-text code. Color conveys authorship; listings stay editable.
local escape = {
    ["\\"]="\\textbackslash{}", ["{"]="\\{", ["}"]="\\}", ["%"]="\\%",
    ["#"]="\\#", ["_"]="\\_", ["$"]="\\$", ["&"]="\\&",
    ["~"]="\\textasciitilde{}", ["^"]="\\textasciicircum{}"
}
local function tex_line(line)
    line = line:gsub("\t", "    "):gsub("%s+$", "")
    -- Allow a long digest to wrap without printing a space or changing its bytes.
    local breaks = {}
    for first, token in line:gmatch("()(%x+)") do
        if #token >= 32 then
            for offset = 8, #token - 1, 8 do breaks[first + offset - 1] = true end
        end
    end
    local result, i = {}, 1
    while i <= #line do
        local c = line:sub(i,i)
        if c == " " then
            local j = i
            while line:sub(j,j) == " " do j = j + 1 end
            local n = j-i
            if i == 1 or n > 1 then
                result[#result+1] = string.format("\\hspace*{%.2fem}",n*.60)
            else
                result[#result+1] = " "
            end
            i = j
        else
            result[#result+1] = escape[c] or c
            if breaks[i] or ("/._-,=+|:([{)]}"):find(c,1,true) then result[#result+1] = "\\allowbreak{}" end
            i = i+1
        end
    end
    return table.concat(result)
end
function print_code(role, path)
    assert(role=="A" or role=="B" or role=="C", "Unknown voice for source code")
    for line in io.lines(path) do
        tex.sprint("\\SourceLine{"..role.."}{"..tex_line(line).."}")
    end
end

function print_inline(text)
    tex.sprint(tex_line(text))
end

-- Paths in a lesson name a file in its frozen snapshot or a shared repository file.
function print_slice(role, directory, path, first, last)
    assert(role == "A" or role == "B" or role == "C", "Unknown author color")
    local name
    if directory == "repository" then
        name = "../../../" .. path
    else
        name = "../../sys/" .. directory .. "/" .. path
    end
    local f = assert(io.open(name, "r"))
    local count = 0
    for line in f:lines() do
        count = count + 1
        if count >= first then
            tex.sprint("\\SourceLine{" .. role .. "}{" .. tex_line(line) .. "}")
        end
        if count == last then break end
    end
    f:close()
    assert(first >= 1 and last >= first and count == last, "Invalid line range in " .. name)
end
