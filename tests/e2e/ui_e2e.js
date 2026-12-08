/*
 * Pruebas E2E de la interfaz (caja negra sobre el DOM real).
 *
 * Uso: con el servidor arrancado, abre http://127.0.0.1:5050 SIN sesión
 * iniciada, pega este archivo en la consola del navegador y espera el
 * resultado (console.table). También devuelve un array con los resultados.
 *
 * Simula al usuario: escribe en los campos, pulsa botones y comprueba
 * lo que se ve en pantalla.
 */
(async () => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const visible = (el) => !!el && !el.closest(".hidden");
  const assert = (cond, msg) => { if (!cond) throw new Error(msg); };

  async function waitFor(fn, msg, timeout = 4000) {
    const t0 = performance.now();
    while (performance.now() - t0 < timeout) {
      try { if (await fn()) return; } catch { /* reintentar */ }
      await sleep(50);
    }
    throw new Error(`Tiempo agotado: ${msg}`);
  }

  function type(el, value) {
    el.focus();
    el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  const field = (name) => $("#product-form").elements.namedItem(name);
  const cards = () => $$("#grid .card");
  const cardByName = (name) => cards().find((c) => $("h4", c).textContent === name);
  const stat = (k) => $(`[data-count="${k}"]`).textContent;
  const lastToast = () => $$(".toast").map((t) => t.textContent).pop() || "";

  const results = [];
  async function test(id, name, fn) {
    const t0 = performance.now();
    try {
      await fn();
      results.push({ id, name, resultado: "PASA", ms: Math.round(performance.now() - t0) });
    } catch (e) {
      results.push({ id, name, resultado: "FALLA", ms: Math.round(performance.now() - t0), error: e.message });
    }
  }

  // ---------------- Login ----------------
  await test("E2E-01", "Login con campos vacíos muestra aviso", async () => {
    assert(visible($("#login-form")), "La vista de login no está visible (cierra sesión antes)");
    type($("#username"), ""); type($("#password"), "");
    $("#login-btn").click();
    await waitFor(() => $("#login-error").textContent === "Completa usuario y contraseña", "mensaje de campos vacíos");
    assert($("#login-form").classList.contains("shake"), "No se animó el formulario");
  });

  await test("E2E-02", "Login con contraseña incorrecta es rechazado", async () => {
    type($("#username"), "admin"); type($("#password"), "incorrecta");
    $("#login-btn").click();
    await waitFor(() => $("#login-error").textContent === "Usuario o contraseña incorrectos", "mensaje de error");
    assert(!visible($("#grid")), "Se mostró el panel sin credenciales válidas");
    assert(!sessionStorage.getItem("nova_token"), "Se guardó un token");
  });

  await test("E2E-03", "Botón de ojo muestra y oculta la contraseña", async () => {
    $("#toggle-pass").click();
    assert($("#password").type === "text", "No se mostró la contraseña");
    $("#toggle-pass").click();
    assert($("#password").type === "password", "No se ocultó la contraseña");
  });

  await test("E2E-04", "Login válido (Autocompletar) abre el panel", async () => {
    $("#fill-demo").click();
    assert($("#username").value === "admin", "Autocompletar no rellenó el usuario");
    $("#login-btn").click();
    await waitFor(() => visible($("#grid")) && cards().length === 8, "panel con 8 productos");
    assert($("#user-name").textContent === "Administrador", "Nombre de usuario incorrecto");
    assert(sessionStorage.getItem("nova_token"), "No se guardó el token de sesión");
  });

  // ---------------- Catálogo ----------------
  await test("E2E-05", "Métricas iniciales correctas", async () => {
    await waitFor(() => stat("value") === "$39,187.37", "valor de inventario");
    assert(stat("total") === "8", `Total = ${stat("total")}`);
    assert(stat("units") === "149", `Unidades = ${stat("units")}`);
    assert(stat("low") === "3", `Stock bajo = ${stat("low")}`);
  });

  await test("E2E-06", "Chips de categoría con contadores", async () => {
    const chips = $$("#chips .chip").map((c) => c.textContent);
    assert(chips.length === 7, `Se esperaban 7 chips y hay ${chips.length}`);
    assert(chips[0] === "Todas8", `Primer chip: ${chips[0]}`);
    assert(chips.includes("Audio2") && chips.includes("Gaming2"), "Contadores por categoría incorrectos");
  });

  // ---------------- Crear ----------------
  await test("E2E-07", "Formulario vacío marca los campos con error", async () => {
    $("#new-btn").click();
    await waitFor(() => visible($("#product-form")), "modal abierto");
    assert($("#modal-title").textContent === "Nuevo producto", "Título del modal incorrecto");
    $("#save-btn").click();
    await waitFor(() => $$("#product-form .input.invalid").length === 3, "3 campos inválidos (nombre, precio, stock)");
    assert($('[data-err="name"]').textContent.includes("al menos 2"), "Falta el error del nombre");
    assert(visible($("#product-form")), "El modal se cerró con errores");
  });

  await test("E2E-08", "Crear producto válido lo añade a la lista", async () => {
    type(field("name"), "Guitarra Nebula");
    type(field("category"), "Audio");
    type(field("price"), "349.90");
    type(field("stock"), "7");
    type(field("description"), "Guitarra eléctrica de prueba E2E");
    $('#emoji-picker [data-emoji="🎸"]').click();
    $("#save-btn").click();
    await waitFor(() => !visible($("#product-form")) && cards().length === 9, "9 tarjetas");
    const card = cardByName("Guitarra Nebula");
    assert(card, "No aparece la tarjeta creada");
    assert($(".card-emoji", card).textContent === "🎸", "Emoji incorrecto");
    assert($(".price", card).textContent === "$349.90", "Precio incorrecto");
    await waitFor(() => stat("total") === "9", "métrica total = 9");
    assert(lastToast().includes("Producto creado"), "No hubo aviso de creación");
  });

  // ---------------- Editar ----------------
  await test("E2E-09", "Editar producto precarga datos y guarda cambios", async () => {
    $('[data-action="edit"]', cardByName("Guitarra Nebula")).click();
    await waitFor(() => visible($("#product-form")), "modal de edición");
    assert($("#modal-title").textContent === "Editar producto", "Título del modal incorrecto");
    assert(field("name").value === "Guitarra Nebula" && field("stock").value === "7", "Datos no precargados");
    type(field("stock"), "0");
    $("#save-btn").click();
    await waitFor(() => !visible($("#product-form")), "modal cerrado");
    const card = cardByName("Guitarra Nebula");
    assert($(".stock", card).textContent.includes("Agotado"), "No muestra 'Agotado'");
    await waitFor(() => stat("low") === "4", "métrica stock bajo = 4");
  });

  await test("E2E-10", "La tecla Escape cierra el modal sin guardar", async () => {
    $('[data-action="edit"]', cardByName("Guitarra Nebula")).click();
    await waitFor(() => visible($("#product-form")), "modal abierto");
    type(field("name"), "No debería guardarse");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await waitFor(() => !visible($("#product-form")), "modal cerrado");
    assert(cardByName("Guitarra Nebula") && !cardByName("No debería guardarse"), "Se guardó al cancelar");
  });

  // ---------------- Eliminar ----------------
  await test("E2E-11", "Cancelar la eliminación conserva el producto", async () => {
    $('[data-action="delete"]', cardByName("Guitarra Nebula")).click();
    await waitFor(() => visible($("#confirm-yes")), "modal de confirmación");
    assert($("#confirm-text").textContent.includes("Guitarra Nebula"), "La confirmación no nombra el producto");
    $("#confirm-modal [data-close]").click();
    await sleep(400);
    assert(cards().length === 9, "Se eliminó al cancelar");
  });

  await test("E2E-12", "Confirmar la eliminación quita el producto", async () => {
    $('[data-action="delete"]', cardByName("Guitarra Nebula")).click();
    await waitFor(() => visible($("#confirm-yes")), "modal de confirmación");
    $("#confirm-yes").click();
    await waitFor(() => cards().length === 8 && !cardByName("Guitarra Nebula"), "8 tarjetas");
    await waitFor(() => stat("total") === "8", "métrica total = 8");
  });

  // ---------------- Buscar, filtrar, ordenar, vistas ----------------
  await test("E2E-13", "Búsqueda por texto filtra en tiempo real", async () => {
    type($("#search"), "teclado");
    await waitFor(() => cards().length === 1, "1 resultado");
    assert($("h4", cards()[0]).textContent === "Teclado Mecánico Flux", "Resultado incorrecto");
    type($("#search"), "batería");  // coincide por descripción
    await waitFor(() => cards().length === 1 && $("h4", cards()[0]).textContent === "Auriculares Pulse Pro", "búsqueda por descripción");
    type($("#search"), "zzzz");
    await waitFor(() => visible($("#empty")), "estado vacío");
    type($("#search"), "");
    await waitFor(() => cards().length === 8, "lista completa");
  });

  await test("E2E-14", "Filtro por categoría", async () => {
    $('#chips [data-cat="Audio"]').click();
    await waitFor(() => cards().length === 2, "2 productos de Audio");
    assert(cards().every((c) => $(".tag", c).textContent === "Audio"), "Hay productos de otra categoría");
    $('#chips [data-cat="Todas"]').click();
    await waitFor(() => cards().length === 8, "todas las categorías");
  });

  await test("E2E-15", "Ordenar por precio (mayor y menor)", async () => {
    type($("#sort"), "price-desc");
    await waitFor(() => $("h4", cards()[0]).textContent === "Bicicleta Strada Carbon", "más caro primero");
    type($("#sort"), "price-asc");
    await waitFor(() => $("h4", cards()[0]).textContent === "Lámpara Aurora RGB", "más barato primero");
    type($("#sort"), "recent");
  });

  await test("E2E-16", "Cambio a vista de tabla y regreso a tarjetas", async () => {
    $('.view-toggle [data-view="table"]').click();
    await waitFor(() => visible($("#table-wrap")) && $$("#table-body tr").length === 8, "tabla con 8 filas");
    assert(!visible($("#grid")), "La cuadrícula sigue visible");
    $('.view-toggle [data-view="grid"]').click();
    await waitFor(() => visible($("#grid")) && cards().length === 8, "vuelta a tarjetas");
  });

  // ---------------- Seguridad en la interfaz ----------------
  await test("E2E-17", "Nombre con HTML malicioso se muestra como texto (XSS)", async () => {
    window.__xss = undefined;
    const evil = '<img src=x onerror="window.__xss=1">';
    $("#new-btn").click();
    await waitFor(() => visible($("#product-form")), "modal abierto");
    type(field("name"), evil); type(field("price"), "1"); type(field("stock"), "1");
    type(field("description"), "<b>negrita</b>");
    $("#save-btn").click();
    await waitFor(() => cardByName(evil), "tarjeta con el texto literal");
    await sleep(300);
    const card = cardByName(evil);
    assert(!$("img", card) && !$("b", card), "Se inyectaron etiquetas HTML");
    assert(window.__xss === undefined, "Se ejecutó JavaScript inyectado");
    $('[data-action="delete"]', card).click();
    await waitFor(() => visible($("#confirm-yes")), "confirmación");
    $("#confirm-yes").click();
    await waitFor(() => cards().length === 8, "limpieza");
  });

  // ---------------- Cerrar sesión ----------------
  await test("E2E-18", "Cerrar sesión vuelve al login y borra el token", async () => {
    $("#logout-btn").click();
    await waitFor(() => visible($("#login-form")) && !visible($("#grid")), "vista de login");
    assert(!sessionStorage.getItem("nova_token"), "El token sigue guardado");
    assert($("#username").value === "", "El formulario conserva datos anteriores");
  });

  console.table(results);
  return results;
})();
