// Starts each tool when the reader gets close to it, so nobody waits for a tool that they don't
// use. tools.py writes a <div class="tool"> for each one, with its data inside.

import "./keyboard.js";

const watch = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    watch.unobserve(target);
    const data = JSON.parse(target.querySelector("script").textContent);
    import(`./${target.dataset.tool}.js`).then(({ draw }) => draw(target, data));
  }
}, { rootMargin: "600px" });

document.querySelectorAll(".tool").forEach((tool) => watch.observe(tool));
