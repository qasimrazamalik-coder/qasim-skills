#!/usr/bin/env node
// buho-unity: CLI para que un agente de IA trabaje con el editor de Unity ABIERTO.
// Habla con el puente (Assets/BuhoBridge/Editor) por 127.0.0.1:47360: una línea JSON de ida y otra de vuelta.
// Sin dependencias: solo Node 18+.

import net from "node:net";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const VERSION = "0.1.0";
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PUENTE = path.join(REPO, "puente", "BuhoBridge");
const HOST = process.env.BUHO_UNITY_HOST || "127.0.0.1";
const PUERTO_BASE = 47360;
const EDITORES = (process.env.BUHO_UNITY_EDITORS || "D:\\Unity\\Editors;C:\\Program Files\\Unity\\Hub\\Editor").split(";");

// ---------- utilidades ----------

const SIN_VALOR = new Set(["json", "forzar", "compilar", "sin-esperar", "completo", "unity", "pila", "componentes", "encuadrar",
  "guardar", "descartar", "sumar", "desarrollo", "camara", "sin-propiedades", "inactivos", "activos", "previo", "quitar", "sin-ventana", "seguir", "texto", "esperar"]);

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--") && a.length > 2) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next === undefined || (next.startsWith("--") && next.length > 2) || SIN_VALOR.has(key)) out[key] = true;
      else { out[key] = next; i++; }
    } else out._.push(a);
  }
  return out;
}

let OPTS = {};
function fail(msg, code = 1) {
  process.stderr.write(`buho-unity: ${msg}\n`);
  process.exit(code);
}
const out = (v) => process.stdout.write(JSON.stringify(v ?? {}, null, OPTS.json ? 0 : 2) + "\n");
const num = (v, def) => (v === undefined || v === true ? def : Number(v));
const str = (v) => (typeof v === "string" ? v : undefined);
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));

function esProyecto(dir) { return dir && fs.existsSync(path.join(dir, "ProjectSettings", "ProjectVersion.txt")); }

function proyecto(opts, obligatorio = false) {
  const cand = [str(opts.proyecto), process.env.BUHO_UNITY_PROJECT];
  // Carpeta actual o alguna superior.
  for (let d = process.cwd(); ; d = path.dirname(d)) { cand.push(d); if (path.dirname(d) === d) break; }
  for (const c of cand) if (c && esProyecto(c)) return path.resolve(c);
  if (obligatorio) fail("no encuentro el proyecto de Unity: pasa --proyecto <carpeta> o define BUHO_UNITY_PROJECT");
  return null;
}

function puerto(opts) {
  if (opts.puerto) return Number(opts.puerto);
  if (process.env.BUHO_UNITY_PORT) return Number(process.env.BUHO_UNITY_PORT);
  const p = proyecto(opts);
  if (p) {
    try { return JSON.parse(fs.readFileSync(path.join(p, "Library", "BuhoBridge", "puerto.json"), "utf8")).puerto; } catch { }
  }
  return PUERTO_BASE;
}

// ---------- transporte ----------

function enviarUna(cmd, args, timeoutMs) {
  return new Promise((resolve, reject) => {
    const sock = net.createConnection({ host: HOST, port: puerto(OPTS) });
    const chunks = [];
    let enviado = false;
    const timer = setTimeout(() => { sock.destroy(); const e = new Error(`Unity no contesta a «${cmd}» en ${Math.round(timeoutMs / 1000)} s`); e.code = "BUHO_TIMEOUT"; reject(e); }, timeoutMs);
    sock.on("connect", () => {
      enviado = true;
      sock.write(JSON.stringify({ cmd, args: { ...args, timeout: Math.max(1, timeoutMs / 1000 - 1) } }) + "\n");
    });
    sock.on("data", (d) => { chunks.push(d); if (d.includes(10)) sock.end(); });
    sock.on("end", () => {
      clearTimeout(timer);
      const txt = Buffer.concat(chunks).toString("utf8").trim();
      if (!txt) { const e = new Error("Unity cortó la conexión sin contestar (¿recarga de dominio?)"); e.code = "BUHO_CORTE"; e.enviado = enviado; return reject(e); }
      try { resolve(JSON.parse(txt)); } catch (e) { reject(new Error("respuesta no válida del puente: " + txt.slice(0, 300))); }
    });
    sock.on("error", (e) => { clearTimeout(timer); e.enviado = enviado && e.code !== "ECONNREFUSED"; reject(e); });
  });
}

// Órdenes que se pueden repetir sin efectos: si se corta (recarga de dominio), se reintenta.
const REPETIBLES = new Set(["ping", "estado", "compilacion", "consola", "escenas", "jerarquia", "buscar", "objeto", "assets", "ultimo-build", "captura"]);

async function pedir(cmd, args = {}, { timeout = num(OPTS.timeout, 600) * 1000, esperaConexion = num(OPTS.reintentar, 10) * 1000 } = {}) {
  const ini = Date.now();
  for (let intento = 0; ; intento++) {
    try {
      const r = await enviarUna(cmd, args, timeout);
      if (!r.ok && r.recarga && Date.now() - ini < esperaConexion) { await dormir(500); continue; }
      return r;
    } catch (e) {
      const sinEjecutar = e.code === "ECONNREFUSED" || (!e.enviado && e.code !== "BUHO_TIMEOUT");
      const cortado = e.code === "ECONNRESET" || e.code === "BUHO_CORTE" || e.code === "EPIPE";
      if ((sinEjecutar || (cortado && REPETIBLES.has(cmd))) && Date.now() - ini < esperaConexion) { await dormir(intento < 4 ? 250 : 750); continue; }
      if (e.code === "ECONNREFUSED")
        throw new Error(`no hay ningún Unity con el puente en ${HOST}:${puerto(OPTS)}. ¿Está abierto el proyecto y el puente instalado? (buho-unity instalar <proyecto>, buho-unity abrir)`);
      throw e;
    }
  }
}

async function r(cmd, args = {}, o) {
  const res = await pedir(cmd, args, o);
  if (!res.ok) {
    if (o && o.lanzar) throw new Error(res.error);   // quien llama decide (p. ej. abrir, que sondea)
    fail(res.error);
  }
  return res.r;
}

// El puerto del proyecto: si no hay puerto.json (Unity sin abrir o sin arrancar el puente), el puerto base puede ser
// de OTRO proyecto abierto. Las órdenes comprueban que el puente que contesta es el del proyecto pedido.
async function comprobarProyecto() {
  const p = proyecto(OPTS);
  if (!p || OPTS.puerto || process.env.BUHO_UNITY_PORT) return;
  if (fs.existsSync(path.join(p, "Library", "BuhoBridge", "puerto.json"))) return;
  let e;
  try { e = await r("ping", {}, { timeout: 3000, esperaConexion: 0, lanzar: true }); } catch { return; }
  if (e && e.proyecto && path.resolve(e.proyecto) !== path.resolve(p))
    fail(`el Unity que contesta en ${HOST}:${puerto(OPTS)} es el de ${e.proyecto}, no el de ${p} (¿no está abierto? buho-unity abrir "${p}")`);
}

// Espera a que Unity termine de importar/compilar/recargar. Devuelve el último ping.
async function esperarQuieto({ max = 600, compilacionesAntes = null, minimo = 1.5 } = {}) {
  const ini = Date.now();
  let quietos = 0, ultimo = null, vioCompilar = false;
  while (Date.now() - ini < max * 1000) {
    let p;
    try { p = await r("ping", {}, { timeout: 5000, esperaConexion: 120000 }); } catch { await dormir(500); continue; }
    if (!p || !p.proyecto) { await dormir(250); continue; }
    ultimo = p;
    if (p.compilando || p.actualizando || p.ocupado) vioCompilar = vioCompilar || p.compilando;
    const ocupado = p.compilando || p.actualizando || (p.ocupado && p.ocupado !== "ping");
    const yaCompilo = compilacionesAntes !== null && p.compilaciones > compilacionesAntes;
    if (!ocupado) quietos++; else quietos = 0;
    // Quieto 3 veces seguidas y, o ya compiló, o ha pasado el mínimo sin que empiece nada.
    if (quietos >= 3 && (yaCompilo || (Date.now() - ini) / 1000 > minimo)) return { ...p, vioCompilar };
    await dormir(250);
  }
  fail(`Unity sigue ocupado tras ${max} s`);
}

// ---------- órdenes ----------

const AYUDA = `buho-unity ${VERSION} · el editor de Unity abierto, desde la terminal (Búho AI)

Instalar y abrir
  instalar <proyecto> [--quitar]            copia el puente a <proyecto>/Assets/BuhoBridge/Editor (solo editor)
  abrir [proyecto] [--esperar 300]          abre Unity con ventana y espera a que conteste el puente
  cerrar [--guardar | --descartar]          cierra Unity (para si hay escenas sin guardar)
  ping | estado                             versión, proyecto, escena, Play, compilando, errores, selección

Compilar y consola
  refrescar [--forzar] [--compilar] [--sin-esperar]
                                            importa cambios, espera a que compile y recargue, y da errores y avisos
  compilacion                               mensajes de la última compilación
  consola [--max 100] [--tipos error,aviso,log,excepcion] [--filtro X] [--desde N] [--unity [--pila]]
  limpiar-consola

Ejecutar
  ejecutar <Tipo.Metodo> [arg1 arg2 ...] [--refrescar]   método estático de editor (p. ej. BZMaps.WriteAll)
  menu "<Menú/Opción>"                      p. ej. menu "Buho Zombies/Regenerar todo"
  cs "<código C#>" | archivo.cs | - [--completo] [--usings "A.B,C"]
                                            C# en el editor (Roslyn de Unity, sin tocar Assets). Una expresión
                                            devuelve su valor; un bloque devuelve lo que haga 'return'

Play
  play [--args "-host -bot -map callejon"] [--segundos N] [--captura salida.png] [--capturas N --cada S]
       [--esperar-log "texto"] [--sin-salir]
                                            entra en Play con argumentos de prueba (variable BUHO_UNITY_ARGS),
                                            espera, captura la Game view y sale; devuelve errores y logs del Play
  stop | pausa [--on true|false] | paso

Ver
  captura <salida.png> [--vista game|scene] [--ancho 1280 --alto 720] [--objeto X] [--desde "x,y,z" --mirar "x,y,z"]
          [--camara [Nombre]]               en Play, la Game view tal cual (con interfaz); fuera, render de la cámara
  escenas | abrir-escena <ruta|nombre> [--guardar|--descartar] [--sumar] | guardar
  jerarquia [--profundidad 2] [--componentes] [--raiz X] [--max 400]
  buscar [texto] [--componente Camera] [--tag Player] [--capa X] [--activos] [--max 100]
  objeto <ruta|nombre|#id> [--componente X] [--sin-propiedades]
  propiedad <objeto> <Componente> <campo> [valor]   lee o cambia un campo serializado (con deshacer)
  seleccionar <obj1,obj2> [--encuadrar]

Assets y build
  importar <archivo|carpeta> [--en Assets/Carpeta]  copia e importa (glb, fbx, png...) y dice qué ha salido
  assets [filtro de búsqueda] [--carpeta Assets/X] [--max 100]   p. ej. assets "t:Prefab zombie"
  build [--salida Build/Juego.exe] [--escenas a.unity,b.unity] [--objetivo win64] [--desarrollo] [--guardar]
  jugar [--exe Build/X.exe] [--args "..."] [--segundos 30] [--capturas carpeta] [--ventana 640x360] [--primer-plano]
                                            lanza el build con argumentos, espera a que salga y lee su log
  log-jugador [--lineas 80] [--filtro X] [--previo]   Player.log del build (AppData/LocalLow/<empresa>/<producto>)
  log-editor [--lineas 80] [--filtro X]     Editor.log

Ayuda
  skill                                     ruta de la skill (SKILL.md)

Opciones: --proyecto <carpeta>, --puerto ${PUERTO_BASE}, --json (una línea), --timeout <s> (600), --reintentar <s> (10)
Variables: BUHO_UNITY_PORT, BUHO_UNITY_PROJECT, BUHO_UNITY_EDITORS, BUHO_UNITY_PATH`;

function copiarDir(origen, destino, copiados) {
  fs.mkdirSync(destino, { recursive: true });
  for (const e of fs.readdirSync(origen, { withFileTypes: true })) {
    const o = path.join(origen, e.name), d = path.join(destino, e.name);
    if (e.isDirectory()) copiarDir(o, d, copiados);
    else {
      const nuevo = fs.readFileSync(o);
      if (!fs.existsSync(d) || !nuevo.equals(fs.readFileSync(d))) { fs.writeFileSync(d, nuevo); copiados.push(d); }
    }
  }
}

function instalar(opts) {
  const p = opts._[1] ? path.resolve(opts._[1]) : proyecto(opts, true);
  if (!esProyecto(p)) fail(`${p} no es un proyecto de Unity (falta ProjectSettings/ProjectVersion.txt)`);
  const destino = path.join(p, "Assets", "BuhoBridge");
  if (opts.quitar) {
    fs.rmSync(destino, { recursive: true, force: true });
    fs.rmSync(destino + ".meta", { force: true });
    return out({ quitado: destino });
  }
  const copiados = [];
  copiarDir(PUENTE, destino, copiados);
  const ver = fs.readFileSync(path.join(p, "ProjectSettings", "ProjectVersion.txt"), "utf8").match(/m_EditorVersion:\s*(\S+)/)?.[1];
  out({
    instalado: destino, version: VERSION, unity: ver, cambiados: copiados,
    siguiente: "si Unity está abierto, se recompila solo al volver a él (o buho-unity refrescar cuando conteste); si no, buho-unity abrir",
    argsPlay: "para que 'play --args' llegue al juego, lee también la variable BUHO_UNITY_ARGS en el editor (ver SKILL.md)",
  });
}

function editorDe(p) {
  if (process.env.BUHO_UNITY_PATH) return process.env.BUHO_UNITY_PATH;
  const ver = fs.readFileSync(path.join(p, "ProjectSettings", "ProjectVersion.txt"), "utf8").match(/m_EditorVersion:\s*(\S+)/)?.[1];
  for (const base of EDITORES) {
    const exe = path.join(base, ver, "Editor", "Unity.exe");
    if (fs.existsSync(exe)) return exe;
  }
  fail(`no encuentro Unity ${ver} en ${EDITORES.join(" ni ")} (define BUHO_UNITY_PATH o BUHO_UNITY_EDITORS)`);
}

function unityAbierto(p) {
  const lock = path.join(p, "Temp", "UnityLockfile");
  if (!fs.existsSync(lock)) return false;
  try { fs.rmSync(lock); return false; } catch { return true; } // si Unity lo tiene abierto, no se puede borrar
}

async function abrir(opts) {
  const p = opts._[1] ? path.resolve(opts._[1]) : proyecto(opts, true);
  OPTS.proyecto = p;
  try { const e = await r("ping", {}, { timeout: 3000, esperaConexion: 0, lanzar: true }); if (path.resolve(e.proyecto) === path.resolve(p)) return out({ yaAbierto: true, ...e }); } catch { }
  if (!fs.existsSync(path.join(p, "Assets", "BuhoBridge"))) fail(`el proyecto no tiene el puente: buho-unity instalar "${p}"`);
  if (unityAbierto(p)) fail("ese proyecto ya está abierto en otro Unity pero el puente no contesta (¿compilando o con un error?). Mira 'buho-unity log-editor'");
  const exe = editorDe(p);
  const args = ["-projectPath", p];
  if (opts.args) args.push(...String(opts.args).split(" ").filter(Boolean));
  const hijo = spawn(exe, args, { detached: true, stdio: "ignore" });
  hijo.unref();
  const ini = Date.now();
  const max = num(opts.esperar, 300) * 1000;
  while (Date.now() - ini < max) {
    await dormir(1500);
    try {
      const e = await r("ping", {}, { timeout: 3000, esperaConexion: 0, lanzar: true });
      if (path.resolve(e.proyecto) === path.resolve(p)) {
        const q = await esperarQuieto({ max: 600 });
        return out({ abierto: true, pid: hijo.pid, segundos: Math.round((Date.now() - ini) / 1000), editor: exe, ...q });
      }
    } catch { }
  }
  fail(`Unity no ha contestado en ${max / 1000} s (mira 'buho-unity log-editor')`);
}

async function refrescar(opts) {
  const antes = await r("ping");
  const marca = antes.consola;
  const rr = await r("refrescar", { forzar: !!opts.forzar, compilar: !!opts.compilar });
  if (opts["sin-esperar"]) return out(rr);
  const q = await esperarQuieto({ compilacionesAntes: rr.compilaciones, minimo: opts.compilar ? 30 : 2.5 });
  const comp = await r("compilacion");
  const compilo = comp.compilaciones > rr.compilaciones;
  const cons = await r("consola", { desde: marca, tipos: "error,excepcion,aviso", max: 60 });
  out({
    compilado: compilo, fallo: comp.fallo,
    errores: compilo || comp.fallo ? comp.errores : [], avisos: compilo ? comp.avisos.slice(0, 30) : [], totalAvisos: compilo ? comp.totalAvisos : 0,
    consola: cons.entradas.filter((e) => !e.msg.startsWith("[BuhoBridge]")), escena: q.escena, play: q.play,
  });
  if (comp.fallo) process.exitCode = 2;
}

function leerCodigo(arg) {
  if (arg === undefined) fail("falta el código: un .cs, un texto entre comillas o '-'");
  if (arg === "-") return fs.readFileSync(0, "utf8");
  if (fs.existsSync(arg) && fs.statSync(arg).isFile()) return fs.readFileSync(arg, "utf8");
  return arg;
}

function valorArg(v) {
  if (v === "true") return true;
  if (v === "false") return false;
  if (v !== "" && !isNaN(Number(v))) return Number(v);
  return v;
}

async function play(opts) {
  const marca = (await r("ping")).consola;
  const args = str(opts.args) || "";
  const e = await r("play", { args });
  // Entrar en Play recarga el dominio (y el puerto se cierra un momento): se espera a que vuelva en Play.
  const ini = Date.now();
  let p;
  while (Date.now() - ini < 180000) {
    try { p = await r("ping", {}, { timeout: 5000, esperaConexion: 60000 }); if (p.play && !p.cambiandoPlay) break; } catch { }
    await dormir(300);
  }
  if (!p?.play) fail("Unity no ha entrado en Play (mira 'buho-unity consola --tipos error,excepcion')");
  const res = { play: true, args, entrar: Math.round((Date.now() - ini) / 100) / 10 };
  const segundos = num(opts.segundos, opts.captura || opts.capturas ? 8 : 0);
  if (opts["esperar-log"]) {
    const t0 = Date.now();
    const max = num(opts["max-espera"], 120) * 1000;
    while (Date.now() - t0 < max) {
      const c = await r("consola", { desde: marca, filtro: String(opts["esperar-log"]), max: 1 });
      if (c.entradas.length) { res.log = c.entradas[0].msg; break; }
      await dormir(500);
    }
    if (!res.log) res.log = null;
  }
  const capturas = [];
  const nCapt = opts.capturas ? num(opts.capturas, 1) : opts.captura ? 1 : 0;
  const cada = num(opts.cada, 0);
  if (segundos > 0) await dormir((nCapt > 1 ? Math.max(0, segundos - cada * (nCapt - 1)) : segundos) * 1000);
  for (let i = 0; i < nCapt; i++) {
    if (i > 0) await dormir(cada * 1000);
    let salida = str(opts.captura) || path.join(proyecto(OPTS) || os.tmpdir(), "Temp", "BuhoBridge", "play.png");
    if (nCapt > 1) salida = salida.replace(/(\.png)?$/i, `_${String(i + 1).padStart(2, "0")}.png`);
    capturas.push(await capturaGame(path.resolve(salida)));
  }
  if (capturas.length) res.capturas = capturas;
  if (!opts["sin-salir"] && (segundos > 0 || nCapt > 0 || opts["esperar-log"])) {
    await r("stop");
    const t1 = Date.now();
    while (Date.now() - t1 < 120000) {
      try { const q = await r("ping", {}, { timeout: 5000, esperaConexion: 60000 }); if (!q.play && !q.cambiandoPlay) break; } catch { }
      await dormir(300);
    }
    res.play = false;
  }
  // Errores y avisos por separado: si no, el spam de logs los deja fuera.
  const errs = await r("consola", { desde: marca, tipos: "error,excepcion,assert", max: 200 });
  const avs = await r("consola", { desde: marca, tipos: "aviso", max: 500 });
  const logs = await r("consola", { desde: marca, tipos: "log", max: 1000 });
  res.errores = agrupar(errs.entradas, num(opts.max, 15), true);
  res.totalErrores = errs.entradas.length;
  res.avisos = agrupar(avs.entradas, 15);
  res.logs = agrupar(logs.entradas, num(opts.logs, 25));
  out(res);
}

// Junta los mensajes repetidos o parecidos (mismo texto salvo nombres con _ o números):
// [{msg, veces, ejemplos?, pila?}] en orden de primera aparición.
function agrupar(entradas, max, conPila = false) {
  const m = new Map();
  const forma = (t) => t.replace(/[\w.-]*[_\d][\w.-]*/g, "#");
  for (const e of entradas) {
    const k = forma(e.msg);
    const g = m.get(k);
    if (g) {
      g.veces++;
      if (g.ejemplos && g.ejemplos.length < 6 && !g.ejemplos.includes(e.msg)) g.ejemplos.push(e.msg);
    } else m.set(k, { msg: e.msg, veces: 1, ejemplos: [e.msg], ...(conPila && e.pila ? { pila: e.pila.split("\n").slice(0, 4).join("\n") } : {}) });
  }
  return [...m.values()].slice(0, max).map((g) => {
    const distintos = g.ejemplos.length;
    if (distintos <= 1) delete g.ejemplos;
    else { g.msg = forma(g.msg).replace(/#/g, "…"); g.ejemplos = g.ejemplos.map((x) => x.slice(0, 120)); }
    return g.veces === 1 && !g.pila ? g.msg : g;
  });
}

async function capturaGame(salida, extra = {}) {
  const c = await r("captura", { vista: "game", salida, ...extra });
  if (!c.pendiente) return c;
  // ScreenCapture escribe el PNG al final del fotograma.
  const ini = Date.now();
  let tam = -1;
  while (Date.now() - ini < 20000) {
    await dormir(150);
    if (fs.existsSync(salida)) {
      const t = fs.statSync(salida).size;
      if (t > 0 && t === tam) return { salida, bytes: t, modo: "game-view" };
      tam = t;
    }
  }
  return { salida, error: "Unity no ha escrito la captura (¿Game view cerrada o minimizada?). Prueba --camara" };
}

// Lo lanzado desde la app de Claude (de la Tienda) escribe AppData en su LocalCache: se mira en los dos sitios
// y gana el más reciente.
function enAppData(raiz, ...rel) {
  const home = os.homedir();
  const cands = [path.join(home, "AppData", raiz, ...rel)];
  const paquetes = path.join(home, "AppData", "Local", "Packages");
  try {
    for (const d of fs.readdirSync(paquetes)) if (/^Claude_/i.test(d)) cands.push(path.join(paquetes, d, "LocalCache", raiz, ...rel));
  } catch { }
  const hay = cands.filter((f) => fs.existsSync(f));
  return hay.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0] || cands[0];
}

function rutaPlayerLog(empresa, producto, previo) {
  return enAppData("LocalLow", empresa, producto, previo ? "Player-prev.log" : "Player.log");
}

function datosProducto(p) {
  const txt = fs.readFileSync(path.join(p, "ProjectSettings", "ProjectSettings.asset"), "utf8");
  return { empresa: txt.match(/companyName:\s*(.*)/)?.[1].trim(), producto: txt.match(/productName:\s*(.*)/)?.[1].trim() };
}

function cola(texto, lineas, filtro) {
  let ls = texto.split(/\r?\n/);
  if (filtro) ls = ls.filter((l) => l.toLowerCase().includes(String(filtro).toLowerCase()));
  return ls.slice(-lineas);
}

async function jugar(opts) {
  const p = proyecto(opts, true);
  const { empresa, producto } = datosProducto(p);
  let exe = str(opts.exe);
  if (!exe) {
    const b = path.join(p, "Build");
    const cands = fs.existsSync(b) ? fs.readdirSync(b).filter((f) => f.endsWith(".exe") && !/CrashHandler/i.test(f)) : [];
    if (!cands.length) fail("no hay ningún .exe en Build/: haz 'buho-unity build' o pasa --exe");
    exe = path.join(b, cands[0]);
  }
  exe = path.resolve(p, exe);
  const args = (str(opts.args) || "").split(" ").filter(Boolean);
  let dirCapt = str(opts.capturas);
  if (dirCapt) { dirCapt = path.resolve(dirCapt); fs.mkdirSync(dirCapt, { recursive: true }); if (!args.includes("-screenshot")) args.push("-screenshot", dirCapt); }
  const antes = dirCapt ? new Set(fs.readdirSync(dirCapt)) : null;
  const segundos = num(opts.segundos, 60);
  const ini = Date.now();
  // Por defecto no molesta: ventana pequeña en una esquina, detrás y sin quitar el foco. --primer-plano = como antes.
  const primerPlano = !!opts["primer-plano"];
  let res;
  if (primerPlano || process.platform !== "win32") {
    res = spawnSync(exe, args, { timeout: (segundos + 30) * 1000, windowsHide: false });
  } else {
    const [w, h] = (str(opts.ventana) || "640x360").split("x").map(Number);
    const extra = ["-screen-fullscreen", "0", "-screen-width", String(w), "-screen-height", String(h)];
    const todos = [...args];
    for (let i = 0; i < extra.length; i += 2) if (!args.includes(extra[i])) todos.push(extra[i], extra[i + 1]);
    const linea = todos.map((a) => (/\s/.test(a) ? `"${a}"` : a)).join(" ");
    const ps = spawnSync("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(REPO, "lib", "jugar_fondo.ps1"),
      "-Exe", exe, "-ArgsLinea", linea, "-Segundos", String(segundos), "-Ancho", String(w), "-Alto", String(h)],
      { timeout: (segundos + 60) * 1000, windowsHide: true, encoding: "utf8" });
    const sal = (ps.stdout || "").trim().split(/\r?\n/).pop();
    res = sal === "CORTADO" ? { status: null, error: { code: "ETIMEDOUT" } } : { status: sal && /^-?\d+$/.test(sal) ? Number(sal) >>> 0 : null, error: ps.error };
  }
  const log = rutaPlayerLog(empresa, producto);
  const texto = fs.existsSync(log) ? fs.readFileSync(log, "utf8") : "";
  const ls = texto.split(/\r?\n/);
  out({
    exe, args, segundos: Math.round((Date.now() - ini) / 1000), codigo: res.status, codigoHex: res.status != null && res.status > 255 ? "0x" + (res.status >>> 0).toString(16).toUpperCase() : undefined, cortado: res.error?.code === "ETIMEDOUT",
    capturas: dirCapt ? fs.readdirSync(dirCapt).filter((f) => !antes.has(f)).map((f) => path.join(dirCapt, f)) : undefined,
    errores: ls.filter((l) => /Exception|error/i.test(l) && !/^\s+at /.test(l)).slice(-20),
    log: cola(texto, num(opts.lineas, 40), opts.filtro), playerLog: log,
  });
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  OPTS = opts;
  const cmd = opts._[0];
  const a1 = opts._[1], a2 = opts._[2];
  const sinPuente = new Set([undefined, "ayuda", "help", "--help", "-h", "version", "--version", "skill", "instalar", "abrir", "jugar", "log-jugador", "log-editor"]);
  if (!sinPuente.has(cmd)) await comprobarProyecto();
  switch (cmd) {
    case undefined: case "ayuda": case "help": case "--help": case "-h": return console.log(AYUDA);
    case "version": case "--version": return out({ version: VERSION });
    case "skill": return out({ skill: path.join(REPO, "SKILL.md") });
    case "instalar": return instalar(opts);
    case "abrir": return abrir(opts);
    case "ping": return out(await r("ping"));
    case "estado": return out(await r("estado"));
    case "cerrar": return out(await r("cerrar", { guardar: !!opts.guardar, descartar: !!opts.descartar }));
    case "refrescar": return refrescar(opts);
    case "compilacion": return out(await r("compilacion"));
    case "consola": return out(await r("consola", { desde: opts.desde !== undefined ? num(opts.desde) : undefined, max: num(opts.max, 100), tipos: str(opts.tipos), filtro: str(opts.filtro), unity: !!opts.unity, pila: !!opts.pila }));
    case "limpiar-consola": return out(await r("limpiar-consola"));
    case "ejecutar": {
      if (!a1) fail("falta Tipo.Metodo");
      if (opts.refrescar) { await r("refrescar", {}); await esperarQuieto({ minimo: 2.5 }); }
      return out(await r("ejecutar", { metodo: a1, args: opts._.slice(2).map(valorArg) }));
    }
    case "menu": if (!a1) fail("falta la ruta del menú"); return out(await r("menu", { ruta: a1 }));
    case "cs": return out(await r("cs", { codigo: leerCodigo(a1), completo: !!opts.completo, usings: str(opts.usings) }));
    case "play": return play(opts);
    case "stop": {
      const s = await r("stop");
      if (s.saliendo) { const t = Date.now(); while (Date.now() - t < 60000) { try { const q = await r("ping", {}, { timeout: 5000, esperaConexion: 60000 }); if (!q.play && !q.cambiandoPlay) break; } catch { } await dormir(300); } }
      return out(s);
    }
    case "pausa": return out(await r("pausa", opts.on !== undefined ? { on: opts.on === "true" || opts.on === true } : {}));
    case "paso": return out(await r("paso"));
    case "captura": {
      const salida = path.resolve(a1 || path.join(os.tmpdir(), "buho-unity-captura.png"));
      const extra = { ancho: opts.ancho ? num(opts.ancho) : undefined, alto: opts.alto ? num(opts.alto) : undefined, objeto: str(opts.objeto), desde: str(opts.desde), mirar: str(opts.mirar), camara: opts.camara };
      if ((str(opts.vista) || "game") === "game") return out(await capturaGame(salida, extra));
      return out(await r("captura", { vista: opts.vista, salida, ...extra }));
    }
    case "escenas": return out(await r("escenas"));
    case "abrir-escena": if (!a1) fail("falta la escena"); return out(await r("abrir-escena", { ruta: a1, guardar: !!opts.guardar, descartar: !!opts.descartar, sumar: !!opts.sumar }));
    case "guardar": return out(await r("guardar"));
    case "jerarquia": return out(await r("jerarquia", { profundidad: num(opts.profundidad, 2), componentes: !!opts.componentes, raiz: str(opts.raiz), max: num(opts.max, 400) }));
    case "buscar": return out(await r("buscar", { texto: a1, componente: str(opts.componente), tag: str(opts.tag), capa: str(opts.capa), inactivos: !opts.activos, max: num(opts.max, 100) }));
    case "objeto": if (!a1) fail("falta el objeto"); return out(await r("objeto", { objeto: a1, componente: str(opts.componente), propiedades: !opts["sin-propiedades"], max: num(opts.max, 60) }));
    case "propiedad": {
      if (opts._.length < 4) fail("uso: propiedad <objeto> <Componente> <campo> [valor]");
      const args = { objeto: a1, componente: a2, campo: opts._[3] };
      if (opts._.length > 4) args.valor = opts._.slice(4).join(" ");
      return out(await r("propiedad", args));
    }
    case "seleccionar": if (!a1) fail("falta el objeto"); return out(await r("seleccionar", { objeto: a1, encuadrar: !!opts.encuadrar }));
    case "importar": if (!a1) fail("falta el archivo"); return out(await r("importar", { origen: path.resolve(a1), destino: str(opts.en) || "Assets/Importado" }));
    case "assets": return out(await r("assets", { filtro: a1 || "", carpeta: str(opts.carpeta), max: num(opts.max, 100) }));
    case "build": {
      const b = await r("build", { salida: str(opts.salida), escenas: str(opts.escenas), objetivo: str(opts.objetivo) || "win64", desarrollo: !!opts.desarrollo, guardar: !!opts.guardar },
        { timeout: num(opts.timeout, 3600) * 1000 });
      out(b);
      if (!b.ok) process.exitCode = 2;
      return;
    }
    case "ultimo-build": return out(await r("ultimo-build"));
    case "jugar": return jugar(opts);
    case "log-jugador": {
      const p = proyecto(opts, true);
      const { empresa, producto } = datosProducto(p);
      const f = rutaPlayerLog(empresa, producto, !!opts.previo);
      if (!fs.existsSync(f)) fail(`no hay log del jugador en ${f} (¿se ha ejecutado el build?)`);
      return out({ archivo: f, modificado: fs.statSync(f).mtime, lineas: cola(fs.readFileSync(f, "utf8"), num(opts.lineas, 80), opts.filtro) });
    }
    case "log-editor": {
      const f = enAppData("Local", "Unity", "Editor", "Editor.log");
      if (!fs.existsSync(f)) fail(`no hay ${f}`);
      return out({ archivo: f, lineas: cola(fs.readFileSync(f, "utf8"), num(opts.lineas, 80), opts.filtro) });
    }
    default: fail(`orden desconocida: ${cmd} (buho-unity ayuda)`);
  }
}

main().catch((e) => fail(e.message || String(e)));
