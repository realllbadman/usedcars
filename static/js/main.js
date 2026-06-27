/* ============================================================
   main.js — saved vehicles, filters, forms, financing calc, toast
   Vanilla JS only. State persisted in localStorage.
   ============================================================ */
(function () {
  "use strict";

  const $ = (sel, ctx) => (ctx || document).querySelector(sel);
  const $$ = (sel, ctx) => Array.from((ctx || document).querySelectorAll(sel));
  const SAVED_KEY = "ucs_saved_vehicles";

  /* ---------------- Toast ---------------- */
  function toast(message, type) {
    const wrap = $("#toastWrap");
    if (!wrap) return alert(message);
    const el = document.createElement("div");
    el.className = "toast toast--" + (type || "success");
    const ok = '<svg class="toast__ic" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg>';
    const err = '<svg class="toast__ic" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8v5M12 16h.01"/><circle cx="12" cy="12" r="9"/></svg>';
    el.innerHTML = (type === "error" ? err : ok) + "<span>" + message + "</span>";
    wrap.appendChild(el);
    requestAnimationFrame(() => el.classList.add("show"));
    setTimeout(() => {
      el.classList.remove("show");
      setTimeout(() => el.remove(), 320);
    }, 3600);
  }

  /* ---------------- Saved vehicles (garage) ---------------- */
  function getSaved() {
    try { return JSON.parse(localStorage.getItem(SAVED_KEY)) || []; }
    catch (e) { return []; }
  }
  function setSaved(list) {
    localStorage.setItem(SAVED_KEY, JSON.stringify(list));
    syncSavedUI();
  }
  function isSaved(slug) { return getSaved().some(v => v.slug === slug); }

  function toggleSaved(data) {
    let list = getSaved();
    if (list.some(v => v.slug === data.slug)) {
      list = list.filter(v => v.slug !== data.slug);
      setSaved(list);
      toast("Removed from your garage");
      return false;
    }
    list.push(data);
    setSaved(list);
    toast("Saved to your garage");
    return true;
  }

  function syncSavedUI() {
    const list = getSaved();
    const countEl = $("#savedCount");
    if (countEl) countEl.textContent = list.length;

    // Reflect saved state on all heart buttons / save controls.
    $$("[data-save]").forEach(btn => {
      const card = btn.closest("[data-slug]") || btn;
      const slug = card.getAttribute("data-slug");
      const saved = slug && isSaved(slug);
      btn.classList.toggle("is-saved", !!saved);
      const label = btn.querySelector("[data-save-label]");
      if (label) label.textContent = saved ? "Saved" : "Save";
    });

    renderDrawer();
  }

  function renderDrawer() {
    const body = $("#savedList");
    if (!body) return;
    const list = getSaved();
    if (!list.length) {
      body.innerHTML = '<div class="drawer-empty"><p>Your garage is empty.</p>' +
        '<p>Tap the heart on any vehicle to save it here.</p></div>';
      return;
    }
    body.innerHTML = list.map(v => (
      '<div class="saved-item">' +
        '<img src="' + v.img + '" alt="" onerror="this.onerror=null;this.src=\'/static/images/placeholder.svg\';" />' +
        '<div class="saved-item__info">' +
          '<a class="saved-item__name" href="/vehicles/' + v.slug + '">' + v.name + '</a>' +
          '<div class="saved-item__price">£' + Number(v.price).toLocaleString() + '</div>' +
          '<button class="saved-item__remove" data-remove="' + v.slug + '">Remove</button>' +
        '</div>' +
      '</div>'
    )).join("");
  }

  function readSaveData(btn) {
    const host = btn.closest("[data-slug]") || btn;
    return {
      slug: host.getAttribute("data-slug"),
      name: host.getAttribute("data-name"),
      price: host.getAttribute("data-price"),
      img: host.getAttribute("data-img") || "/static/images/placeholder.svg",
    };
  }

  document.addEventListener("click", function (e) {
    const saveBtn = e.target.closest("[data-save]");
    if (saveBtn) {
      e.preventDefault();
      const data = readSaveData(saveBtn);
      if (!data.slug) return;
      toggleSaved(data);
      // Microinteractions: pop the heart + bump the nav count.
      saveBtn.classList.remove("pop"); void saveBtn.offsetWidth; saveBtn.classList.add("pop");
      const count = $("#savedCount");
      if (count) { count.classList.remove("bump"); void count.offsetWidth; count.classList.add("bump"); }
    }
    const rm = e.target.closest("[data-remove]");
    if (rm) {
      const slug = rm.getAttribute("data-remove");
      setSaved(getSaved().filter(v => v.slug !== slug));
      toast("Removed from your garage");
    }
  });

  /* ---------------- Drawer ---------------- */
  function openDrawer() { $("#savedDrawer").classList.add("is-open"); $("#drawerOverlay").classList.add("is-open"); }
  function closeDrawer() { $("#savedDrawer").classList.remove("is-open"); $("#drawerOverlay").classList.remove("is-open"); }
  if ($("#savedBtn")) $("#savedBtn").addEventListener("click", openDrawer);
  if ($("#drawerClose")) $("#drawerClose").addEventListener("click", closeDrawer);
  if ($("#drawerOverlay")) $("#drawerOverlay").addEventListener("click", closeDrawer);

  /* ---------------- Modal (request info / test drive) ---------------- */
  function openModal(vehicle, mode) {
    const overlay = $("#modalOverlay");
    if (!overlay) return;
    $("#infoVehicle").value = vehicle || "";
    $("#modalVehicle").textContent = vehicle ? vehicle : "Tell us how to reach you and we'll be in touch.";
    $("#modalTitle").textContent = mode === "testdrive" ? "Book a Test Drive" : "Request Information";
    $("#infoForm").querySelector('[name="service"]').value = mode === "testdrive" ? "Test Drive" : "Information Request";
    overlay.classList.add("is-open");
  }
  function closeModal() { const o = $("#modalOverlay"); if (o) o.classList.remove("is-open"); }
  if ($("#modalClose")) $("#modalClose").addEventListener("click", closeModal);
  if ($("#modalOverlay")) $("#modalOverlay").addEventListener("click", e => { if (e.target === $("#modalOverlay")) closeModal(); });

  document.addEventListener("click", function (e) {
    const info = e.target.closest("[data-request-info]");
    if (info) { e.preventDefault(); openModal(info.getAttribute("data-vehicle"), "info"); }
    const td = e.target.closest("[data-book-testdrive]");
    if (td) { e.preventDefault(); openModal(td.getAttribute("data-vehicle"), "testdrive"); }
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") { closeModal(); closeDrawer(); } });

  /* ---------------- Fetch helper ---------------- */
  async function postJSON(url, data) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      let msg = "Something went wrong. Please try again.";
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : msg; } catch (e) {}
      throw new Error(msg);
    }
    return res.json();
  }

  function formToObject(form) {
    const o = {};
    new FormData(form).forEach((val, key) => { o[key] = val; });
    return o;
  }
  function setBusy(btn, busy, busyText) {
    if (!btn) return;
    if (busy) { btn.dataset.label = btn.textContent; btn.textContent = busyText || "Sending..."; btn.disabled = true; }
    else { if (btn.dataset.label) btn.textContent = btn.dataset.label; btn.disabled = false; }
  }

  /* ---------------- Info / test drive modal submit ---------------- */
  if ($("#infoForm")) {
    $("#infoForm").addEventListener("submit", async function (e) {
      e.preventDefault();
      const d = formToObject(this);
      try {
        await postJSON("/api/bookings", {
          first_name: d.first_name, last_name: d.last_name, phone: d.phone, email: d.email,
          service: d.service || "Information Request", vehicle_interest: d.vehicle_interest || "",
          details: d.details || "",
        });
        closeModal(); this.reset();
        toast("Request sent! We'll be in touch soon.");
      } catch (err) { toast(err.message, "error"); }
    });
  }

  /* ---------------- Financing application ---------------- */
  if ($("#financeForm")) {
    $("#financeForm").addEventListener("submit", async function (e) {
      e.preventDefault();
      const d = formToObject(this);
      const btn = $("#financeSubmit");
      const details = [
        "Employment: " + (d.employment || "—"),
        "Gross monthly income: " + (d.income ? "£" + d.income : "—"),
        "Down payment: " + (d.down_payment ? "£" + d.down_payment : "—"),
        d.details ? ("Notes: " + d.details) : "",
      ].filter(Boolean).join(" | ");
      setBusy(btn, true, "Submitting...");
      try {
        await postJSON("/api/bookings", {
          first_name: d.first_name, last_name: d.last_name, phone: d.phone, email: d.email,
          service: "Financing Application",
          vehicle_interest: d.vehicle_interest || "Open to options",
          details: details,
        });
        this.classList.add("hidden");
        $("#financeSuccess").classList.remove("hidden");
        window.scrollTo({ top: 0, behavior: "smooth" });
        toast("Application submitted!");
      } catch (err) { setBusy(btn, false); toast(err.message, "error"); }
    });
  }

  /* ---------------- Contact form ---------------- */
  if ($("#contactForm")) {
    $("#contactForm").addEventListener("submit", async function (e) {
      e.preventDefault();
      const d = formToObject(this);
      const btn = $("#contactSubmit");
      setBusy(btn, true, "Sending...");
      try {
        await postJSON("/api/bookings", {
          first_name: d.first_name, last_name: d.last_name, phone: d.phone, email: d.email,
          service: d.service || "General Inquiry",
          vehicle_interest: d.vehicle_interest || "",
          preferred_date: d.preferred_date || "",
          details: d.details || "",
        });
        this.classList.add("hidden");
        $("#contactSuccess").classList.remove("hidden");
        window.scrollTo({ top: 0, behavior: "smooth" });
        toast("Message sent!");
      } catch (err) { setBusy(btn, false); toast(err.message, "error"); }
    });
  }

  /* ---------------- Financing calculator ---------------- */
  (function calculator() {
    const price = $("#calcPrice"), down = $("#calcDown"), apr = $("#calcApr"), term = $("#calcTerm");
    if (!price || !apr || !term) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const fmt = n => "£" + Math.round(n).toLocaleString();

    // Tween the headline monthly number so it feels responsive, not static.
    let raf = 0, monthlyEl = $("#calcMonthly"), shown = 0;
    function tweenMonthly(target) {
      if (!monthlyEl) return;
      cancelAnimationFrame(raf);
      if (reduce) { shown = target; monthlyEl.textContent = fmt(target); return; }
      const start = shown, t0 = performance.now(), dur = 350;
      const step = (now) => {
        const p = Math.min((now - t0) / dur, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        shown = start + (target - start) * eased;
        monthlyEl.textContent = fmt(shown);
        if (p < 1) raf = requestAnimationFrame(step);
        else shown = target;
      };
      raf = requestAnimationFrame(step);
    }

    function recalc() {
      const P = Math.max((parseFloat(price.value) || 0) - (parseFloat(down.value) || 0), 0);
      const n = parseInt(term.value, 10) || 60;
      const r = ((parseFloat(apr.value) || 0) / 100) / 12;
      let monthly;
      if (r === 0) monthly = P / n;
      else { const f = Math.pow(1 + r, n); monthly = P * r * f / (f - 1); }
      monthly = isFinite(monthly) ? monthly : 0;
      const total = monthly * n;
      tweenMonthly(monthly);
      $("#calcFinanced").textContent = fmt(P);
      $("#calcTotal").textContent = fmt(total);
      $("#calcInterest").textContent = fmt(Math.max(total - P, 0));
    }
    [price, down, apr, term].forEach(el => el && el.addEventListener("input", recalc));
    recalc();
  })();

  /* ---------------- Image gallery (crossfade) ---------------- */
  (function gallery() {
    const main = $("#galleryMain");
    if (!main) return;
    $$(".gallery__thumb").forEach(thumb => {
      thumb.addEventListener("click", () => {
        const src = thumb.getAttribute("data-img");
        $$(".gallery__thumb").forEach(t => t.classList.remove("is-active"));
        thumb.classList.add("is-active");
        if (!src) return;
        // Preload, then crossfade in for a smooth swap.
        main.classList.add("is-swapping");
        const img = new Image();
        const swap = () => { main.src = src; requestAnimationFrame(() => main.classList.remove("is-swapping")); };
        img.onload = swap;
        img.onerror = swap;
        img.src = src;
      });
    });
  })();

  /* ---------------- Chip slider arrows ---------------- */
  (function chipScroll() {
    const track = $("#chipTrack");
    if (!track) return;
    $$(".chipbar__arrow").forEach(btn => {
      btn.addEventListener("click", () => {
        track.scrollBy({ left: 220 * parseInt(btn.getAttribute("data-scroll"), 10), behavior: "smooth" });
      });
    });
  })();

  /* ---------------- Active category chip (reads filters from URL) ---------------- */
  (function activeChip() {
    const chips = $$(".chip");
    if (!chips.length) return;
    // Build a signature from the filter params we surface as chips.
    const KEYS = ["make", "body", "max_price"];
    const sigOf = (params) => KEYS.map(k => k + "=" + (params.get(k) || "")).join("|");
    const current = sigOf(new URLSearchParams(location.search));

    let matched = false, allChip = null;
    chips.forEach(chip => {
      const url = new URL(chip.getAttribute("href"), location.origin);
      if (url.pathname === "/inventory" && !url.search) allChip = chip;
      const on = sigOf(url.searchParams) === current;
      chip.classList.toggle("is-active", on);
      if (on) matched = true;
    });
    // No specific chip matched (e.g. combined filters) -> ALL is the default active.
    if (!matched && allChip) allChip.classList.add("is-active");
    // Keep the active chip in view within the scroller.
    const active = $(".chip.is-active");
    if (active && active.scrollIntoView) {
      active.scrollIntoView({ inline: "center", block: "nearest" });
    }
  })();

  /* ---------------- Testimonials carousel ---------------- */
  (function testimonials() {
    const root = $("#tCarousel");
    if (!root) return;
    const viewport = $(".tcarousel__viewport", root);
    const track = $("#tTrack", root);
    const cards = $$(".tcard", track);
    const dotsWrap = $("#tDots", root);
    if (!cards.length || !viewport) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let i = 0, timer = 0;

    cards.forEach((_, idx) => {
      const d = document.createElement("button");
      d.className = "tdot";
      d.type = "button";
      d.setAttribute("aria-label", "Go to review " + (idx + 1));
      d.addEventListener("click", () => { go(idx); restart(); });
      dotsWrap.appendChild(d);
    });
    const dots = $$(".tdot", dotsWrap);

    function go(n) {
      i = (n + cards.length) % cards.length;
      // Show only the active card (full width); hide the rest. No translate,
      // so card width and position can never desync — text is never clipped.
      cards.forEach((c, k) => c.classList.toggle("is-active", k === i));
      dots.forEach((d, k) => d.classList.toggle("is-active", k === i));
    }
    function restart() {
      clearInterval(timer);
      if (reduce) return;
      timer = setInterval(() => go(i + 1), 5500);
    }
    $$(".tcarousel__arrow", root).forEach(b =>
      b.addEventListener("click", () => { go(i + parseInt(b.getAttribute("data-tdir"), 10)); restart(); }));
    root.addEventListener("mouseenter", () => clearInterval(timer));
    root.addEventListener("mouseleave", restart);

    go(0);
    restart();
  })();

  /* ---------------- Shop filters: applied chips + body quick-pick ---------------- */
  (function shopFilters() {
    const form = $("#filterForm");
    if (!form) return;
    const esc = (s) => (window.CSS && CSS.escape) ? CSS.escape(s) : s;

    // Remove an applied filter when its chip is clicked.
    $$(".fchip").forEach((chip) => chip.addEventListener("click", () => {
      const field = chip.getAttribute("data-field");
      const value = chip.getAttribute("data-value");
      if (value !== null) {
        const cb = form.querySelector('input[name="' + field + '"][value="' + esc(value) + '"]');
        if (cb) cb.checked = false;
      } else {
        const el = form.querySelector('[name="' + field + '"]');
        if (el) el.value = "";
      }
      form.submit();
    }));

    // Body-style quick picks toggle the matching body checkbox.
    $$("[data-bodytoggle]").forEach((btn) => btn.addEventListener("click", () => {
      if (btn.disabled) return;
      const cb = form.querySelector('input[name="body"][value="' + esc(btn.getAttribute("data-bodytoggle")) + '"]');
      if (cb) { cb.checked = !cb.checked; form.submit(); }
    }));
  })();

  /* ---------------- Mobile menu ---------------- */
  (function mobileMenu() {
    const burger = $("#navBurger"), menu = $("#mobileMenu");
    if (!burger || !menu) return;
    burger.addEventListener("click", () => menu.classList.toggle("open"));
  })();

  /* ---------------- Quick sort auto-submit ---------------- */
  (function quickSort() {
    const qs = $("#quickSort");
    if (qs) qs.addEventListener("change", () => { const f = $("#filterForm"); if (f) f.submit(); });
  })();

  /* ---------------- Shared API for page-specific scripts ---------------- */
  window.UCS = { toast: toast, postJSON: postJSON };

  /* ---------------- Init ---------------- */
  syncSavedUI();
})();
