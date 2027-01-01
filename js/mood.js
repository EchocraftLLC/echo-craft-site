// Changing colors: the page takes on the color of the section being read, and the old color blows
// away like dust. Visitors can pick Warm, Golden hour or Dark next to the menu.
// The colors themselves are at the end of css/style.css. Loaded in <head> so the first paint is right.
(function () {
  const root = document.documentElement;
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  const LOOKS = { warm: "Warm", golden: "Golden hour", dark: "Dark" };
  let look = "warm";
  try { look = localStorage.getItem("echocraft-look") || look; } catch (e) {}
  if (!LOOKS[look]) look = "warm";

  let mood = "cream";
  let themeTag = null;
  const apply = () => {
    root.dataset.look = look;
    root.dataset.mood = mood;
    root.dataset.tone = look === "dark" || mood === "night" ? "dark" : "light";
  };
  apply();

  // ---- the dust ----
  let canvas = null;
  let frame = 0;
  function blowAway(color) {
    cancelAnimationFrame(frame);
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.className = "mood-dust";
      canvas.setAttribute("aria-hidden", "true");
      document.body.appendChild(canvas);
    }
    canvas.hidden = false;
    const w = (canvas.width = window.innerWidth);
    const h = (canvas.height = window.innerHeight);
    const ctx = canvas.getContext("2d");
    const size = Math.max(6, Math.round(Math.sqrt((w * h) / 16000))); // about 16,000 grains on any screen
    const cols = Math.ceil(w / size);
    const rows = Math.ceil(h / size);
    const SWEEP = 520, DRIFT = 480;
    // each grain lets go in turn, lower left first, with some luck mixed in
    const leave = new Float32Array(cols * rows);
    for (let i = 0; i < leave.length; i++) {
      const along = ((i % cols) / cols) * 0.35 + (1 - Math.floor(i / cols) / rows) * 0.35;
      leave[i] = (along + Math.random() * 0.3) * SWEEP;
    }
    const begin = performance.now();
    const draw = (now) => {
      const t = Math.max(0, now - begin);
      ctx.clearRect(0, 0, w, h);
      if (t > SWEEP + DRIFT) { canvas.hidden = true; return; }
      ctx.fillStyle = color;
      for (let i = 0; i < leave.length; i++) {
        const age = (t - leave[i]) / DRIFT;
        if (age >= 1) continue;
        const x = (i % cols) * size;
        const y = Math.floor(i / cols) * size;
        if (age <= 0) { ctx.fillRect(x, y, size, size); continue; }
        const s = size * (1 - age) * 0.8;
        const sway = ((i * 7919) % 100) / 100;
        ctx.fillRect(x + age * age * (40 + 70 * sway), y - age * age * (30 + 90 * sway), s, s);
      }
      frame = requestAnimationFrame(draw);
    };
    draw(begin);
  }

  let settle = 0;
  function change(next) {
    const before = getComputedStyle(root).getPropertyValue("--color-bg");
    next();
    if (!calm.matches) {
      root.classList.add("mood-turning");
      clearTimeout(settle);
      settle = setTimeout(() => root.classList.remove("mood-turning"), 600);
      blowAway(before);
    }
    apply();
    tintBrowser();
  }

  // Phone browsers color their own bar to match
  function tintBrowser() {
    if (!themeTag) {
      themeTag = document.createElement("meta");
      themeTag.name = "theme-color";
      document.head.appendChild(themeTag);
    }
    const was = root.style.transition;
    root.style.transition = "none";
    themeTag.content = getComputedStyle(root).getPropertyValue("--color-bg").trim();
    root.style.transition = was;
  }

  document.addEventListener("DOMContentLoaded", () => {
    // ---- which section is being read ----
    // Sections can name their color with data-mood. Pages that name none start on cream and take turns.
    let stops = [...document.querySelectorAll("[data-mood]")].filter((el) => el !== root);
    if (!stops.length) {
      const turns = ["coral", "night", "gold"];
      stops = [...document.querySelectorAll("body > .section, .group, .service-details")]
        .filter((el) => !el.querySelector(".group"));
      stops.forEach((el, i) => { el.dataset.mood = i ? turns[(i - 1) % turns.length] : "cream"; });
    }
    const read = () => {
      const vh = window.innerHeight;
      const left = Math.max(0, root.scrollHeight - vh - window.scrollY);
      // halfway down the screen, sliding to the bottom at the end so a short last section gets its turn
      const line = window.scrollY < 4 ? 0 : vh * (1 - 0.5 * Math.min(1, left / (vh * 0.5)));
      let now = "cream";
      stops.forEach((el) => { if (el.getBoundingClientRect().top <= line) now = el.dataset.mood; });
      return now;
    };
    let waiting = false;
    const check = () => {
      if (waiting) return;
      waiting = true;
      requestAnimationFrame(() => {
        waiting = false;
        const now = read();
        if (now !== mood) change(() => { mood = now; });
      });
    };
    mood = read();
    apply();
    tintBrowser();
    requestAnimationFrame(() => root.classList.add("mood-ready"));
    window.addEventListener("scroll", check, { passive: true });
    window.addEventListener("resize", check);

    // ---- Warm / Golden hour / Dark ----
    const nav = document.querySelector(".site-nav");
    if (!nav) return;
    const box = document.createElement("div");
    box.className = "look-pick";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "Color theme");
    Object.entries(LOOKS).forEach(([key, name]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.pick = key;
      b.title = name;
      b.innerHTML = `<i></i><span>${name}</span>`;
      b.setAttribute("aria-pressed", String(key === look));
      b.addEventListener("click", () => {
        if (key === look) return;
        change(() => { look = key; });
        try { localStorage.setItem("echocraft-look", key); } catch (e) {}
        box.querySelectorAll("button").forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
      });
      box.appendChild(b);
    });
    nav.appendChild(box);
  });
})();
