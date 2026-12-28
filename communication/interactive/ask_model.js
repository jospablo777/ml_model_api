// The model of our API for any hour of 2011 and 2012, with the weather that the reader wants.
//
// The first view comes with the page. The trees and the hours (100 KB) arrive with the first
// change.

import { Model, rowOf, startOf } from "./model.js";
import { add, choices, slider } from "./parts.js";

const SKIES = { "The real one": "real", Clear: "clear", Cloudy: "cloudy", Rain: "rain" };
const GROUPS = {
  hour: "The hour",
  day: "The day",
  weather: "The weather",
  temperature: "The temperature",
};
const MARGIN = { top: 12, right: 14, bottom: 28, left: 44 }; // Pixels around the chart

const bikes = (value) => Math.round(value).toLocaleString("en-US");
const signed = (value) => `${value < 0 ? "\u2212" : "+"}${bikes(Math.abs(value))}`;
const midnight = (row) => row - (row % 24);
const clock = (row) => `${row % 24}:00`;
const write = (row, options) =>
  new Date(`${startOf(row)}Z`).toLocaleDateString("en-US", { timeZone: "UTC", ...options });

export function draw(root, { days, first }) {
  let state = days[0].state;
  let view = first;
  let missing = false;
  let loading;

  const names = days.map(({ name }) => name);
  const [showDay, place] = choices(
    root,
    "Day",
    names,
    (name) => change(days[names.indexOf(name)].state),
  );
  const box = add(place, "label", {}, "Another one ");
  const date = add(box, "input", { type: "date", min: "2011-01-01", max: "2012-12-31" });
  date.addEventListener("change", () => {
    // While somebody writes the year, the date is empty or it's outside of the data
    if (date.value && date.validity.valid) {
      change({ row: rowOf(Date.parse(date.value)) + (state.row % 24) });
    }
  });
  const note = add(root, "p", { class: "tool-note" });
  const [showSky] = choices(
    root,
    "Sky",
    Object.keys(SKIES),
    (name) => change({ sky: SKIES[name] }),
  );
  const showDegrees = slider(root, "Temperature", -10, 10, (degrees) => change({ degrees }));

  const legend = add(root, "p", { class: "tool-legend", "aria-hidden": "true" });
  const chart = add(root, "div", { class: "tool-chart" });
  // Its place under the chart makes it the pointer of the axis, so it doesn't need to write the
  // hour
  const showHour = slider(
    add(root, "div", { class: "tool-hour" }),
    "Hour",
    0,
    23,
    (hour) => change({ row: midnight(state.row) + hour }),
  );
  const answer = add(root, "p", { class: "tool-answer", "aria-live": "polite" });
  const bars = add(root, "div", { class: "tool-bars" });
  const details = add(root, "details");
  add(details, "summary", {}, "The same question for your API");
  const command = add(add(details, "pre"), "code");

  async function change(part) {
    state = { ...state, ...part };
    showControls();
    loading ??= fetch(new URL("ask_model.json", import.meta.url)).then((file) => file.json());
    let model;
    try {
      model = new Model(await loading);
    } catch {
      loading = null; // The next change tries again
      answer.textContent =
        "The trees didn't arrive. Check your connection, and move something again.";
      return;
    }
    const row = model.closest(state.row);
    missing = row !== state.row;
    state.row = row;
    view = model.look(state);
    show();
  }

  function showControls() {
    const day = days.find(({ state: { row } }) => midnight(row) === midnight(state.row));
    showDay(day?.name);
    note.textContent = missing
      ? "The data doesn't have that hour, so this is the closest one."
      : day?.note ?? "";
    date.value = startOf(state.row).slice(0, 10);
    showSky(Object.keys(SKIES).find((name) => SKIES[name] === state.sky));
    showDegrees(state.degrees, state.degrees ? `${signed(state.degrees)} °C` : "The real one");
    showHour(state.row % 24, clock(state.row));
  }

  function show() {
    showControls();
    const { request, hours, explanation } = view;
    const now = hours.find(({ row }) => row === state.row);
    const changed = state.sky !== "real" || state.degrees !== 0;
    showLegend(legend, changed);
    drawChart(chart, hours, now, changed, (row) => change({ row }));

    const day = write(state.row, {
      weekday: "long",
      month: "long",
      day: "numeric",
      year: "numeric",
    });
    answer.replaceChildren();
    add(answer, "strong", {}, `${bikes(now.rentals)} bikes`);
    answer.append(
      ` on ${day} at ${clock(state.row)}, and between ${bikes(now.low)} and `,
      `${bikes(now.high)} in 9 of each 10 hours like this one. `,
      changed ? `With the real weather, the model says ${bikes(now.with_real_weather)}. ` : "",
      `The real number was ${bikes(now.real)}.`,
    );
    showBars(bars, explanation, now, write(state.row, { month: "long", year: "numeric" }));
    command.textContent = 'curl -X POST "http://127.0.0.1:8000/v2/explain" \\\n' +
      `-H "Content-Type: application/json" \\\n-d '${JSON.stringify(request, null, 2)}'`;
  }

  // The chart measures the same pixels as its place in the page, so its letters keep their size on
  // a phone. This runs at the beginning too
  let width;
  new ResizeObserver(() => {
    if (chart.clientWidth === width) return;
    width = chart.clientWidth;
    show();
  }).observe(chart);
}

function showLegend(legend, changed) {
  legend.replaceChildren();
  const names = { line: "Prediction", band: "Interval", real: "Reality" };
  if (changed) names.before = "Prediction with the real weather";
  for (const [kind, name] of Object.entries(names)) {
    add(legend, "span", { class: `tool-${kind}` }, name);
  }
}

function drawChart(parent, hours, now, changed, choose) {
  const width = parent.clientWidth;
  const height = width < 560 ? 220 : 280;
  const floor = height - MARGIN.bottom;
  const top = Math.max(...hours.flatMap((hour) => [hour.high, hour.real, hour.with_real_weather]));
  const x = (row) => MARGIN.left + ((row % 24) / 23) * (width - MARGIN.left - MARGIN.right);
  const y = (value) => floor - (value / top) * (floor - MARGIN.top);
  // The data doesn't have all the hours, and the line stops before the holes
  const line = (value) =>
    hours.map((hour) => {
      const follows = hours.some(({ row }) => row === hour.row - 1);
      return `${follows ? "L" : "M"}${x(hour.row)} ${y(value(hour))}h0`;
    }).join("");

  parent.replaceChildren();
  const svg = add(parent, "svg", { width, height, "aria-hidden": "true" });
  const step = [10, 20, 50, 100, 200, 500].find((size) => top / size <= 5);
  for (let value = 0; value <= top; value += step) {
    add(svg, "path", {
      class: "tool-grid",
      d: `M${MARGIN.left} ${y(value)}H${width - MARGIN.right}`,
    });
    add(svg, "text", { x: MARGIN.left - 10, y: y(value) + 4, "text-anchor": "end" }, value);
  }
  for (let hour = 0; hour < 24; hour += width < 560 ? 6 : 3) {
    add(svg, "text", { x: x(hour), y: height - 6, "text-anchor": "middle" }, `${hour}:00`);
  }
  for (const hour of hours) {
    const next = hours.find(({ row }) => row === hour.row + 1);
    if (next) {
      add(svg, "path", {
        class: "tool-band",
        d: `M${x(hour.row)} ${y(hour.low)}V${y(hour.high)}L${x(next.row)} ${y(next.high)}V${
          y(next.low)
        }Z`,
      });
    }
  }
  add(svg, "path", { class: "tool-now", d: `M${x(now.row)} ${MARGIN.top}V${floor}` });
  if (changed) {
    add(svg, "path", {
      class: "tool-before",
      d: line((hour) => hour.with_real_weather),
    });
  }
  add(svg, "path", { class: "tool-line", d: line((hour) => hour.rentals) });
  add(svg, "circle", { class: "tool-point", cx: x(now.row), cy: y(now.rentals), r: 7 });
  for (const { row, real } of hours) {
    add(svg, "circle", { class: "tool-real", cx: x(row), cy: y(real), r: 4 });
  }

  // The slider below does the same work for the people who don't use a mouse
  const pick = (event) => {
    const place = (event.offsetX - MARGIN.left) / (width - MARGIN.left - MARGIN.right);
    const hour = Math.round(Math.min(1, Math.max(0, place)) * 23);
    if (hour !== now.row % 24) choose(midnight(now.row) + hour);
  };
  svg.addEventListener("pointerdown", pick);
  svg.addEventListener("pointermove", (event) => event.buttons && pick(event));
}

function showBars(parent, { average_hour, contributions }, { rentals, real }, month) {
  let place = average_hour;
  const steps = contributions.map(({ group, value, bikes }) => {
    const from = place;
    place += bikes;
    return {
      name: GROUPS[group],
      value,
      from,
      to: place,
      text: signed(bikes),
      kind: bikes < 0 ? "less" : "more",
    };
  });
  const rows = [
    {
      name: "The average hour",
      value: month,
      from: 0,
      to: average_hour,
      text: bikes(average_hour),
      kind: "start",
    },
    ...steps,
    {
      name: "The prediction",
      value: `and ${bikes(real)} real rentals`,
      from: 0,
      to: rentals,
      text: bikes(rentals),
      kind: "more",
    },
  ];
  const longest = Math.max(...rows.map(({ to }) => to));
  parent.replaceChildren();
  for (const { name, value, from, to, text, kind } of rows) {
    const row = add(parent, "div");
    add(row, "strong", {}, name);
    add(row, "span", {}, value);
    const style = `--from: ${Math.min(from, to) / longest}; --to: ${Math.max(from, to) / longest}`;
    add(add(row, "div", { class: `tool-bar ${kind}`, style }), "span", {}, text);
  }
}
