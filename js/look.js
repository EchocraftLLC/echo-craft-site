// Movement, phone buttons, photo swiping and booking shortcuts, shared by every page.
(function () {
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const page = location.pathname.split("/").pop() || "index.html";
  const base = location.pathname.includes("/cue/") ? "../" : "";

  // Home page: clear header while it sits on the opening photos
  const hero = document.querySelector(".home .hero");
  const header = document.querySelector(".site-header");
  if (hero && header) {
    new IntersectionObserver(([e]) => header.classList.toggle("over-hero", e.isIntersecting), {
      rootMargin: "-80px 0px 0px 0px",
    }).observe(hero);
  }

  // Home page: the opening photos change slowly, one at a time
  const panels = [...document.querySelectorAll(".hero-panel")];
  const pause = document.querySelector(".hero-pause");
  if (panels.length && !calm) {
    const phone = window.matchMedia("(max-width: 720px)");
    let step = 0;
    let timer = null;
    const tick = () => {
      if (phone.matches) {
        const now = panels.findIndex((p) => p.classList.contains("is-active"));
        panels[now].classList.remove("is-active");
        panels[(now + 1) % panels.length].classList.add("is-active");
      } else {
        const panel = panels[step++ % panels.length];
        const next = panel.querySelector("[data-src], .hero-panel__next");
        if (next.dataset.src) {
          next.src = next.dataset.src;
          next.removeAttribute("data-src");
        }
        next.decode().then(() => panel.classList.toggle("show-next")).catch(() => {});
      }
    };
    const play = (on) => {
      clearInterval(timer);
      timer = on ? setInterval(tick, 4500) : null;
      pause.textContent = on ? "Pause photos" : "Play photos";
      pause.setAttribute("aria-pressed", on ? "false" : "true");
    };
    pause.hidden = false;
    pause.addEventListener("click", () => play(!timer));
    play(true);
  }

  // Photos and sections fade in the first time they scroll into view
  if (!calm && "IntersectionObserver" in window) {
    const seen = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          e.target.classList.add("is-in");
          seen.unobserve(e.target);
        }),
      { rootMargin: "0px 0px -6% 0px" }
    );
    document
      .querySelectorAll(".gallery-item, .work-tile, .portfolio-card, .meet > *, .testimonial, .package, .promo-section > *")
      .forEach((el) => {
        if (el.getBoundingClientRect().top < window.innerHeight) return; // already on screen
        el.classList.add("reveal");
        seen.observe(el);
      });
  }

  // Phones: Book and Portfolio buttons along the bottom, except where a form is the point of the page
  if (!["book.html", "mini-sessions.html"].includes(page) && document.querySelector(".site-nav")) {
    const cta = document.querySelector(".gallery-page-cta a");
    const root = document.querySelector('.site-nav a[href^="/"]') ? "/" : base;
    const bar = document.createElement("nav");
    bar.className = "phone-bar";
    bar.setAttribute("aria-label", "Quick links");
    const add = (href, text, ghost) => {
      const a = document.createElement("a");
      a.href = href;
      a.className = ghost ? "btn btn--ghost" : "btn";
      a.textContent = text;
      bar.appendChild(a);
    };
    add(cta ? cta.getAttribute("href") : root + "book.html", "Book a session");
    if (page === "portfolio.html") add(root + "pricing.html", "Pricing", true);
    else add(root + "portfolio.html", "Portfolio", true);
    document.body.appendChild(bar);
    document.body.classList.add("has-phone-bar");
  }

  // Phones: swipe between photos in the full-screen viewer (js/main.js builds it)
  const viewer = document.querySelector(".lightbox");
  if (viewer) {
    let start = null;
    viewer.addEventListener("touchstart", (e) => {
      start = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
    }, { passive: true });
    viewer.addEventListener("touchend", (e) => {
      if (!start || e.touches.length) return;
      const dx = e.changedTouches[0].clientX - start.x;
      const dy = e.changedTouches[0].clientY - start.y;
      start = null;
      if (window.visualViewport && window.visualViewport.scale > 1.05) return; // zoomed in: let them pan
      if (Math.abs(dx) < 45 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
      viewer.querySelector(dx < 0 ? ".lightbox__next" : ".lightbox__prev").click();
    }, { passive: true });
  }

  // Booking shortcuts: book.html#maternity opens the form with that session chosen
  const SESSIONS = {
    portrait: "Portrait",
    branding: "Business & branding",
    family: "Family & lifestyle",
    maternity: "Maternity",
    event: "Event coverage",
    sports: "Sports",
    fashion: "Fashion / editorial",
  };
  document.querySelectorAll('.package a[href="book.html"]').forEach((a) => {
    const title = a.closest(".package").querySelector("h2").textContent.toLowerCase();
    const key = Object.keys(SESSIONS).find((k) => title.includes(k));
    if (key) a.href = "book.html#" + key;
  });
  const select = document.getElementById("session-type");
  const choose = () => {
    const name = SESSIONS[location.hash.slice(1)];
    if (!select || !name) return;
    let option = [...select.options].find((o) => o.text === name);
    if (!option) {
      option = new Option(name);
      select.add(option, select.options[select.options.length - 1]);
    }
    option.selected = true;
  };
  choose();
  window.addEventListener("hashchange", choose);
})();
