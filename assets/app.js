/* Letralia TOP50 Babelia · versión 0.2 (beta). Todo se pinta desde datos/top50.js (window.TOP50). */
(function () {
  "use strict";
  var D = window.TOP50, R = D.resumen, L = D.libros, C = R.comparacion;
  var pagina = document.documentElement.getAttribute("data-page");
  var main = document.getElementById("main");
  /* En la versión pública, datos/publicacion.js define TOP50_PUB (dirección, DOI y citas) y los datos no llevan los titulares
     de Google Noticias, solo los recuentos por medio. */
  var PUB = window.TOP50_PUB || null, VER = "Versión 0.2 (beta)";

  /* ---------- utilidades ---------- */
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fmt(n) { if (n == null || n === "") return "—"; var s = String(Math.round(n)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function dec(n, d) { return n == null ? "—" : Number(n).toFixed(d == null ? 1 : d).replace(".", ","); }
  function pct(x) { return x == null ? "—" : dec(100 * x, 0) + " %"; }
  function corto(n) { if (n == null) return "—"; if (n >= 1e6) return dec(n / 1e6, 1) + " M"; return fmt(n); }
  function signo(n) { return n > 0 ? "+" + n : n < 0 ? "−" + Math.abs(n) : "0"; }
  function rhoTxt(r) { return (r > 0 ? "+" : r < 0 ? "−" : "") + dec(Math.abs(r), 2); }
  var MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  var MESL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  function fecha(iso) { if (!iso) return ""; var p = iso.slice(0, 10).split("-"); return (p[2] ? Number(p[2]) + " " : "") + MES[Number(p[1]) - 1] + " " + p[0]; }
  function mesAnio(iso) { if (!iso) return ""; var p = iso.split("-"); return MES[Number(p[1]) - 1] + " " + p[0]; }
  function mesLargo(iso) { var p = iso.split("-"); return MESL[Number(p[1]) - 1] + " de " + p[0]; }
  function plural(n, uno, varios) { return n === 1 ? uno : varios; }
  function param(k) { return new URLSearchParams(location.search).get(k); }
  function enlace(url, texto, clase) { return url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener"' + (clase ? ' class="' + clase + '"' : "") + ">" + texto + "</a>" : texto; }
  function ns(r) { return Math.abs(r.rho) < 1.96 / Math.sqrt(r.n - 1) ? ' <small class="gris" title="No se distingue del azar con ' + r.n + ' libros">n. s.</small>' : ""; }
  function libro(pos) { return L[pos - 1]; }
  function fila(dt, dd) { return dd == null || dd === "" ? "" : "<div><dt>" + dt + "</dt><dd>" + dd + "</dd></div>"; }

  /* Medidas. Las seis del índice van por ámbitos: cada ámbito tiene una medida de volumen (QN) y otra de intensidad (QL). */
  var DIM = {
    bab: { c: "var(--c-bab)", nombre: "Babelia", largo: "Consagración crítica (Babelia)", unidad: "puesto" },
    icq: { c: "var(--letral)", nombre: "ICQ²A", largo: "Índice sintético ICQ²A", unidad: "puntos" },
    qn: { c: "var(--gris-oscuro)", nombre: "QN", largo: "Dimensión cuantitativa (QN)", unidad: "puntos" },
    ql: { c: "var(--gris-oscuro)", nombre: "QL", largo: "Dimensión cualitativa (QL)", unidad: "puntos" },
    lib: { c: "var(--c-lib)", nombre: "Librerías", largo: "Librerías con el libro", unidad: "librerías", uno: "librería", letra: "L", dim: "QN" },
    ven: { c: "var(--c-lib)", nombre: "Ventas", largo: "Semanas entre los más vendidos", unidad: "de sus semanas", letra: "V", dim: "QL", prop: true },
    pre: { c: "var(--c-pr)", nombre: "Prensa", largo: "Piezas de prensa", unidad: "piezas", uno: "pieza", letra: "P", dim: "QN" },
    ref: { c: "var(--c-pr)", nombre: "Referencia", largo: "Prensa de referencia", unidad: "de su prensa", letra: "R", dim: "QL", prop: true },
    bib: { c: "var(--c-cc)", nombre: "Bibliotecas", largo: "Bibliotecas con el libro", unidad: "bibliotecas", uno: "biblioteca", letra: "B", dim: "QN" },
    tpr: { c: "var(--c-cc)", nombre: "Préstamo", largo: "Tasa de préstamo", unidad: "de sus ejemplares", letra: "T", dim: "QL", prop: true },
    bpe: { c: "var(--c-cc)", nombre: "Bibl. públicas", largo: "Ejemplares en bibliotecas públicas", unidad: "ejemplares" },
    bpp: { c: "var(--c-cc)", nombre: "Prestados", largo: "Ejemplares prestados", unidad: "prestados" },
    sem: { c: "var(--c-lib)", nombre: "Ventas", largo: "Semanas entre los más vendidos", unidad: "semanas" },
    rb: { c: "var(--c-rb)", nombre: "REBIUN", largo: "Presencia universitaria (REBIUN)", unidad: "centros", uno: "centro" },
    wp: { c: "var(--c-wp)", nombre: "Wikipedia", largo: "Memoria enciclopédica (Wikipedia)", unidad: "vistas" },
    gd: { c: "var(--c-gd)", nombre: "GD", largo: "Lectura social (GD)", unidad: "valoraciones" }
  };
  var SEIS = ["lib", "pre", "bib", "ven", "ref", "tpr"];
  var CONF = { alta: "alta", media: "media", baja: "baja", sin_dato: "sin dato", no_consultable: "no consultable" };
  var ORDEN_CONF = ["alta", "media", "baja", "sin_dato", "no_consultable"];
  var MESES_ET = R.meses.map(function (m) { return MES[Number(m.slice(5)) - 1].charAt(0).toUpperCase(); });

  /* valor de una medida en un libro, ya formateado */
  function valor(b, k) {
    if (k === "ref" || k === "tpr" || k === "ven") return pct(b.prop[k].laplace);
    if (k === "sem") return fmt(b.ventas.semanas);
    if (k === "icq" || k === "qn" || k === "ql") return dec(b.v[k], 1);
    if (k === "wp") return corto(b.v.wp);
    return fmt(b.v[k]);
  }
  function crudoNum(b, k) { return (k === "ref" || k === "tpr" || k === "ven") ? b.prop[k].laplace : k === "sem" ? b.ventas.semanas : b.v[k]; }
  function puestoDe(b, k) { return k === "sem" ? b.r.ven : b.r[k]; }

  function chapas(b) {
    return '<span class="chapas" title="En cabeza: medidas del índice en las que el libro está entre los diez primeros">' + SEIS.map(function (k) {
      var on = b.cabeza.indexOf(k) >= 0;
      return '<span class="chapa' + (on ? "" : " no") + (DIM[k].dim === "QL" ? " ql" : "") + '" style="--c:' + DIM[k].c + '" title="' + esc(DIM[k].largo) + (on ? ": entre los diez primeros" : ": fuera de los diez primeros") + '">' + DIM[k].letra + "</span>";
    }).join("") + "</span>";
  }
  function delta(d) {
    if (d === 0) return '<span class="delta igual" title="Mismo puesto en Babelia y por datos">=</span>';
    return '<span class="delta ' + (d > 0 ? "sube" : "baja") + '" title="' + (d > 0 ? "Los datos lo ponen " + d + " " + plural(d, "puesto", "puestos") + " más arriba que Babelia" : "Babelia lo pone " + (-d) + " " + plural(-d, "puesto", "puestos") + " más arriba que los datos") + '">' + (d > 0 ? "▲" : "▼") + Math.abs(d) + "</span>";
  }

  /* ---------- cabecera y pie ---------- */
  function marco() {
    var nav = [["index.html", "Ranking", "inicio"], ["comparacion.html", "Babelia frente a los datos", "comparacion"], ["metodo.html", "Indicadores y fuentes", "metodo"], ["acerca.html", "Acerca de", "acerca"]];
    var cab = document.createElement("header");
    cab.className = "cab";
    cab.innerHTML = '<a class="marca" href="index.html"><img src="assets/logo.png" alt=""><span>Letralia <b class="top50">TOP50</b> <i>Babelia</i></span></a>' +
      "<nav>" + nav.map(function (n) { return '<a href="' + n[0] + '"' + (pagina === n[2] || (pagina === "ficha" && n[2] === "inicio") ? ' class="activo"' : "") + ">" + n[1] + "</a>"; }).join("") + "</nav>";
    var arriba = document.createElement("div");
    arriba.className = "arriba";
    arriba.innerHTML = '<a class="a-top10" href="https://letralia.github.io/letralia-top10/es/acerca.html" target="_blank" rel="noopener"><span class="a-nombre">Letralia <b class="top50">TOP10</b></span><span class="a-lema">La cima de la ficción editada en España, 2001-2025</span><span aria-hidden="true">↗</span></a>';
    document.body.insertBefore(arriba, main);
    document.body.insertBefore(cab, main);
    var pie = document.createElement("footer");
    pie.className = "pie";
    pie.innerHTML = "<span>" + VER + " · datos del " + fecha(R.fecha_datos) + "</span><span>" + (PUB ? '<a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es" target="_blank" rel="noopener">CC BY-NC-ND 4.0</a> · ' : "") + "Proyecto LETRAL-IA (PID2023-152400OB-I00) · producción experimental, puede contener errores</span><span>Estudio independiente, sin vinculación con El País ni con Babelia.</span>";
    document.body.appendChild(pie);
  }

  /* ---------- portada y ranking ---------- */
  function inicio() {
    var est = { orden: param("orden") || "bab", dir: param("dir") || "", vista: param("vista") || "indice", ver: param("ver") || "valor", trad: param("trad") || "todas", ed: param("ed") || "", q: param("q") || "" };
    var eds = {};
    L.forEach(function (b) { eds[b.editorial] = (eds[b.editorial] || 0) + 1; });
    var listaEds = Object.keys(eds).sort(function (a, b) { return eds[b] - eds[a] || a.localeCompare(b, "es"); });
    var primero = libro(C.primero_icq), A = window.TOP50_AUDITORIA;
    var COLS = {
      indice: [["icq", "ICQ²A", "índice"], ["d", "Dif.", "con Babelia"], ["qn", "QN", "volumen"], ["ql", "QL", "intensidad"], ["lib", "Librerías", "con el libro"], ["pre", "Prensa", "piezas"], ["bib", "Bibliot.", "con el libro"], ["ven", "Ventas", "% semanas"], ["ref", "Refer.", "% prensa"], ["tpr", "Préstamo", "% ejempl."]],
      plataformas: [["lib", "Librerías", "con el libro"], ["sem", "Ventas", "semanas en lista"], ["pre", "Prensa", "piezas"], ["bpe", "Bibl. públicas", "ejemplares"], ["bpp", "Prestados", "ese día"], ["rb", "REBIUN", "centros"], ["wp", "Wikipedia", "vistas del autor"], ["gd", "GD", "valoraciones"]]
    };
    var h = '<div class="raya"><span></span><span></span><span></span><span></span><span></span></div>' +
      '<p class="vers">' + VER + " · " + fecha(R.fecha_datos) + "</p>" +
      "<h1>Los 50 mejores libros de 2026 según Babelia, medidos uno a uno</h1>" +
      '<p class="entrada">Letralia <b class="top50">TOP50</b> <i>Babelia</i> toma la lista que la crítica votó para Babelia (El País, 12 de diciembre de 2026) y mide la atención que cada libro tenía fuera de ella cuando se publicó: en las librerías, en las listas de ventas, en la prensa y en las bibliotecas. Con seis de esas medidas construye un índice sintético, el ICQ²A, y lo compara con el orden de los críticos.</p>' +
      '<div class="cifras-inicio">' +
      "<div><b>" + R.libros + '</b><div class="et">libros</div><div class="sub">de ' + R.editoriales + " editoriales; " + R.traducciones + " son traducciones</div></div>" +
      "<div><b>" + R.fuentes_por_libro + '</b><div class="et">fuentes por libro</div><div class="sub">cada una con su fecha y su nivel de confianza en la ficha</div></div>' +
      "<div><b>ρ " + rhoTxt(C.rho).replace("+", "") + '</b><div class="et">acuerdo entre Babelia y los datos</div><div class="sub">' + C.top10 + " de los 10 primeros coinciden; el primero, " + (C.mismo_primero ? "también" : "no") + "</div></div>" +
      "<div><b>" + (A ? A.resumen.comprobaciones : "—") + '</b><div class="et">comprobaciones de auditoría</div><div class="sub">' + (A ? A.resumen.correctas + " cuadran del todo; " + A.resumen.con_diferencias + " tienen diferencias, anotadas" : "") + "</div></div>" +
      "</div>" +
      '<p class="aviso-exp">Letralia TOP50 Babelia es una versión beta de investigación, en desarrollo y corrección, y puede contener errores. Es un estudio independiente, sin vinculación con El País ni con Babelia. Los datos se recogieron el ' + fecha(R.fecha_datos) + ". Babelia pone primero <a href=\"libro.html?pos=1\">" + esc(libro(1).titulo) + "</a>; por datos, el primero es <a href=\"libro.html?pos=" + primero.pos + "\">" + esc(primero.titulo) + "</a>" + (primero.pos === 1 ? "" : ", que en Babelia es el n.º " + primero.pos) + ". El detalle está en <a href=\"comparacion.html\">Babelia frente a los datos</a>.</p>" +
      '<h2 id="ranking">Ranking</h2>' +
      '<div class="panel">' +
      '<div class="grupo"><span class="et">Familia de indicadores</span><div class="ops" id="op-vista"><button data-v="indice">Índice ICQ²A</button><button data-v="plataformas">Plataformas</button></div></div>' +
      '<div class="grupo"><span class="et">Mostrar</span><div class="ops mostrar" id="op-ver"><button data-v="valor">Valor</button><button data-v="puesto">Puesto entre los 50</button></div></div>' +
      '<div class="grupo"><span class="et">Lengua de escritura</span><div class="ops" id="op-trad"><button data-v="todas">Todos</button><button data-v="orig">Sin traductor</button><button data-v="trad">Traducciones</button></div></div>' +
      '<div class="grupo"><label class="et" for="f-ed">Editorial</label><select id="f-ed"><option value="">Todas</option>' + listaEds.map(function (e) { return '<option value="' + esc(e) + '">' + esc(e) + " (" + eds[e] + ")</option>"; }).join("") + "</select></div>" +
      '<div class="grupo"><label class="et" for="f-q">Filtrar por título o autor</label><input id="f-q" type="search" placeholder="Carrère, Anagrama…" autocomplete="off"></div>' +
      "</div>" +
      '<p class="recuento" id="recuento"></p>' +
      '<div class="tabla-caja"><table class="rk" id="tabla"><thead><tr id="cabecera"></tr></thead><tbody id="cuerpo"></tbody></table></div>' +
      '<div class="leyenda" id="leyenda"></div>' +
      '<details class="notas"><summary>Cómo leer la tabla</summary>' +
      "<p><b>ICQ²A</b>: índice sintético de 0 a 100, producto de la dimensión cuantitativa (QN, volumen de atención) y la cualitativa (QL, intensidad). <b>Dif.</b>: puesto en Babelia menos puesto por el índice; ▲ quiere decir que los datos ponen el libro más arriba que la crítica y ▼, más abajo.</p>" +
      "<p><b>Librerías</b>: librerías con el libro disponible (Todostuslibros). <b>Prensa</b>: piezas con el libro o el autor en el titular, sin contar El País y hasta el 11 de diciembre (Google Noticias). <b>Bibliotecas</b>: bibliotecas públicas de ocho redes autonómicas y centros de REBIUN que tienen el libro. <b>Ventas</b>: parte de sus semanas en el mercado que ha pasado en las listas de más vendidos de El Cultural. <b>Referencia</b>: parte de sus piezas de prensa publicada en un panel de 11 medios de referencia. <b>Préstamo</b>: parte de sus ejemplares de biblioteca pública que estaba prestada el día de la consulta.</p>" +
      "<p>Una raya (—) significa que el libro no tiene dato en esa fuente; nunca se pone un cero que no se ha observado. El puesto de cada medida se calcula solo entre los libros con dato.</p></details>" +
      '<h2>Los primeros en cada medida del índice</h2><p class="gris">Entre paréntesis, el puesto de cada libro en la lista de Babelia.</p><div class="tres seis" id="tops"></div>';
    main.innerHTML = h;

    var maximo = {};
    ["icq", "qn", "ql", "lib", "pre", "bib", "ven", "ref", "tpr", "sem", "bpe", "bpp", "rb", "wp", "gd"].forEach(function (k) { maximo[k] = Math.max.apply(null, L.map(function (b) { return crudoNum(b, k) || 0; })); });

    function celda(b, k) {
      if (k === "d") return '<td class="val">' + delta(b.icq.d) + '<span class="sub">n.º ' + b.icq.puesto + "</span></td>";
      var v = crudoNum(b, k), c = DIM[k].c, r = puestoDe(b, k);
      if (v == null) {
        var t = k === "gd" ? "Goodreads bloqueó la consulta automática" : k === "rb" ? "Sin registro en REBIUN" : k === "wp" ? "Sin artículo del autor en Wikipedia en español" : "Sin dato";
        return '<td class="val"><span class="nc" title="' + t + '">—</span></td>';
      }
      var txt = est.ver === "puesto" ? (r == null ? "—" : "n.º " + r) : valor(b, k);
      var sub = est.ver === "puesto" ? '<span class="sub">' + valor(b, k) + "</span>" : (k === "icq" ? '<span class="sub">n.º ' + b.icq.puesto + "</span>" : "");
      var n = R.n_dato[k === "sem" ? "ven" : k];
      return '<td class="val' + (k === "icq" ? " fuerte" : "") + '" style="--c:' + c + '" title="' + esc(DIM[k].largo) + ": " + valor(b, k) + (r == null ? "" : " · n.º " + r + " de " + n) + '">' + txt + sub + '<span class="barra"><i style="width:' + (maximo[k] ? Math.max(2, 100 * v / maximo[k]) : 0) + '%"></i></span></td>';
    }
    function cabecera() {
      var cols = COLS[est.vista];
      document.getElementById("cabecera").innerHTML = '<th class="izq" data-k="bab" title="Puesto en la lista de Babelia"><button>N.º<small>Babelia</small></button></th><th class="izq" data-k="titulo"><button>Libro</button></th>' +
        cols.map(function (c) {
          var col = c[0] === "d" ? "var(--letral)" : DIM[c[0]].c;
          return '<th data-k="' + c[0] + '" style="--c:' + col + '" title="' + esc(c[0] === "d" ? "Puesto en Babelia menos puesto por el índice" : DIM[c[0]].largo) + '"><button>' + c[1] + "<small>" + c[2] + '</small></button><span class="raya-col' + (DIM[c[0]] && DIM[c[0]].dim === "QL" ? " punteada" : "") + '"></span></th>';
        }).join("") + (est.vista === "indice" ? '<th data-k="cabeza" title="Medidas del índice en las que el libro está entre los diez primeros"><button>En cabeza</button></th>' : "");
      document.querySelectorAll("#cabecera th").forEach(function (th) {
        th.querySelector("button").addEventListener("click", function () {
          var k = th.getAttribute("data-k"), porDefectoAsc = k === "bab" || k === "titulo";
          if (est.orden === k) { var asc = est.dir ? est.dir === "asc" : porDefectoAsc; est.dir = asc ? "desc" : "asc"; } else { est.orden = k; est.dir = ""; }
          pinta();
        });
      });
      document.getElementById("leyenda").innerHTML = est.vista === "indice" ?
        "<span>" + SEIS.map(function (k) { return '<span class="chapa' + (DIM[k].dim === "QL" ? " ql" : "") + '" style="--c:' + DIM[k].c + '">' + DIM[k].letra + "</span>"; }).join("") + ' entre los diez primeros en cada medida: rellenas, las de volumen; con borde, las de intensidad</span><span><span class="delta sube">▲</span> los datos lo ponen más arriba que Babelia · <span class="delta baja">▼</span> más abajo</span>' :
        "<span>Valores brutos de cada plataforma. Bibliotecas públicas: ocho redes autonómicas con ejemplares legibles. Wikipedia: vistas del artículo del autor en español, enero-noviembre de 2026. GD: solo " + R.n_dato.gd + " libros, sin puesto.</span>";
    }
    function pinta() {
      var cols = COLS[est.vista];
      if (est.orden !== "bab" && est.orden !== "titulo" && est.orden !== "cabeza" && !cols.some(function (c) { return c[0] === est.orden; })) { est.orden = "bab"; est.dir = ""; }
      if (est.orden === "cabeza" && est.vista !== "indice") { est.orden = "bab"; est.dir = ""; }
      var q = est.q.trim().toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
      var filas = L.filter(function (b) {
        if (est.trad === "orig" && b.es_traduccion) return false;
        if (est.trad === "trad" && !b.es_traduccion) return false;
        if (est.ed && b.editorial !== est.ed) return false;
        if (q) { var t = (b.titulo + " " + b.autor + " " + b.editorial).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); if (t.indexOf(q) < 0) return false; }
        return true;
      });
      var k = est.orden, asc = est.dir ? est.dir === "asc" : (k === "bab" || k === "titulo");
      function val(b) { return k === "bab" ? b.pos : k === "titulo" ? b.titulo : k === "cabeza" ? b.cabeza.length : k === "d" ? b.icq.d : crudoNum(b, k); }
      filas.sort(function (a, b) {
        var x = val(a), y = val(b);
        if (x == null && y == null) return a.pos - b.pos;
        if (x == null) return 1; if (y == null) return -1;
        var c = typeof x === "string" ? x.localeCompare(y, "es") : x - y;
        return (asc ? c : -c) || a.pos - b.pos;
      });
      document.getElementById("cuerpo").innerHTML = filas.map(function (b) {
        return '<tr><td class="n num">' + b.pos + '</td><td class="obra izq"><a class="t" href="libro.html?pos=' + b.pos + '" title="' + esc(b.titulo) + '">' + esc(b.titulo) + '</a><span class="m">' + esc(b.autor) + " · " + esc(b.editorial) + " · " + mesAnio(b.fecha) + (b.es_traduccion ? " · traducción" : "") + "</span></td>" +
          cols.map(function (c) { return celda(b, c[0]); }).join("") + (est.vista === "indice" ? "<td>" + chapas(b) + "</td>" : "") + "</tr>";
      }).join("") || '<tr><td colspan="14" class="izq nc">Ningún libro con esos filtros.</td></tr>';
      document.getElementById("recuento").textContent = filas.length + " " + plural(filas.length, "libro", "libros") + (filas.length < L.length ? " de " + L.length : "");
      document.querySelectorAll("#cabecera th").forEach(function (th) {
        if (th.getAttribute("data-k") === k) th.setAttribute("aria-sort", asc ? "ascending" : "descending"); else th.removeAttribute("aria-sort");
      });
      [["op-vista", "vista"], ["op-ver", "ver"], ["op-trad", "trad"]].forEach(function (p) {
        document.querySelectorAll("#" + p[0] + " button").forEach(function (bt) { bt.setAttribute("aria-pressed", String(bt.getAttribute("data-v") === est[p[1]])); });
      });
      document.getElementById("tabla").className = "rk vista-" + est.vista;
      var u = new URLSearchParams();
      if (est.orden !== "bab") u.set("orden", est.orden);
      if (est.dir) u.set("dir", est.dir);
      if (est.vista !== "indice") u.set("vista", est.vista);
      if (est.ver !== "valor") u.set("ver", est.ver);
      if (est.trad !== "todas") u.set("trad", est.trad);
      if (est.ed) u.set("ed", est.ed);
      if (est.q) u.set("q", est.q);
      var s = u.toString();
      try { history.replaceState(null, "", location.pathname + (s ? "?" + s : "")); sessionStorage.setItem("top50_volver", s); } catch (e) { /* file:// */ }
    }
    document.querySelectorAll("#op-vista button").forEach(function (bt) { bt.addEventListener("click", function () { est.vista = bt.getAttribute("data-v"); cabecera(); pinta(); }); });
    document.querySelectorAll("#op-ver button").forEach(function (bt) { bt.addEventListener("click", function () { est.ver = bt.getAttribute("data-v"); pinta(); }); });
    document.querySelectorAll("#op-trad button").forEach(function (bt) { bt.addEventListener("click", function () { est.trad = bt.getAttribute("data-v"); pinta(); }); });
    var fed = document.getElementById("f-ed"), fq = document.getElementById("f-q");
    fed.value = est.ed; fq.value = est.q;
    fed.addEventListener("change", function () { est.ed = fed.value; pinta(); });
    fq.addEventListener("input", function () { est.q = fq.value; pinta(); });
    cabecera(); pinta();

    document.getElementById("tops").innerHTML = SEIS.map(function (k) {
      var top = L.slice().sort(function (a, b) { return a.r[k] - b.r[k] || a.pos - b.pos; }).slice(0, 5);
      return '<div class="lista-top" style="--c:' + DIM[k].c + '"><h3><span class="punto"></span>' + DIM[k].largo + "</h3><ol>" + top.map(function (b) {
        return '<li><span class="o num">' + b.r[k] + '</span><a href="libro.html?pos=' + b.pos + '" title="' + esc(b.titulo + ", " + b.autor) + '">' + esc(b.titulo) + ' <span class="gris">(' + b.pos + ')</span></a><span class="b num">' + valor(b, k) + "</span></li>";
      }).join("") + "</ol></div>";
    }).join("");
  }

  /* ---------- ficha de libro ---------- */
  function escalera(b, k) {
    var r = puestoDe(b, k), n = k === "bab" ? 50 : R.n_dato[k === "sem" ? "ven" : k];
    if (r == null) return '<div class="escalera"><span></span><span></span><span></span><span></span></div>';
    var t = b.tramo[k === "sem" ? "ven" : k], f;
    if (t === 3) f = (3 - r) / 2; else if (t === 2) f = (10 - r) / 6; else if (t === 1) f = (25 - r) / 14; else f = n > 26 ? (n - r) / (n - 26) : 0.5;
    var x = (t + 0.12 + 0.76 * Math.max(0, Math.min(1, f))) / 4 * 100;
    return '<div class="escalera" style="--c:' + DIM[k].c + '">' + [0, 1, 2, 3].map(function (i) { return "<span" + (i === t ? ' class="on"' : "") + "></span>"; }).join("") + '<i style="left:' + x.toFixed(1) + '%"></i></div>';
  }
  function estadoEnlace(e) {
    if (e === "comprobado_titulo") return '<span class="conf alta" title="La página responde y nombra el título">comprobado</span>';
    if (e === "comprobado_autor") return '<span class="conf media" title="La página responde y nombra al autor, no el título">nombra al autor</span>';
    if (e === "sin_mencion") return '<span class="conf baja" title="La página responde, pero no se ha encontrado el título ni el autor en su texto">sin mención</span>';
    return '<span class="conf sin_dato" title="La página no deja leerse de forma automática (de pago, bloqueo o error)">no comprobable</span>';
  }
  function ficha() {
    var pos = Number(param("pos")) || 1;
    var b = L.filter(function (x) { return x.pos === pos; })[0];
    if (!b) { main.innerHTML = '<p class="nc">No hay ningún libro en ese puesto.</p>'; return; }
    document.title = b.titulo + " · Letralia TOP50 Babelia";
    var volver = "";
    try { volver = sessionStorage.getItem("top50_volver") || ""; } catch (e) { /* file:// */ }
    var meta = [esc(b.autor), esc(b.editorial), fecha(b.fecha)];
    if (b.es_traduccion) meta.push("traducción de " + esc(b.traductor) + (b.lengua_original ? " (" + esc(b.lengua_original) + ")" : ""));
    var w = b.wiki, p = b.prensa, cr = b.critica, I = b.icq, V = b.ventas, P = b.publicas;

    var frase = I.clase === "coinciden" ? (I.d === 0 ? "Babelia y los datos lo dejan en el mismo puesto." : "Babelia y los datos lo dejan casi en el mismo sitio.") :
      I.clase === "datos_arriba" ? "Los datos lo ponen " + I.d + " puestos más arriba que la crítica." : "La crítica lo pone " + (-I.d) + " puestos más arriba que los datos.";
    var h = '<a class="volver" href="index.html' + (volver ? "?" + esc(volver) : "") + '#ranking">← Volver al ranking</a>' +
      '<div class="ficha-cab"><div class="tipo">Libro · n.º ' + b.pos + " de la lista de Babelia</div><h1>" + esc(b.titulo) + '</h1><p class="meta">' + meta.join(" · ") + "</p></div>" +
      '<nav class="indice" aria-label="Apartados de la ficha"><a href="#indice">Índice ICQ²A</a><a href="#retrato">Retrato</a><a href="#plataformas">Plataformas</a><a href="#resenas">Prensa y reseñas</a><a href="#datos">Más datos</a><a href="#confianza">Confianza de las fuentes</a><a href="#citar">Citar</a></nav>' +
      '<div class="frente" id="indice">' +
      '<div class="lado" style="--c:var(--c-bab)"><div class="pl">Babelia · la crítica</div><b>' + b.pos + '.º</b><div class="u">de 50 en la lista</div></div>' +
      '<div class="medio">' + delta(I.d) + "<span>" + frase + "</span></div>" +
      '<div class="lado" style="--c:var(--letral)"><div class="pl">ICQ²A · los datos</div><b>' + I.puesto + '.º</b><div class="u">' + dec(I.valor, 1) + " puntos de 100</div></div>" +
      "</div>" +
      '<p class="pie-cifras">' + (I.min === I.max ? "Su puesto por datos no cambia al quitar una a una las seis medidas del índice." : "Al quitar una a una las seis medidas del índice, su puesto por datos se mueve entre el " + I.min + ".º y el " + I.max + ".º.") +
      " " + (I.firme ? "El sentido de la comparación con Babelia se mantiene en todos los casos." : "El sentido de la comparación con Babelia cambia según qué medida se quite: hay que leerla con cautela.") + ' Cómo se calcula: <a href="metodo.html#icq">Indicadores y fuentes</a>.</p>' +
      '<div class="tablero">' + [["QN", "Dimensión cuantitativa · volumen", "qn", ["lib", "pre", "bib"]], ["QL", "Dimensión cualitativa · intensidad", "ql", ["ven", "ref", "tpr"]]].map(function (g) {
        return '<div class="dimension"><div class="dim-cab"><span class="pl">' + g[1] + "</span><b>" + dec(b.v[g[2]], 1) + '</b><span class="p">' + g[0] + " · n.º " + b.r[g[2]] + " de 50</span></div>" +
          g[3].map(function (k) {
            var pr = b.prop[k], det = k === "lib" ? fmt(b.v.lib) + " " + plural(b.v.lib, "librería", "librerías") : k === "pre" ? fmt(b.v.pre) + " " + plural(b.v.pre, "pieza", "piezas") + " en " + b.v.prem + " " + plural(b.v.prem, "medio", "medios") :
              k === "bib" ? fmt(b.v.bib) + " " + plural(b.v.bib, "biblioteca", "bibliotecas") : k === "ven" ? pr.k + " de sus " + pr.n + " semanas" : k === "ref" ? pr.k + " de sus " + pr.n + " piezas" : fmt(pr.k) + " de " + fmt(pr.n) + " ejemplares";
            return '<div class="medida" style="--c:' + DIM[k].c + '"><span class="nom"><span class="chapa' + (DIM[k].dim === "QL" ? " ql" : "") + '">' + DIM[k].letra + "</span><span>" + DIM[k].largo + "<small>" + det + '</small></span></span><span class="barra-n"><i style="width:' + Math.max(1, 100 * I.norm[k]) + '%"></i></span><span class="vl"><b>' + valor(b, k) + "</b><small>n.º " + b.r[k] + "</small></span></div>";
          }).join("") + "</div>";
      }).join("") + "</div>" +
      '<p class="pie-cifras">La barra es el valor del libro dividido por el máximo de los 50. Las proporciones se estiman con la regla de Laplace, (k + 1) / (n + 2), para que una proporción con muy pocos casos no valga 0 ni 100 %.</p>';

    /* retrato */
    h += '<h2 id="retrato">Retrato</h2><p>Puesto del libro entre los 50 en cada medida, en cuatro tramos del mismo ancho para que se distingan el podio y los diez primeros. A la derecha, el puesto y la cifra.</p>' +
      '<div class="retrato"><div class="ejes"><span class="nom"></span><div class="tr"><span>mitad baja</span><span>mitad alta</span><span>diez primeros</span><span>podio</span></div><span class="dr">puesto</span></div>';
    ["bab", "icq", "lib", "ven", "pre", "ref", "bib", "tpr"].forEach(function (k) {
      var der = k === "bab" ? "<b>" + b.pos + ".º</b><small>de 50</small>" : "<b>" + b.r[k] + ".º</b><small>" + valor(b, k) + (k === "icq" ? " puntos" : DIM[k].prop ? " " + DIM[k].unidad : " " + (b.v[k] === 1 ? DIM[k].uno : DIM[k].unidad)) + "</small>";
      h += '<div class="fila' + (k === "icq" ? " sep" : "") + '"><span class="nom"><span class="punto" style="--c:' + DIM[k].c + '"></span>' + DIM[k].largo + (DIM[k].dim ? ' <small class="gris">' + DIM[k].dim + "</small>" : "") + "</span>" + escalera(b, k) + '<span class="dr">' + der + "</span></div>";
    });
    h += '</div><div class="cabeza-fila"><span>En cabeza ' + chapas(b) + "</span><span>" +
      (b.cabeza.length ? "Entre los diez primeros en " + b.cabeza.length + " de las 6 medidas del índice" : "No está entre los diez primeros en ninguna de las 6 medidas del índice") + "</span></div>";

    /* plataformas: cifras brutas */
    function cifra(k, val, unidad, pie) { return '<div class="cifra" style="--c:' + DIM[k].c + '"><div class="pl">' + DIM[k].nombre + "</div><b" + (val === "—" ? ' class="sin"' : "") + ">" + val + '</b><div class="u">' + unidad + '</div><div class="p">' + pie + "</div></div>"; }
    function pto(k) { var r = puestoDe(b, k), n = R.n_dato[k === "sem" ? "ven" : k]; return r == null ? "sin puesto" : "n.º " + r + " de " + n + (n < 50 ? " con dato" : ""); }
    h += '<h2 id="plataformas">Plataformas</h2><div class="cifras seis">' +
      cifra("lib", fmt(b.v.lib), "librerías con el libro", pto("lib")) +
      cifra("sem", fmt(V.semanas), plural(V.semanas, "semana", "semanas") + " entre los más vendidos", V.semanas ? "mejor puesto, " + V.mejor_puesto + ".º en " + V.categoria : "no ha entrado en las listas") +
      cifra("pre", fmt(b.v.pre), plural(b.v.pre, "pieza", "piezas") + " en " + b.v.prem + " " + plural(b.v.prem, "medio", "medios"), pto("pre")) +
      cifra("bpe", fmt(b.v.bpe), "ejemplares en bibliotecas públicas", P.redes_con_registro + " de " + P.redes_consultadas + " redes · " + fmt(b.v.bpp) + " prestados") +
      cifra("rb", fmt(b.v.rb), b.v.rb == null ? "sin registro en REBIUN" : plural(b.v.rb, "centro universitario", "centros universitarios"), pto("rb")) +
      cifra("wp", corto(b.v.wp), b.v.wp == null ? "sin artículo del autor" : "vistas del autor en Wikipedia", pto("wp")) +
      "</div>" +
      '<p class="pie-cifras">Cifra bruta de cada fuente. ' + (b.meses != null ? "El libro lleva " + dec(b.meses, 1) + " meses publicado. " : "") + "Las vistas de Wikipedia son del artículo del autor en español, de enero a noviembre de 2026, y no entran en el índice porque no todos los autores tienen artículo.</p>";

    /* ventas y bibliotecas públicas */
    h += '<div class="dos"><div class="bloque" style="--c:var(--c-lib)"><h3><span class="punto"></span>Ventas · listas de más vendidos</h3><dl>';
    if (V.semanas) h += fila("Semanas en las listas de El Cultural", enlace(V.url, fmt(V.semanas))) + fila("Mejor puesto", V.mejor_puesto + ".º en " + esc(V.categoria)) + fila("Primera y última semana vistas", fecha(V.primera) + " – " + fecha(V.ultima));
    else h += fila("Semanas en las listas de El Cultural", '<span class="gris">ninguna de las ' + V.listas_consultadas + " de 2026</span>");
    h += fila("Los 100 más vendidos de las librerías", V.top100 ? enlace(V.top100_url, V.top100 + ".º") + ' <span class="gris">semana del ' + esc(V.top100_semana) + "</span>" : '<span class="gris">fuera de los 100 (semana del ' + esc(V.top100_semana) + ")</span>");
    h += "</dl>";
    if (V.historia.length) {
      var sems = [], d0 = new Date("2026-01-02T00:00:00Z");
      for (var i = 0; i < 50; i++) { sems.push(new Date(d0.getTime() + i * 7 * 864e5).toISOString().slice(0, 10)); }
      var mapa = {}; V.historia.forEach(function (x) { mapa[x.s] = x.p; });
      h += '<div class="semanas" role="img" aria-label="Puesto en la lista de más vendidos, semana a semana de 2026">' + sems.map(function (s) { var pp = mapa[s]; return '<i class="' + (pp ? "" : "cero") + '" style="height:' + (pp ? Math.max(8, 100 * (21 - pp) / 20) : 0) + '%" title="' + fecha(s) + (pp ? ": " + pp + ".º" : ": fuera de la lista") + '"></i>'; }).join("") + '</div><p class="nota">Semana a semana de 2026; cuanto más alta la barra, mejor puesto (de 1.º a 20.º).</p>';
    }
    h += '</div><div class="bloque" style="--c:var(--c-cc)"><h3><span class="punto"></span>Bibliotecas públicas · red a red</h3>' +
      '<table class="lst redes"><thead><tr><th>Red</th><th class="d">Ejemplares</th><th class="d">Prestados</th><th class="d">Bibliotecas</th></tr></thead><tbody>' +
      P.redes.map(function (x) {
        if (x.via !== "isbn" && x.via !== "titulo_e_isbn") return "<tr><td>" + esc(x.nombre) + '</td><td class="d gris" colspan="3">' + (x.via === "error" ? "no respondió" : "sin registro") + "</td></tr>";
        if (!x.lee_ejemplares) return "<tr><td>" + esc(x.nombre) + '</td><td class="d gris" colspan="3">con registro; ejemplares no legibles</td></tr>';
        return "<tr><td>" + esc(x.nombre) + '</td><td class="d">' + fmt(x.ejemplares) + '</td><td class="d">' + fmt(x.prestados) + '</td><td class="d">' + fmt(x.bibliotecas) + "</td></tr>";
      }).join("") + '<tr class="total"><td>Total</td><td class="d">' + fmt(P.ejemplares) + '</td><td class="d">' + fmt(P.prestados) + '</td><td class="d">' + fmt(P.bibliotecas) + "</td></tr></tbody></table>" +
      '<p class="nota">Catálogo de cada red el ' + fecha(R.fecha_datos) + ". «Prestados» son los ejemplares que ese día estaban en préstamo" + (P.tasa != null ? ": " + pct(P.tasa) + " del total" : "") + ". Faltan las redes que no se pudieron consultar: es un mínimo.</p></div></div>";

    /* prensa y reseñas */
    h += '<h2 id="resenas">Prensa y reseñas</h2>';
    h += '<div class="bloque" style="--c:var(--c-pr)"><h3><span class="punto"></span>Eco en prensa · Google Noticias</h3></div>';
    if (p.piezas) {
      var maxM = Math.max.apply(null, p.por_mes.concat([1]));
      var pubIdx = R.meses.indexOf((b.fecha || "").slice(0, 7));
      h += '<div class="prensa-cab"><p style="margin-top:0.7rem">Google Noticias devuelve <b>' + fmt(p.piezas) + " " + plural(p.piezas, "pieza", "piezas") + "</b> de " + fmt(p.medios) + " " + plural(p.medios, "medio", "medios") + ' para la consulta <span class="gris">' + esc(p.consulta) + "</span>. " +
        (p.piezas_titular ? "En <b>" + fmt(p.piezas_titular) + "</b> el título o el autor están en el titular. Para el índice se cuentan <b>" + fmt(p.ind_piezas) + "</b>: se dejan fuera " + (p.elpais ? p.elpais + " de El País" : "las de El País (ninguna)") + (p.despues ? " y las publicadas desde el día de la lista" : "") + "." : "En ninguna están el título o el autor en el titular.") +
        (p.tope ? " La consulta alcanzó el tope de 100 piezas: puede haber más." : "") + "</p>" +
        '<div><div class="meses" role="img" aria-label="Piezas contadas para el índice, por mes">' + p.por_mes.map(function (n, i) { return '<i class="' + (n ? "" : "cero") + (i === pubIdx ? " pub" : "") + '" style="height:' + (n ? Math.max(6, 100 * n / maxM) : 0) + '%" title="' + mesAnio(R.meses[i]) + ": " + n + (i === pubIdx ? " · mes de publicación" : "") + '"></i>'; }).join("") + "</div>" +
        '<div class="meses-eje">' + MESES_ET.map(function (m) { return "<span>" + m + "</span>"; }).join("") + '</div><p class="gris" style="font-size:0.74rem;margin:0.2rem 0 0">Piezas contadas para el índice, por mes, de septiembre de 2025 a diciembre de 2026. El recuadro marca el mes de publicación.</p></div></div>';
      h += '<p style="font-size:0.92rem;margin:0.6rem 0 0.2rem"><b>Panel de referencia:</b> ' + (p.panel.length ? p.panel.length + " de 11 medios lo han tratado antes de la lista (" + p.panel.map(esc).join(", ") + ")" : "ninguno de los 11 medios del panel lo ha tratado antes de la lista") + ". " + (p.elpais ? "El País, que no entra en el índice, le ha dedicado " + p.elpais + " " + plural(p.elpais, "pieza", "piezas") + "." : "") + "</p>";
      if (p.medios_lista) {
        var filaM = function (x) { return '<tr><td>' + esc(x.m) + (x.ref && !x.ep ? ' <span class="etq" title="Medio del panel de referencia">ref.</span>' : "") + (x.ep ? ' <span class="etq fuera-i" title="No cuenta para el índice">fuera del índice</span>' : "") + '</td><td class="d">' + x.n + '</td><td class="d">' + x.ni + '</td><td class="f">' + (x.desde === x.hasta ? fecha(x.desde) : fecha(x.desde) + " – " + fecha(x.hasta)) + "</td></tr>"; };
        if (p.medios_lista.length) {
          h += '<table class="lst"><thead><tr><th>Medio</th><th class="d">Piezas</th><th class="d">En el índice</th><th>Fechas</th></tr></thead><tbody>' + p.medios_lista.slice(0, 10).map(filaM).join("") + "</tbody></table>";
          if (p.medios_lista.length > 10) h += '<details class="mas"><summary>Ver los otros ' + (p.medios_lista.length - 10) + ' medios</summary><table class="lst"><thead><tr><th>Medio</th><th class="d">Piezas</th><th class="d">En el índice</th><th>Fechas</th></tr></thead><tbody>' + p.medios_lista.slice(10).map(filaM).join("") + "</tbody></table></details>";
        }
        h += '<p class="gris" style="font-size:0.84rem;max-width:86ch">Recuento por medio de las piezas con el libro o el autor en el titular' + (p.solo_texto ? "; otras " + p.solo_texto + " lo nombran solo en el texto" : "") + ". Las piezas se pueden leer en " + enlace(p.consulta_url, "la búsqueda de Google Noticias") + ", que cambia con el tiempo.</p>";
      } else {
      var tit = p.items.filter(function (x) { return x.tit; }), resto = p.items.filter(function (x) { return !x.tit; });
      var filaP = function (x) { return '<tr><td class="f">' + fecha(x.f) + '</td><td class="md">' + esc(x.m) + (x.ref && !x.ep ? ' <span class="etq" title="Medio del panel de referencia">ref.</span>' : "") + "</td><td>" + enlace(x.u, esc(x.t)) + (x.tipo !== "otra" ? ' <span class="etq">' + ({ lista: "lista", critica: "crítica", entrevista: "entrevista" }[x.tipo]) + "</span>" : "") + (x.tit && x.ep ? ' <span class="etq fuera-i" title="No cuenta para el índice: es de El País">fuera del índice</span>' : x.tit && !x.ant ? ' <span class="etq fuera-i" title="No cuenta para el índice: se publicó desde el día de la lista">fuera del índice</span>' : "") + "</td></tr>"; };
      var cabP = "<thead><tr><th>Fecha</th><th>Medio</th><th>Titular</th></tr></thead>";
      if (tit.length) {
        h += '<table class="lst">' + cabP + "<tbody>" + tit.slice(0, 8).map(filaP).join("") + "</tbody></table>";
        if (tit.length > 8) h += '<details class="mas"><summary>Ver las otras ' + (tit.length - 8) + " piezas con el libro o el autor en el titular</summary><table class=\"lst\"><tbody>" + tit.slice(8).map(filaP).join("") + "</tbody></table></details>";
      }
      if (resto.length) h += '<details class="mas"><summary>Ver ' + resto.length + " " + plural(resto.length, "pieza que lo nombra", "piezas que lo nombran") + " solo en el texto, según el buscador</summary><table class=\"lst\"><tbody>" + resto.map(filaP).join("") + "</tbody></table></details>";
      }
    } else {
      h += '<p class="nc" style="margin-top:0.7rem">Google Noticias no devuelve piezas para este libro.</p>';
    }

    h += '<div class="bloque" style="--c:var(--c-ia)"><h3><span class="punto"></span>Reseñas, entrevistas y críticas localizadas y leídas</h3></div>';
    if (b.resenas.length) {
      h += '<div class="resumen-critica"><span><b>' + b.resenas.length + "</b> " + plural(b.resenas.length, "pieza localizada", "piezas localizadas") + "</span>" +
        (cr.valoradas ? "<span><b>" + cr.valoradas + "</b> " + plural(cr.valoradas, "reseña con juicio", "reseñas con juicio") + ": " + [cr.positivas ? cr.positivas + " " + plural(cr.positivas, "positiva", "positivas") : "", cr.mixtas ? cr.mixtas + " " + plural(cr.mixtas, "mixta", "mixtas") : "", cr.negativas ? cr.negativas + " " + plural(cr.negativas, "negativa", "negativas") : ""].filter(Boolean).join(", ") + "</span>" : "<span>ninguna reseña con juicio crítico entre ellas</span>") + "</div>" +
        '<table class="lst res"><thead><tr><th>Medio</th><th>Pieza</th><th>Juicio</th><th>Resumen (redactado por IA)</th><th>Enlace</th></tr></thead><tbody>' +
        b.resenas.map(function (x) {
          return '<tr><td class="md">' + enlace(x.url, esc(x.medio)) + "<br><small>" + [esc(x.autor_resena), fecha(x.fecha)].filter(Boolean).join(" · ") + "</small></td>" +
            '<td><span class="etq">' + esc(x.tipo) + "</span>" + (x.ambito === "internacional" ? ' <span class="etq">original</span>' : "") + (x.verificacion === "resultado_busqueda" ? '<br><small title="La pieza se vio en el buscador, sin abrir la página">vista en el buscador</small>' : "") + "</td>" +
            '<td><span class="juicio ' + esc(x.valoracion) + '">' + ({ positiva: "positiva", mixta: "mixta", negativa: "negativa", no_valorativa: "no valora", sin_determinar: "sin determinar" }[x.valoracion] || "—") + "</span></td>" +
            "<td>" + (x.nota ? esc(x.nota) : '<span class="gris">Sin resumen: la pieza no se abrió.</span>') + "</td><td>" + estadoEnlace(x.enlace) + "</td></tr>";
        }).join("") + "</tbody></table>";
    } else {
      h += '<p class="nc" style="margin-top:0.7rem">La búsqueda asistida no localizó ninguna pieza de este libro.</p>';
    }
    h += '<p class="gris" style="font-size:0.84rem;max-width:86ch;margin-top:0.5rem">Localizadas con una búsqueda web asistida por IA el ' + fecha(R.fecha_datos) + " (" + b.busquedas_ia + " " + plural(b.busquedas_ia, "consulta", "consultas") + " para este libro). El buscador limitó el número de consultas y no alcanza varios diarios: la lista es parcial, no sirve para comparar libros y no entra en el índice. El juicio y el resumen los redactó la IA al leer cada pieza; el enlace se comprobó después con una petición directa.</p>";

    h += '<div class="dos"><div class="bloque" style="--c:var(--c-ia)"><h3><span class="punto"></span>Otras listas y selecciones</h3>';
    if (b.listas.length) h += "<dl>" + b.listas.map(function (x) { return "<div><dt>" + enlace(x.url, esc(x.lista)) + "<br><small class=\"gris\">" + [esc(x.medio), fecha(x.fecha), x.ambito === "internacional" ? "del original" : ""].filter(Boolean).join(" · ") + "</small></dt><dd>" + (x.puesto ? "n.º " + esc(x.puesto) : '<span class="gris">sin orden</span>') + "<br>" + estadoEnlace(x.enlace) + "</dd></div>"; }).join("") + "</dl>";
    else h += '<p class="nota">Ninguna localizada. La de Babelia no se cuenta aquí.</p>';
    h += (p.listas_ajenas ? '<p class="nota">Además, Google Noticias lo encuentra en ' + p.listas_ajenas + " " + plural(p.listas_ajenas, "artículo", "artículos") + " con titular de lista o selección de libros de otros medios" + (PUB ? "" : " (marcados «lista» en la tabla de prensa)") + ".</p>" : "");
    h += '</div><div class="bloque" style="--c:var(--c-ia)"><h3><span class="punto"></span>Premios de la obra</h3>';
    if (b.premios.length) h += "<dl>" + b.premios.map(function (x) { return "<div><dt>" + enlace(x.url, esc(x.premio)) + (x.anio ? ' <span class="gris">' + esc(x.anio) + "</span>" : "") + "</dt><dd>" + esc(x.resultado) + "<br>" + estadoEnlace(x.enlace) + "</dd></div>"; }).join("") + "</dl>";
    else h += '<p class="nota">Ninguno localizado.</p>';
    h += "</div></div>";

    var G = b.gd;
    h += '<div class="bloque" style="--c:var(--c-gd)"><h3><span class="punto"></span>Opinión de lectores</h3><dl>';
    if (G.valoraciones == null) h += fila("Goodreads (GD)", '<span class="conf no_consultable">no consultable</span>');
    else {
      h += fila("Valoraciones en Goodreads (obra entera, todas las lenguas)", enlace(G.url, fmt(G.valoraciones)) + (G.media ? " · media " + String(G.media).replace(".", ",") : ""));
      h += fila("Reseñas escritas en Goodreads", G.resenas != null ? fmt(G.resenas) + (G.resenas_es != null ? ' <span class="gris">(' + fmt(G.resenas_es) + " en español)</span>" : "") : "");
      if (G.estrellas && G.estrellas.length === 5) { var mxE = Math.max.apply(null, G.estrellas.concat([1])); h += fila("Reparto de estrellas (de 1 a 5)", '<span class="estrellas">' + G.estrellas.map(function (n, i) { return '<i style="height:' + Math.max(4, 100 * n / mxE) + '%" title="' + (i + 1) + " " + plural(i + 1, "estrella", "estrellas") + ": " + fmt(n) + '"></i>'; }).join("") + "</span>"); }
      if (G.titulo_original && G.titulo_original !== b.titulo) h += fila("Título original en Goodreads", esc(G.titulo_original));
    }
    h += fila("Opiniones de lectores en Todostuslibros", b.ttl.opiniones != null ? enlace(b.ttl.url, fmt(b.ttl.opiniones)) : '<span class="gris">ninguna</span>');
    h += fila("Lectores que lo quieren leer en Open Library", b.ol.via === "isbn" ? fmt(b.ol.quiero_leer) : '<span class="gris">sin ficha</span>');
    h += "</dl>" + (G.valoraciones == null ? '<p class="nota">Goodreads activó tres veces su control anti-bots ante las consultas automáticas del ' + fecha(R.fecha_datos) + " y no se ha esquivado. Solo hay dato de " + R.n_dato.gd + " libros.</p>" : '<p class="nota">Goodreads suma todas las ediciones y lenguas de la obra. Solo hay dato de ' + R.n_dato.gd + " libros, así que no se calcula puesto ni entra en el índice.</p>") + "</div>";

    /* más datos */
    var O = b.oficial;
    h += '<h2 id="datos">Más datos</h2><div class="dos">';
    h += '<div class="bloque" style="--c:var(--c-lib)"><h3><span class="punto"></span>Edición · Todostuslibros y registro del ISBN</h3><dl>' +
      fila("ISBN", enlace(b.ttl.url, esc(b.isbn))) + fila("Editorial", esc(b.editorial)) + fila("Colección", esc(b.coleccion)) + fila("Fecha de publicación", fecha(b.fecha)) +
      fila("Páginas", b.paginas ? fmt(b.paginas) : "") + fila("Precio", b.precio ? String(b.precio).replace(".", ",") + " €" : "") + fila("Traducción", b.es_traduccion ? esc(b.traductor) : "") +
      fila("Lengua original", b.lengua_original ? esc(b.lengua_original) + ' <small class="gris">(' + esc(b.lengua_fuente.split(":")[0]) + ")</small>" : "") + fila("Ilustración", esc(b.ilustracion)) +
      fila("Registro oficial del ISBN", O.via === "isbn" ? enlace(O.url, "coincide") + ' <small class="gris">' + esc(O.editorial) + ", " + esc(O.anio) + "</small>" : O.via === "isbn_no_espanol" ? '<span class="gris">ISBN no español</span>' : '<span class="gris">aún no figura</span>') +
      fila("Otras ediciones en el catálogo", b.ttl.otras.length ? b.ttl.otras.map(function (o) { return esc([o.editorial, o.lengua, o.formato].filter(Boolean).join(", ")); }).join("<br>") : "") + "</dl></div>";
    var rbv = b.rebiun, ccv = b.ccbip;
    h += '<div><div class="bloque" style="--c:var(--c-rb)"><h3><span class="punto"></span>Presencia universitaria · REBIUN</h3><dl>' +
      (rbv.centros ? fila("Centros con ejemplar", enlace(rbv.url, fmt(rbv.centros))) + fila("Siglas de los centros", '<span style="font-size:0.84rem">' + esc(rbv.codigos.join(" · ")) + "</span>") : fila("Centros con ejemplar", '<span class="gris">' + (rbv.via === "dudoso" ? "coincidencia dudosa, descartada" : "sin registro") + "</span>")) + "</dl></div>" +
      '<div class="bloque" style="--c:var(--c-ol)"><h3><span class="punto"></span>CCBIP y Open Library</h3><dl>' +
      fila("Catálogo colectivo CCBIP", ccv.registros ? fmt(ccv.redes) + " " + plural(ccv.redes, "red", "redes") + " (" + esc(ccv.codigos.join(", ")) + ")" : '<span class="gris">sin registro</span>') +
      fila("Open Library", b.ol.via === "isbn" ? enlace(b.ol.url, "con ficha") + " · " + fmt(b.ol.ediciones) + " " + plural(b.ol.ediciones, "edición", "ediciones") : '<span class="gris">sin ficha</span>') +
      '</dl><p class="nota">El CCBIP va con retraso en los libros de 2026; por eso las bibliotecas públicas se han consultado red a red.</p></div></div>';
    h += '<div class="bloque" style="--c:var(--c-wp)"><h3><span class="punto"></span>Memoria enciclopédica · Wikipedia y Wikidata</h3><dl>';
    if (w.a_qid) {
      h += fila("Artículo del autor en español", w.a_es_url ? enlace(w.a_es_url, fmt(w.a_es_vistas) + " vistas (ene.-nov. 2026)") : '<span class="gris">no tiene</span>') +
        fila("En todas las lenguas", w.a_total != null ? fmt(w.a_total) + " vistas en " + fmt(w.a_idiomas) + " " + plural(w.a_idiomas, "lengua", "lenguas") : fmt(w.a_idiomas) + " " + plural(w.a_idiomas, "lengua", "lenguas")) +
        fila("Lenguas con más vistas", w.a_top && w.a_top.length ? w.a_top.slice(0, 4).map(function (x) { return esc(x[0]) + " " + corto(Number(x[1])); }).join(" · ") : "") +
        fila("Entidad de Wikidata del autor", enlace("https://www.wikidata.org/wiki/" + w.a_qid, w.a_qid)) +
        fila("País · año de nacimiento (Wikidata)", [esc(w.a_pais), esc(w.a_nacimiento)].filter(Boolean).join(" · "));
    } else h += fila("Artículo del autor", '<span class="gris">' + (w.a_via === "ambiguo" ? "varias personas con ese nombre" : "sin artículo con ese nombre exacto") + "</span>");
    if (w.o_qid) h += fila("Artículo de la obra", (w.o_idiomas ? enlace(w.o_url, fmt(w.o_vistas) + " vistas en " + w.o_idiomas + " " + plural(w.o_idiomas, "lengua", "lenguas")) : "entidad sin artículos") + (w.o_nombre ? '<br><small class="gris">' + esc(w.o_nombre) + "</small>" : ""));
    else h += fila("Artículo de la obra", '<span class="gris">no tiene</span>');
    h += "</dl></div>";
    var t = b.t10;
    h += '<div class="bloque" style="--c:var(--letral)"><h3><span class="punto"></span>El autor en Letralia TOP10 · ficción editada en España, 2001-2025</h3>';
    if (t.url) h += "<dl>" + fila("Perfil", enlace(t.url, esc(t.nombre) + " ↗")) + fila("Obras en el corpus", fmt(t.obras) + (t.anio_min ? ' <span class="gris">(' + t.anio_min + "-" + t.anio_max + ")</span>" : "")) + fila("Obras en el top 10 % de alguna plataforma", fmt(t.incluidas)) +
      fila("Índice h en GD · CCBIP · REBIUN", [t.gd_h, t.cc_h, t.rb_h].map(function (x) { return x == null ? "—" : x; }).join(" · ")) + "</dl>";
    else h += '<p class="nota">Sin perfil: Letralia TOP10 solo recoge autores con alguna obra de ficción en el 10 % superior entre 2001 y 2025.</p>';
    h += "</div></div>";

    /* control de confianza */
    var s = b.sello;
    h += '<h2 id="confianza">Confianza de las fuentes</h2><p>Qué se consultó para este libro, cómo se enlazó con él, qué devolvió y cuánta confianza merece. La regla de cada nivel está en <a href="metodo.html#confianza">Indicadores y fuentes</a>.</p>' +
      '<div class="sello"><div class="gran">' + s.con_dato + "<small> de " + s.consultadas + '</small></div><div><div class="barra-conf">' + ORDEN_CONF.map(function (k) { return s[k] ? '<i class="' + k + '" style="flex:' + s[k] + '" title="' + CONF[k] + ": " + s[k] + '"></i>' : ""; }).join("") + "</div>" +
      "<span>fuentes con dato: " + [s.alta ? s.alta + " de confianza alta" : "", s.media ? s.media + " media" : "", s.baja ? s.baja + " baja" : ""].filter(Boolean).join(", ") + "." + (s.sin_dato || s.no_consultable ? " " + [s.sin_dato ? s.sin_dato + " sin dato" : "", s.no_consultable ? s.no_consultable + " no consultable" : ""].filter(Boolean).join(" y ") + "." : "") + "</span></div></div>" +
      '<table class="fuentes"><thead><tr><th>Fuente</th><th>Cómo se enlaza con el libro</th><th>Resultado</th><th>Confianza</th><th>Consulta</th></tr></thead><tbody>' +
      b.fuentes.map(function (f) {
        return '<tr><td class="fu"><b>' + (f.url ? enlace(f.url, esc(f.fuente)) : esc(f.fuente)) + "</b><small>" + esc(f.que) + "</small></td><td>" + esc(f.enlace) + "</td><td>" + esc(f.resultado) + (f.nota ? "<small>" + esc(f.nota) + "</small>" : "") + '</td><td><span class="conf ' + f.conf + '">' + CONF[f.conf] + '</span></td><td class="fe">' + (f.fecha ? fecha(f.fecha) : "") + "</td></tr>";
      }).join("") + "</tbody></table>";

    h += '<h2 id="citar">Citar</h2><p class="cita">«' + esc(b.titulo) + "», de " + esc(b.autor) + ". En <i>Letralia TOP50 Babelia</i> (versión 0.2). Proyecto LETRAL-IA, Universidad de Granada. Datos del " + fecha(R.fecha_datos) + "." + (PUB ? " " + (PUB.doiWeb ? "https://doi.org/" + PUB.doiWeb : PUB.web + "libro.html?pos=" + b.pos) : "") + "</p>";
    var ant = L.filter(function (x) { return x.pos === pos - 1; })[0], sig = L.filter(function (x) { return x.pos === pos + 1; })[0];
    h += '<nav class="nav-fichas" aria-label="Otras fichas">' + (ant ? '<a href="libro.html?pos=' + ant.pos + '"><small>← n.º ' + ant.pos + "</small>" + esc(ant.titulo) + "</a>" : "<span></span>") + (sig ? '<a href="libro.html?pos=' + sig.pos + '" style="text-align:right"><small>n.º ' + sig.pos + " →</small>" + esc(sig.titulo) + "</a>" : "<span></span>") + "</nav>";
    main.innerHTML = h;
  }

  /* ---------- Babelia frente a los datos ---------- */
  function comparacion() {
    var primero = libro(C.primero_icq);
    var arriba = L.filter(function (b) { return b.icq.clase === "datos_arriba"; }).sort(function (a, b) { return b.icq.d - a.icq.d; });
    var abajo = L.filter(function (b) { return b.icq.clase === "critica_arriba"; }).sort(function (a, b) { return a.icq.d - b.icq.d; });
    var igual = L.filter(function (b) { return b.icq.clase === "coinciden"; }).sort(function (a, b) { return a.pos - b.pos; });
    var COLOR = { coinciden: "#000", datos_arriba: "var(--letral)", critica_arriba: "var(--c-pr)" };

    /* gráfico 1: puesto en Babelia frente a puesto por el índice */
    var W = 760, H = 560, m = { l: 56, r: 20, t: 20, b: 50 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
    function sx(v) { return m.l + (v - 1) / 49 * iw; } function sy(v) { return m.t + (v - 1) / 49 * ih; }
    var g1 = '<svg viewBox="0 0 ' + W + " " + H + '" class="graf" role="img" aria-label="Puesto en Babelia frente a puesto por el índice ICQ²A">';
    g1 += '<polygon points="' + [[1, 6], [45, 50], [50, 50], [50, 45], [6, 1], [1, 1]].map(function (pp) { return sx(pp[0]) + "," + sy(pp[1]); }).join(" ") + '" fill="#f1f1f1"/>';
    [1, 10, 20, 30, 40, 50].forEach(function (v) {
      g1 += '<line x1="' + sx(v) + '" y1="' + m.t + '" x2="' + sx(v) + '" y2="' + (m.t + ih) + '" stroke="#e4e4e4"/><line x1="' + m.l + '" y1="' + sy(v) + '" x2="' + (m.l + iw) + '" y2="' + sy(v) + '" stroke="#e4e4e4"/>' +
        '<text x="' + sx(v) + '" y="' + (m.t + ih + 18) + '" text-anchor="middle" class="eje">' + v + '</text><text x="' + (m.l - 10) + '" y="' + (sy(v) + 4) + '" text-anchor="end" class="eje">' + v + "</text>";
    });
    g1 += '<line x1="' + sx(1) + '" y1="' + sy(1) + '" x2="' + sx(50) + '" y2="' + sy(50) + '" stroke="#000" stroke-width="1"/>';
    g1 += '<text x="' + (m.l + iw / 2) + '" y="' + (H - 8) + '" text-anchor="middle" class="eje-t">Puesto en Babelia →</text><text transform="translate(16,' + (m.t + ih / 2) + ') rotate(-90)" text-anchor="middle" class="eje-t">← Puesto por datos (ICQ²A)</text>';
    g1 += '<text x="' + (sx(50) - 6) + '" y="' + (sy(1) + 14) + '" text-anchor="end" class="zona" fill="var(--letral)">los datos los ponen más arriba</text><text x="' + (sx(1) + 8) + '" y="' + (sy(50) - 8) + '" class="zona" fill="var(--c-pr)">la crítica los pone más arriba</text>';
    var rotular = {};
    arriba.slice(0, 5).concat(abajo.slice(0, 5)).concat([libro(1), primero]).forEach(function (b) { rotular[b.pos] = 1; });
    L.forEach(function (b) {
      var x = sx(b.pos), y = sy(b.icq.puesto);
      g1 += '<a href="libro.html?pos=' + b.pos + '"><circle cx="' + x + '" cy="' + y + '" r="5.5" fill="' + COLOR[b.icq.clase] + '" stroke="#fff" stroke-width="1.5"><title>' + esc(b.titulo) + " · Babelia " + b.pos + ".º · datos " + b.icq.puesto + ".º (" + signo(b.icq.d) + ")</title></circle></a>";
      if (rotular[b.pos]) { var izq = x > m.l + iw * 0.7; g1 += '<text x="' + (x + (izq ? -9 : 9)) + '" y="' + (y + 4) + '" text-anchor="' + (izq ? "end" : "start") + '" class="rot">' + esc(b.titulo.length > 26 ? b.titulo.slice(0, 24) + "…" : b.titulo) + "</text>"; }
    });
    g1 += "</svg>";

    /* gráfico 2: mapa QN × QL, como en el IFQ²A */
    var mxN = R.maximo.qn, mxL = R.maximo.ql;
    function qx(v) { return m.l + v / (mxN * 1.05) * iw; } function qy(v) { return m.t + ih - v / (mxL * 1.05) * ih; }
    var g2 = '<svg viewBox="0 0 ' + W + " " + H + '" class="graf" role="img" aria-label="Mapa de los 50 libros por dimensión cuantitativa y cualitativa">';
    [0, 20, 40, 60, 80, 100].forEach(function (v) {
      if (v <= mxN * 1.05) g2 += '<line x1="' + qx(v) + '" y1="' + m.t + '" x2="' + qx(v) + '" y2="' + (m.t + ih) + '" stroke="#ececec"/><text x="' + qx(v) + '" y="' + (m.t + ih + 18) + '" text-anchor="middle" class="eje">' + v + "</text>";
      if (v <= mxL * 1.05) g2 += '<line x1="' + m.l + '" y1="' + qy(v) + '" x2="' + (m.l + iw) + '" y2="' + qy(v) + '" stroke="#ececec"/><text x="' + (m.l - 10) + '" y="' + (qy(v) + 4) + '" text-anchor="end" class="eje">' + v + "</text>";
    });
    g2 += '<line x1="' + qx(C.qn_media) + '" y1="' + m.t + '" x2="' + qx(C.qn_media) + '" y2="' + (m.t + ih) + '" stroke="#000" stroke-dasharray="4 4"/><line x1="' + m.l + '" y1="' + qy(C.ql_media) + '" x2="' + (m.l + iw) + '" y2="' + qy(C.ql_media) + '" stroke="#000" stroke-dasharray="4 4"/>';
    g2 += '<text x="' + (m.l + iw / 2) + '" y="' + (H - 8) + '" text-anchor="middle" class="eje-t">QN · dimensión cuantitativa (volumen) →</text><text transform="translate(16,' + (m.t + ih / 2) + ') rotate(-90)" text-anchor="middle" class="eje-t">QL · dimensión cualitativa (intensidad) →</text>';
    g2 += '<text x="' + (m.l + iw - 6) + '" y="' + (m.t + 14) + '" text-anchor="end" class="zona">A · mucho volumen y mucha intensidad</text><text x="' + (m.l + iw - 6) + '" y="' + (m.t + ih - 8) + '" text-anchor="end" class="zona">B · mucho volumen, menos intensidad</text><text x="' + (m.l + 8) + '" y="' + (m.t + 14) + '" class="zona">C · poco volumen, mucha intensidad</text><text x="' + (m.l + 8) + '" y="' + (m.t + ih - 8) + '" class="zona">D · ni uno ni otra</text>';
    L.forEach(function (b) {
      var x = qx(b.v.qn), y = qy(b.v.ql), top = b.pos <= 10;
      g2 += '<a href="libro.html?pos=' + b.pos + '"><circle cx="' + x + '" cy="' + y + '" r="10" fill="' + (top ? "#000" : "#fff") + '" stroke="#000" stroke-width="1.2"><title>' + esc(b.titulo) + " · Babelia " + b.pos + ".º · QN " + dec(b.v.qn, 1) + " · QL " + dec(b.v.ql, 1) + " · ICQ²A " + b.icq.puesto + '.º</title></circle><text x="' + x + '" y="' + (y + 3.5) + '" text-anchor="middle" class="num-p" fill="' + (top ? "#fff" : "#000") + '">' + b.pos + "</text></a>";
    });
    g2 += "</svg>";

    function listaDif(arr, tope) {
      return '<ol class="difs">' + arr.slice(0, tope).map(function (b) {
        return '<li><a href="libro.html?pos=' + b.pos + '">' + esc(b.titulo) + '</a><span class="gris"> ' + esc(b.autor) + '</span><span class="pp">Babelia ' + b.pos + ".º · datos " + b.icq.puesto + ".º " + delta(b.icq.d) + (b.icq.firme ? "" : ' <small class="gris" title="El sentido de la diferencia cambia al quitar alguna medida">inestable</small>') + "</span></li>";
      }).join("") + "</ol>";
    }
    var V = C.variantes, NV = { sin_ajuste: "Sin sumar 1 ni regla de Laplace (la fórmula del artículo, tal cual)", aritmetica: "Media aritmética en lugar de geométrica", percentiles: "Las mismas seis medidas, agregadas por percentiles", sin_lib: "Sin librerías", sin_pre: "Sin prensa", sin_bib: "Sin bibliotecas", sin_ven: "Sin ventas", sin_ref: "Sin prensa de referencia", sin_tpr: "Sin tasa de préstamo" };
    var cb = R.corr_babelia, cd = R.corr_dim, Q = C.cuadrantes;
    function rhoFila(nombre, r, col) { var wv = Math.abs(r.rho) * 50; return "<tr><td>" + nombre + '</td><td><span class="rho" style="--c:' + (col || "var(--tinta)") + '"><i style="' + (r.rho >= 0 ? "left:50%" : "right:50%") + ";width:" + wv + '%"></i></span>' + rhoTxt(r.rho) + ns(r) + "</td></tr>"; }

    var respuesta = C.rho >= 0.8 ? "Casi." : C.rho >= 0.5 ? "Se parecen, pero no son el mismo orden." : C.rho >= C.umbral_rho ? "Solo a medias." : "No.";
    var h = '<p class="vers">Babelia frente a los datos</p><h1>¿Es igual la lista de los críticos que la que sale de los datos?</h1>' +
      '<p class="entrada"><b>' + respuesta + "</b> Si se ordenan los 50 libros por el índice sintético ICQ²A, que mide la atención recibida en librerías, listas de ventas, prensa y bibliotecas antes de publicarse la lista, la correlación de rangos con el orden de Babelia es ρ = " + rhoTxt(C.rho).replace("+", "") + ". " +
      C.top10 + " de los 10 primeros de Babelia están también entre los 10 primeros por datos, y " + C.top25 + " de los 25. " + (C.mismo_primero ? "El primero coincide: <a href=\"libro.html?pos=1\">" + esc(libro(1).titulo) + "</a>." : "El primero no coincide: Babelia pone <a href=\"libro.html?pos=1\">" + esc(libro(1).titulo) + "</a>, que por datos es el " + libro(1).icq.puesto + ".º; los datos ponen <a href=\"libro.html?pos=" + primero.pos + "\">" + esc(primero.titulo) + "</a>, que en Babelia es el " + primero.pos + ".º.") + "</p>" +
      '<div class="cifras-inicio">' +
      "<div><b>ρ " + rhoTxt(C.rho).replace("+", "") + '</b><div class="et">correlación de rangos</div><div class="sub">de Spearman; τ de Kendall, ' + rhoTxt(C.tau).replace("+", "") + ". Por debajo de " + dec(C.umbral_rho, 2) + " no se distinguiría del azar</div></div>" +
      "<div><b>" + C.top10 + ' de 10</b><div class="et">primeros en común</div><div class="sub">al azar se esperarían ' + dec(C.azar_top10, 0) + "; entre los 25 primeros, " + C.top25 + " (al azar, " + dec(C.azar_top25, 1) + ")</div></div>" +
      "<div><b>" + dec(C.dif_media, 1) + '</b><div class="et">puestos de diferencia media</div><div class="sub">al azar serían ' + dec(C.azar_dif_media, 1) + "; la mediana es " + dec(C.dif_mediana, 0) + "</div></div>" +
      "<div><b>" + C.clases.coinciden + '</b><div class="et">libros casi en el mismo sitio</div><div class="sub">a 5 puestos o menos; ' + C.clases.datos_arriba + " suben con los datos y " + C.clases.critica_arriba + " bajan</div></div>" +
      "</div>" +
      '<nav class="indice"><a href="#uno">Puesto a puesto</a><a href="#difs">Dónde difieren</a><a href="#mapa">Volumen e intensidad</a><a href="#robustez">¿Aguanta el resultado?</a><a href="#lectura">Cómo leerlo</a></nav>' +
      '<h2 id="uno">Puesto a puesto</h2><p>Cada punto es un libro. Sobre la diagonal, Babelia y los datos coinciden; la franja gris abarca 5 puestos a cada lado. Por encima de la diagonal, los datos ponen el libro más arriba que la crítica; por debajo, más abajo. Cada punto lleva a su ficha.</p>' +
      '<div class="graf-caja">' + g1 + "</div>" +
      '<div class="leyenda"><span><span class="punto" style="--c:#000"></span> coinciden (' + C.clases.coinciden + ')</span><span><span class="punto" style="--c:var(--letral)"></span> los datos lo ponen más arriba (' + C.clases.datos_arriba + ')</span><span><span class="punto" style="--c:var(--c-pr)"></span> la crítica lo pone más arriba (' + C.clases.critica_arriba + ")</span></div>" +
      '<h2 id="difs">Dónde difieren</h2><div class="dos"><div><h3>Los datos los ponen más arriba</h3><p class="gris" style="font-size:0.9rem">Libros con más presencia en librerías, ventas, prensa y bibliotecas de la que sugiere su puesto en la lista.</p>' + listaDif(arriba, 10) + "</div>" +
      '<div><h3>La crítica los pone más arriba</h3><p class="gris" style="font-size:0.9rem">Libros que los críticos destacan y que, hasta la víspera de la lista, habían circulado menos.</p>' + listaDif(abajo, 10) + "</div></div>" +
      "<h3>Casi en el mismo sitio</h3>" + '<p class="en-linea">' + igual.map(function (b) { return '<a href="libro.html?pos=' + b.pos + '">' + esc(b.titulo) + '</a> <span class="gris">(' + b.pos + ".º y " + b.icq.puesto + ".º)</span>"; }).join(" · ") + "</p>" +
      '<p class="gris" style="font-size:0.88rem">Las traducciones quedan de media ' + dec(Math.abs(C.por_tipo.traducciones.d_medio), 1) + " puestos " + (C.por_tipo.traducciones.d_medio < 0 ? "más abajo" : "más arriba") + " por datos que en Babelia (" + C.por_tipo.traducciones.n + " libros); los libros sin traductor, " + dec(Math.abs(C.por_tipo.originales.d_medio), 1) + " puestos " + (C.por_tipo.originales.d_medio < 0 ? "más abajo" : "más arriba") + " (" + C.por_tipo.originales.n + "). Las medidas son de España: una traducción puede tener fuera una atención que aquí no se ve.</p>" +
      '<h2 id="mapa">Volumen e intensidad</h2><p>El ICQ²A es el producto de dos dimensiones, como el IFQ²A-index del que procede. La cuantitativa (QN) mide cuánta atención ha acumulado el libro; la cualitativa (QL), con qué intensidad, con independencia del volumen. Las líneas de puntos son las medias. El número de cada punto es el puesto en Babelia; en negro, sus diez primeros.</p>' +
      '<div class="graf-caja">' + g2 + "</div>" +
      '<table class="plana" style="max-width:48rem"><thead><tr><th>Cuadrante</th><th class="d">Libros</th><th class="d">Puesto medio en Babelia</th></tr></thead><tbody>' +
      [["A", "Mucho volumen y mucha intensidad"], ["B", "Mucho volumen, menos intensidad"], ["C", "Poco volumen, mucha intensidad"], ["D", "Ni uno ni otra"]].map(function (q) { return "<tr><td><b>" + q[0] + "</b> · " + q[1] + '</td><td class="d">' + Q[q[0]].n + '</td><td class="d">' + (Q[q[0]].n ? dec(Q[q[0]].bab_medio, 1) : "—") + "</td></tr>"; }).join("") + "</tbody></table>" +
      '<h2 id="robustez">¿Aguanta el resultado?</h2><p>Un índice sintético depende de decisiones: qué medidas entran y cómo se combinan. Para saber cuánto pesan, el índice se ha recalculado de nueve maneras distintas. Si el resultado cambiara mucho de una a otra, no habría que fiarse de él.</p>' +
      '<table class="plana"><thead><tr><th>Variante</th><th class="d">ρ con Babelia</th><th class="d">ρ con el ICQ²A</th><th class="d">Diez primeros en común con el ICQ²A</th></tr></thead><tbody>' +
      '<tr class="total"><td>ICQ²A, tal como se publica</td><td class="d">' + rhoTxt(C.rho) + '</td><td class="d">—</td><td class="d">—</td></tr>' +
      ["sin_ajuste", "aritmetica", "percentiles", "sin_lib", "sin_pre", "sin_bib", "sin_ven", "sin_ref", "sin_tpr"].map(function (k) { return "<tr><td>" + NV[k] + '</td><td class="d">' + rhoTxt(V[k].rho_bab) + '</td><td class="d">' + rhoTxt(V[k].rho_icq) + '</td><td class="d">' + V[k].top10 + " de 10</td></tr>"; }).join("") +
      '<tr><td>Solo la dimensión cuantitativa (QN)</td><td class="d">' + rhoTxt(C.solo_qn_rho) + '</td><td class="d">—</td><td class="d">—</td></tr><tr><td>Solo la dimensión cualitativa (QL)</td><td class="d">' + rhoTxt(C.solo_ql_rho) + '</td><td class="d">—</td><td class="d">—</td></tr></tbody></table>' +
      '<p style="margin-top:0.8rem">En cada ficha se da la horquilla de puestos del libro al quitar una a una las seis medidas. De las ' + (C.clases.datos_arriba + C.clases.critica_arriba) + " diferencias con Babelia, " + (C.firmes.datos_arriba + C.firmes.critica_arriba) + " mantienen su sentido en todas esas variantes; las demás están marcadas como inestables.</p>" +
      '<div class="dos"><div><h3>Babelia y cada medida</h3><table class="plana"><thead><tr><th>Puesto en Babelia y…</th><th>ρ</th></tr></thead><tbody>' +
      rhoFila("<b>ICQ²A</b>", cb.icq, "var(--letral)") + rhoFila("QN · volumen", cb.qn) + rhoFila("QL · intensidad", cb.ql) +
      rhoFila('<span class="punto" style="--c:var(--c-lib)"></span> Librerías', cb.lib, "var(--c-lib)") + rhoFila('<span class="punto" style="--c:var(--c-pr)"></span> Prensa', cb.pre, "var(--c-pr)") + rhoFila('<span class="punto" style="--c:var(--c-cc)"></span> Bibliotecas', cb.bib, "var(--c-cc)") +
      rhoFila('<span class="punto" style="--c:var(--c-lib)"></span> Ventas (% semanas)', cb.pven, "var(--c-lib)") + rhoFila('<span class="punto" style="--c:var(--c-pr)"></span> Prensa de referencia (%)', cb.ref, "var(--c-pr)") + rhoFila('<span class="punto" style="--c:var(--c-cc)"></span> Tasa de préstamo', cb.tpr, "var(--c-cc)") +
      '</tbody></table></div><div><h3>Fuera del índice</h3><table class="plana"><thead><tr><th>Puesto en Babelia y…</th><th>ρ</th></tr></thead><tbody>' +
      rhoFila("Semanas en las listas de ventas", cb.ven, "var(--c-lib)") + rhoFila("Ejemplares en bibliotecas públicas", cb.bpe, "var(--c-cc)") + rhoFila("Ejemplares prestados", cb.bpp, "var(--c-cc)") + rhoFila("Centros REBIUN (" + cb.rb.n + " libros)", cb.rb, "var(--c-rb)") + rhoFila("Vistas del autor en Wikipedia (" + cb.wp.n + " libros)", cb.wp, "var(--c-wp)") +
      '</tbody></table><h3>Las dos dimensiones entre sí</h3><table class="plana"><tbody>' + rhoFila("QN y QL", cd.qn_ql) + '</tbody></table><p class="gris" style="font-size:0.86rem">En el artículo del IFQ²A las dos dimensiones eran independientes. ' + (Math.abs(cd.qn_ql.rho) < 0.28 ? "Aquí también lo son." : "Aquí no lo son del todo: los libros con más volumen tienden a tener también más intensidad.") + "</p></div></div>" +
      '<p class="gris" style="font-size:0.88rem">ρ: correlación de rangos de Spearman; con signo positivo, un mejor puesto en Babelia va con un valor más alto. n. s.: no se distingue del azar con ese número de libros (umbral aproximado, 1,96 / √(n − 1)).</p>' +
      '<h2 id="lectura">Cómo leerlo</h2><ul class="plano">' +
      "<li><b>No dice quién tiene razón.</b> La lista de Babelia es un juicio de valor de un jurado; el índice mide circulación y atención. Que difieran es lo esperable: un libro puede ser muy bueno y circular poco, y al revés.</li>" +
      "<li><b>Mide lo ocurrido antes de la lista.</b> La prensa se cuenta hasta el 11 de diciembre y sin El País, las ventas hasta la lista del 11 de diciembre, y librerías y bibliotecas se consultaron al día siguiente de publicarse. El efecto de salir en la lista no está recogido.</li>" +
      "<li><b>Los 50 ya son una selección.</b> Están escogidos entre todo lo publicado en el año: dentro de un grupo así las diferencias de puesto son pequeñas y cualquier medida las separa con más dificultad.</li>" +
      "<li><b>El tiempo cuenta.</b> Un libro de febrero ha tenido diez meses para llegar a bibliotecas y periódicos; uno de noviembre, uno. Las tres medidas de intensidad corrigen parte de ese efecto; las de volumen, no.</li>" +
      '<li><b>Es una versión beta.</b> La definición del índice, sus adaptaciones y sus límites están en <a href="metodo.html#icq">Indicadores y fuentes</a>.</li></ul>';
    main.innerHTML = h;
  }

  /* ---------- indicadores y fuentes ---------- */
  function metodo() {
    var c = R.cobertura, cf = R.confianza, A = window.TOP50_AUDITORIA;
    var totalConf = ORDEN_CONF.reduce(function (a, k) { return a + cf[k]; }, 0);
    var fechas = L.map(function (b) { return b.fecha; }).filter(Boolean).sort();
    function ind(k, pl, titulo, texto, filas, pend) {
      return '<div class="ind' + (pend ? " pend" : "") + '" style="--c:' + DIM[k].c + '"><div class="pl">' + pl + "</div><h3>" + titulo + "</h3><p>" + texto + "</p><dl>" + filas.map(function (f) { return "<div><dt>" + f[0] + "</dt><dd>" + f[1] + "</dd></div>"; }).join("") + "</dl></div>";
    }
    var ej = libro(C.primero_icq), ejp = ej.prop;
    var redes = Object.keys(R.redes).map(function (k) { return R.redes[k]; });
    var h = '<p class="vers">Indicadores y fuentes</p><h1>Qué se mide, de dónde sale y cuánto se puede confiar</h1>' +
      '<p class="entrada">La lista de Babelia es una medida de consagración crítica: un jurado de expertos ordena cincuenta libros. Letralia TOP50 Babelia la deja como está y pone a su lado otras medidas de atención, cada una con su fuente, su fecha y su nivel de confianza, y un índice sintético que las resume.</p>' +
      '<nav class="indice"><a href="#proceso">Del listado a la ficha</a><a href="#icq">El índice ICQ²A</a><a href="#indicadores">Las seis medidas</a><a href="#otras">Otras medidas</a><a href="#fuentes">Fuentes y cobertura</a><a href="#confianza">Confianza</a><a href="#auditoria">Auditoría</a><a href="#limites">Límites</a><a href="#descargas">Descargas</a></nav>' +
      '<h2 id="proceso">Del listado a la ficha</h2><div class="pasos">' +
      "<div><b>1. La lista</b>Los 50 títulos y su puesto se leen del gráfico que publicó Babelia el 12 de diciembre de 2026. La lectura la hizo una IA dos veces y por separado.</div>" +
      "<div><b>2. La edición</b>Cada título se identifica en Todostuslibros por título y autor exactos; de ahí sale el ISBN, que se contrasta con el registro oficial.</div>" +
      "<div><b>3. Las fuentes</b>Con el ISBN o con el nombre exacto se consulta cada fuente. Cada respuesta se guarda tal como llegó, con su dirección y su hora.</div>" +
      "<div><b>4. Los indicadores</b>Valor, puesto entre los 50 y tramo; después, el índice sintético y su comparación con Babelia.</div>" +
      "<div><b>5. La auditoría</b>Cada dato se contrasta con otra fuente o se recalcula por otro camino, y cada ficha dice cuánta confianza merece cada fuente.</div></div>" +

      '<h2 id="icq">El índice sintético ICQ²A</h2>' +
      '<div class="dos-col"><div><p>El ICQ²A (Índice Cultumétrico Cuantitativo-Cualitativo) adapta a los libros el <b>IFQ²A-index</b>, un índice bidimensional pensado para ordenar universidades por campos científicos (Torres-Salinas, Moreno-Torres, Delgado-López-Cózar y Herrera, 2011). Aquel combinaba tres indicadores de producción bruta y tres de calidad relativa; este combina tres medidas de volumen de atención y tres de intensidad.</p>' +
      "<p>El procedimiento es el del artículo, paso a paso:</p><ol class=\"plano\">" +
      "<li><b>Seis medidas no restrictivas.</b> Solo entran medidas que tienen dato para los 50 libros, como pedía el artículo; por eso quedan fuera Wikipedia, REBIUN por separado y Goodreads. Además, son independientes de la lista: no cuentan las piezas de El País ni nada posterior al 11 de diciembre.</li>" +
      "<li><b>Normalización por el máximo.</b> Cada medida se divide por el valor más alto de los 50, de modo que va de 0 a 1.</li>" +
      "<li><b>Dos dimensiones.</b> La cuantitativa, QN, es la raíz cúbica del producto de las tres medidas de volumen; la cualitativa, QL, la raíz cúbica del producto de las tres de intensidad.</li>" +
      "<li><b>El índice.</b> ICQ²A = QN × QL. Se presenta de 0 a 100.</li></ol>" +
      '<p class="formula">QN = ∛(librerías · prensa · bibliotecas)<br>QL = ∛(ventas · prensa de referencia · tasa de préstamo)<br><b>ICQ²A = QN × QL</b></p>' +
      "<p>Cada ámbito aporta una medida a cada dimensión. El mercado: las librerías que tienen el libro (cuánto) y la parte de sus semanas que ha estado entre los más vendidos (con qué intensidad). Los medios: las piezas de prensa y la parte publicada en medios de referencia. Las bibliotecas: las que lo tienen y la parte de sus ejemplares que está prestada.</p>" +
      "<h3>Dos adaptaciones</h3><p>En las universidades ningún indicador vale cero y las proporciones se calculan sobre miles de artículos. En los libros, no: hay recuentos nulos, que anularían todo el producto, y proporciones sobre muy pocos casos. Por eso:</p><ul class=\"plano\">" +
      "<li>a los tres recuentos se les suma 1 antes de normalizar;</li>" +
      "<li>las tres proporciones se estiman con la regla de sucesión de Laplace, (k + 1) / (n + 2): un libro con una sola pieza de prensa, publicada en un medio de referencia, no tiene un 100 % sino un 67 %.</li></ul>" +
      '<p>El índice se ha recalculado también sin esas dos adaptaciones y de otras ocho maneras; los resultados están en <a href="comparacion.html#robustez">Babelia frente a los datos</a>.</p>' +
      '<p class="cita">Torres-Salinas, D., Moreno-Torres, J. G., Delgado-López-Cózar, E. y Herrera, F. (2011). A methodology for Institution-Field ranking based on a bidimensional analysis: the IFQ²A index. <i>Scientometrics</i>, 88(3), 771-786. <a href="https://doi.org/10.1007/s11192-011-0418-6" target="_blank" rel="noopener">https://doi.org/10.1007/s11192-011-0418-6</a></p></div>' +
      '<aside><div class="bloque" style="--c:var(--letral)"><h3>Un ejemplo: ' + esc(ej.titulo) + "</h3><dl>" +
      fila("Librerías", fmt(ej.v.lib) + " → " + dec(ej.icq.norm.lib, 2)) + fila("Piezas de prensa", fmt(ej.v.pre) + " → " + dec(ej.icq.norm.pre, 2)) + fila("Bibliotecas", fmt(ej.v.bib) + " → " + dec(ej.icq.norm.bib, 2)) +
      fila("<b>QN</b>", "<b>" + dec(ej.v.qn, 1) + "</b>") +
      fila("Semanas en ventas", ejp.ven.k + " de " + ejp.ven.n + " → " + dec(ej.icq.norm.ven, 2)) + fila("Prensa de referencia", ejp.ref.k + " de " + ejp.ref.n + " → " + dec(ej.icq.norm.ref, 2)) + fila("Ejemplares prestados", fmt(ejp.tpr.k) + " de " + fmt(ejp.tpr.n) + " → " + dec(ej.icq.norm.tpr, 2)) +
      fila("<b>QL</b>", "<b>" + dec(ej.v.ql, 1) + "</b>") + fila("<b>ICQ²A</b>", "<b>" + dec(ej.icq.valor, 1) + "</b> · n.º " + ej.icq.puesto) +
      '</dl><p class="nota">A la derecha de cada flecha, el valor normalizado por el máximo de los 50. Es el primer libro por el índice; en Babelia es el n.º ' + ej.pos + ".</p></div>" +
      '<div class="bloque"><h3>Del IFQ²A al ICQ²A</h3><dl>' + fila("QNIF (cuantitativa)", "QN") + fila("Documentos", "Librerías") + fila("Citas", "Piezas de prensa") + fila("Índice h", "Bibliotecas") + fila("QLIF (cualitativa)", "QL") + fila("% en revistas Q1", "% en prensa de referencia") + fila("Citas por documento", "Préstamos por ejemplar") + fila("% muy citados", "% de semanas en ventas") + "</dl></div></aside></div>" +

      '<h2 id="indicadores">Las seis medidas del índice</h2><div class="fichas-ind">' +
      ind("lib", "QN · Mercado · Todostuslibros", "Librerías con el libro", "Librerías que dan el libro como disponible en Todostuslibros, la base de CEGAL, el día de la consulta. Es la cifra de la ficha del libro, la que la web presenta como «Disponible en N librerías».", [["Libros con dato", "50 de 50"], ["Mediana", fmt(R.mediana.lib)], ["Máximo", fmt(R.maximo.lib)]]) +
      ind("pre", "QN · Medios · Google Noticias", "Piezas de prensa", "Piezas que Google Noticias devuelve al buscar el título y el autor entre comillas y que nombran a uno de los dos en el titular. No cuentan las de El País ni las publicadas desde el 12 de diciembre.", [["Libros con dato", "50 de 50"], ["Mediana", fmt(R.mediana.pre)], ["Máximo", fmt(R.maximo.pre)], ["Piezas contadas", fmt(R.prensa_ind) + " de " + fmt(R.prensa_titular)]]) +
      ind("bib", "QN · Bibliotecas · catálogos", "Bibliotecas con el libro", "Bibliotecas públicas con algún ejemplar en ocho redes autonómicas, más centros universitarios y de investigación de REBIUN. Todas se enlazan por el ISBN de la edición.", [["Libros con dato", "50 de 50"], ["Mediana", fmt(R.mediana.bib)], ["Máximo", fmt(R.maximo.bib)]]) +
      ind("ven", "QL · Mercado · El Cultural", "Semanas entre los más vendidos", "Parte de las semanas que el libro lleva publicado que ha pasado en alguna de las listas semanales de más vendidos de El Cultural (ficción, no ficción, poesía, cómic). Se leyeron las " + R.ventas_listas + " listas de 2026.", [["Libros que han entrado", R.ventas_con_semanas + " de 50"], ["Máximo", pct(R.max_prop.ven)]]) +
      ind("ref", "QL · Medios · Google Noticias", "Prensa de referencia", "Parte de sus piezas de prensa publicada en un panel fijo de 11 medios: El Mundo, ABC, La Vanguardia, El Periódico, La Razón, El Español (El Cultural), elDiario.es, El Confidencial, RTVE, Cadena SER y Zenda.", [["Libros con dato", "50 de 50"], ["Máximo", pct(R.max_prop.ref)]]) +
      ind("tpr", "QL · Bibliotecas · catálogos", "Tasa de préstamo", "Parte de sus ejemplares en bibliotecas públicas que estaba prestada el día de la consulta. Es el uso real de lo que las bibliotecas han comprado.", [["Libros con dato", "50 de 50"], ["Ejemplares vistos", fmt(R.suma.bpe)], ["Prestados ese día", fmt(R.suma.bpp)], ["Máximo", pct(R.max_prop.tpr)]]) +
      "</div>" +
      "<h3>Indicadores derivados</h3><ul class=\"plano\">" +
      "<li><b>Puesto</b>: orden descendente entre los libros con dato en esa medida; los empates comparten puesto.</li>" +
      "<li><b>Tramo</b>: podio (1 a 3), diez primeros (4 a 10), mitad alta (11 a 25) y mitad baja (del 26 en adelante). Es la escalera del retrato de cada ficha.</li>" +
      "<li><b>En cabeza</b>: en cuántas de las seis medidas del índice el libro está entre los diez primeros. Es la transversalidad de Letralia TOP10.</li>" +
      "<li><b>Diferencia con Babelia</b>: puesto en Babelia menos puesto por el índice. Con 5 puestos o menos de diferencia se considera que coinciden.</li>" +
      "<li><b>Sin normalizar por tema</b>: en Letralia TOP10 cada obra se compara con las de su tema y su periodo. Para libros de 2026 no hay todavía conjunto de referencia, así que aquí cada libro se compara solo con los otros 49.</li></ul>" +

      '<h2 id="otras">Otras medidas, fuera del índice</h2><p>Se enseñan en el ranking («Plataformas») y en cada ficha, pero no entran en el índice porque no tienen dato para los 50 libros o porque miden al autor y no al libro.</p><div class="fichas-ind">' +
      ind("rb", "REBIUN", "Centros universitarios", "Bibliotecas universitarias y de investigación con algún ejemplar. Es el indicador de presencia universitaria de Letralia TOP10. En el índice va sumado a las bibliotecas públicas.", [["Libros con dato", c.rb + " de 50"], ["Mediana", fmt(R.mediana.rb)], ["Máximo", fmt(R.maximo.rb)]]) +
      ind("wp", "Wikipedia", "Vistas del autor", "Vistas de usuarios, de enero a noviembre de 2026, del artículo del autor en Wikipedia en español; en la ficha, también en todas las lenguas. Mide al autor, no al libro.", [["Autores con artículo en español", c.wa_es + " de 50"], ["Mediana", fmt(R.mediana.wp)], ["Obras con artículo propio", c.wo + " de 50"]]) +
      ind("sem", "El Cultural y Todostuslibros", "Ventas, en bruto", "Semanas en las listas de El Cultural, mejor puesto y categoría; además, puesto en los 100 más vendidos de las librerías la semana del " + esc(R.ventas_top100_semana) + ".", [["Con semanas en lista", R.ventas_con_semanas + " de 50"], ["En los 100 de las librerías", R.ventas_top100 + " de 50"]]) +
      ind("gd", "Goodreads", "Lectura social", "El indicador de lectura social de Letralia TOP10. Goodreads activó tres veces su control anti-bots ante las consultas automáticas y no se ha esquivado: solo hay dato de " + c.gd + " libros.", [["Libros con dato", c.gd + " de 50"], ["Puesto", "no se calcula"]], true) +
      "</div>" +
      '<table class="plana" style="margin-top:1.2rem;max-width:52rem"><thead><tr><th>Red de bibliotecas públicas</th><th class="d">Libros con registro</th><th class="d">Ejemplares</th><th class="d">Prestados</th></tr></thead><tbody>' +
      redes.map(function (x) { return "<tr><td>" + esc(x.nombre) + '</td><td class="d">' + x.con_registro + ' de 50</td><td class="d">' + (x.lee ? fmt(x.ejemplares) : '<span class="gris">no legibles</span>') + '</td><td class="d">' + (x.lee ? fmt(x.prestados) : "") + "</td></tr>"; }).join("") + "</tbody></table>" +

      '<h2 id="fuentes">Fuentes y cobertura</h2><table class="plana"><thead><tr><th>Fuente</th><th>Qué aporta</th><th>Cómo se enlaza</th><th class="d">Libros con dato</th><th>Uso</th></tr></thead><tbody>' +
      [["Babelia (El País)", "Puesto en la lista", "Lectura del gráfico publicado, dos veces", "50", "punto de partida"],
       ["Todostuslibros (CEGAL)", "ISBN, editorial, fecha, traductor; librerías con el libro; los 100 más vendidos", "Título y autor exactos; ficha por ISBN", c.ttl, "índice"],
       ["Registro oficial del ISBN", "Título, editorial, año, lengua de origen", "ISBN", c.of, "auditoría"],
       ["El Cultural: más vendidos", "Semanas en lista, puesto, categoría", "Título y autor exactos en cada lista semanal", c.ec + " con semanas (50 observados)", "índice"],
       ["Google Noticias (RSS)", "Piezas de prensa, medios y fechas", "Consulta de texto con título y autor entre comillas", c.pr, "índice"],
       ["Catálogos de 9 redes de bibliotecas públicas", "Ejemplares, bibliotecas y ejemplares prestados", "ISBN en el catálogo de cada red", c.bp, "índice"],
       ["REBIUN", "Centros con ejemplar", "ISBN; si no, título y autor con registro único de 2025-2026", c.rb, "índice (sumado)"],
       ["Wikipedia y Wikidata (autor)", "Vistas de 2026 en español y en todas las lenguas, país, año de nacimiento", "Artículo con el nombre exacto y ocupación compatible", c.wa + " (" + c.wa_es + " con artículo en español)", "ficha"],
       ["Wikipedia y Wikidata (obra)", "Vistas de 2026 en todas las lenguas", "Obra de ese autor en Wikidata con el mismo título", c.wo, "ficha"],
       ["Goodreads", "Valoraciones, media, reseñas, estrellas", "ISBN o título y autor", c.gd, "ficha"],
       ["CCBIP", "Catálogo colectivo de bibliotecas públicas", "Título y autor; ISBN en el registro", c.cc, "ficha (con retraso)"],
       ["Open Library", "Ficha, ediciones enlazadas, lectores", "ISBN", c.ol, "ficha"],
       ["Búsqueda web asistida por IA", "Reseñas, entrevistas, otras listas y premios, con juicio y resumen", "Título y autor; cada enlace se comprueba después", c.ia, "ficha (muestra)"],
       ["Letralia TOP10", "Trayectoria del autor en la ficción de 2001-2025", "Identificador de Wikidata o nombre exacto", c.t10, "ficha (contexto)"]
      ].map(function (f) { return "<tr><td><b>" + f[0] + "</b></td><td>" + f[1] + "</td><td>" + f[2] + '</td><td class="d">' + f[3] + "</td><td>" + f[4] + "</td></tr>"; }).join("") + "</tbody></table>" +
      '<p style="margin-top:0.8rem">La búsqueda asistida localizó ' + R.resenas + " piezas (" + R.resenas_criticas + " reseñas, de las que " + R.resenas_valoradas + " llevan juicio: " + R.resenas_positivas + " positivas, " + R.resenas_mixtas + " mixtas y " + R.resenas_negativas + " negativas), " + R.listas + " apariciones en otras listas y " + R.premios + " premios. De esos " + R.enlaces + " enlaces, " + R.enlaces_comprobados + " responden y nombran el libro. Usó " + R.busquedas_ia + " consultas, hasta agotar el tope del buscador.</p>" +

      '<h2 id="confianza">Niveles de confianza</h2><p>Cada ficha termina con una tabla de las ' + R.fuentes_por_libro + " fuentes consultadas. El nivel no juzga a la fuente, sino el enlace entre el dato y el libro.</p>" +
      '<table class="plana" style="max-width:56rem"><thead><tr><th>Nivel</th><th>Cuándo se asigna</th><th class="d">Casos</th></tr></thead><tbody>' +
      [["alta", "El dato se enlaza con un identificador exacto (ISBN o Wikidata), o con título y autor exactos en un catálogo o en una lista publicada, y la respuesta de la fuente está archivada. Un cero observado (no aparece en ninguna de las listas leídas) también es un dato de confianza alta."],
       ["media", "El enlace depende de un nombre o de una consulta de texto (Google Noticias, búsqueda por título y autor), o el dato lo leyó una IA y solo se comprobó que el enlace responde y nombra el libro."],
       ["baja", "Coincidencia dudosa que se descarta, o enlaces que en su mayoría no se pudieron comprobar."],
       ["sin_dato", "La fuente se consultó y no devolvió nada para el libro. No se convierte en cero."],
       ["no_consultable", "La fuente no dejó consultarse de forma automática y no se ha forzado."]
      ].map(function (f) { return '<tr><td><span class="conf ' + f[0] + '">' + CONF[f[0]] + "</span></td><td>" + f[1] + '</td><td class="d">' + fmt(cf[f[0]]) + " <small>(" + dec(100 * cf[f[0]] / totalConf, 0) + " %)</small></td></tr>"; }).join("") + "</tbody></table>" +
      '<p class="gris" style="font-size:0.88rem">' + fmt(totalConf) + " consultas en total: " + (totalConf / R.libros) + " fuentes por cada uno de los " + R.libros + " libros.</p>";

    /* auditoría */
    h += '<h2 id="auditoria">Auditoría de los datos</h2>';
    if (A) {
      var ar = A.resumen, bloque = "";
      h += "<p>Cada dato se ha contrastado con una segunda fuente, con la respuesta archivada o con un recálculo independiente. Son " + ar.comprobaciones + " comprobaciones: " + ar.correctas + " cuadran en todos sus casos, " + ar.con_diferencias + " tienen alguna diferencia, que se detalla, y " + ar.informativas + " son informativas. En las que tienen resultado cuadran " + fmt(ar.casos_ok) + " de " + fmt(ar.casos) + " casos.</p>" +
        '<table class="plana aud"><thead><tr><th>N.º</th><th>Comprobación</th><th class="d">Casos</th><th class="d">Cuadran</th><th>Resultado</th></tr></thead><tbody>';
      A.pruebas.forEach(function (a) {
        if (a.bloque !== bloque) { bloque = a.bloque; h += '<tr class="grupo"><td colspan="5">' + esc(bloque) + "</td></tr>"; }
        h += "<tr><td>" + a.id + "</td><td>" + esc(a.que) + (a.nota ? "<small> " + esc(a.nota) + "</small>" : "") + (a.detalle.length ? '<details class="mas"><summary>' + a.detalle.length + " " + plural(a.detalle.length, "caso", "casos") + ", uno a uno</summary><ul class=\"plano\">" + a.detalle.map(function (d) { return "<li>" + esc(d) + "</li>"; }).join("") + "</ul></details>" : "") +
          '</td><td class="d">' + fmt(a.comprobados) + '</td><td class="d">' + fmt(a.correctos) + '</td><td><span class="conf ' + (a.estado === "correcto" ? "alta" : a.estado === "informativo" ? "sin_dato" : "media") + '">' + a.estado + "</span></td></tr>";
      });
      h += "</tbody></table>";
    } else h += '<p class="nc">La auditoría no está cargada.</p>';

    h += '<h2 id="limites">Límites</h2><div class="limites">' +
      "<div><b>Un índice sintético simplifica.</b> El ICQ²A resume seis medidas en una cifra. Letralia TOP10 evita las notas globales; aquí se usa una porque el encargo es contrastar dos órdenes. Hay que leerlo siempre junto a sus dos dimensiones y a su horquilla.</div>" +
      "<div><b>Goodreads no se pudo consultar.</b> El 13 de diciembre activó tres veces su control anti-bots: a las 13:33, ante una tanda rápida; a las 14:36, tras dieciséis peticiones a una cada 20 segundos, y a las 15:08, a la tercera petición. No se ha esquivado. Hay dato de " + c.gd + " libros; el resto se puede incorporar con un fichero del equipo.</div>" +
      "<div><b>Faltan redes de bibliotecas.</b> Se consultaron nueve redes autonómicas. Las demás (Cataluña, Comunidad Valenciana, País Vasco, Murcia, Extremadura, Canarias, Baleares, La Rioja, Ceuta y Melilla) quedaron fuera: unas no respondieron a una petición normal y otras usan programas para los que no se preparó la consulta. En Castilla-La Mancha se sabe si hay registro, pero no cuántos ejemplares. Las cifras de bibliotecas son un mínimo y no representan a toda España.</div>" +
      "<div><b>Solo la edición española identificada.</b> Las bibliotecas y las librerías se consultan por el ISBN de una edición. Los ejemplares en catalán, euskera o gallego, los audiolibros y las ediciones de bolsillo no se suman.</div>" +
      "<div><b>Tiempo publicado.</b> Los libros salieron entre " + mesLargo(fechas[0]) + " y " + mesLargo(fechas[fechas.length - 1]) + ". Las medidas de volumen favorecen a los más antiguos. Y con muy pocas semanas en el mercado, la regla de Laplace da a un libro que no ha entrado en las listas de ventas una proporción algo mayor que a uno antiguo que tampoco ha entrado.</div>" +
      "<div><b>El panel de prensa es una elección.</b> Sus 11 medios se escogieron a la vista de los más frecuentes en el conjunto de los 50 libros; otro panel daría otras proporciones. Además tiene techo. Un libro con una cobertura muy amplia suma muchas piezas de medios locales y su proporción en el panel baja. Es el mismo efecto del porcentaje en revistas de primer cuartil del índice original.</div>" +
      "<div><b>Google Noticias es un buscador.</b> Devuelve como máximo 100 piezas, decide qué es noticia y qué medios indexa. Por eso se cuentan solo las que nombran el libro o al autor en el titular; los titulares no se han leído uno a uno.</div>" +
      "<div><b>Dos cifras de librerías.</b> Todostuslibros da una cifra en la ficha del libro y otra, más baja, en sus listados, y avisa de que la disponibilidad es orientativa. Se usa la de la ficha; el orden de los libros casi no cambia con la otra.</div>" +
      "<div><b>Las listas de ventas son de un medio.</b> Las de El Cultural recogen 20 títulos por categoría y semana, y no publican cifras de ejemplares. Estar en lista no dice cuánto se ha vendido.</div>" +
      "<div><b>Las reseñas localizadas son una muestra.</b> La búsqueda asistida agotó el tope de consultas y no alcanza varios diarios. Sirve para leer cada libro, no para compararlos, y no entra en el índice. El juicio (positiva, mixta, negativa) lo asignó una IA.</div>" +
      "<div><b>La lista se leyó de un gráfico.</b> El artículo original de El País no se ha consultado. Dos lecturas del gráfico, hechas por separado con IA, coinciden en los 50 títulos; doce puestos están además contrastados con una segunda fuente.</div>" +
      "<div><b>Sin comparación fuera de la lista.</b> No se sabe cómo quedan estos 50 frente al resto de lo publicado en 2026. Una cifra baja aquí puede ser alta en el conjunto de la edición.</div>" +
      "</div>" +
      '<h2 id="descargas">Descargas</h2><p>Los datos de la web, en CSV (UTF-8, coma como separador; una celda vacía significa «sin dato»).</p><ul class="plano">' +
      (PUB ? '<li><a href="datos/libros.csv" download>libros.csv</a>: una fila por libro, con el índice, sus dos dimensiones, las seis medidas y las demás.</li>' +
      '<li><a href="datos/ediciones.csv" download>ediciones.csv</a>: ediciones identificadas en Todostuslibros.</li>' +
      '<li><a href="datos/ventas_semanas.csv" download>ventas_semanas.csv</a>: cada aparición en las listas de más vendidos de El Cultural.</li>' +
      '<li><a href="datos/bibliotecas_publicas.csv" download>bibliotecas_publicas.csv</a>: ejemplares, prestados y bibliotecas de cada libro en cada red.</li>' +
      '<li><a href="datos/prensa_medios.csv" download>prensa_medios.csv</a>: piezas de prensa por libro, medio y mes. No se publican los titulares ni los enlaces de Google Noticias, porque las condiciones de su canal no lo permiten.</li>' +
      '<li><a href="datos/resenas.csv" download>resenas.csv</a>, <a href="datos/otras_listas.csv" download>otras_listas.csv</a> y <a href="datos/premios.csv" download>premios.csv</a>: lo localizado con la búsqueda asistida, con el estado de cada enlace.</li>' +
      '<li><a href="datos/diccionario.csv" download>diccionario.csv</a>: qué significa cada columna.</li></ul>' +
      "<p>" + (PUB.doiDatos ? "Los datos están depositados en Zenodo: " + enlace("https://doi.org/" + PUB.doiDatos, "https://doi.org/" + PUB.doiDatos) + ". " : "") + "El código está en " + enlace(PUB.repo, "GitHub") + ". Licencia CC BY-NC-ND 4.0.</p>" : '<li><a href="datos/top50.csv" download>top50.csv</a>: una fila por libro, con el índice, sus dos dimensiones, las seis medidas y las demás.</li>' +
      '<li><a href="datos/01_ediciones.csv" download>01_ediciones.csv</a>: ediciones identificadas en Todostuslibros.</li>' +
      '<li><a href="datos/01d_vendidos_cultural_semanas.csv" download>01d_vendidos_cultural_semanas.csv</a>: cada aparición en las listas de más vendidos de El Cultural.</li>' +
      '<li><a href="datos/05b_redes_publicas.csv" download>05b_redes_publicas.csv</a>: ejemplares, prestados y bibliotecas de cada libro en cada red.</li>' +
      '<li><a href="datos/03_prensa.csv" download>03_prensa.csv</a>: las ' + fmt(R.prensa_piezas) + " piezas de Google Noticias.</li>" +
      '<li><a href="datos/08_resenas.csv" download>08_resenas.csv</a>, <a href="datos/08_listas.csv" download>08_listas.csv</a> y <a href="datos/08_premios.csv" download>08_premios.csv</a>: lo localizado con la búsqueda asistida, con el estado de cada enlace.</li></ul>');
    main.innerHTML = h;
  }

  /* ---------- acerca de ----------  misma estructura que «Acerca de» de Letralia TOP10 */
  function acerca() {
    var SECS = [["equipo", "Equipo de desarrollo"], ["proyecto", "En el marco del proyecto LETRAL-IA"], ["ia", "Declaración de uso de inteligencia artificial"], ["licencia", "Licencia"], ["citar", "Cómo citar"]];
    function num(i) { return '<span class="ac-n">0' + (i + 1) + "</span>"; }
    function sec(i, cuerpo) { return '<section class="ac-sec" id="ac-' + SECS[i][0] + '"><h2 class="ac-h">' + num(i) + SECS[i][1] + "</h2>" + cuerpo + "</section>"; }
    function persona(ini, nombre, rol, cargos) {
      return '<div class="ac-persona"><span class="ac-mono" aria-hidden="true">' + ini + '</span><div><p class="ac-nombre">' + nombre + '</p><p class="ac-rol">' + rol + '</p><ul class="ac-cargos">' + cargos.map(function (c) { return "<li>" + c + "</li>"; }).join("") + "</ul></div></div>";
    }
    function doi(d) { return enlace("https://doi.org/" + d, "https://doi.org/" + d); }
    function cita(id, rotulo, texto) {
      return '<p class="ac-cita-et">' + rotulo + '</p><div class="ac-cita"><p class="cita" id="' + id + '">' + esc(texto).replace(/https:\/\/doi\.org\/\S+/, function (u) { return enlace(u, u); }) + '</p><button type="button" class="boton" data-copiar="' + id + '">Copiar la cita</button></div>';
    }
    function lista(t, cl, xs) { return '<div class="ac-ia-c ' + cl + '"><h3>' + t + "</h3><ol>" + xs.map(function (x) { return "<li><span>" + x + "</span></li>"; }).join("") + "</ol></div>"; }
    var CC = "https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es";

    var h = '<h1>Acerca de</h1><p class="entrada">Letralia <b class="top50">TOP50</b> <i>Babelia</i> toma los 50 mejores libros de 2026 según Babelia y mide la atención que ha recibido cada uno en librerías, listas de ventas, prensa, bibliotecas y otras fuentes. Compara después el orden de los críticos con el que sale de los datos. Es abierta, no pide registro y dice de dónde sale cada cifra.</p>' +
      '<nav class="ac-indice" aria-label="Acerca de">' + SECS.map(function (s, i) { return '<a href="#ac-' + s[0] + '">' + num(i) + s[1] + "</a>"; }).join("") + "</nav>";

    h += sec(0, '<div class="ac-personas">' +
      persona("DT", "Daniel Torres-Salinas", "Profesor Titular del Departamento de Información y Comunicación de la Universidad de Granada", ["Director del grupo de investigación Evaluación de la Ciencia y la Comunicación Científica (EC3)"]) +
      persona("AG", "Ana Gallego Cuiñas", "Catedrática del Departamento de Literatura Española de la Universidad de Granada", ["Directora del Instituto de Estudios Iberoamericanos y Culturas del Sur", "Directora del grupo de investigación LETRAL"]) + "</div>" +
      '<p class="ac-nota aviso-exp">Letralia TOP50 Babelia es una versión beta de investigación, en desarrollo y corrección, y puede contener errores. Si detectas alguno, escribe a su equipo de desarrollo. Es un estudio independiente: no está vinculado a El País ni a Babelia ni cuenta con su aval.</p>');

    h += sec(1, '<div class="ac-g"><div class="ac-txt">' +
      "<p>Letralia TOP50 Babelia es uno de los resultados de LETRAL-IA, un proyecto de I+D+i de la Universidad de Granada que analiza y cartografía la cultura literaria en español del siglo XXI con herramientas teóricas, sociológicas y computacionales, del big data a la inteligencia artificial. Estudia cómo se producen y circulan las obras, cómo las reciben los lectores y cómo se construyen nuevas identidades de autora y de autor, para entender cómo la era digital ha transformado la figura del escritor y la circulación de la literatura.</p>" +
      "<p>Aplica a una lista de prensa cultural el método de " + enlace("https://letralia.github.io/letralia-top10/es/index.html", "Letralia TOP10") + ", con otro objeto. TOP10 parte de 252.854 obras de ficción editadas en España entre 2001 y 2025 y enseña las que están en el 10 % superior. Aquí son 50 libros de 2026 que los críticos ya han elegido, de ficción y de no ficción, y la pregunta es si su orden se parece al que sale de los datos.</p>" +
      '<a class="ac-web" href="https://letralia.eu" target="_blank" rel="noopener"><img src="assets/logo.png" alt=""><span><span class="gris">Web del proyecto</span><b>letralia.eu</b></span></a></div>' +
      '<dl class="ac-ficha"><div><dt>Título</dt><dd>Tecnologías del escritor: producción, circulación y recepción de la cultura literaria en la era de la inteligencia artificial</dd></div><div><dt>Referencia</dt><dd>PID2023-152400OB-I00</dd></div><div><dt>Investigadores principales</dt><dd>Ana Gallego Cuiñas<br>Daniel Torres-Salinas</dd></div><div><dt>Equipo de investigación</dt><dd>Wenceslao Arroyo-Machado</dd></div><div><dt>Institución</dt><dd>Universidad de Granada</dd></div><div><dt>Financiación</dt><dd>MICIU/AEI/10.13039/501100011033 y FEDER, UE</dd></div></dl></div>' +
      '<h3 class="ac-sub">Marco y datos</h3><p class="ac-intro">El marco teórico, los indicadores y el índice sintético proceden de estas publicaciones. Los datos de esta web son propios: se recogieron el ' + fecha(R.fecha_datos) + ' en las fuentes que se detallan en <a href="metodo.html#fuentes">Indicadores y fuentes</a>.</p><ul class="ac-refs">' +
      "<li>Gallego Cuiñas, A., Torres-Salinas, D. y Arroyo-Machado, W. (2027). <i>Cultumetría crítica. Teoría y técnica en la era del dato</i>. De Gruyter. " + doi("10.1515/9783112226995") + "</li>" +
      "<li>Torres-Salinas, D. y Gallego Cuiñas, A. (2026). <i>Atlas cultumétrico de la ficción editada en España, 2001-2025</i> [informe técnico de resultados]. Proyecto LETRAL-IA. Granada. Zenodo. " + doi("10.5281/zenodo.25002350") + "</li>" +
      "<li>Torres-Salinas, D., Moreno-Torres, J. G., Delgado-López-Cózar, E. y Herrera, F. (2011). A methodology for Institution-Field ranking based on a bidimensional analysis: the IFQ²A index. <i>Scientometrics</i>, 88(3), 771-786. " + doi("10.1007/s11192-011-0418-6") + "</li>" +
      "<li>Torres-Salinas, D., Arroyo-Machado, W. y Gallego Cuiñas, A. (2026). <i>LETRAL-IA Knowledge Graph: construcción y descripción de un grafo de conocimiento de la ficción editada en España, 2001-2025</i> [informe técnico]. Versión 1.0. Zenodo. " + doi("10.5281/zenodo.24389467") + "</li>" +
      "<li>Torres-Salinas, D., Arroyo-Machado, W. y Gallego Cuiñas, A. (2026). <i>LETRAL-IA Dataset: corpus bibliográfico y de recepción de ficción editada en España</i> [Dataset]. (Version 1). Zenodo. " + doi("10.5281/zenodo.24387853") + "</li></ul>");

    h += sec(2, '<p class="ac-intro">Letralia TOP50 Babelia es una idea del equipo, que aportó el marco y el método y dirigió el trabajo. Se ha desarrollado con la asistencia de modelos de inteligencia artificial generativa de Anthropic (Claude), utilizados a través de la herramienta Claude Code en diciembre de 2026.</p><div class="ac-ia3">' +
      lista("Qué hicieron las personas", "ac-ia-1", [
        "Concebir Letralia TOP50 Babelia: medir la lista de los críticos y preguntarse si coincide con lo que dicen los datos.",
        "Aportar el marco: la cultumetría crítica, los indicadores y criterios del proyecto LETRAL-IA y el modelo de Letralia TOP10.",
        "Elegir como base del índice el IFQ²A-index, del que es coautor Daniel Torres-Salinas.",
        "Definir qué debía ofrecer: una ficha por libro, varias plataformas, un control de confianza de cada fuente y la comparación entre los críticos y los datos.",
        "Dirigir el desarrollo: ampliar las fuentes, encargar una auditoría completa y pedir correcciones en la web.",
        "Decidir su publicación. El equipo es el único responsable del contenido."]) +
      lista("En qué ayudó la IA", "ac-ia-2", [
        "Programar la recogida de los datos, los cálculos, la auditoría y la web, y redactar los textos según las indicaciones del equipo.",
        "Proponer las seis medidas con las que el índice se adapta a los libros.",
        "Leer el gráfico de la lista; localizar reseñas, otras listas y premios, y redactar el juicio y el resumen de cada reseña."]) +
      lista("Garantías", "ac-ia-3", [
        "Ninguna cifra de los indicadores procede de un modelo de lenguaje: se calculan con scripts a partir de las respuestas archivadas de cada fuente.",
        "Lo que la IA localizó o redactó va marcado en las fichas y no entra en el índice.",
        'Los datos pasan una auditoría, con sus diferencias anotadas, que se publica en <a href="metodo.html#auditoria">Indicadores y fuentes</a>.']) + "</div>");

    h += sec(3, '<div class="ac-lic"><a class="ac-cc" href="' + CC + '" target="_blank" rel="noopener"><span>CC</span><b>BY-NC-ND 4.0</b></a>' +
      '<ul class="ac-sellos"><li><span class="ac-sello">BY</span><b>Reconocimiento</b><span>Cita siempre la fuente</span></li><li><span class="ac-sello">NC</span><b>No comercial</b><span>Ningún uso con fines comerciales</span></li><li><span class="ac-sello">ND</span><b>Sin obras derivadas</b><span>Solo se comparte tal como está</span></li></ul></div>' +
      '<p class="ac-intro">Los contenidos y los datos propios de Letralia TOP50 Babelia se publican con la licencia Creative Commons Reconocimiento-NoComercial-SinObraDerivada 4.0 Internacional. Puedes consultarlos, descargarlos y compartirlos tal como están, siempre que cites la fuente. No está permitido usarlos con fines comerciales ni crear obras derivadas a partir de ellos: adaptarlos, transformarlos, combinarlos con otros datos o construir productos o servicios sobre ellos.</p>' +
      '<p class="ac-sinlucro">Letralia TOP50 Babelia es un proyecto de investigación sin ánimo de lucro y sin ninguna intención comercial.</p>' +
      '<p class="ac-nota">La lista de Babelia se cita como objeto de estudio. La lista, los datos de terceros y los logotipos son de sus titulares y no están cubiertos por esta licencia. ' + enlace(CC, "Texto de la licencia") + ".</p>");

    h += sec(4, (PUB ? cita("cita-plataforma", "La plataforma", PUB.cita) + (PUB.doiDatos ? cita("cita-datos", "Los datos", PUB.citaDatos) : "") : '<p class="ac-intro">La cita y los DOI están en la web publicada: ' + enlace("https://letralia.github.io/letralia-top50-babelia/acerca.html#ac-citar", "letralia.github.io/letralia-top50-babelia") + ".</p>") +
      '<p class="ac-nota">' + VER + ", diciembre de 2026. Datos del " + fecha(R.fecha_datos) + "." + (PUB ? " El código y los datos están también en " + enlace(PUB.repo, "GitHub") + "." : "") + "</p>");

    h += '<section class="ac-inst"><h2>Instituciones</h2><div class="ac-logos"><a href="https://www.ugr.es" target="_blank" rel="noopener"><img class="lg-ugr" src="assets/logo_ugr.svg" alt="Universidad de Granada"></a><span><img class="lg-letral" src="assets/logo_proyecto_letral.png" alt="Proyecto Letral"></span><span><img class="lg-ec3" src="assets/logo_ec3.png" alt="EC3 investigación"></span></div></section>' +
      '<section class="ac-inst ac-fin"><h2>Financiación</h2><p>Proyecto PID2023-152400OB-I00 financiado por:</p><img src="assets/logo_financiacion.svg" alt="Ministerio de Ciencia, Innovación y Universidades; Cofinanciado por la Unión Europea; Agencia Estatal de Investigación"></section>';
    main.innerHTML = h;

    main.addEventListener("click", function (e) {
      var b = e.target.closest("[data-copiar]");
      if (!b) return;
      var p = document.getElementById(b.getAttribute("data-copiar"));
      function dicho(t) { b.textContent = t; setTimeout(function () { b.textContent = "Copiar la cita"; }, 1800); }
      function aMano() { var s = getSelection(), r = document.createRange(); r.selectNodeContents(p); s.removeAllRanges(); s.addRange(r); dicho("Cita seleccionada"); }
      if (navigator.clipboard) navigator.clipboard.writeText(p.textContent).then(function () { dicho("Copiada"); }, aMano); else aMano();
    });
    if (location.hash) { var d = document.getElementById(location.hash.slice(1)); if (d) d.scrollIntoView({ behavior: "instant" }); }
  }

  marco();
  if (pagina === "inicio") inicio(); else if (pagina === "ficha") ficha(); else if (pagina === "comparacion") comparacion(); else if (pagina === "metodo") metodo(); else if (pagina === "acerca") acerca();
})();
