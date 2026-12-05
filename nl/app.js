var _TT = {"Caja de sobres": "Display", "Sobre": "Booster", "Sobre en cartón": "Booster (karton)", "Baraja": "Deck", "Colección": "Collectie", "Blíster": "Blister", "Lata": "Tin", "Bundle": "Bundle", "Elite Trainer Box": "Elite Trainer Box"}; function _t(s) { return _TT[s] || s; }
// Pillao Cartas: lee datos/productos.json y pinta la lista de productos, los filtros y las ofertas.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var D = null, PAGINA = 24, mostrar = PAGINA;
  function sinAgotados(d) { // Las ofertas agotadas no se enseñan; un producto sin ninguna con stock no sale
    if (d && d.productos) d.productos = d.productos.map(function (p) { var o = (p.ofertas || []).filter(function (x) { return x.stock !== false; }); return o.length ? Object.assign({}, p, { ofertas: o }) : null; }).filter(Boolean);
    return d;
  }
  var f = { q: "", tema: "Todos", tipo: "Todos", idioma: "todos", stock: false, orden: "precio" };

  var eur = function (n) { return n.toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €"; };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var norm = function (s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); };

  var IDIOMA = { ES: "Spaans", EN: "Engels", LAT: "Latijns-Amerika", JP: "Japans", KO: "Koreaans", ZH: "Chinees" };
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

  function slug(t, n) { t = String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""); return n ? t.slice(0, n).replace(/-+$/, "") : t; }
  function fichaUrl(p) { if (p.u) return p.u; return "producto/" + slug(p.id, 80) + "/"; }
  // Marcas para generar.py (no tocar): set__fila · set__ficha · closest(".set")
  var COLOR = { "Pokémon": "#ffcb2e", "Magic": "#e0773a", "Lorcana": "#7aa7ff", "Dragon Ball": "#ff8a3d", "Yu-Gi-Oh!": "#b98cff", "Digimon": "#4fd1ff", "One Piece": "#ff5a5f", "Star Wars": "#e8e8e8" };
  function color(j) { return COLOR[j] || "#b98cff"; }
  function coleccion(p) { return String(p.coleccion || p.nombre).replace(/^Colecci[oó]n\s+/i, "").replace(/\bTcg\b/i, "").trim() || p.nombre; }
  function altDe(p) { return esc(p.tipo + " " + coleccion(p) + " de " + p.juego); }
  function img(p, carga) { return p.img ? '<img src="' + esc(p.img) + '" alt="' + altDe(p) + '" loading="' + carga + '" decoding="async" referrerpolicy="no-referrer">' : ""; }

  function tarjeta(p, i) {
    var b = mejor(p), nt = tiendas(p).length, ps = porSobre(p, b), k = D.productos.indexOf(p);
    return '<li class="set" data-k="' + k + '"><div class="carta" style="--g:' + color(p.juego) + '">' +
      '<button type="button" class="carta__abre" aria-expanded="false" aria-label="Aanbiedingen bekijken: ' + esc(coleccion(p)) + '"></button><div class="marco">' +
      '<div class="ventana">' + img(p, i < 8 ? "eager" : "lazy") + (b.stock ? "" : '<span class="agot">Uitverkocht</span>') + "</div>" +
      '<div class="txt"><p class="sup"><i></i>' + esc(p.juego) + " · " + esc(_t(p.tipo)) + (p.idioma ? '<span class="idi">' + esc(p.idioma) + "</span>" : "") + "</p>" +
      '<h3><span class="carta__nom">' + esc(coleccion(p)) + '<span class="sr"> (' + esc(_t(p.tipo)) + ")</span></span></h3>" +
      '<p class="pr"><strong>' + eur(b.total) + "</strong>" + (ps ? '<span class="ps">' + eur(ps) + "/sobre</span>" : "") +
      "<small>" + (b.envio ? eur(b.precio) + " + " + eur(b.envio) + " verzending · " : "") + (nt === 1 ? "Bij " + esc(tiendaN(b.tienda)) : nt + " winkels") + (p.sobres > 1 ? " · " + p.sobres + " boosters" : "") + "</small></p></div></div></div>" +
      (window.pillaoCampana ? window.pillaoCampana(k, p, true) : "") + "</li>";
  }

  // ---------- Al pulsar un producto se despliegan sus ofertas debajo de su fila (como en Pillao Juegos) ----------
  var X_CERRAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  // Cupones de la tienda (Miravia…) que valen para esta oferta: el que más ahorra primero; solo si la oferta llega al mínimo de compra
  function cuponesHtml(o) {
    var hoy = new Date().toISOString().slice(0, 10);
    var cs = (D.cupones || []).filter(function (c) { return c.tienda === o.tienda && (!c.hasta || c.hasta >= hoy); })
      .sort(function (a, b) { return (b.euros || 0) - (a.euros || 0); });
    if (!cs.length) return "";
    var vale = cs.filter(function (c) { return o.precio >= (c.minimo || 0); })[0];
    return '<details class="cupones"><summary><b>🎟️ ' + cs.length + (cs.length === 1 ? " kortingscode" : " kortingscodes") + " van " + esc(tiendaN(o.tienda)) + "</b>" +
      (vale && vale.euros ? '<span class="cupones__con">Con <code>' + esc(vale.codigo) + "</code>: <b>" + eur(Math.max(0, o.total - vale.euros)) + "</b></span>" : "") +
      '<span class="cupones__fl" aria-hidden="true">▾</span></summary><ul>' + cs.map(function (c) {
        var ok = o.precio >= (c.minimo || 0);
        return '<li' + (ok ? "" : ' class="no"') + '><code>' + esc(c.codigo) + "</code>" + (c.euros ? '<span class="cupones__dto">−' + eur(c.euros) + "</span>" : "") +
          '<button type="button" class="cupones__copiar" data-cod="' + esc(c.codigo) + '">Kopiëren</button>' +
          '<span class="cupones__que">' + esc(c.txt) + "</span>" +
          '<span class="cupones__cond">' + (c.hasta ? "Tot " + new Date(c.hasta + "T12:00:00").toLocaleDateString("nl-NL", { day: "numeric", month: "long" }) : "Zonder einddatum") +
          (ok ? "" : " · dit product mist nog " + eur((c.minimo || 0) - o.precio) + " om hem te gebruiken") + "</span></li>";
      }).join("") + "</ul></details>";
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".cupones__copiar"); if (!b) return;
    e.preventDefault(); e.stopPropagation();
    try { navigator.clipboard.writeText(b.dataset.cod); } catch (x) {}
    b.textContent = "Gekopieerd!"; setTimeout(function () { b.textContent = "Kopiëren"; }, 1600);
  });
  function ofertasHtml(p) {
    var ofs = p.ofertas.slice().sort(function (a, b) { return (b.stock - a.stock) || a.total - b.total; });
    return ofs.map(function (o, n) {
      var top = n === 0 && o.stock, ps = porSobre(p, o);
      return '<li class="of' + (top ? " of--top" : "") + (o.stock ? "" : " of--agot") + '"><div class="of__t"><b translate="no">' + esc(tiendaN(o.tienda)) + "</b>" +
        (top ? '<span class="etq">Goedkoopst</span>' : "") + (o.tienda === "ebay" ? '<span class="etq etq--gris">Particulier of winkel</span>' : "") +
        "<small>" + (o.stock ? "Op voorraad" : "Uitverkocht") + " · " + (o.envio ? eur(o.precio) + " + " + eur(o.envio) + " verzending" : "Verzending inbegrepen") + "</small>" +
        (o.titulo ? '<small class="of__titulo">' + esc(o.titulo) + "</small>" : "") + "</div>" +
        '<strong class="of__p">' + eur(o.total) + (ps ? '<span class="of__ps">' + eur(ps) + " por sobre</span>" : "") + "</strong>" +
        '<a class="boton' + (top ? "" : " boton--sec") + '" href="' + esc(o.url) + '" data-t="' + esc(o.tienda) + '" data-j="' + esc(String(p.id)) + '" target="_blank" rel="nofollow sponsored noopener">Naar de winkel<span class="sr"> ' + esc(tiendaN(o.tienda)) + "</span></a>" + cuponesHtml(o) + "</li>";
    }).join("");
  }
  function cerrarDesp() {
    var d = document.querySelector("#lista .desp"); if (d) d.remove();
    document.querySelectorAll("#lista .set.abierta").forEach(function (s) { s.classList.remove("abierta"); s.querySelector(".carta__abre").setAttribute("aria-expanded", "false"); });
  }
  function abrirDesp(li) {
    var ya = li.classList.contains("abierta"); cerrarDesp(); if (ya) return;
    var p = D.productos[+li.dataset.k], nt = tiendas(p).length;
    var fila = li, top = li.offsetTop;
    while (fila.nextElementSibling && fila.nextElementSibling.classList.contains("set") && fila.nextElementSibling.offsetTop === top) fila = fila.nextElementSibling;
    var d = document.createElement("li"); d.className = "desp"; d.id = "desp"; d.style.setProperty("--g", color(p.juego));
    var hermanos = [].slice.call(li.parentNode.children).filter(function (x) { return x.offsetTop === top; });
    d.style.setProperty("--x", ((hermanos.indexOf(li) + .5) / hermanos.length * 100).toFixed(2) + "%");
    d.innerHTML = '<div class="desp__cab">' + (p.img ? '<a class="desp__foto" href="' + fichaUrl(p) + '" tabindex="-1" aria-hidden="true"><img src="' + esc(p.img) + '" alt="' + altDe(p) + '" referrerpolicy="no-referrer"></a>' : "") + '<div><p class="sup"><i></i>' + esc(p.juego) + " · " + esc(_t(p.tipo)) + (p.idioma ? " · " + esc(p.idioma) : "") + "</p>" +
      "<h3><a class=\"desp__nom\" href=\"" + fichaUrl(p) + "\">" + esc(coleccion(p)) + "</a></h3><p class=\"desp__n\">" + p.ofertas.length + (p.ofertas.length > 1 ? " aanbiedingen" : " aanbieding") + " van " + nt + (nt > 1 ? " winkels" : " winkel") + ", inclusief verzending</p></div>" +
      '<a class="desp__ficha" href="' + fichaUrl(p) + '">Details en prijsgeschiedenis<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></a>' +
      '<button type="button" class="desp__x" aria-label="Sluiten">' + X_CERRAR + "</button></div>" +
      '<ol class="ofertas">' + ofertasHtml(p) + "</ol>";
    fila.after(d);
    li.classList.add("abierta"); li.querySelector(".carta__abre").setAttribute("aria-expanded", "true");
    var r = d.getBoundingClientRect(); if (r.bottom > innerHeight) window.scrollBy({ top: Math.min(r.bottom - innerHeight + 16, li.getBoundingClientRect().top - 80), behavior: "smooth" });
  }
  $("lista").addEventListener("click", function (e) {
    if (e.target.closest(".desp__x")) { var li = document.querySelector("#lista .set.abierta"); cerrarDesp(); if (li) li.querySelector(".carta__abre").focus(); return; }
    var b = e.target.closest(".carta__abre"); if (b) abrirDesp(b.closest(".set"));
  });
  var anchoAntes = innerWidth;
  window.addEventListener("resize", function () { if (innerWidth !== anchoAntes) { anchoAntes = innerWidth; cerrarDesp(); } });

  var TITULO = { precio: "Nu het goedkoopst", sobre: "Goedkoopst per booster", tiendas: "In de meeste winkels", nombre: "Van A tot Z" };
  function pintar() {
    var lista = D.productos.filter(pasa).sort(ORDEN[f.orden]);
    document.body.classList.toggle("buscando", !!f.q);
    $("titulo-lista").textContent = f.q ? "Resultaten voor ‘" + f.q + "’" : (f.tema !== "Todos" ? f.tema + ": " + TITULO[f.orden].charAt(0).toLowerCase() + TITULO[f.orden].slice(1) : TITULO[f.orden]);
    $("cuenta").textContent = lista.length === 1 ? "1 product" : lista.length.toLocaleString("nl-NL") + " producten";
    $("lista").innerHTML = lista.length ? lista.slice(0, mostrar).map(tarjeta).join("") :
      '<li class="vacio"><p>Geen product past bij deze zoekopdracht.</p><button type="button" class="boton" id="limpiar">Alle producten tonen</button></li>';
    $("mas").hidden = lista.length <= mostrar;
    movil(lista.length);
    var l = $("limpiar");
    if (l) l.onclick = function () { $("q").value = ""; f.q = ""; borrarTodo(); };
  }

  function montarTemas() {
    var cj = {}, ct = {};
    D.productos.forEach(function (p) { cj[p.juego] = (cj[p.juego] || 0) + 1; ct[p.tipo] = (ct[p.tipo] || 0) + 1; });
    var oj = Object.keys(cj).sort(function (a, b) { return cj[b] - cj[a] || a.localeCompare(b, "es"); });
    $("temas").innerHTML = $("juegos-f").innerHTML = oj.map(function (t) {
      return '<button type="button" class="juego" aria-pressed="' + (f.tema === t) + '" data-t="' + esc(t) + '" style="--g:' + color(t) + '"><i></i>' + esc(t) + "<em>" + cj[t] + "</em></button>";
    }).join("");
    var OK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>';
    $("jmenu").innerHTML = ["Todos"].concat(oj).map(function (t) {
      return '<button type="button" role="option" aria-selected="' + (f.tema === t) + '" data-t="' + esc(t) + '"><i style="background:' + (t === "Todos" ? "var(--tinta)" : color(t)) + '"></i>' +
        (t === "Todos" ? "Alle kaarten" : esc(t)) + "<em>" + (t === "Todos" ? D.productos.length : cj[t]) + "</em>" + (f.tema === t ? OK : "") + "</button>";
    }).join("");
    var ot = Object.keys(ct).sort(function (a, b) { return ct[b] - ct[a] || a.localeCompare(b, "es"); });
    $("tipos").innerHTML = ["Todos"].concat(ot).map(function (t) {
      return '<button type="button" class="tipo" aria-pressed="' + (f.tipo === t) + '" data-t="' + esc(t) + '">' + (t === "Todos" ? "Alles" : esc(_t(t))) + "</button>";
    }).join("");
    $("tipos-h").innerHTML = ["Todos"].concat(ot).map(function (t) {
      return '<button type="button" aria-pressed="' + (f.tipo === t) + '" data-t="' + esc(t) + '">' + (t === "Todos" ? "Alles" : esc(_t(t))) + "<em>" + (t === "Todos" ? D.productos.length : ct[t]) + "</em></button>";
    }).join("");
  }

  function portada() {
    var sobres = D.productos.filter(function (p) { return p.tipo === "Sobre" && p.img && mejor(p).stock; })
      .sort(function (a, b) { return tiendas(b).length - tiendas(a).length || mejor(a).total - mejor(b).total; });
    var vistos = {}, fan = [];
    sobres.forEach(function (p) { if (fan.length < 3 && !vistos[p.img]) { vistos[p.img] = 1; fan.push(p); } });
    if (fan.length === 3) $("abanico").innerHTML = [fan[1], fan[0], fan[2]].map(function (p, i) {
      return '<a class="f' + i + '" href="' + fichaUrl(p) + '" tabindex="-1">' + img(p, "eager") + "</a>";
    }).join("");
    var rk = D.productos.filter(function (p) { return p.sobres > 1 && mejor(p).stock; })
      .sort(function (a, b) { return porSobre(a, mejor(a)) - porSobre(b, mejor(b)); }).slice(0, 5);
    if (rk.length >= 3) {
      $("ranking-l").innerHTML = rk.map(function (p) {
        return '<li><a href="' + fichaUrl(p) + '">' + img(p, "lazy") + "<b>" + esc(coleccion(p)) + "</b><small>" + esc(_t(p.tipo)) + " · " + p.sobres + " boosters · " + esc(p.idioma) +
          "</small><em>" + eur(porSobre(p, mejor(p))) + '<span class="sr"> por sobre</span></em></a></li>';
      }).join("");
      $("ranking").hidden = false;
    }
  }

  // ---------- «Filtrar y ordenar», juegos, filtros activos y hoja (móvil y ordenador) ----------
  var IDI_N = { ES: "Spaans", EN: "Engels", LAT: "Latijns-Amerika", JP: "Japans", KO: "Koreaans", ZH: "Chinees" };
  var X_ICO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  var IDI_N = { ES: "Spaans", EN: "Engels", LAT: "Latijns-Amerika", JP: "Japans", KO: "Koreaans", ZH: "Chinees" };
  var X_ICO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  function movil(n) {
    $("cuenta-m").textContent = $("cuenta").textContent;
    $("jsel-t").textContent = f.tema === "Todos" ? "Cartas" : f.tema; $("jsel-c").style.background = f.tema === "Todos" ? "" : color(f.tema);
    $("ver").textContent = n ? (n === 1 ? "1 product tonen" : n.toLocaleString("nl-NL") + " producten tonen") : "Geen product met deze filters";
    var act = [];
    if (f.tema !== "Todos") act.push(["tema", f.tema]);
    if (f.tipo !== "Todos") act.push(["tipo", f.tipo]);
    if (f.idioma !== "todos") act.push(["idioma", IDI_N[f.idioma] || f.idioma]);
    if (f.stock) act.push(["stock", "Op voorraad"]);
    var nf = act.length + (f.orden !== "precio");
    $("nf").hidden = !nf; $("nf").textContent = nf;
    $("activos").innerHTML = act.length ? act.map(function (a) {
      return '<button type="button" data-quita="' + a[0] + '" aria-label="Verwijderen: ' + esc(a[1]) + '">' + esc(a[1]) + X_ICO + "</button>";
    }).join("") + (act.length > 1 ? '<button type="button" class="borrar" data-quita="todo">Borrar todo</button>' : "") : "";
    document.querySelectorAll("#orden-h button").forEach(function (x) { x.setAttribute("aria-checked", x.dataset.v === f.orden); });
    document.querySelectorAll("#tipos-h button").forEach(function (x) { x.setAttribute("aria-pressed", x.dataset.t === f.tipo); });
    $("stock-h").checked = f.stock;
  }
  function borrarTodo() {
    f.tema = "Todos"; f.tipo = "Todos"; f.idioma = "todos"; f.stock = false; f.orden = "precio";
    $("f-stock").checked = false; $("orden").value = "precio"; marcarIdioma(); montarTemas(); mostrar = PAGINA; pintar();
  }
  $("activos").addEventListener("click", function (e) {
    var b = e.target.closest("[data-quita]"); if (!b) return;
    var k = b.dataset.quita;
    if (k === "todo") return borrarTodo();
    if (k === "tema") f.tema = "Todos"; else if (k === "tipo") f.tipo = "Todos"; else if (k === "idioma") f.idioma = "todos"; else if (k === "stock") { f.stock = false; $("f-stock").checked = false; }
    marcarIdioma(); montarTemas(); mostrar = PAGINA; pintar();
  });
  var ultimoFoco = null;
  var TIT = { tipo: "Producttype", idioma: "Taal van de kaarten", orden: "Sorteren op" };
  function hoja(abre, solo) {
    if (abre) { if (solo) $("hoja").dataset.solo = solo; else delete $("hoja").dataset.solo; $("hoja-t").textContent = solo ? TIT[solo] : "Filteren en sorteren"; }
    $("hoja").hidden = $("hoja-velo").hidden = !abre;
    document.body.classList.toggle("hoja-abierta", abre);
    $("filtrar").setAttribute("aria-expanded", abre);
    if (abre) { ultimoFoco = document.activeElement; ($("hoja").querySelector(solo ? '[data-sec="' + solo + '"] button' : "#ver") || $("ver")).focus({ preventScroll: true }); }
    else { if (ultimoFoco) ultimoFoco.focus({ preventScroll: true }); arriba(); }
  }
  $("filtrar").addEventListener("click", function () { hoja(true); });
  $("hoja-velo").addEventListener("click", function () { hoja(false); });
  $("ver").addEventListener("click", function () { hoja(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !$("hoja").hidden) hoja(false); });
  $("borrar").addEventListener("click", borrarTodo);
  $("orden-h").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    f.orden = b.dataset.v; $("orden").value = f.orden; mostrar = PAGINA; pintar();
  });
  $("tipos-h").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    f.tipo = b.dataset.t; mostrar = PAGINA;
    document.querySelectorAll("#tipos .tipo").forEach(function (x) { x.setAttribute("aria-pressed", x.dataset.t === f.tipo); });
    pintar();
  });
  $("stock-h").addEventListener("change", function () { f.stock = this.checked; $("f-stock").checked = f.stock; mostrar = PAGINA; pintar(); });

  function arriba() { var s = $("productos"); if (s.getBoundingClientRect().top < 0) s.scrollIntoView({ block: "start" }); }
  function eligeJuego(e) {
    var b = e.target.closest(".juego"); if (!b) return;
    f.tema = f.tema === b.dataset.t ? "Todos" : b.dataset.t; mostrar = PAGINA;
    montarTemas(); pintar();
  }
  $("temas").addEventListener("click", eligeJuego);
  $("juegos-f").addEventListener("click", eligeJuego);
  function menuJuegos(abre) { $("jmenu").hidden = !abre; $("jsel").setAttribute("aria-expanded", abre); }
  $("jsel").addEventListener("click", function (e) { e.stopPropagation(); menuJuegos($("jmenu").hidden); });
  $("jmenu").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    f.tema = b.dataset.t; mostrar = PAGINA; menuJuegos(false); montarTemas(); pintar(); arriba();
  });
  document.addEventListener("click", function (e) { if (!$("jmenu").hidden && !e.target.closest(".jdesp")) menuJuegos(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !$("jmenu").hidden) { menuJuegos(false); $("jsel").focus(); } });
  $("tipos").addEventListener("click", function (e) {
    var b = e.target.closest(".tipo"); if (!b) return;
    f.tipo = b.dataset.t; mostrar = PAGINA;
    this.querySelectorAll(".tipo").forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
    pintar(); arriba();
  });
  function marcarIdioma() { document.querySelectorAll(".idioma button").forEach(function (x) { x.setAttribute("aria-checked", x.dataset.v === f.idioma); }); }
  document.querySelectorAll(".idioma").forEach(function (g) {
    g.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      f.idioma = b.dataset.v; mostrar = PAGINA; marcarIdioma(); pintar();
    });
  });
  $("orden").addEventListener("change", function () { f.orden = this.value; mostrar = PAGINA; pintar(); });
  $("f-stock").addEventListener("change", function (e) { f.stock = e.target.checked; mostrar = PAGINA; pintar(); });
  $("mas").addEventListener("click", function () { mostrar += PAGINA; pintar(); });
  var t; $("q").addEventListener("input", function (e) {
    clearTimeout(t); t = setTimeout(function () { var antes = !!f.q; f.q = e.target.value.trim(); mostrar = PAGINA; pintar(); if (f.q && !antes) window.scrollTo(0, 0); }, 120);
  });
  $("q").addEventListener("keydown", function (e) { if (e.key === "Enter") this.blur(); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "SELECT") { e.preventDefault(); $("q").focus(); }
  });
  // Cabecera: al bajar se queda arriba con fondo
  var cab = $("cab"), pegar = function () { cab.classList.toggle("pegada", window.scrollY > 8); };
  window.addEventListener("scroll", pegar, { passive: true }); pegar();
  document.querySelector(".tema").addEventListener("click", function () {
    var r = document.documentElement; r.dataset.theme = r.dataset.theme === "light" ? "dark" : "light";
    try { if (window.pillaoPrefs && window.pillaoPrefs()) localStorage.setItem("tema", r.dataset.theme); } catch (e) {}
  });

  window.PILLAO = { producto: function (i) { return D && D.productos[i]; }, mejor: mejor, titulo: function (p) { return nombreLimpio(p) + (p.idioma ? " (" + p.idioma + ")" : ""); } };
  fetch("/datos/productos" + (document.body.dataset.pais ? "-" + document.body.dataset.pais : "") + ".json").then(function (r) { return r.json(); }).then(function (d) {
    D = sinAgotados(d);
    var nt = Object.keys(d.tiendas).filter(function (k) { return d.productos.some(function (p) { return tiendas(p).indexOf(k) >= 0; }); }).length;
    $("resumen").innerHTML = "We vergelijken <b>" + d.productos.length + " producten</b> met verzamelkaarten in <b>" + nt + " winkels</b> die naar Nederland verzenden, inclusief verzending, en vertellen je wat elke booster kost.";
    montarTemas(); portada(); pintar();
  }).catch(function () { $("lista").innerHTML = '<li class="vacio"><p>De prijzen konden niet worden geladen. Laad de pagina zo opnieuw.</p></li>'; });
})();
