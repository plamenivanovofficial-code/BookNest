// BookNest front-end helpers (no framework).
document.addEventListener("DOMContentLoaded", () => {
  // Mobile navigation
  const header = document.querySelector("[data-header]");
  const toggle = document.querySelector("[data-nav-toggle]");
  if (header && toggle) {
    toggle.addEventListener("click", () => {
      const open = header.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Close the user menu when clicking outside of it
  document.addEventListener("click", (event) => {
    document.querySelectorAll("details.user-menu[open]").forEach((menu) => {
      if (!menu.contains(event.target)) menu.removeAttribute("open");
    });
  });

  // Dismissible flash messages (auto-hide success messages after 6s)
  document.querySelectorAll("[data-dismissible]").forEach((notice) => {
    const close = () => notice.remove();
    notice.querySelector("[data-dismiss]")?.addEventListener("click", close);
    if (notice.classList.contains("notice-success")) setTimeout(close, 6000);
  });

  // Live unread-notification badge, fed by the REST API.
  const bell = document.querySelector(".icon-btn[href*='notifications']");
  if (bell) {
    const refresh = async () => {
      try {
        const response = await fetch("/api/notifications/unread_count/", { credentials: "same-origin", headers: { Accept: "application/json" } });
        if (!response.ok) return;
        const { unread } = await response.json();
        let badge = bell.querySelector("[data-unread-badge]");
        if (unread > 0) {
          if (!badge) {
            badge = document.createElement("span");
            badge.className = "dot-badge";
            badge.dataset.unreadBadge = "";
            bell.appendChild(badge);
          }
          badge.textContent = unread;
        } else if (badge) {
          badge.remove();
        }
      } catch (_) { /* offline: keep the server-rendered value */ }
    };
    setInterval(refresh, 60000);
  }
});
