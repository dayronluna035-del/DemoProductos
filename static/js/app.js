/* =========================================================
   Nova Store · Frontend (POO con clases ES6)
   ========================================================= */
"use strict";

/* ---------------- Utilidades ---------------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const money = new Intl.NumberFormat("es-US", { style: "currency", currency: "USD" });
const escapeHtml = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------------- Capa de datos ---------------- */
class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

class ApiClient {
  static TOKEN_KEY = "nova_token";

  constructor(baseUrl = "/api") {
    this.baseUrl = baseUrl;
    this.onUnauthorized = () => {};
  }

  get token() { return sessionStorage.getItem(ApiClient.TOKEN_KEY); }
  set token(value) {
    value ? sessionStorage.setItem(ApiClient.TOKEN_KEY, value) : sessionStorage.removeItem(ApiClient.TOKEN_KEY);
  }

  async request(method, path, body) {
    const headers = { "Content-Type": "application/json" };
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    const res = await fetch(this.baseUrl + path, {
      method, headers, body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      if (res.status === 401 && path !== "/login") this.onUnauthorized();
      throw new ApiError(data.error || "Error inesperado", res.status, data.fields);
    }
    return data;
  }

  login(username, password) { return this.request("POST", "/login", { username, password }); }
  logout() { return this.request("POST", "/logout"); }
  me() { return this.request("GET", "/me"); }
  categories() { return this.request("GET", "/categories"); }
  resetProducts() { return this.request("POST", "/products/reset"); }
  createProduct(data) { return this.request("POST", "/products", data); }
  updateProduct(id, data) { return this.request("PUT", `/products/${id}`, data); }
  deleteProduct(id) { return this.request("DELETE", `/products/${id}`); }
}

/** Estado de productos en el cliente + filtros. Notifica a sus suscriptores. */
class ProductStore {
  constructor(api) {
    this.api = api;
    this.items = [];
    this.filters = { search: "", category: "Todas", sort: "recent" };
    this.listeners = new Set();
  }

  subscribe(fn) { this.listeners.add(fn); }
  emit(meta = {}) { this.listeners.forEach((fn) => fn(this, meta)); }

  async load() { this.items = await this.api.resetProducts(); this.emit(); }

  async create(data) {
    const p = await this.api.createProduct(data);
    this.items.push(p);
    this.emit({ highlight: p.id });
    return p;
  }

  async update(id, data) {
    const p = await this.api.updateProduct(id, data);
    this.items = this.items.map((x) => (x.id === id ? p : x));
    this.emit({ highlight: id });
    return p;
  }

  async remove(id) {
    const p = await this.api.deleteProduct(id);
    this.items = this.items.filter((x) => x.id !== id);
    this.emit();
    return p;
  }

  find(id) { return this.items.find((x) => x.id === id); }

  setFilter(key, value) { this.filters[key] = value; this.emit(); }

  get visible() {
    const { search, category, sort } = this.filters;
    const q = search.trim().toLowerCase();
    const list = this.items.filter((p) =>
      (category === "Todas" || p.category === category) &&
      (!q || p.name.toLowerCase().includes(q) || p.description.toLowerCase().includes(q))
    );
    const sorters = {
      recent: (a, b) => b.id - a.id,
      name: (a, b) => a.name.localeCompare(b.name),
      "price-desc": (a, b) => b.price - a.price,
      "price-asc": (a, b) => a.price - b.price,
      "stock-asc": (a, b) => a.stock - b.stock,
    };
    return list.sort(sorters[sort]);
  }

  get stats() {
    return {
      total: this.items.length,
      units: this.items.reduce((s, p) => s + p.stock, 0),
      value: this.items.reduce((s, p) => s + p.price * p.stock, 0),
      low: this.items.filter((p) => p.stock_status !== "ok").length,
    };
  }

  countBy(category) {
    return category === "Todas" ? this.items.length : this.items.filter((p) => p.category === category).length;
  }
}

/* ---------------- Componentes de UI ---------------- */
class Toast {
  static ICONS = { success: "✅", error: "⛔", info: "✨" };

  static show(message, type = "info") {
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${Toast.ICONS[type]}</span><span>${escapeHtml(message)}</span>`;
    $("#toasts").appendChild(el);
    setTimeout(() => { el.classList.add("hide"); el.addEventListener("animationend", () => el.remove()); }, 3000);
  }
}

class Modal {
  constructor(el) {
    this.el = el;
    $$("[data-close]", el).forEach((b) => b.addEventListener("click", () => this.close()));
    el.addEventListener("mousedown", (e) => { if (e.target === el) this.close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && this.isOpen) this.close(); });
  }
  get isOpen() { return !this.el.classList.contains("hidden"); }
  open() { this.el.classList.remove("hidden"); }
  close() { this.el.classList.add("hidden"); }
}

class ConfirmModal extends Modal {
  constructor(el) {
    super(el);
    this.yesBtn = $("#confirm-yes", el);
    this.yesBtn.addEventListener("click", () => {
      const resolve = this.resolve;
      this.resolve = null;
      this.close();
      resolve?.(true);
    });
  }
  ask(text) {
    $("#confirm-text", this.el).textContent = text;
    this.open();
    return new Promise((resolve) => { this.resolve = resolve; });
  }
  close() { super.close(); this.resolve?.(false); this.resolve = null; }
}

class ProductFormModal extends Modal {
  static EMOJIS = ["📦", "💻", "📱", "🎧", "🎮", "⌨️", "🖱️", "📷", "⌚", "🔊", "💡", "🛋️", "🚴", "⚽", "👟", "🎒", "🧴", "☕", "🍫", "🎸"];

  constructor(el, store) {
    super(el);
    this.store = store;
    this.formEl = $("#product-form");
    this.saveBtn = $("#save-btn");
    this.editingId = null;
    this.emoji = "📦";
    this.renderEmojiPicker();
    this.formEl.addEventListener("submit", (e) => this.submit(e));
  }

  /** Acceso seguro a los campos (form.name sería el atributo del <form>). */
  field(name) { return this.formEl.elements.namedItem(name); }

  setCategories(categories) {
    this.field("category").innerHTML = categories.map((c) => `<option>${escapeHtml(c)}</option>`).join("");
  }

  renderEmojiPicker() {
    const picker = $("#emoji-picker");
    picker.innerHTML = ProductFormModal.EMOJIS.map((e) => `<button type="button" data-emoji="${e}">${e}</button>`).join("");
    picker.addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-emoji]");
      if (btn) this.selectEmoji(btn.dataset.emoji);
    });
  }

  selectEmoji(emoji) {
    this.emoji = emoji;
    const preview = $("#emoji-preview");
    preview.textContent = emoji;
    preview.animate([{ transform: "scale(.6) rotate(-20deg)" }, { transform: "scale(1)" }], { duration: 350, easing: "cubic-bezier(.2,.8,.2,1)" });
    $$("#emoji-picker button").forEach((b) => b.classList.toggle("active", b.dataset.emoji === emoji));
  }

  openFor(product = null) {
    this.editingId = product?.id ?? null;
    $("#modal-title").textContent = product ? "Editar producto" : "Nuevo producto";
    const f = this.formEl;
    f.reset();
    this.clearErrors();
    if (product) {
      ["name", "category", "price", "stock", "description"].forEach((k) => (this.field(k).value = product[k]));
    }
    this.selectEmoji(product?.emoji || "📦");
    this.open();
    setTimeout(() => this.field("name").focus(), 50);
  }

  clearErrors() {
    $$(".input", this.formEl).forEach((l) => l.classList.remove("invalid"));
    $$("[data-err]", this.formEl).forEach((e) => (e.textContent = ""));
  }

  showErrors(fields) {
    Object.entries(fields).forEach(([name, msg]) => {
      const err = $(`[data-err="${name}"]`, this.formEl);
      if (err) { err.textContent = msg; err.closest(".input").classList.add("invalid"); }
    });
  }

  async submit(e) {
    e.preventDefault();
    this.clearErrors();
    const data = { emoji: this.emoji };
    ["name", "category", "price", "stock", "description"].forEach((k) => (data[k] = this.field(k).value));
    this.saveBtn.classList.add("loading");
    try {
      if (this.editingId) {
        await this.store.update(this.editingId, data);
        Toast.show("Producto actualizado", "success");
      } else {
        await this.store.create(data);
        Toast.show("Producto creado 🎉", "success");
      }
      this.close();
    } catch (err) {
      if (err.fields) this.showErrors(err.fields);
      this.formEl.animate([{ transform: "translateX(-6px)" }, { transform: "translateX(6px)" }, { transform: "none" }], { duration: 300 });
      Toast.show(err.message, "error");
    } finally {
      this.saveBtn.classList.remove("loading");
    }
  }
}

/** Contadores animados de las tarjetas de métricas. */
class StatsPanel {
  constructor(root) {
    this.els = Object.fromEntries($$("[data-count]", root).map((el) => [el.dataset.count, el]));
    this.current = { total: 0, units: 0, value: 0, low: 0 };
  }

  update(stats) {
    Object.entries(stats).forEach(([key, target]) => {
      const el = this.els[key];
      const from = this.current[key];
      const isMoney = el.hasAttribute("data-money");
      const start = performance.now();
      const step = (t) => {
        const k = Math.min(1, (t - start) / 700);
        const v = from + (target - from) * (1 - Math.pow(1 - k, 3));
        el.textContent = isMoney ? money.format(v) : Math.round(v).toLocaleString("es");
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
      this.current[key] = target;
    });
  }
}

/** Renderiza el listado en modo tarjetas o tabla. */
class ProductListView {
  static STOCK_LABEL = { ok: "En stock", low: "Stock bajo", out: "Agotado" };

  constructor(store, { onEdit, onDelete }) {
    this.store = store;
    this.mode = "grid";
    this.grid = $("#grid");
    this.tableWrap = $("#table-wrap");
    this.tbody = $("#table-body");
    this.empty = $("#empty");
    this.onEdit = onEdit;
    this.onDelete = onDelete;

    [this.grid, this.tbody].forEach((root) =>
      root.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const id = Number(btn.dataset.id);
        btn.dataset.action === "edit" ? this.onEdit(id) : this.onDelete(id, btn.closest(".card, tr"));
      })
    );
    // Brillo que sigue al cursor en las tarjetas
    this.grid.addEventListener("mousemove", (e) => {
      const card = e.target.closest(".card");
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - r.left}px`);
      card.style.setProperty("--my", `${e.clientY - r.top}px`);
    });
  }

  setMode(mode) { this.mode = mode; this.render(); }

  stockBadge(p) {
    const label = p.stock_status === "out" ? ProductListView.STOCK_LABEL.out : `${p.stock} · ${ProductListView.STOCK_LABEL[p.stock_status]}`;
    return `<span class="stock ${p.stock_status}">${label}</span>`;
  }

  cardHtml(p, i) {
    const pct = Math.min(100, (p.stock / 60) * 100);
    return `
      <article class="card glass" data-id="${p.id}" style="animation-delay:${i * 45}ms">
        <div class="card-top">
          <div class="card-emoji">${escapeHtml(p.emoji)}</div>
          <span class="tag">${escapeHtml(p.category)}</span>
        </div>
        <div>
          <h4>${escapeHtml(p.name)}</h4>
        </div>
        <p>${escapeHtml(p.description) || "<em>Sin descripción</em>"}</p>
        <div class="bar"><i style="width:${pct}%"></i></div>
        <div class="card-bottom">
          <span class="price">${money.format(p.price)}</span>
          ${this.stockBadge(p)}
        </div>
        <div class="card-actions">
          <button class="btn btn-ghost" data-action="edit" data-id="${p.id}">✏️ Editar</button>
          <button class="icon-btn danger" data-action="delete" data-id="${p.id}" title="Eliminar">🗑️</button>
        </div>
      </article>`;
  }

  rowHtml(p, i) {
    return `
      <tr data-id="${p.id}" style="animation-delay:${i * 30}ms">
        <td><div class="t-prod"><div class="card-emoji">${escapeHtml(p.emoji)}</div>
          <div><strong>${escapeHtml(p.name)}</strong><small>${escapeHtml(p.description)}</small></div></div></td>
        <td><span class="tag">${escapeHtml(p.category)}</span></td>
        <td class="t-price">${money.format(p.price)}</td>
        <td>${this.stockBadge(p)}</td>
        <td><div class="t-actions">
          <button class="icon-btn" data-action="edit" data-id="${p.id}" title="Editar">✏️</button>
          <button class="icon-btn danger" data-action="delete" data-id="${p.id}" title="Eliminar">🗑️</button>
        </div></td>
      </tr>`;
  }

  render(meta = {}) {
    const list = this.store.visible;
    const isGrid = this.mode === "grid";
    this.empty.classList.toggle("hidden", list.length > 0);
    this.grid.classList.toggle("hidden", !isGrid || !list.length);
    this.tableWrap.classList.toggle("hidden", isGrid || !list.length);

    if (isGrid) this.grid.innerHTML = list.map((p, i) => this.cardHtml(p, i)).join("");
    else this.tbody.innerHTML = list.map((p, i) => this.rowHtml(p, i)).join("");

    if (meta.highlight) {
      const el = $(`[data-id="${meta.highlight}"]`, isGrid ? this.grid : this.tbody);
      if (el) { el.classList.add("flash"); el.scrollIntoView({ behavior: "smooth", block: "nearest" }); }
    }
  }
}

/** Chips de filtro por categoría. */
class CategoryChips {
  constructor(root, store) {
    this.root = root;
    this.store = store;
    this.categories = [];
    root.addEventListener("click", (e) => {
      const chip = e.target.closest(".chip");
      if (chip) store.setFilter("category", chip.dataset.cat);
    });
  }
  setCategories(c) { this.categories = ["Todas", ...c]; }
  render() {
    const active = this.store.filters.category;
    this.root.innerHTML = this.categories
      .map((c) => `<button class="chip ${c === active ? "active" : ""}" data-cat="${escapeHtml(c)}">${escapeHtml(c)}<b>${this.store.countBy(c)}</b></button>`)
      .join("");
  }
}

/* ---------------- Efectos visuales ---------------- */
class ParticleField {
  constructor(canvas, count = 70) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.count = count;
    this.mouse = { x: -999, y: -999 };
    this.resize();
    this.particles = Array.from({ length: count }, () => this.spawn());
    window.addEventListener("resize", () => this.resize());
    window.addEventListener("mousemove", (e) => { this.mouse.x = e.clientX; this.mouse.y = e.clientY; });
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) this.loop();
  }
  resize() {
    this.w = this.canvas.width = innerWidth;
    this.h = this.canvas.height = innerHeight;
  }
  spawn() {
    return {
      x: Math.random() * this.w, y: Math.random() * this.h,
      vx: (Math.random() - 0.5) * 0.4, vy: (Math.random() - 0.5) * 0.4,
      r: Math.random() * 1.8 + 0.4, hue: [270, 320, 190][Math.floor(Math.random() * 3)],
    };
  }
  loop() {
    const { ctx, particles } = this;
    ctx.clearRect(0, 0, this.w, this.h);
    for (const p of particles) {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > this.w) p.vx *= -1;
      if (p.y < 0 || p.y > this.h) p.vy *= -1;
      const dx = p.x - this.mouse.x, dy = p.y - this.mouse.y, d = Math.hypot(dx, dy);
      if (d < 120) { p.x += dx / d; p.y += dy / d; }
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `hsla(${p.hue}, 90%, 70%, .8)`;
      ctx.fill();
    }
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const a = particles[i], b = particles[j], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < 110) {
          ctx.strokeStyle = `rgba(167, 139, 250, ${0.12 * (1 - d / 110)})`;
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
        }
      }
    }
    requestAnimationFrame(() => this.loop());
  }
}

class Typewriter {
  constructor(el, words) {
    this.el = el; this.words = words; this.i = 0; this.chars = 0; this.deleting = false;
    this.tick();
  }
  tick() {
    const word = this.words[this.i];
    this.chars += this.deleting ? -1 : 1;
    this.el.textContent = word.slice(0, this.chars);
    let delay = this.deleting ? 45 : 95;
    if (!this.deleting && this.chars === word.length) { delay = 1800; this.deleting = true; }
    else if (this.deleting && this.chars === 0) { this.deleting = false; this.i = (this.i + 1) % this.words.length; delay = 300; }
    setTimeout(() => this.tick(), delay);
  }
}

/** Tarjeta con inclinación 3D según la posición del cursor. */
class TiltCard {
  constructor(el, max = 8) {
    el.addEventListener("mousemove", (e) => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      el.style.transform = `perspective(900px) rotateY(${(x - 0.5) * max}deg) rotateX(${(0.5 - y) * max}deg)`;
      el.style.setProperty("--mx", `${x * 100}%`);
      el.style.setProperty("--my", `${y * 100}%`);
    });
    el.addEventListener("mouseleave", () => { el.style.transform = ""; });
  }
}

/* ---------------- Vistas ---------------- */
class LoginView {
  constructor(api, onSuccess) {
    this.api = api;
    this.onSuccess = onSuccess;
    this.root = $("#login-view");
    this.form = $("#login-form");
    this.error = $("#login-error");
    this.btn = $("#login-btn");

    new TiltCard(this.form);
    new Typewriter($("#typed"), ["productos", "inventario", "catálogo", "negocio"]);

    this.form.addEventListener("submit", (e) => this.submit(e));
    $("#toggle-pass").addEventListener("click", () => {
      const p = $("#password");
      p.type = p.type === "password" ? "text" : "password";
    });
    $("#fill-demo").addEventListener("click", () => {
      $("#username").value = "admin";
      $("#password").value = "admin123";
      $("#password").focus();
    });
  }

  show() { this.root.classList.remove("hidden"); this.form.reset(); this.error.textContent = ""; }
  hide() { this.root.classList.add("hidden"); }

  async submit(e) {
    e.preventDefault();
    const username = $("#username").value.trim();
    const password = $("#password").value;
    if (!username || !password) return this.fail("Completa usuario y contraseña");

    this.btn.classList.add("loading");
    this.error.textContent = "";
    try {
      const { token, user } = await this.api.login(username, password);
      this.api.token = token;
      this.onSuccess(user);
    } catch (err) {
      this.fail(err.message);
    } finally {
      this.btn.classList.remove("loading");
    }
  }

  fail(message) {
    this.error.textContent = message;
    this.form.classList.remove("shake");
    void this.form.offsetWidth; // reinicia la animación
    this.form.classList.add("shake");
  }
}

class DashboardView {
  constructor(api, onLogout) {
    this.api = api;
    this.onLogout = onLogout;
    this.root = $("#app-view");
    this.store = new ProductStore(api);
    this.stats = new StatsPanel(this.root);
    this.chips = new CategoryChips($("#chips"), this.store);
    this.formModal = new ProductFormModal($("#product-modal"), this.store);
    this.confirm = new ConfirmModal($("#confirm-modal"));
    this.list = new ProductListView(this.store, {
      onEdit: (id) => this.formModal.openFor(this.store.find(id)),
      onDelete: (id, el) => this.deleteProduct(id, el),
    });

    this.store.subscribe((store, meta) => {
      this.stats.update(store.stats);
      this.chips.render();
      this.list.render(meta);
    });

    this.bindToolbar();
  }

  bindToolbar() {
    $("#new-btn").addEventListener("click", () => this.formModal.openFor());
    $("#search").addEventListener("input", (e) => this.store.setFilter("search", e.target.value));
    $("#sort").addEventListener("change", (e) => this.store.setFilter("sort", e.target.value));
    $("#logout-btn").addEventListener("click", () => this.onLogout());
    $$(".view-toggle button").forEach((b) =>
      b.addEventListener("click", () => {
        $$(".view-toggle button").forEach((x) => x.classList.toggle("active", x === b));
        this.list.setMode(b.dataset.view);
      })
    );
  }

  async show(user) {
    $("#user-name").textContent = user.name;
    $("#avatar").textContent = user.name.charAt(0).toUpperCase();
    this.root.classList.remove("hidden");
    const categories = await this.api.categories();
    this.chips.setCategories(categories);
    this.formModal.setCategories(categories);
    await this.store.load(); // reinicia los datos en cada carga de página
  }

  hide() { this.root.classList.add("hidden"); }

  async deleteProduct(id, el) {
    const p = this.store.find(id);
    if (!p || !(await this.confirm.ask(`"${p.name}" se eliminará de la lista.`))) return;
    el?.classList.add("removing");
    await new Promise((r) => setTimeout(r, 300));
    try {
      await this.store.remove(id);
      Toast.show(`${p.name} eliminado`, "info");
    } catch (err) {
      el?.classList.remove("removing");
      Toast.show(err.message, "error");
    }
  }
}

/* ---------------- Aplicación ---------------- */
class App {
  constructor() {
    this.api = new ApiClient();
    this.api.onUnauthorized = () => this.showLogin("Tu sesión expiró, vuelve a entrar");
    this.login = new LoginView(this.api, (user) => this.showDashboard(user));
    this.dashboard = new DashboardView(this.api, () => this.logout());
    new ParticleField($("#particles"));
  }

  async start() {
    if (!this.api.token) return this.showLogin();
    try {
      this.showDashboard(await this.api.me());
    } catch {
      this.showLogin();
    }
  }

  showLogin(message) {
    this.api.token = null;
    this.dashboard.hide();
    this.login.show();
    if (message) Toast.show(message, "error");
  }

  async showDashboard(user) {
    this.login.hide();
    try {
      await this.dashboard.show(user);
      Toast.show(`¡Hola, ${user.name}! 🚀`, "success");
    } catch (err) {
      Toast.show(err.message, "error");
    }
  }

  async logout() {
    try { await this.api.logout(); } catch { /* sesión ya inválida */ }
    this.showLogin();
    Toast.show("Sesión cerrada", "info");
  }
}

new App().start();
