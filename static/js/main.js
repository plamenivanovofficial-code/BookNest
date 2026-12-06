document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector("[data-nav-toggle]");
  const header = document.querySelector(".header");
  if (toggle && header) {
    toggle.addEventListener("click", () => header.classList.toggle("open"));
  }
});
