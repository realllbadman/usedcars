/* ============================================================
   order.js — multi-step checkout controller for /order
   Step navigation, per-step validation, live summary, count-up,
   and submit -> POST /api/orders. Uses window.UCS from main.js.
   ============================================================ */
(function () {
  "use strict";

  const form = document.getElementById("orderForm");
  if (!form) return;

  const $ = (s, c) => (c || document).querySelector(s);
  const $$ = (s, c) => Array.from((c || document).querySelectorAll(s));
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const toast = (window.UCS && window.UCS.toast) || ((m) => alert(m));
  const postJSON = (window.UCS && window.UCS.postJSON);

  const price = parseFloat(form.getAttribute("data-vehicle-price")) || 0;
  const steps = $$(".step", form);
  const dots = $$(".stepper__dot", form);
  const fill = $("#stepFill", form);
  let current = 0;

  const money = (n) => "£" + Math.round(n || 0).toLocaleString();

  /* ---------------- Count-up (shared feel with site stats) ---------------- */
  function countTo(el, target, prefix) {
    target = Math.round(target || 0);
    if (reduce) { el.textContent = (prefix || "") + target.toLocaleString(); return; }
    const start = parseFloat((el.textContent || "0").replace(/[^0-9.-]/g, "")) || 0;
    const dur = 420, t0 = performance.now();
    function step(now) {
      const p = Math.min((now - t0) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      const val = Math.round(start + (target - start) * eased);
      el.textContent = (prefix || "") + val.toLocaleString();
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ---------------- Live summary ---------------- */
  function purchaseType() {
    const r = form.querySelector('input[name="purchase_type"]:checked');
    return r ? r.value : "Full Purchase";
  }
  function fulfillment() {
    const r = form.querySelector('input[name="fulfillment"]:checked');
    return r ? r.value : "Pickup";
  }
  function deposit() {
    if (purchaseType() !== "Reserve with Deposit") return 0;
    return Math.max(parseFloat($("#depositAmount").value) || 0, 0);
  }

  function updateLive() {
    const isReserve = purchaseType() === "Reserve with Deposit";
    $("#liveType").textContent = purchaseType();
    $("#liveFulfill").textContent = fulfillment();
    const depRow = $("#liveDepositRow");
    if (depRow) {
      depRow.hidden = !isReserve;
      if (isReserve) countTo($("#liveDeposit"), deposit(), "£");
    }
    // Balance due = price minus deposit (deposit is applied to purchase).
    countTo($("#liveDue"), Math.max(price - deposit(), 0), "£");
  }

  /* ---------------- Choice cards (radio styling) ---------------- */
  function wireChoices(name, onChange) {
    $$('input[name="' + name + '"]', form).forEach((input) => {
      input.addEventListener("change", () => {
        $$('input[name="' + name + '"]', form).forEach((i) =>
          i.closest(".choice").classList.toggle("is-selected", i.checked));
        onChange && onChange(input.value);
      });
    });
  }

  wireChoices("purchase_type", () => {
    $("#depositField").hidden = purchaseType() !== "Reserve with Deposit";
    updateLive();
  });
  wireChoices("fulfillment", () => {
    $("#addressFields").hidden = fulfillment() !== "Delivery";
    updateLive();
  });
  const depInput = $("#depositAmount");
  if (depInput) depInput.addEventListener("input", updateLive);

  // Payment "Other" reveal
  const payMethod = $("#paymentMethod"), otherWrap = $("#paymentOtherWrap");
  if (payMethod && otherWrap) {
    payMethod.addEventListener("change", () =>
      otherWrap.classList.toggle("hidden", payMethod.value !== "Other"));
  }

  /* ---------------- Step navigation ---------------- */
  function showStep(idx, dir, animate) {
    idx = Math.max(0, Math.min(steps.length - 1, idx));
    steps.forEach((s, i) => {
      s.classList.toggle("is-active", i === idx);
      if (i === idx && animate !== false && !reduce) {
        s.classList.remove("slide-in");
        // re-trigger entrance animation
        void s.offsetWidth;
        s.classList.add("slide-in");
        s.style.setProperty("--dir", dir < 0 ? "-1" : "1");
      } else if (i !== idx) {
        s.classList.remove("slide-in");
      }
    });
    dots.forEach((d, i) => {
      d.classList.toggle("is-active", i === idx);
      d.classList.toggle("is-done", i < idx);
    });
    fill.style.width = (idx / (steps.length - 1) * 100) + "%";
    current = idx;
    if (idx === steps.length - 1) buildReview();
    // Scroll the stepper into view when navigating (not on initial load).
    if (animate !== false) {
      const top = form.getBoundingClientRect().top + window.scrollY - 90;
      window.scrollTo({ top, behavior: reduce ? "auto" : "smooth" });
    }
  }

  function validateStep(idx) {
    const step = steps[idx];
    const fields = $$("input, select, textarea", step).filter((el) => {
      if (el.disabled || el.type === "radio" || el.type === "checkbox") return false;
      if (el.closest("[hidden]")) return false;          // skip hidden groups
      return el.hasAttribute("required") || el.name === "deposit_amount";
    });
    // Delivery address required only when delivering.
    if (idx === 2 && fulfillment() === "Delivery") {
      ["street", "city", "zip_code"].forEach((n) => {   // county (state) is optional in the UK
        const el = form.querySelector('[name="' + n + '"]');
        if (el && !el.value.trim()) el.dataset.req = "1";
      });
    }
    let ok = true, first = null;
    fields.forEach((el) => {
      const needed = el.hasAttribute("required") || el.dataset.req === "1";
      const empty = !String(el.value).trim();
      const bad = needed && empty;
      if (idx === 2 && fulfillment() === "Delivery" &&
          ["street", "city", "zip_code"].includes(el.name) && empty) {
        el.classList.add("is-invalid"); ok = false; if (!first) first = el; return;
      }
      el.classList.toggle("is-invalid", bad);
      if (bad) { ok = false; if (!first) first = el; }
      // basic email check
      if (el.type === "email" && el.value && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(el.value)) {
        el.classList.add("is-invalid"); ok = false; if (!first) first = el;
      }
    });
    if (!ok) { toast("Please fill in the highlighted fields.", "error"); if (first) first.focus(); }
    return ok;
  }

  $$("[data-next]", form).forEach((b) =>
    b.addEventListener("click", () => { if (validateStep(current)) showStep(current + 1, 1); }));
  $$("[data-prev]", form).forEach((b) =>
    b.addEventListener("click", () => showStep(current - 1, -1)));
  // Allow clicking a previous step dot to go back.
  dots.forEach((d, i) =>
    d.addEventListener("click", () => { if (i < current) showStep(i, -1); }));

  // Clear invalid state as the user types.
  form.addEventListener("input", (e) => e.target.classList.remove("is-invalid"));

  /* ---------------- Review ---------------- */
  function val(name) {
    const el = form.querySelector('[name="' + name + '"]');
    return el ? el.value.trim() : "";
  }
  function buildReview() {
    const name = (val("first_name") + " " + val("last_name")).trim() || "—";
    const isReserve = purchaseType() === "Reserve with Deposit";
    const payment = payMethod && payMethod.value === "Other" && val("payment_other")
      ? val("payment_other") : (payMethod ? payMethod.value : "Cash");
    const addr = fulfillment() === "Delivery"
      ? [val("street"), val("city"), val("state"), val("zip_code")].filter(Boolean).join(", ") || "—"
      : "Pickup at dealership";
    const rows = [
      ["Vehicle", form.getAttribute("data-vehicle-name")],
      ["Vehicle price", money(price)],
      ["Order type", purchaseType()],
      isReserve ? ["Deposit today", money(deposit())] : null,
      ["Balance due", money(Math.max(price - deposit(), 0))],
      ["Buyer", name],
      ["Phone", val("phone") || "—"],
      ["Email", val("email") || "—"],
      ["Fulfillment", fulfillment()],
      ["Address", addr],
      ["Payment", payment],
      form.querySelector('[name="financing_interest"]').checked ? ["Financing help", "Yes"] : null,
      val("trade_in") ? ["Trade-in", val("trade_in")] : null,
      val("notes") ? ["Notes", val("notes")] : null,
    ].filter(Boolean);
    $("#reviewBody").innerHTML = rows.map((r) =>
      '<div class="review__row"><span>' + r[0] + '</span><strong>' + escapeHtml(r[1]) + "</strong></div>").join("");
  }
  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /* ---------------- Submit ---------------- */
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!postJSON) { toast("Could not place order. Please reload.", "error"); return; }
    const btn = $("#orderSubmit");
    const isReserve = purchaseType() === "Reserve with Deposit";
    const payment = payMethod && payMethod.value === "Other" && val("payment_other")
      ? val("payment_other") : (payMethod ? payMethod.value : "Cash");
    const original = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = "Placing order…";
    try {
      const order = await postJSON("/api/orders", {
        first_name: val("first_name"), last_name: val("last_name"),
        phone: val("phone"), email: val("email"),
        street: fulfillment() === "Delivery" ? val("street") : "",
        city: fulfillment() === "Delivery" ? val("city") : "",
        state: fulfillment() === "Delivery" ? val("state") : "",
        zip_code: fulfillment() === "Delivery" ? val("zip_code") : "",
        vehicle_slug: form.getAttribute("data-vehicle-slug") || "",
        vehicle_name: form.getAttribute("data-vehicle-name") || "",
        vehicle_price: price || null,
        purchase_type: purchaseType(),
        deposit_amount: isReserve ? deposit() : null,
        fulfillment: fulfillment(),
        payment_method: payment || "Cash",
        financing_interest: form.querySelector('[name="financing_interest"]').checked,
        trade_in: val("trade_in"),
        notes: val("notes"),
      });
      // Success state
      $("#successOrderNum").textContent = order.order_number || "";
      $("#successName").textContent = val("first_name") || "there";
      $("#successVehicle").textContent = form.getAttribute("data-vehicle-name") || "your vehicle";
      form.classList.add("hidden");
      $("#orderSuccess").classList.remove("hidden");
      window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
      toast("Order " + (order.order_number || "") + " placed!");
    } catch (err) {
      btn.disabled = false;
      btn.innerHTML = original;
      toast(err.message || "Could not place order.", "error");
    }
  });

  /* ---------------- Init ---------------- */
  updateLive();
  showStep(0, 1, false);
})();
