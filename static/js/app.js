document.body.addEventListener("htmx:afterSwap", () => {
  document.querySelector("#catalog")?.scrollIntoView({ behavior: "smooth", block: "start" });
});

window.setTimeout(() => {
  document.querySelectorAll(".toast-stack .alert").forEach((item) => item.remove());
}, 4500);

