/* ============================================================
   animations.js — sticky nav, scroll reveal, hero particles,
   page-transition fade (+ bfcache pageshow fix)
   ============================================================ */
(function () {
  "use strict";

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------- Sticky nav .scrolled ---------------- */
  (function stickyNav() {
    const nav = document.getElementById("siteNav");
    if (!nav) return;
    const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  })();

  /* ---------------- Scroll progress bar ---------------- */
  (function scrollProgress() {
    const bar = document.getElementById("scrollProgress");
    if (!bar) return;
    const onScroll = () => {
      const h = document.documentElement;
      const max = h.scrollHeight - h.clientHeight;
      bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
  })();

  /* ---------------- Scroll reveal (index-based stagger) ---------------- */
  (function reveal() {
    const els = Array.from(document.querySelectorAll(".reveal"));
    if (!els.length) return;
    if (reduce || !("IntersectionObserver" in window)) {
      els.forEach(el => el.classList.add("is-visible"));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          const el = entry.target;
          // Stagger by position among siblings for a clean cascade.
          const siblings = el.parentElement ? Array.from(el.parentElement.children) : [el];
          const idx = Math.max(0, siblings.indexOf(el));
          el.style.transitionDelay = Math.min(idx * 0.07, 0.42).toFixed(2) + "s";
          el.classList.add("is-visible");
          io.unobserve(el);
        }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    els.forEach(el => io.observe(el));
  })();

  /* ---------------- Count-up numbers ([data-count]) ---------------- */
  (function countUp() {
    const els = Array.from(document.querySelectorAll("[data-count]"));
    if (!els.length) return;
    const run = (el) => {
      const target = parseFloat(el.getAttribute("data-count")) || 0;
      if (reduce) { el.textContent = target.toLocaleString(); return; }
      const dur = 1100, t0 = performance.now();
      const tick = (now) => {
        const p = Math.min((now - t0) / dur, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased).toLocaleString();
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    };
    if (!("IntersectionObserver" in window)) { els.forEach(run); return; }
    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => { if (e.isIntersecting) { run(e.target); io.unobserve(e.target); } });
    }, { threshold: 0.5 });
    els.forEach(el => io.observe(el));
  })();

  /* ---------------- Hero parallax + mouse spotlight ---------------- */
  (function heroParallax() {
    const hero = document.querySelector(".hero");
    if (!hero || reduce || window.matchMedia("(max-width: 900px)").matches) return;
    const cards = hero.querySelector(".hero__cards");
    hero.addEventListener("mousemove", (e) => {
      const r = hero.getBoundingClientRect();
      const dx = (e.clientX - r.left) / r.width - 0.5;
      const dy = (e.clientY - r.top) / r.height - 0.5;
      if (cards) cards.style.transform = "translate(" + (dx * -14).toFixed(1) + "px," + (dy * -10).toFixed(1) + "px)";
      // Spotlight follows the cursor.
      hero.style.setProperty("--mx", (e.clientX - r.left).toFixed(0) + "px");
      hero.style.setProperty("--my", (e.clientY - r.top).toFixed(0) + "px");
    });
    hero.addEventListener("mouseleave", () => { if (cards) cards.style.transform = ""; });
  })();

  /* ---------------- Image fade-in (loading animation) ---------------- */
  (function imageFade() {
    document.querySelectorAll("img.img-fade").forEach((img) => {
      const done = () => {
        img.classList.add("is-loaded");
        const m = img.closest(".card__media, .btype__art");
        if (m) m.classList.add("media-loaded");
      };
      if (reduce) { done(); return; }
      if (img.complete && img.naturalWidth > 0) done();
      else { img.addEventListener("load", done); img.addEventListener("error", done); }
    });
  })();

  /* ---------------- 3D tilt on cards/tiles ---------------- */
  (function tilt() {
    if (reduce || window.matchMedia("(hover: none)").matches) return;
    document.querySelectorAll("[data-tilt]").forEach((el) => {
      el.addEventListener("mouseenter", () => { el.style.transition = "transform .08s linear"; });
      el.addEventListener("mousemove", (e) => {
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = "perspective(760px) rotateX(" + (-py * 4.5).toFixed(2) +
          "deg) rotateY(" + (px * 6).toFixed(2) + "deg) translateY(-5px)";
      });
      el.addEventListener("mouseleave", () => { el.style.transition = ""; el.style.transform = ""; });
    });
  })();

  /* ---------------- Page preloader (one-time per session) ---------------- */
  (function preloader() {
    const el = document.getElementById("preloader");
    if (!el) return;
    if (reduce || sessionStorage.getItem("ucs_seen")) { el.remove(); return; }
    try { sessionStorage.setItem("ucs_seen", "1"); } catch (e) {}
    // Decorative splash — fade on a short fixed timer (don't wait for full
    // window load, which can lag on fonts/images and feel slow).
    setTimeout(() => el.classList.add("is-done"), 750);
  })();

  /* ---------------- Marquee (seamless loop via duplicated track) ---------------- */
  (function marquee() {
    document.querySelectorAll(".marquee__track").forEach((track) => {
      if (reduce) return;
      const clone = track.cloneNode(true);
      clone.setAttribute("aria-hidden", "true");
      Array.from(clone.querySelectorAll("a")).forEach(a => a.setAttribute("tabindex", "-1"));
      // Append clones into the same track so the -50% keyframe loops seamlessly.
      Array.from(clone.children).forEach(child => track.appendChild(child));
    });
  })();

  /* ---------------- Hero particles ---------------- */
  (function particles() {
    const canvas = document.getElementById("heroParticles");
    if (!canvas || reduce) return;
    const ctx = canvas.getContext("2d");
    let w, h, dots, raf;

    function size() {
      const rect = canvas.parentElement.getBoundingClientRect();
      w = canvas.width = rect.width;
      h = canvas.height = rect.height;
    }
    function build() {
      const count = Math.max(28, Math.min(70, Math.floor(w / 22)));
      dots = Array.from({ length: count }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - 0.5) * 0.35, vy: (Math.random() - 0.5) * 0.35,
        r: Math.random() * 1.8 + 0.6,
      }));
    }
    function frame() {
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < dots.length; i++) {
        const d = dots[i];
        d.x += d.vx; d.y += d.vy;
        if (d.x < 0 || d.x > w) d.vx *= -1;
        if (d.y < 0 || d.y > h) d.vy *= -1;
        ctx.beginPath();
        ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255,255,255,0.35)";
        ctx.fill();
        for (let j = i + 1; j < dots.length; j++) {
          const o = dots[j];
          const dist = Math.hypot(d.x - o.x, d.y - o.y);
          if (dist < 120) {
            ctx.beginPath();
            ctx.moveTo(d.x, d.y); ctx.lineTo(o.x, o.y);
            ctx.strokeStyle = "rgba(255,255,255," + (0.22 * (1 - dist / 120)).toFixed(3) + ")";
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }
      }
      raf = requestAnimationFrame(frame);
    }
    function init() { cancelAnimationFrame(raf); size(); build(); frame(); }
    init();
    let t;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(init, 200); });
  })();

  /* ---------------- Rotating announce promo ---------------- */
  (function announce() {
    const el = document.querySelector(".announce__msg");
    if (!el || reduce) return;
    const msgs = [
      "FREE NATIONWIDE DELIVERY ON EVERY ORDER",
      "ORDER ONLINE IN MINUTES — DRIVE THIS WEEK",
      "FINANCING FOR ALL CREDIT — GET PRE-APPROVED",
    ];
    let i = 0;
    setInterval(() => {
      i = (i + 1) % msgs.length;
      el.style.opacity = "0";
      setTimeout(() => { el.textContent = msgs[i]; el.style.opacity = "1"; }, 260);
    }, 4200);
  })();

  /* ---------------- Page-transition fade ---------------- */
  (function pageFade() {
    if (reduce) return;
    const isInternal = (a) => {
      if (!a) return false;
      if (a.target === "_blank" || a.hasAttribute("download")) return false;
      const href = a.getAttribute("href") || "";
      if (!href || href.startsWith("#") || href.startsWith("mailto:") ||
          href.startsWith("tel:") || href.startsWith("javascript:")) return false;
      return a.hostname === window.location.hostname;
    };
    document.addEventListener("click", (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      const a = e.target.closest("a");
      if (!isInternal(a)) return;
      // Skip in-page actions handled by JS.
      if (a.matches("[data-save],[data-request-info],[data-book-testdrive]")) return;
      e.preventDefault();
      document.body.classList.add("is-leaving");
      setTimeout(() => { window.location.href = a.href; }, 200);
    });
    // Clear leave-state when arriving (also fixes blank page on bfcache Back).
    window.addEventListener("pageshow", () => document.body.classList.remove("is-leaving"));
  })();
})();
