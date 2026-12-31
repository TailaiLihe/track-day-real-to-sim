/* Track Day Real to SIM · © 2026 Tailai Lihe · MIT */
(() => {
  "use strict";
  // Keep relative links usable in an extracted copy and under a Pages subpath.
  function updateLinks() {
    for (const link of document.querySelectorAll("[data-language]")) {
      link.hash = location.hash;
    }
  }
  window.addEventListener("hashchange", updateLinks);
  updateLinks();
})();
