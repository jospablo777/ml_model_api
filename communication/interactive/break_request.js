// A request that the reader can break. tools.py asked our API for all these answers.

import { add, choices, showJson } from "./parts.js";

// Pydantic checks each field by itself, so we have the errors of each value. If all the fields are
// right, the answer depends on the whole request, because some rules look at several fields
export function answer({ fields, problems, answers }, chosen) {
  const errors = fields.flatMap(({ options }, i) => options[chosen[i]].errors);
  if (!errors.length) return answers[chosen.join("")];
  const { status, type, body } = problems[errors.length - 1];
  return { status, type, body: { ...body, errors } };
}

export function draw(root, data) {
  let chosen = data.examples[0].chosen;
  const names = data.examples.map(({ name }) => name);
  const [showExample] = choices(root, "Examples", names, (name) => {
    chosen = data.examples[names.indexOf(name)].chosen;
    show();
  });

  const columns = add(root, "div", { class: "tool-columns" });
  const request = add(columns, "div", { class: "tool-request" });
  add(request, "p", { class: "tool-title" }, "Your request");
  const code = add(add(request, "pre", { class: "sourceCode" }), "code", {
    class: "sourceCode json",
  });
  add(code, "span", { class: "tool-line" }, "[");
  add(code, "span", { class: "tool-line", style: "--indent: 2ch" }, "{");
  const selects = data.fields.map(({ name, options }, field) => {
    const row = add(code, "span", { class: "tool-field" });
    add(row, "span", { class: "dt" }, `"${name}":`);
    const select = add(row, "select", { "aria-label": name });
    if (field < data.fields.length - 1) add(row, "span", {}, ",");
    options.forEach(({ text }, i) => add(select, "option", { value: i }, text));
    select.addEventListener("change", () => {
      chosen = chosen.with(field, Number(select.value));
      show();
    });
    return select;
  });
  add(code, "span", { class: "tool-line", style: "--indent: 2ch" }, "}");
  add(code, "span", { class: "tool-line" }, "]");

  const response = add(columns, "div", { class: "tool-response" });
  add(response, "p", { class: "tool-title" }, "The answer of the API");
  // With tabindex, a reader without a mouse can move the long answers
  const box = add(response, "div", { class: "tool-scroll", tabindex: 0, "aria-live": "polite" });
  const lines = add(add(box, "pre", { class: "sourceCode" }), "code", { class: "sourceCode json" });

  function show() {
    const { status, type, body } = answer(data, chosen);
    const works = status.startsWith("200");
    showExample(names.find((_, i) => data.examples[i].chosen.join() === chosen.join()));
    selects.forEach((select, i) => {
      select.value = chosen[i];
      select.setAttribute("aria-invalid", data.fields[i].options[chosen[i]].errors.length > 0);
    });
    // The rules for several fields point to the whole request, "#/0"
    request.classList.toggle("wrong", !works && body.errors[0].pointer === "#/0");
    lines.replaceChildren();
    box.scrollTop = 0;
    add(lines, "strong", { class: works ? "tool-good" : "tool-bad" }, `HTTP/1.1 ${status}`);
    add(lines, "span", { class: "tool-line" }, `content-type: ${type}`);
    add(lines, "span", { class: "tool-line" }, " ");
    showJson(lines, body);
  }
  show();
}
