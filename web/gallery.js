/* Track Day Real to SIM · © 2026 Tailai Lihe · MIT */
(() => {
  "use strict";
  const $ = (selector, node = document) => node.querySelector(selector);
  const all = (selector, node = document) => Array.from(node.querySelectorAll(selector));
  const mark = (button, on) => button.setAttribute("aria-pressed", String(on));
  const phone = matchMedia("(max-width: 720px)");
  const toggle = $("#menu");
  const navigation = $("#navigation");
  function menu(show) {
    navigation.classList.toggle("open", show);
    toggle.setAttribute("aria-expanded", String(show));
    toggle.setAttribute("aria-label", show ? "Close menu" : "Open menu");
  }
  toggle.hidden = false;
  toggle.setAttribute("aria-controls", navigation.id);
  toggle.addEventListener("click", () => menu(!navigation.classList.contains("open")));
  navigation.addEventListener("click", () => menu(false));
  document.addEventListener("click", e => { if (!e.target.closest(".nav")) menu(false); });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && navigation.classList.contains("open")) {
      menu(false);
      toggle.focus();
    }
  });
  phone.addEventListener("change", () => menu(false));

  $(".phases").hidden = false;
  const phases = all("[data-phase]");
  phases.forEach(button => button.addEventListener("click", () => {
    $(".intro").classList.toggle("is-clay", button.dataset.phase === "clay");
    phases.forEach(b => mark(b, button === b));
  }));

  const moments = all(".moment");
  const sets = all(".shot-set");
  const circuits = all("[data-circuit]");
  const filter = $("#camera-filter");
  const viewer = $("#viewer");
  const lens = $(".viewer-image");
  const strip = $(".filmstrip");
  const wipe = $("#wipe");
  const base = $("#base-plate");
  const top = $("#top-plate");
  const modes = all("[data-display]");
  const choices = ["real", "clay", "render"];
  const expand = $("#show-all");
  const collapseLimit = 4;
  const supportsDialog = typeof viewer.showModal === "function";
  let circuit = "all";
  let expanded = false;
  let included = [];
  let position = 0;
  let display = "render";
  let oldFocus;

  function activate(moment, set) {
    all(".shot-set", moment).forEach(view => { view.hidden = set !== view; });
    all("[data-angle]", moment).forEach(b => mark(b, b.getAttribute("aria-controls") === set.id));
    $(".shot-tools", moment).hidden = false;
    $(".loupe", moment).hidden = !supportsDialog;
  }
  function matches(set) {
    return (circuit === "all" || set.closest(".moment").dataset.track === circuit)
      && (filter.value === "all" || set.dataset.group === filter.value);
  }
  function refresh() {
    circuits.forEach(b => mark(b, circuit === b.dataset.circuit));
    // Disable only combinations without a shot. A circuit change clears a conflicting angle.
    Array.from(filter.options).forEach(option => {
      option.disabled = option.value !== "all" && !sets.some(s =>
        (circuit === "all" || s.closest(".moment").dataset.track === circuit)
        && s.dataset.group === option.value);
    });
    if (filter.selectedOptions[0]?.disabled) filter.value = "all";
    included = sets.filter(matches);
    const filtered = circuit !== "all" || filter.value !== "all";
    let count = 0;
    let shown = 0;
    moments.forEach(moment => {
      const available = all(".shot-set", moment).filter(matches);
      if (available.length) count++;
      moment.hidden = !available.length || (!expanded && !filtered && count > collapseLimit);
      if (moment.hidden) return;
      shown++;
      const preference = available.find(s => s.id === moment.dataset.chosen);
      activate(moment, preference || available[0]);
      const buttons = $(".angle-switch", moment);
      if (buttons) buttons.hidden = available.length === 1;
    });
    expand.hidden = filtered || count <= collapseLimit;
    expand.setAttribute("aria-expanded", String(expanded));
    expand.firstChild.textContent = expanded ? "Show fewer " : "Show all " + count + " moments ";
    $(".gallery-count").textContent = "Showing " + shown + " / " + count + (count === 1 ? " moment · " : " moments · ") +
      included.length + (included.length === 1 ? " comparison" : " comparisons");
    $(".more").hidden = false;
    $(".filters").hidden = false;
  }

  function hashTarget() {
    const el = document.getElementById(location.hash.slice(1));
    const moment = el?.closest(".moment");
    if (!moment) return;
    circuit = "all";
    filter.value = "all";
    if (moments.indexOf(moment) >= collapseLimit) expanded = true;
    if (el.classList.contains("shot-set")) moment.dataset.chosen = el.id;
    refresh();
    moment.scrollIntoView({block:"start", behavior:"instant"});
  }
  window.addEventListener("hashchange", hashTarget);
  all('a[href^="#"]').forEach(a => a.addEventListener("click", () => {
    if (location.hash === a.hash) hashTarget();
  }));
  circuits.forEach(b => b.addEventListener("click", () => {
    circuit = b.dataset.circuit;
    refresh();
  }));
  filter.addEventListener("change", refresh);
  expand.addEventListener("click", () => {
    expanded = !expanded;
    refresh();
    if (expanded) {
      const next = moments[collapseLimit];
      const target = $(".shot-tools button:not([hidden])", next) || $("a.still", next);
      target.focus({preventScroll:true});
      next.scrollIntoView({block:"start"});
    } else {
      $("#gallery").scrollIntoView({block:"start"});
      $('[data-circuit="all"]').focus({preventScroll:true});
    }
  });
  all("[data-angle]").forEach(b => b.addEventListener("click", () => {
    const moment = b.closest(".moment");
    moment.dataset.chosen = b.getAttribute("aria-controls");
    activate(moment, document.getElementById(moment.dataset.chosen));
    document.querySelectorAll("[data-language]").forEach(a => { a.hash = moment.dataset.chosen; });
  }));

  function split() {
    const percent = Number(wipe.value);
    lens.style.setProperty("--split", percent + "%");
    wipe.setAttribute("aria-valuetext", (display === "passes" ? "Clay " : "Onboard ") +
      percent + "%, render " + (100 - percent) + "%");
  }
  function makeStrip() {
    const tiles = included.map((set, index) => {
      const button = document.createElement("button");
      const img = document.createElement("img");
      const text = document.createElement("span");
      const where = $("h3", set.closest(".moment")).innerText.trim();
      const label = where + " · " + set.dataset.label;
      button.type = "button";
      button.title = label;
      button.setAttribute("aria-label", label);
      img.src = $(".still:last-child img", set).src;
      img.alt = "";
      img.decoding = "async";
      text.textContent = String(index + 1).padStart(2, "0");
      button.append(img, text);
      button.addEventListener("click", () => {
        position = index;
        update();
      });
      return button;
    });
    strip.replaceChildren(...tiles);
    strip.hidden = tiles.length < 2;
  }
  function syncStrip() {
    const tiles = all("button", strip);
    tiles.forEach((tile, index) => {
      mark(tile, position === index);
      tile.tabIndex = position === index ? 0 : -1;
    });
    if (strip.hidden || !viewer.open) return;
    const target = tiles[position];
    strip.scrollLeft = target.offsetLeft - (strip.clientWidth - target.offsetWidth) / 2;
    if (strip.contains(document.activeElement)) target.focus({preventScroll:true});
  }
  function update() {
    const set = included[position], moment = set.closest(".moment");
    const isFront = set.dataset.group === "front";
    const sources = all(".still img", set);
    // Wipe the real camera only against a matched synthetic front camera.
    if (display === "match" && !isFront) display = "passes";
    const isWipe = display === "match" || display === "passes";
    modes.forEach(button => {
      button.hidden = button.dataset.display === "match" && !isFront;
      mark(button, button.dataset.display === display);
    });
    const main = sources[isWipe ? 2 : choices.indexOf(display)];
    const cover = sources[display === "match" ? 0 : 1];
    lens.style.setProperty("--ratio", Number(main.getAttribute("width")) / Number(main.getAttribute("height")));
    base.src = main.src;
    base.alt = main.alt;
    if (isWipe) top.src = cover.src;
    top.alt = isWipe ? cover.alt : "";
    top.hidden = $(".divider", lens).hidden = wipe.hidden = !isWipe;
    $("#full-image").href = main.src;
    $("#full-image").firstChild.textContent = isWipe ? "Full render " : "Full size ";
    $("#viewer-title").textContent = $("h3", moment).textContent.trim();
    $("#viewer-setup").textContent = $(".timing", moment).textContent.trim() + "  /  " +
      set.dataset.label + " · " + set.dataset.lens + " mm";
    $("#viewer-count").textContent = String(position + 1).padStart(2, "0") + " / " +
      String(included.length).padStart(2, "0");
    $("#viewer-caption").textContent = $(".commentary p", set).textContent;
    all("[data-step]").forEach(b => b.disabled = included.length < 2);
    split();
    syncStrip();
  }
  function open(set, mode, focus) {
    if (!supportsDialog || !set || !included.includes(set)) return;
    position = included.indexOf(set);
    display = mode;
    oldFocus = focus;
    wipe.value = "50";
    makeStrip();
    update();
    viewer.showModal();
    viewer.scrollTop = 0;
    syncStrip();
  }
  function step(n) {
    position = (position + n + included.length) % included.length;
    update();
  }
  all(".still").forEach(a => a.addEventListener("click", e => {
    if (!supportsDialog || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    open(a.closest(".shot-set"), choices[all(".still", a.parentElement).indexOf(a)], a);
  }));
  all(".loupe").forEach(b => b.addEventListener("click", () => {
    const set = $(".shot-set:not([hidden])", b.closest(".moment"));
    open(set, set.dataset.group === "front" ? "match" : "passes", b);
  }));
  wipe.addEventListener("input", split);
  all("[data-step]").forEach(b => b.addEventListener("click", () => step(Number(b.dataset.step))));
  modes.forEach(b => b.addEventListener("click", () => { display = b.dataset.display; update(); }));
  viewer.addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target !== wipe && ["ArrowLeft","ArrowRight"].includes(e.key)) {
      e.preventDefault();
      step(e.key === "ArrowLeft" ? -1 : 1);
    }
    if (["1","2","3"].includes(e.key)) {
      display = choices[Number(e.key)-1];
      update();
    }
  });
  viewer.addEventListener("click", e => {
    if (e.target === viewer) {
      const r = viewer.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
        viewer.close();
    }
  });
  viewer.addEventListener("close", () => oldFocus?.focus({preventScroll:true}));
  refresh();
  hashTarget();
})();
