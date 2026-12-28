// The parts that the two tools share. Their colors are in styles/tools.scss, so they follow the
// light and the dark mode of the page.

const SVG = "http://www.w3.org/2000/svg";

// Creates an element inside of its parent. Without its namespace, the browser doesn't draw an SVG
export function add(parent, tag, attributes = {}, text = "") {
  const inSvg = tag === "svg" || parent.namespaceURI === SVG;
  const element = inSvg ? document.createElementNS(SVG, tag) : document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (text !== "") element.append(text);
  parent.append(element);
  return element;
}

// A group of buttons with one active. It returns the place of the buttons, and a function that
// changes the active one
export function choices(parent, label, options, choose) {
  const group = add(parent, "div", { class: "tool-choices", role: "group", "aria-label": label });
  add(group, "span", { "aria-hidden": "true" }, label);
  const place = add(group, "div");
  const buttons = options.map((option) => {
    const button = add(place, "button", { type: "button" }, option);
    button.addEventListener("click", () => choose(option));
    return button;
  });
  const show = (active) =>
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", options[i] === active));
  return [show, place];
}

export function slider(parent, label, min, max, choose) {
  const box = add(parent, "label", { class: "tool-slider" });
  add(box, "span", {}, label);
  const input = add(box, "input", { type: "range", min, max });
  const output = add(box, "output");
  input.addEventListener("input", () => choose(Number(input.value)));
  return (value, text) => {
    input.value = value;
    input.setAttribute("aria-valuetext", text); // A screen reader says "14:00", and without it "14"
    output.textContent = text;
  };
}

// Writes JSON with the colors of the other blocks of code. Each line is an element, so the long
// ones continue under their own beginning
export function showJson(parent, value) {
  const text = JSON.stringify(value, null, 2)
    .replace(/\[\s+([^[\]{}]+?)\s+\]/g, (_, items) => `[${items.replace(/,\s+/g, ", ")}]`);
  for (const line of text.split("\n")) {
    const row = add(parent, "span", {
      class: "tool-line",
      style: `--indent: ${line.search(/\S/)}ch`,
    });
    const parts = line.trim().matchAll(
      /(?<dt>"[^"]*"(?=:))|(?<st>"(?:\\.|[^"\\])*")|(?<dv>-?\d[\d.]*)|[^"\d-]+/g,
    );
    for (const { 0: part, groups } of parts) {
      const kind = Object.keys(groups).find((name) => groups[name]);
      if (kind) add(row, "span", { class: kind }, part);
      else row.append(part);
    }
  }
}
