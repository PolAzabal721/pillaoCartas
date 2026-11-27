// Pillao Cartas: lee datos/productos.json y pinta la lista de productos, los filtros y las ofertas.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var D = null, PAGINA = 24, mostrar = PAGINA;
  var f = { q: "", tema: "Todos", tipo: "Todos", idioma: "todos", stock: false, orden: "precio" };

  var eur = function (n) { return n.toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €"; };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var norm = function (s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); };

  var ICONOS = {
    "Todos": '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
    "Pokémon": '<path d="M13.5 2.5 5 13.5h6l-1.5 8 8.5-11h-6l1.5-8Z"/>',
    "Magic": '<path d="m12 3 2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8L12 3Z"/>',
    "Lorcana": '<path d="M12 2.8c3.6 4.2 6 7.2 6 10.6a6 6 0 0 1-12 0c0-3.4 2.4-6.4 6-10.6Z"/><path d="M9.2 14a3 3 0 0 0 2.3 2.7"/>',
    "Dragon Ball": '<circle cx="12" cy="12" r="9"/><path d="m12 8.2.9 2.1 2.3.2-1.8 1.5.6 2.2-2-1.2-2 1.2.6-2.2-1.8-1.5 2.3-.2.9-2.1Z"/>',
    "Yu-Gi-Oh!": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>',
    "Digimon": '<rect x="5" y="5" width="14" height="14" rx="2.5"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2.5v2.5M15 2.5v2.5M9 19v2.5M15 19v2.5M2.5 9H5M2.5 15H5M19 9h2.5M19 15h2.5"/>',
    "Otros": '<rect x="4.5" y="4" width="11" height="15" rx="2" transform="rotate(-8 10 11.5)"/><rect x="9" y="5" width="11" height="15" rx="2" transform="rotate(8 14.5 12.5)"/>'
  };
  function icono(t) { return ICONOS[t] ? '<svg class="chip__ico" viewBox="0 0 24 24" aria-hidden="true">' + ICONOS[t] + "</svg>" : ""; }
  var IDIOMA = { ES: "Español", EN: "Inglés", LAT: "Latino", JP: "Japonés" };
  function tema(p) { return p.juego; }
  function nombreLimpio(p) {
    var n = String(p.coleccion || p.nombre).replace(/^Coleccion\s+/i, "").replace(/\bTcg\b/i, "").trim();
    return p.tipo + " " + n;
  }
  function porSobre(p, o) { return p.sobres > 1 ? o.total / p.sobres : null; }
  function tiendaN(id) { return (D.tiendas[id] || {}).nombre || id; }
  function conStock(p) { var s = p.ofertas.filter(function (o) { return o.stock; }); return s.length ? s : p.ofertas; }
  function mejor(p) { return conStock(p).slice().sort(function (a, b) { return a.total - b.total; })[0]; }
  function tiendas(p) { return p.ofertas.map(function (o) { return o.tienda; }).filter(function (v, i, a) { return a.indexOf(v) === i; }); }
  function ahorro(p) {
    var s = p.ofertas.filter(function (o) { return o.stock; }).map(function (o) { return o.total; });
    return s.length > 1 ? Math.max.apply(0, s) - Math.min.apply(0, s) : 0;
  }

  function pasa(p) {
    if (f.q && norm(p.nombre + " " + (p.coleccion || "") + " " + p.tipo + " " + p.juego + " " + (p.sobres ? p.sobres + " sobres" : "")).indexOf(norm(f.q)) < 0) return false;
    if (f.tema !== "Todos" && tema(p) !== f.tema) return false;
    if (f.tipo !== "Todos" && p.tipo !== f.tipo) return false;
    if (f.idioma !== "todos" && p.idioma !== f.idioma) return false;
    if (f.stock && !p.ofertas.some(function (o) { return o.stock; })) return false;
    return true;
  }
  var ORDEN = {
    precio: function (a, b) { return mejor(a).total - mejor(b).total; },
    sobre: function (a, b) { var x = porSobre(a, mejor(a)), y = porSobre(b, mejor(b)); return (x == null) - (y == null) || (x - y) || mejor(a).total - mejor(b).total; },
    tiendas: function (a, b) { return tiendas(b).length - tiendas(a).length || mejor(a).total - mejor(b).total; },
    nombre: function (a, b) { return nombreLimpio(a).localeCompare(nombreLimpio(b), "es"); }
  };

  function ofertasHtml(p) {
    var ofs = p.ofertas.slice().sort(function (a, b) { return (b.stock - a.stock) || a.total - b.total; });
    return '<ol class="ofertas">' + ofs.map(function (o, k) {
      var top = k === 0 && o.stock;
      return '<li class="of' + (top ? " of--top" : "") + (o.stock ? "" : " of--agot") + '">' +
        '<div class="of__t"><b translate="no">' + esc(tiendaN(o.tienda)) + "</b>" + (top ? '<span class="etq">Más barato</span>' : "") +
        (o.tienda === "ebay" ? '<span class="etq etq--gris">Particular o tienda</span>' : "") +
        "<small>" + (o.stock ? "En stock" : "Agotado") + " · " + (o.envio ? eur(o.precio) + " + " + eur(o.envio) + " de envío" : "Envío incluido") + "</small>" +
        (o.titulo ? '<small class="of__titulo">' + esc(o.titulo) + "</small>" : "") + "</div>" +
        '<strong class="of__p">' + eur(o.total) + "</strong>" +
        '<a class="boton' + (top ? "" : " boton--sec") + '" href="' + esc(o.url) + '" target="_blank" rel="nofollow sponsored noopener">Ir a la tienda<span class="sr"> ' + esc(tiendaN(o.tienda)) + "</span></a></li>";
    }).join("") + "</ol>";
  }

  function ofertasHtml(p) {
    var ofs = p.ofertas.slice().sort(function (a, b) { return (b.stock - a.stock) || a.total - b.total; });
    return '<ol class="ofertas">' + ofs.map(function (o, k) {
      var top = k === 0 && o.stock, ps = porSobre(p, o);
      return '<li class="of' + (top ? " of--top" : "") + (o.stock ? "" : " of--agot") + '">' +
        '<div class="of__t"><b translate="no">' + esc(tiendaN(o.tienda)) + "</b>" + (top ? '<span class="etq">Más barato</span>' : "") +
        (o.tienda === "ebay" ? '<span class="etq etq--gris">Particular o tienda</span>' : "") +
        "<small>" + (o.stock ? "En stock" : "Agotado") + " · " + (o.envio ? eur(o.precio) + " + " + eur(o.envio) + " de envío" : "Envío incluido") + "</small>" +
        (o.titulo ? '<small class="of__titulo">' + esc(o.titulo) + "</small>" : "") + "</div>" +
        '<strong class="of__p">' + eur(o.total) + (ps ? '<span class="of__ps">' + eur(ps) + " por sobre</span>" : "") + "</strong>" +
        '<a class="boton' + (top ? "" : " boton--sec") + '" href="' + esc(o.url) + '" target="_blank" rel="nofollow sponsored noopener">Ir a la tienda<span class="sr"> ' + esc(tiendaN(o.tienda)) + "</span></a></li>";
    }).join("") + "</ol>";
  }

  function tarjeta(p, i) {
    var b = mejor(p), nt = tiendas(p).length, id = "o" + D.productos.indexOf(p), ps = porSobre(p, b);
    return '<li class="set"><button class="set__btn" type="button" aria-expanded="false" aria-controls="' + id + '">' +
      '<span class="set__foto">' + (p.img ? '<img src="' + esc(p.img) + '" alt="" loading="' + (i < 6 ? "eager" : "lazy") + '" decoding="async" width="120" height="120" referrerpolicy="no-referrer">' : "") + "</span>" +
      '<span class="set__info"><span class="set__meta"><span>' + esc(p.juego) + '</span><span class="idi">' + esc(p.idioma) + "</span></span>" +
      '<span class="set__nombre">' + esc(nombreLimpio(p)) + "</span>" +
      '<span class="set__tiendas">' + (nt === 1 ? "En " + esc(tiendaN(b.tienda)) : "<b>" + nt + "</b> tiendas") + (p.sobres > 1 ? " · " + p.sobres + " sobres" : "") + "</span></span>" +
      '<span class="set__precio"><small>desde</small>' + eur(b.total) + (ps ? '<small class="set__ps"><b>' + eur(ps) + "</b> por sobre</small>" : "") + (b.stock ? "" : "<em>agotado</em>") + "</span>" +
      '<svg class="set__flecha" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button>' +
      '<div class="set__ofertas" id="' + id + '" hidden></div></li>';
  }

  function pintar() {
    var lista = D.productos.filter(pasa).sort(ORDEN[f.orden]);
    $("cuenta").textContent = lista.length === 1 ? "1 producto" : lista.length.toLocaleString("es-ES") + " productos";
    $("aplicar").textContent = "Ver " + $("cuenta").textContent;
    var n = (f.tema !== "Todos") + (f.tipo !== "Todos") + (f.idioma !== "todos") + f.stock; $("nf").textContent = n ? " · " + n : "";
    $("lista").innerHTML = lista.length ? lista.slice(0, mostrar).map(tarjeta).join("") :
      '<li class="vacio"><p>No hay ningún producto con esa búsqueda.</p><button type="button" class="boton" id="limpiar">Ver todos los productos</button></li>';
    $("mas").hidden = lista.length <= mostrar;
    var l = $("limpiar");
    if (l) l.onclick = function () { f.q = ""; f.tema = "Todos"; f.tipo = "Todos"; f.idioma = "todos"; f.stock = false; $("q").value = ""; $("f-stock").checked = false; document.querySelectorAll("#idioma button").forEach(function (x) { x.setAttribute("aria-checked", x.dataset.v === "todos"); }); montarTemas(); pintar(); };
  }

  function lista(clave, id, actual) {
    var cont = {}; D.productos.forEach(function (p) { cont[p[clave]] = (cont[p[clave]] || 0) + 1; });
    var orden = Object.keys(cont).sort(function (a, b) { return cont[b] - cont[a] || a.localeCompare(b, "es"); });
    $(id).innerHTML = ["Todos"].concat(orden).map(function (t) {
      return '<button type="button" class="chip" aria-pressed="' + (actual === t) + '" data-t="' + esc(t) + '">' + (clave === "juego" ? icono(t) : "") +
        '<span class="chip__n">' + esc(t) + "</span><span>" + (t === "Todos" ? D.productos.length : cont[t]) + "</span></button>";
    }).join("");
  }
  function montarTemas() { lista("juego", "temas", f.tema); lista("tipo", "tipos", f.tipo); }

  $("lista").addEventListener("click", function (e) {
    var b = e.target.closest(".set__btn"); if (!b) return;
    var c = $(b.getAttribute("aria-controls")), abre = b.getAttribute("aria-expanded") !== "true";
    if (abre && !c.innerHTML) c.innerHTML = ofertasHtml(D.productos[+c.id.slice(1)]);
    b.setAttribute("aria-expanded", abre); c.hidden = !abre; b.parentNode.classList.toggle("abierto", abre);
  });
  function filtros(abre) { document.body.classList.toggle("f-abiertos", abre); $("velo").hidden = !abre; $("ver-f").setAttribute("aria-expanded", abre); }
  $("ver-f").onclick = function () { filtros(true); };
  $("cerrar-f").onclick = $("velo").onclick = $("aplicar").onclick = function () { filtros(false); };
  $("orden").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    this.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-checked", x === b); });
    f.orden = b.dataset.v; pintar();
  });
  function selector(id, clave) {
    $(id).addEventListener("click", function (e) {
      var b = e.target.closest(".chip"); if (!b) return;
      f[clave] = b.dataset.t; mostrar = PAGINA;
      this.querySelectorAll(".chip").forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      pintar();
    });
  }
  selector("temas", "tema"); selector("tipos", "tipo");
  $("idioma").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    this.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-checked", x === b); });
    f.idioma = b.dataset.v; mostrar = PAGINA; pintar();
  });
  $("f-stock").addEventListener("change", function (e) { f.stock = e.target.checked; mostrar = PAGINA; pintar(); });
  $("mas").addEventListener("click", function () { mostrar += PAGINA; pintar(); });
  var t; $("q").addEventListener("input", function (e) { clearTimeout(t); t = setTimeout(function () { f.q = e.target.value.trim(); mostrar = PAGINA; pintar(); }, 120); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement.tagName !== "INPUT" && !document.body.classList.contains("f-abiertos")) { e.preventDefault(); $("q").focus(); }
  });
  document.querySelector(".tema").addEventListener("click", function () {
    var r = document.documentElement, osc = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme:dark)").matches;
    r.dataset.theme = osc ? "light" : "dark"; try { localStorage.setItem("tema", r.dataset.theme); } catch (e) {}
  });

  fetch("datos/productos.json").then(function (r) { return r.json(); }).then(function (d) {
    D = d;
    var nt = Object.keys(d.tiendas).filter(function (k) { return d.productos.some(function (p) { return tiendas(p).indexOf(k) >= 0; }); }).length;
    $("resumen").innerHTML = "<b>" + d.productos.length + " productos</b> en <b>" + nt + " tiendas</b>, con envío incluido · " +
      new Date(d.actualizado).toLocaleDateString("es-ES", { day: "numeric", month: "long" });
    montarTemas(); pintar();
  }).catch(function () { $("lista").innerHTML = '<li class="vacio"><p>No se han podido cargar los precios. Recarga la página en un momento.</p></li>'; });
})();
