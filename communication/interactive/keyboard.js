// The boxes of Quarto that open and close only work with a mouse. With these lines they are buttons
// for a keyboard and for a screen reader too.
for (const title of document.querySelectorAll('.callout-header[data-bs-toggle="collapse"]')) {
  title.setAttribute("role", "button");
  title.removeAttribute("aria-label"); // It says "Toggle callout", and the title says more
  title.tabIndex = 0;
  title.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault(); // Without this line, the space bar also moves the page
    title.click();
  });
}
