// Interfaz del juego RPSLS. Toda la lógica del juego vive en el servidor
// (clases OOP de Python); este script solo pinta el estado y envía las jugadas.

const EMOJI = {
  piedra: "🪨", papel: "📄", tijeras: "✂️", lagarto: "🦎", spock: "🖖",
};

const $ = (id) => document.getElementById(id);
let maxRondas = null;
let numRonda = 0;
let terminada = false;
let girando = false; // bloquea clics mientras el carrete de la máquina gira

// --- Construir botones de opción -------------------------------------------
function pintarOpciones() {
  const cont = $("opciones");
  cont.innerHTML = "";
  window.OPCIONES.forEach((op) => {
    const b = document.createElement("button");
    b.className = "op";
    b.innerHTML = `<span class="e">${EMOJI[op]}</span><span class="t">${op}</span>`;
    b.onclick = () => jugar(op);
    cont.appendChild(b);
  });
}

async function post(url, body) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  return r.json();
}

// --- Iniciar partida --------------------------------------------------------
$("btn-iniciar").onclick = async () => {
  const nombre = $("nombre").value.trim() || "Jugador";
  const mr = $("max-rondas").value;
  maxRondas = mr ? parseInt(mr, 10) : null;
  numRonda = 0;
  terminada = false;

  const data = await post("/api/nueva", { nombre, max_rondas: maxRondas });
  if (!data.ok) return;

  $("lbl-jugador").textContent = data.nombre;
  $("pts-jugador").textContent = "0";
  $("pts-maquina").textContent = "0";
  $("contador-rondas").textContent = "Ronda 0";
  $("resultado").textContent = "Elige tu jugada";
  $("resultado").className = "resultado";
  numRonda = 0;
  girando = false;
  $("mano-jugador").className = "mano";
  $("mano-maquina").className = "mano";
  $("mano-jugador").querySelector(".emoji").textContent = "❔";
  $("mano-jugador").querySelector(".nom").textContent = "—";
  $("mano-maquina").querySelector(".nom").textContent = "—";
  setOpcionesActivas(true);

  $("pantalla-inicio").classList.add("oculto");
  $("pantalla-resumen").classList.add("oculto");
  $("pantalla-juego").classList.remove("oculto");
  arrancarCarrete(); // medir la ventana ya visible y empezar a girar
};

// --- Jugar una ronda --------------------------------------------------------
async function jugar(opcion) {
  if (terminada || girando) return;
  const data = await post("/api/jugar", { eleccion: opcion });
  if (!data.ok) {
    $("resultado").textContent = data.error || "Error";
    return;
  }
  const r = data.ronda;
  numRonda = r.ronda;

  const mj = $("mano-jugador"), mm = $("mano-maquina");
  const res = $("resultado");

  // El jugador se revela al instante; la máquina "gira" antes de mostrarse.
  // El resultado ya viene fijado por el servidor: el giro es solo visual y
  // no se puede detener, así que no hay forma de cronometrarlo para ganar.
  mj.className = "mano";
  mm.className = "mano";
  mj.querySelector(".emoji").textContent = EMOJI[r.eleccion_jugador];
  mj.querySelector(".nom").textContent = r.eleccion_jugador;
  mm.querySelector(".nom").textContent = "—";
  res.className = "resultado";
  res.textContent = "La máquina decide…";
  setOpcionesActivas(false); // se bloquean mientras frena la ruleta

  await detenerCarrete(r.eleccion_maquina);
  mm.querySelector(".nom").textContent = r.eleccion_maquina;

  // Estado ganador/perdedor visual
  if (r.resultado === "Gana jugador") {
    mj.classList.add("gana"); mm.classList.add("pierde");
    res.classList.add("gana");
    res.textContent = `✔ ${r.regla_aplicada} — ¡Ganaste la ronda!`;
  } else if (r.resultado === "Gana máquina") {
    mm.classList.add("gana"); mj.classList.add("pierde");
    res.classList.add("pierde");
    res.textContent = `✘ ${r.regla_aplicada} — Gana la máquina`;
  } else {
    res.classList.add("empate");
    res.textContent = "= Empate: misma elección";
  }

  // Marcador
  $("pts-jugador").textContent = data.puntaje_jugador;
  $("pts-maquina").textContent = data.puntaje_maquina;
  $("contador-rondas").textContent = `Ronda ${numRonda}`;

  // Fin por número de rondas (mejora 1)
  if (maxRondas && numRonda >= maxRondas) {
    terminada = true;
    const gj = data.puntaje_jugador, gm = data.puntaje_maquina;
    const final = gj > gm ? "🏆 ¡Ganaste la partida!"
                : gm > gj ? "💻 La máquina gana la partida"
                : "🤝 Partida empatada";
    res.textContent = `${res.textContent}  ·  ${final}`;
    mostrarResumen();
  } else {
    // La partida sigue: se reactivan los botones y, tras mostrar el resultado
    // un instante, la ruleta vuelve a girar ("analizando" la próxima jugada).
    setOpcionesActivas(true);
    setTimeout(() => { if (!terminada) reanudarCarrete(); }, 1200);
  }
}

// --- Análisis con pandas ----------------------------------------------------
$("btn-resumen").onclick = mostrarResumen;

async function mostrarResumen() {
  const r = await fetch("/api/resumen");
  const data = await r.json();
  if (!data.ok) {
    $("resultado").textContent = data.error || "Aún no hay rondas";
    return;
  }
  const s = data.stats;
  $("stats-grid").innerHTML = `
    <div class="stat"><div class="v">${s.total_rondas}</div><div class="k">Rondas</div></div>
    <div class="stat j"><div class="v">${s.victorias_jugador}</div><div class="k">Ganó jugador (${s.pct_jugador}%)</div></div>
    <div class="stat m"><div class="v">${s.victorias_maquina}</div><div class="k">Ganó máquina (${s.pct_maquina}%)</div></div>
    <div class="stat e"><div class="v">${s.empates}</div><div class="k">Empates (${s.pct_empates}%)</div></div>
    <div class="stat"><div class="v">${EMOJI[s.opcion_top_jugador] || ""}</div><div class="k">Tu opción top: ${s.opcion_top_jugador}</div></div>
    <div class="stat"><div class="v">${EMOJI[s.opcion_top_maquina] || ""}</div><div class="k">Opción top máquina: ${s.opcion_top_maquina}</div></div>
  `;
  $("grafico").src = "/descargar/grafico?t=" + Date.now();
  pausarCarrete(); // no hace falta girar mientras se ve el resumen
  $("pantalla-juego").classList.add("oculto");
  $("pantalla-resumen").classList.remove("oculto");
}

$("btn-volver").onclick = () => {
  if (terminada) { $("btn-iniciar").click(); return; }
  $("pantalla-resumen").classList.add("oculto");
  $("pantalla-juego").classList.remove("oculto");
  reanudarCarrete();
};

$("btn-reiniciar").onclick = () => {
  $("pantalla-juego").classList.add("oculto");
  $("pantalla-inicio").classList.remove("oculto");
};

function setOpcionesActivas(activo) {
  document.querySelectorAll("#opciones .op").forEach((b) => {
    b.disabled = !activo;
    b.style.opacity = activo ? "1" : ".45";
    b.style.pointerEvents = activo ? "auto" : "none";
  });
}

// --- Carrete tipo ruleta/bingo de la máquina (motor requestAnimationFrame) ---
// La ruleta gira SIEMPRE mientras espera ("la máquina analiza tu jugada") y se
// frena con desaceleración cuando el usuario elige, aterrizando en la opción
// que el servidor ya decidió al azar. El giro previo es puramente estético.
let _Hcelda = 0;      // alto de una celda (= alto de la ventana), en px
let _pos = 0;         // desplazamiento acumulado en px
let _estado = "pausa"; // 'idle' (girando) | 'frenando' | 'pausa'
let _raf = null;
let _ultimoTs = 0;
let _frenoIni = 0, _frenoDesde = 0, _frenoHasta = 0, _frenoCb = null;
const _FRENO_MS = 1200;

const _ciclo = () => 5 * _Hcelda;              // 5 opciones = un ciclo completo
const _paso = () => (5 * _Hcelda) / 430;       // px por ms en giro libre
const _modulo = (a, n) => ((a % n) + n) % n;
const _easeOut = (k) => 1 - Math.pow(1 - k, 3);

function _render() {
  $("reel-strip").style.transform =
    `translateY(${-_modulo(_pos, _ciclo())}px)`;
}

function _bucle(ts) {
  if (!_ultimoTs) _ultimoTs = ts;
  const dt = ts - _ultimoTs;
  _ultimoTs = ts;

  if (_estado === "idle") {
    _pos += _paso() * dt;
  } else if (_estado === "frenando") {
    let k = (ts - _frenoIni) / _FRENO_MS;
    if (k > 1) k = 1;
    _pos = _frenoDesde + (_frenoHasta - _frenoDesde) * _easeOut(k);
    if (k >= 1) {
      _estado = "pausa";
      _render();
      $("reel-window").classList.remove("girando");
      const cb = _frenoCb; _frenoCb = null;
      if (cb) cb();
      _raf = requestAnimationFrame(_bucle);
      return;
    }
  }
  _render();
  _raf = requestAnimationFrame(_bucle);
}

// Construye la tira (2 repeticiones de las 5 opciones) y arranca el giro libre.
function arrancarCarrete() {
  const strip = $("reel-strip"), win = $("reel-window");
  const patron = [];
  for (let r = 0; r < 2; r++) window.OPCIONES.forEach((op) => patron.push(op));
  strip.style.transition = "none";
  strip.innerHTML = patron.map((op) => `<div class="reel-cell">${EMOJI[op]}</div>`).join("");
  _Hcelda = win.clientHeight || Math.round(4.2 * 16); // respaldo si mide 0
  _pos = 0; _ultimoTs = 0; _estado = "idle";
  if (!_raf) _raf = requestAnimationFrame(_bucle);
}

function reanudarCarrete() {
  if (_estado !== "frenando") { _ultimoTs = 0; _estado = "idle"; }
}

function pausarCarrete() { _estado = "pausa"; }

// Frena la ruleta hasta aterrizar en `final`. Promesa que resuelve al detenerse.
function detenerCarrete(final) {
  return new Promise((resolve) => {
    girando = true;
    const idx = window.OPCIONES.indexOf(final);
    const C = _ciclo();
    const base = _pos + 3 * C;                 // ~3 vueltas de frenado
    const resto = _modulo(idx * _Hcelda - _modulo(base, C), C);
    _frenoDesde = _pos;
    _frenoHasta = base + resto;                // (_frenoHasta % C) == idx*H
    _frenoIni = performance.now();
    _frenoCb = () => { girando = false; resolve(); };
    $("reel-window").classList.add("girando");
    _estado = "frenando";
  });
}

pintarOpciones();
