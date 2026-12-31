/* Track Day Real to SIM · © 2026 Tailai Lihe · MIT */
(() => {
  "use strict";
  const find = s => document.querySelector(s);
  const list = s => Array.from(document.querySelectorAll(s));
  const modal = find("#sync");
  const video = find("#atlas");
  if (!modal.showModal || !video.canPlayType("video/mp4")) return;

  const fps = 24;
  const pad = n => String(n).padStart(4, "0");
  const time = n => ((n - 1) / fps).toFixed(3);
  const cases = {
    vp: {
      title: "VP Bridge → T6", start: 1014,
      angles: [[1014,"Side tracking"],[1062,"Rear chase"],[1122,"Low front left"]],
      cues: [[1040,"Uphill"],[1074,"Bridge"],[1162,"Kerb"]]
    },
    carousel: {
      title: "T6 · Carousel", start: 913,
      angles: [[913,"Outside pan"],[972,"High chase"],[998,"Low chase"],[1039,"High chase"],[1080,"Head-on"]],
      cues: [[940,"Entry"],[985,"Apex"],[1019,"Exit"]]
    }
  };
  const contexts = list(".sync-panels canvas").map(x => x.getContext("2d", { alpha:false }));
  if (contexts.some(x => !x)) return;
  const slider = find("#reel");
  const play = find("#play-sync");
  const frames = find("#lap-frame");
  const shots = list("[data-shot]");
  const tracks = list(".sync-tracks a");
  const cameras = list("[data-cam]");
  const jumps = find(".sync-jumps");
  const help = find("#sync-help");
  const guidance = help.textContent;
  const raw = find("#open-sync");
  const limit = Number(slider.max);
  let clip, source, exterior = false, shown = 0, pending = null, before;
  let ticket = null;
  let linked = false;
  const rvfc = typeof video.requestVideoFrameCallback === "function";
  function status(msg) {
    help.textContent = msg;
  }
  function controls() {
    const state = video.paused || video.ended;
    play.setAttribute("aria-label", state ? "Play" : "Pause");
    play.querySelector("use").setAttribute("href", state ? "#go" : "#pause");
  }
  function currentIndex() {
    return Math.floor(video.currentTime * fps + .00001);
  }
  function draw(index) {
    if (!modal.open || !clip || video.readyState < 2 || video.seeking) return;
    shown = Math.min(limit, Math.max(0, index));
    const frame = clip.start + shown;
    // The MP4 carries five 640x320 plates in a single 1920x720 frame.
    // Switching virtual cameras changes crop coordinates only. The left side never moves.
    for (const [i, ctx] of contexts.entries()) {
      ctx.drawImage(video, 640*i, i && exterior ? 400 : 40, 640, 320, 0, 0, 640, 320);
    }
    const angle = exterior ? clip.angles.filter(([at]) => at <= frame).at(-1)[1] : "Onboard";
    for (const node of shots) node.textContent = angle;
    frames.textContent = "F" + pad(frame) + "   " + time(frame) + " s";
    slider.value = shown;
    slider.setAttribute("aria-valuetext", "Frame " + frame + ", lap time " + time(frame) + " seconds");
    for (const b of jumps.children) b.classList.toggle("here", Number(b.dataset.at) === frame);
    for (const b of list("[data-jog]")) b.disabled = shown + Number(b.dataset.jog) < 0 || shown + Number(b.dataset.jog) > limit;
  }
  function cancel() {
    if (ticket === null) return;
    if (rvfc) video.cancelVideoFrameCallback(ticket);
    else cancelAnimationFrame(ticket);
    ticket = null;
  }
  function tick() {
    if (ticket !== null || !modal.open || video.paused) return;
    if (rvfc) ticket = video.requestVideoFrameCallback((_, info) => {
      ticket = null;
      if (!video.paused && pending === null) draw(Math.round(info.mediaTime * fps));
      tick();
    });
    else ticket = requestAnimationFrame(() => {
      ticket = null;
      if (!video.paused && pending === null) draw(currentIndex());
      tick();
    });
  }
  function seek(i) {
    video.pause();
    cancel();
    pending = Math.max(0, Math.min(limit, i));
    // Seek just inside the sample interval to avoid rounding to the preceding PTS.
    if (video.readyState >= 1) video.currentTime = (pending + .15) / fps;
  }
  function start() {
    if (video.ended || (shown === limit && pending === null)) video.currentTime = 0;
    video.play().catch(e => {
      if (modal.open && e.name !== "AbortError") status("Press play to continue or open the full five-panel clip.");
    });
  }
  function toggle() {
    if (video.paused) start();
    else video.pause();
  }
  function angle(value) {
    exterior = value;
    for (const b of cameras) b.setAttribute("aria-pressed", String((b.dataset.cam === "rig") === value));
    draw(shown);
  }
  function load(key, frame, useRig) {
    const link = find("#sync-" + key);
    if (!link) return;
    cancel();
    video.pause();
    status(guidance);
    clip = cases[key];
    source = key;
    raw.href = link.href;
    pending = null;
    shown = 0;
    find("#sync-location").textContent = clip.title + "   /   7 s   /   24 fps";
    for (const a of tracks) a.setAttribute("aria-current", a === link ? "true" : "false");
    const buttons = clip.cues.map(([at, label]) => {
      const b = document.createElement("button");
      const stamp = document.createElement("span");
      stamp.textContent = time(at) + " s";
      b.dataset.at = at;
      b.append(label, stamp);
      b.addEventListener("click", () => seek(at - clip.start));
      return b;
    });
    jumps.replaceChildren(...buttons);
    slider.value = 0;
    frames.textContent = "Loading";
    for (const ctx of contexts) ctx.clearRect(0,0,640,320);
    video.preload = "auto";
    video.src = link.href;
    video.load();
    angle(useRig);
    if (frame) seek(frame - clip.start);
    else start();
  }
  function open(key, frame, rig, launcher) {
    if (!cases[key]) return;
    linked = !launcher;
    if (!modal.open) {
      before = launcher || document.activeElement;
      find("#movie").pause();
      modal.showModal();
      modal.scrollTop = 0;
    }
    load(key, frame, rig);
  }
  for (const a of list("a[data-sync]")) a.addEventListener("click", e => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
    e.preventDefault();
    const group = a.closest(".shot-set");
    if (modal.open && a.dataset.sync === source) return;
    if (modal.open) {
      if (linked) {
        try { history.replaceState(null, "", "#sync-" + a.dataset.sync); } catch {}
      }
      load(a.dataset.sync, 0, exterior);
      return;
    }
    open(a.dataset.sync, Number(a.dataset.freeze), Boolean(group && group.dataset.group !== "front"), a);
  });
  for (const b of cameras) b.addEventListener("click", () => angle(b.dataset.cam === "rig"));
  for (const b of list("[data-jog]")) b.addEventListener("click", () => seek((pending ?? shown) + Number(b.dataset.jog)));
  play.addEventListener("click", toggle);
  slider.addEventListener("input", () => seek(Number(slider.value)));
  video.addEventListener("loadedmetadata", () => {
    if (pending !== null) video.currentTime = (pending + .15) / fps;
  });
  // A paused deep link can finish its first seek before loadeddata fires.
  video.addEventListener("loadeddata", () => { if (pending === null) draw(currentIndex()); });
  video.addEventListener("seeked", () => {
    if (video.seeking || !modal.open) return;
    const actual = currentIndex();
    if (pending !== null && actual !== pending) return;
    pending = null;
    draw(actual);
    tick();
  });
  video.addEventListener("play", () => { controls(); tick(); });
  video.addEventListener("pause", () => { cancel(); controls(); });
  video.addEventListener("ended", () => { draw(limit); controls(); });
  video.addEventListener("error", () => { if (modal.open) status("Clip unavailable. Extract the entire archive or open the full five-panel clip."); });
  modal.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (["ArrowLeft","ArrowRight"].includes(e.key)) {
      e.preventDefault();
      seek((pending ?? shown) + (e.key === "ArrowRight" ? 1 : -1));
    } else if (e.code === "Space" && !e.target.closest("button,a")) {
      e.preventDefault(); toggle();
    }
  });
  modal.addEventListener("click", e => {
    if (e.target !== modal) return;
    const r = modal.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) modal.close();
  });
  modal.addEventListener("close", () => {
    // The close event can arrive after a new deep link has already opened.
    if (modal.open) return;
    cancel(); video.pause(); pending = null;
    video.removeAttribute("src"); video.load();
    if (linked && /^#sync-(vp|carousel)$/.test(location.hash)) {
      try { history.replaceState(null, "", "#gallery"); } catch {}
    }
    if (linked) find("#gallery").scrollIntoView({block:"start"});
    before?.focus({preventScroll:true});
  });
  function route() {
    const key = location.hash.match(/^#sync-(vp|carousel)$/)?.[1];
    if (key) open(key, 0, false);
    else if (modal.open) modal.close();
  }
  window.addEventListener("hashchange", route);
  route();
})();
