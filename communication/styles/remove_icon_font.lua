-- Quarto adds a font with 2,000 icons to every page, and the browser has to read its list (99 KB)
-- before it draws anything. We only need three icons, and they are in common.scss, so this script
-- takes the font out. Quarto runs it after each render, because _quarto.yml says so.

local function read(path)
  local file = assert(io.open(path, "rb"), "We didn't find " .. path)
  local text = file:read("a")
  file:close()
  return text
end

local folder = os.getenv("QUARTO_PROJECT_OUTPUT_DIR")

for path in os.getenv("QUARTO_PROJECT_OUTPUT_FILES"):gmatch("[^\n]+") do
  local page = path:match("%.html$") and read(path) or ""
  local theme = page:match('href="(site_libs/bootstrap/bootstrap%-%x+%.min%.css)"')
  if theme then
    -- Without the font, an icon that isn't in our style would be an empty space
    theme = read(folder .. "/" .. theme)
    for icon in page:gmatch('class="bi (bi%-[%w%-]+)') do
      assert(theme:find("." .. icon .. "::before", 1, true), "Add the icon " .. icon .. " to common.scss")
    end
    local file = assert(io.open(path, "wb"))
    file:write((page:gsub('<link href="site_libs/bootstrap/bootstrap%-icons%.css"[^>]*>\n?', "")))
    file:close()
  end
end

os.remove(folder .. "/site_libs/bootstrap/bootstrap-icons.css")
os.remove(folder .. "/site_libs/bootstrap/bootstrap-icons.woff")
