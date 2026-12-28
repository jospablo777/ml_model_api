-- Prepares the figures and the names of the files for the page.
--
-- In the article we write ![Caption](img/diagrams/restaurant.svg), and this filter puts
-- restaurant-light.svg and restaurant-dark.svg in its place. Quarto hides the one that doesn't match
-- the mode of the page. It does the same with the charts and with the captures of the screen. The
-- diagrams and the charts have two more versions for phones, and common.scss chooses by the width of
-- the page.
--
-- The screen readers need a text that describes the image. In a diagram and in a chart it is the
-- description that our Python code wrote inside of the file. In a capture it is the fig-alt that we
-- give in the article.

local versions = {
  {suffix = "-light", classes = {"light-content", "on-computer"}},
  {suffix = "-dark", classes = {"dark-content", "on-computer"}},
  {suffix = "-phone-light", classes = {"light-content", "on-phone"}},
  {suffix = "-phone-dark", classes = {"dark-content", "on-phone"}}
}
local kinds = {diagrams = "drawing", charts = "drawing", screens = "screen"}

local function exists(path)
  local file = io.open(path)
  return file ~= nil and file:close()
end

local function description(path)
  local file = assert(io.open(path), "We didn't find " .. path .. ". Did you run its code?")
  local svg = file:read("a")
  file:close()
  return svg:match("<desc>(.-)</desc>"):gsub("&quot;", '"'):gsub("&#x27;", "'"):gsub("&amp;", "&")
end

-- The folder, the name and the extension of an image with versions. The memes don't have them.
local function parts(image)
  local folder, name, extension = image.src:match("^img/(%a+)/(.+)(%.%a+)$")
  if kinds[folder] and not name:match("%-light$") and not name:match("%-dark$") then
    return folder, name, extension
  end
end

-- Quarto keeps a single image in the figures without a number, so each version is a complete figure
local function Figure(figure)
  local original
  figure:walk({Image = function(image) original = parts(image) and image or original end})
  if not original then
    return nil
  end
  local folder, name, extension = parts(original)
  local base = "img/" .. folder .. "/" .. name
  local with_phone = exists(base .. "-phone-light" .. extension)

  local figures = {}
  for _, version in ipairs(versions) do
    local path = base .. version.suffix .. extension
    local classes = {version.classes[1]}
    if with_phone then
      table.insert(classes, version.classes[2])
    end
    if with_phone or version.classes[2] == "on-computer" then
      local copy = figure:walk({
        Image = function(image)
          image.src = path
          image.classes:insert(kinds[folder])
          image.attributes["alt"] = image.attributes["fig-alt"] or description(path)
          image.attributes["fig-alt"] = nil
          return image
        end
      })
      table.insert(figures, pandoc.Div({copy}, pandoc.Attr("", classes)))
    end
  end
  return figures
end

-- The browser downloads each image when the reader gets close to it. We write the width and the
-- height too, so the browser leaves the space ready and the links of the page go to the right place.
-- The first image has loading="eager" in the article, because the reader sees it from the beginning.
local function Image(image)
  local file = io.open(image.src, "rb")
  if not file then
    return nil
  end
  -- Pandoc doesn't know the size of some JPEG files. Those have their width and height in the article
  local known, size = pcall(pandoc.image.size, file:read("a"))
  file:close()
  image.attributes["loading"] = image.attributes["loading"] or "lazy"
  if known then
    image.attributes["width"] = string.format("%.0f", size.width)
    image.attributes["height"] = string.format("%.0f", size.height)
  end
  return image
end

-- "Filename: `app/main.py`" gets a class, and common.scss joins it to the code that follows
local function Para(paragraph)
  local first = paragraph.content[1]
  if first and first.t == "Str" and (first.text == "Filename:" or first.text == "File:") then
    return pandoc.Div({paragraph}, pandoc.Attr("", {"file-name"}))
  end
end

return {{Figure = Figure, Para = Para}, {Image = Image}}
