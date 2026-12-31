/* Track Day Real to SIM · © 2026 Tailai Lihe · MIT */
(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const pad = (n, digits = 2) => String(n).padStart(digits, "0");
  let toastTimer;
  function message(text) {
    clearTimeout(toastTimer);
    $("#toast").textContent = text;
    toastTimer = setTimeout(() => { $("#toast").textContent = ""; }, 2900);
  }

  // Keep the install link useful for an unpacked copy and for a custom domain.
  // On a standard project Pages host, resolve the repository from its public URL.
  const owner = location.hostname.match(/^([a-z0-9-]+)\.github\.io$/i);
  const firstPart = location.pathname.split("/").filter(Boolean)[0];
  const repoName = firstPart && !/^index(?:\.zh-CN)?\.html$/i.test(firstPart) ? firstPart : location.hostname;
  if (owner && /^[\w.-]+$/i.test(repoName)) {
    const url = "https://github.com/" + owner[1] + "/" + repoName;
    const source = $("#source");
    source.href = url;
    source.firstChild.textContent = "GitHub ";
    source.querySelector("use").setAttribute("href", "#ne");
    const branch = $('meta[name="source-branch"]').content;
    $("#archive").href = url + "/archive/refs/heads/" + encodeURIComponent(branch) + ".zip";
    $("#archive").hidden = false;
  }

  const views = [
    ["sonoma-clay", "sonoma-color", "Sonoma · GR Supra 159", "Front three-quarter tracking shot of GR Supra 159"],
    ["hood-clay", "hood-color", "Laguna Seca · Onboard", "Painted kerb on the crest above the hood"],
    ["track-clay", "track-new", "Sonoma · T4 entry", "Pavement and grandstand at turn-in from the driver’s seat"],
    ["laguna-clay", "laguna-color", "Laguna Seca · Head-on", "Looking back at the nose of GR Supra 159"]
  ];
  let page = 0;
  const split = $("#split");
  function reveal() {
    const pct = Number(split.value);
    $("#compare").style.setProperty("--split", pct + "%");
    $(".clay-tag").style.opacity = pct < 17 ? 0 : 1;
    $(".color-tag").style.opacity = pct > 83 ? 0 : 1;
    split.setAttribute("aria-valuetext", "Clay " + pct + "%, render " + (100 - pct) + "%");
  }
  function change(step) {
    page = (page + step + views.length) % views.length;
    const [clay, color, caption, alt] = views[page];
    const base = "skills/build-blender-circuit/assets/case/";
    $("#clayImage").src = base + clay + ".webp";
    $("#colorImage").src = base + color + ".webp";
    $("#clayImage").alt = alt + ", clay";
    $("#colorImage").alt = alt + ", final render";
    $("#counter").textContent = pad(page + 1) + " / " + pad(views.length);
    $("#viewName").textContent = caption;
  }
  split.addEventListener("input", reveal);
  $("#prev").addEventListener("click", () => change(-1));
  $("#next").addEventListener("click", () => change(1));
  reveal();

  // Use visible, selectable text if a file:// browser denies clipboard access.
  all("[data-copy]").forEach(button => button.addEventListener("click", async () => {
    const text = document.getElementById(button.dataset.copy).textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
      message(button.dataset.copy.startsWith("p-") ? "Prompt copied. Paste into Codex" : "Command copied");
    } catch {
      const dialog = $("#manual-copy");
      const area = dialog.querySelector("textarea");
      area.value = text;
      dialog.showModal();
      area.focus();
      area.select();
    }
  }));
  const openSection = () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target && target.tagName === "DETAILS") target.open = true;
  };
  window.addEventListener("hashchange", openSection);
  all('a[href^="#"]').forEach(a => a.addEventListener("click", () => {
    const dest = document.getElementById(a.hash.slice(1));
    if (dest?.tagName === "DETAILS") dest.open = true;
  }));
  openSection();

  const data = window.practiceFrames;
  const video = $("#movie");
  if (!data || data.length !== 288) {
    $(".instruments").hidden = true;
    $("#events").hidden = true;
    $("#readtip").textContent = "Practice data missing. Extract the full archive and reopen this page.";
    return;
  }
  const fps = 24;
  const labels = ["Chase", "Chase", "Fixed", "Front wheel", "Kerb", "Overhead", "Chase"];
  const hints = {
    97: "Pressure rises to about 26 bar and the brake lights come on. Play to hear the squeal fade as the brakes release.",
    157: "Steering points right while the body still turns left. Compare the right front wheel with the sign of the yaw rate.",
    176: "The tires cross a row of teeth. Compare the sound with the single soft impact at 9.46 s.",
    203: "Third to fourth. Step back one frame and compare gear and engine speed.",
    228: "Listen for a short low thump as the wheel leaves the raised kerb. This one has no repeated teeth."
  };
  const defaultTip = $("#readtip").textContent;
  const scrub = $("#scrub");
  const buttons = all("#events button");
  const chart = (col, y) => data.map((row, i) =>
    (i ? "L" : "M") + (i * 480 / (data.length - 1)).toFixed(2) + " " + y(row[col]).toFixed(2)).join(" ");
  $("#steerLine").setAttribute("d", chart(3, val => 44 - val * .49));
  $("#brakeLine").setAttribute("d", chart(2, val => 85 - val * 2.95));
  let previous = 0;
  function draw(frame) {
    if (previous === frame) return;
    previous = frame;
    const [rpm, gear, bar, wheel, yaw, light, section] = data[frame - 1];
    const clock = ((frame - 1) / fps).toFixed(3);
    $("#frameNumber").textContent = "F" + pad(frame, 3);
    $("#elapsed").textContent = clock + " s";
    $("#camera").textContent = pad(section) + " / 07 · " + labels[section - 1];
    $("#rpm").textContent = rpm;
    $("#gear").textContent = gear;
    $("#brake").textContent = bar.toFixed(1);
    $("#wheel").textContent = wheel.toFixed(1);
    $("#yaw").textContent = yaw.toFixed(1);
    $("#lamp").textContent = light ? "On" : "Off";
    $("#lamp").classList.toggle("on", Boolean(light));
    scrub.value = frame;
    scrub.setAttribute("aria-valuetext", "Frame " + frame + ", " + clock + " seconds");
    $("#cursor").setAttribute("d", "M" + (1 + 478 * (frame - 1) / (data.length - 1)) + " 0V88");
    buttons.forEach(b => b.setAttribute("aria-pressed", String(Number(b.dataset.frame) === frame)));
    const note = video.paused && hints[frame] || defaultTip;
    if ($("#readtip").textContent !== note) $("#readtip").textContent = note;
  }
  const sync = () => draw(Math.min(data.length, Math.max(1, 1 + Math.floor(video.currentTime * fps + .00001))));
  let ticker;
  function clock() {
    sync();
    if (!video.paused && !video.ended) ticker = requestAnimationFrame(clock);
  }
  function seek(frame) {
    video.pause();
    // Seek into the desired frame, avoiding decoder roundoff at its exact boundary.
    video.currentTime = (frame - .8) / fps;
    previous = 0;
    draw(frame);
  }
  buttons.forEach(button => button.addEventListener("click", () => seek(Number(button.dataset.frame))));
  scrub.addEventListener("input", () => seek(Number(scrub.value)));
  ["loadedmetadata", "seeked", "timeupdate", "ended"].forEach(event => video.addEventListener(event, sync));
  video.addEventListener("play", () => { cancelAnimationFrame(ticker); previous = 0; clock(); });
  video.addEventListener("pause", () => { cancelAnimationFrame(ticker); previous = 0; sync(); });
  video.addEventListener("error", () => {
    $("#readtip").textContent = "Playback is unavailable. Download the clip or use a browser with H.264 support.";
  });
  draw(1);
})();
