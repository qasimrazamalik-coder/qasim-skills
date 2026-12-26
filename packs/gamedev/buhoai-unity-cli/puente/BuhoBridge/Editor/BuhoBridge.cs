// Búho Bridge: servidor local para que buho-unity (y cualquier agente) maneje el editor de Unity ABIERTO.
// - Escucha en 127.0.0.1:47360 (o el siguiente libre) una línea JSON por conexión: {"cmd":"estado","args":{...}}
//   y contesta otra línea JSON {"ok":true,"r":...} o {"ok":false,"error":"..."}.
// - Las órdenes se ejecutan en el hilo principal (cola leída en EditorApplication.update). Si Unity no tiene el foco,
//   se le despierta con un mensaje a su ventana para que la cola no espere.
// - Sobrevive a las recargas de dominio: cierra el puerto antes de recargar y lo vuelve a abrir al cargar
//   ([InitializeOnLoad]); la consola y los mensajes de compilación se guardan en SessionState.
// - Solo editor (asmdef de editor): no entra en el build.
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEngine;

namespace BuhoBridge
{
    [InitializeOnLoad]
    public static class BuhoServidor
    {
        public const string Version = "0.1.0";
        public const int PuertoBase = 47360;

        public static int Puerto { get; private set; }
        static TcpListener listener;
        static Thread hilo;
        static volatile bool parando;
        static readonly ConcurrentQueue<Peticion> cola = new ConcurrentQueue<Peticion>();
        static IntPtr ventana = IntPtr.Zero;
        public static volatile string Ocupado; // orden que se está ejecutando en el hilo principal
        static string instantanea = "{}";      // estado rápido (se actualiza en el hilo principal)
        static double ultimaInstantanea;

        class Peticion
        {
            public string Cmd;
            public Dictionary<string, object> Args;
            public string Respuesta;
            public readonly ManualResetEventSlim Hecho = new ManualResetEventSlim(false);
        }

        static BuhoServidor()
        {
            if (Application.isBatchMode && Environment.GetEnvironmentVariable("BUHO_BRIDGE_BATCH") != "1") return;
            BuhoConsola.Iniciar();
            BuhoCSharp.Iniciar(EditorApplication.applicationContentsPath);
            AssemblyReloadEvents.beforeAssemblyReload += Parar;
            EditorApplication.quitting += Parar;
            EditorApplication.update += Bombear;
            EditorApplication.playModeStateChanged += BuhoComandos.CambioPlay;
            try { ventana = System.Diagnostics.Process.GetCurrentProcess().MainWindowHandle; } catch { }
            Arrancar();
        }

        static void Arrancar()
        {
            int preferido = PuertoBase;
            var env = Environment.GetEnvironmentVariable("BUHO_UNITY_PORT");
            if (!string.IsNullOrEmpty(env) && int.TryParse(env, out var p)) preferido = p;
            var conf = Path.Combine("UserSettings", "BuhoBridge.json");
            try
            {
                if (File.Exists(conf) && BuhoJson.Parse(File.ReadAllText(conf)) is Dictionary<string, object> d && d.TryGetValue("puerto", out var pp))
                    preferido = Convert.ToInt32(pp);
            }
            catch { }
            // El puerto de la sesión anterior (antes de una recarga) primero, para que el CLI no lo pierda.
            int anterior = SessionState.GetInt("buho.puerto", 0);
            var candidatos = new List<int>();
            if (anterior > 0) candidatos.Add(anterior);
            for (int i = 0; i < 10; i++) candidatos.Add(preferido + i);
            for (int intento = 0; intento < 20 && listener == null; intento++)
            {
                foreach (var c in candidatos)
                {
                    try
                    {
                        var l = new TcpListener(IPAddress.Loopback, c);
                        l.Server.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ExclusiveAddressUse, true);
                        l.Start();
                        listener = l;
                        Puerto = c;
                        break;
                    }
                    catch (SocketException) { }
                }
                if (listener == null) Thread.Sleep(100); // el socket de antes de la recarga aún se está cerrando
            }
            if (listener == null) { Debug.LogWarning("[BuhoBridge] no hay ningún puerto libre entre " + preferido + " y " + (preferido + 9)); return; }
            SessionState.SetInt("buho.puerto", Puerto);
            EscribirPuerto();
            parando = false;
            hilo = new Thread(Escuchar) { IsBackground = true, Name = "BuhoBridge" };
            hilo.Start();
        }

        static void EscribirPuerto()
        {
            try
            {
                Directory.CreateDirectory(Path.Combine("Library", "BuhoBridge"));
                File.WriteAllText(Path.Combine("Library", "BuhoBridge", "puerto.json"),
                    BuhoJson.Write(new Dictionary<string, object> { { "puerto", Puerto }, { "pid", System.Diagnostics.Process.GetCurrentProcess().Id }, { "version", Version } }));
            }
            catch { }
        }

        static void Parar()
        {
            parando = true;
            BuhoConsola.Guardar();
            try { listener?.Stop(); } catch { }
            listener = null;
            // Lo que estaba en cola no se va a ejecutar: se contesta para que el CLI reintente.
            while (cola.TryDequeue(out var p))
            {
                p.Respuesta = Error("Unity está recargando (recarga de dominio); vuelve a intentarlo", true);
                p.Hecho.Set();
            }
        }

        static void Escuchar()
        {
            var l = listener;
            while (!parando && l != null)
            {
                TcpClient cli;
                try { cli = l.AcceptTcpClient(); }
                catch { break; }
                ThreadPool.QueueUserWorkItem(_ => Atender(cli));
            }
        }

        static void Atender(TcpClient cli)
        {
            try
            {
                using (cli)
                {
                    cli.NoDelay = true;
                    var s = cli.GetStream();
                    var linea = LeerLinea(s);
                    if (linea == null) return;
                    string resp;
                    try { resp = Resolver(linea); }
                    catch (Exception e) { resp = Error(e.Message); }
                    var bytes = Encoding.UTF8.GetBytes(resp + "\n");
                    s.Write(bytes, 0, bytes.Length);
                    s.Flush();
                }
            }
            catch { }
        }

        static string LeerLinea(NetworkStream s)
        {
            var ms = new MemoryStream();
            var buf = new byte[65536];
            while (true)
            {
                int n = s.Read(buf, 0, buf.Length);
                if (n <= 0) break;
                int nl = Array.IndexOf(buf, (byte)'\n', 0, n);
                if (nl >= 0) { ms.Write(buf, 0, nl); break; }
                ms.Write(buf, 0, n);
            }
            return ms.Length == 0 ? null : Encoding.UTF8.GetString(ms.ToArray());
        }

        static string Resolver(string linea)
        {
            var req = BuhoJson.Parse(linea) as Dictionary<string, object>;
            if (req == null) return Error("petición no válida");
            var cmd = req.TryGetValue("cmd", out var c) ? c as string : null;
            var args = req.TryGetValue("args", out var a) ? a as Dictionary<string, object> ?? new Dictionary<string, object>() : new Dictionary<string, object>();
            if (string.IsNullOrEmpty(cmd)) return Error("falta cmd");

            // Contestadas desde este hilo, aunque el hilo principal esté ocupado (compilando, en un build...).
            if (cmd == "ping")
                return instantanea == "{}" ? Error("el puente está arrancando (recién recargado)", true) : "{\"ok\":true,\"r\":" + instantanea + "}";

            // C#: se compila aquí (fuera del hilo principal) y luego se ejecuta en el principal.
            if (cmd == "cs")
            {
                var comp = BuhoCSharp.Compilar(args);
                if (comp.error != null) return BuhoJson.Write(new Dictionary<string, object> { { "ok", false }, { "error", comp.error }, { "compilacion", true } });
                args["_ensamblado"] = comp.bytes;
            }

            var p = new Peticion { Cmd = cmd, Args = args };
            cola.Enqueue(p);
            Despertar();
            double espera = args.TryGetValue("timeout", out var t) ? Convert.ToDouble(t) : 1800;
            if (!p.Hecho.Wait(TimeSpan.FromSeconds(espera)))
                return Error("Unity no ha contestado en " + espera + " s (sigue en cola u ocupado con: " + (Ocupado ?? "?") + ")");
            return p.Respuesta;
        }

        // Sin foco, Unity duerme entre fotogramas del editor: un mensaje a su ventana lo despierta.
        [DllImport("user32.dll")] static extern bool PostMessage(IntPtr hWnd, uint msg, IntPtr w, IntPtr l);
        static void Despertar()
        {
            try { if (ventana != IntPtr.Zero) PostMessage(ventana, 0 /* WM_NULL */, IntPtr.Zero, IntPtr.Zero); } catch { }
        }

        static void Bombear()
        {
            if (ventana == IntPtr.Zero)
                try { ventana = System.Diagnostics.Process.GetCurrentProcess().MainWindowHandle; } catch { }
            double ahora = EditorApplication.timeSinceStartup;
            if (ahora - ultimaInstantanea > 0.25 || !cola.IsEmpty)
            {
                ultimaInstantanea = ahora;
                try { instantanea = BuhoJson.Write(BuhoComandos.EstadoRapido()); } catch { }
            }
            int hechas = 0;
            while (hechas++ < 20 && cola.TryDequeue(out var p))
            {
                Ocupado = p.Cmd;
                try { instantanea = BuhoJson.Write(BuhoComandos.EstadoRapido()); } catch { } // ping ve qué se está haciendo
                try
                {
                    var r = BuhoComandos.Ejecutar(p.Cmd, p.Args);
                    p.Respuesta = BuhoJson.Write(new Dictionary<string, object> { { "ok", true }, { "r", r } });
                }
                catch (BuhoError e) { p.Respuesta = Error(e.Message); }
                catch (System.Reflection.TargetInvocationException e) { p.Respuesta = Error(Excepcion(e.InnerException ?? e)); }
                catch (Exception e) { p.Respuesta = Error(Excepcion(e)); }
                finally { Ocupado = null; p.Hecho.Set(); }
                try { instantanea = BuhoJson.Write(BuhoComandos.EstadoRapido()); } catch { }
            }
            BuhoComandos.Tic();
        }

        public static string Excepcion(Exception e) => e.GetType().Name + ": " + e.Message + "\n" + e.StackTrace;

        public static string Error(string msg, bool recarga = false) =>
            BuhoJson.Write(new Dictionary<string, object> { { "ok", false }, { "error", msg }, { "recarga", recarga } });
    }

    public class BuhoError : Exception { public BuhoError(string m) : base(m) { } }

    // ---------- consola y compilación (sobreviven a la recarga) ----------

    public static class BuhoConsola
    {
        public class Entrada { public long n; public string tipo; public string msg; public string pila; public double t; }

        static readonly List<Entrada> entradas = new List<Entrada>();
        static readonly object cerrojo = new object();
        static long contador;
        public static readonly List<Dictionary<string, object>> Compilacion = new List<Dictionary<string, object>>();
        public static long CompilacionesHechas;
        public static bool Compilando;
        public static double FinCompilacion;

        public static void Iniciar()
        {
            Cargar();
            Application.logMessageReceivedThreaded += Recibir;
            CompilationPipeline.compilationStarted += _ => { lock (cerrojo) { Compilacion.Clear(); Compilando = true; } };
            CompilationPipeline.assemblyCompilationFinished += (asm, msgs) =>
            {
                lock (cerrojo)
                    foreach (var m in msgs)
                        Compilacion.Add(new Dictionary<string, object> {
                            { "tipo", m.type == CompilerMessageType.Error ? "error" : m.type == CompilerMessageType.Warning ? "aviso" : "info" },
                            { "archivo", m.file }, { "linea", m.line }, { "columna", m.column }, { "msg", m.message }, { "ensamblado", Path.GetFileName(asm) } });
            };
            CompilationPipeline.compilationFinished += _ =>
            {
                lock (cerrojo) { Compilando = false; CompilacionesHechas++; FinCompilacion = EditorApplication.timeSinceStartup; }
                Guardar();
            };
        }

        static void Recibir(string msg, string pila, LogType tipo)
        {
            lock (cerrojo)
            {
                entradas.Add(new Entrada
                {
                    n = ++contador,
                    tipo = tipo == LogType.Log ? "log" : tipo == LogType.Warning ? "aviso" : tipo == LogType.Exception ? "excepcion" : tipo == LogType.Assert ? "assert" : "error",
                    msg = msg,
                    pila = tipo == LogType.Log || tipo == LogType.Warning ? null : Recortar(pila, 1500),
                    t = DateTime.UtcNow.Subtract(new DateTime(1970, 1, 1)).TotalSeconds,
                });
                if (entradas.Count > 3000) entradas.RemoveRange(0, entradas.Count - 3000);
            }
        }

        static string Recortar(string s, int n) => s == null ? null : s.Length > n ? s.Substring(0, n) + "…" : s;

        public static long Ultimo { get { lock (cerrojo) return contador; } }

        public static List<Dictionary<string, object>> Leer(long desde, int max, string tipos, string filtro)
        {
            var out_ = new List<Dictionary<string, object>>();
            lock (cerrojo)
            {
                for (int i = entradas.Count - 1; i >= 0 && out_.Count < max; i--)
                {
                    var e = entradas[i];
                    if (e.n <= desde) break;
                    if (tipos != null && tipos.IndexOf(e.tipo, StringComparison.Ordinal) < 0) continue;
                    if (filtro != null && e.msg.IndexOf(filtro, StringComparison.OrdinalIgnoreCase) < 0) continue;
                    var d = new Dictionary<string, object> { { "n", e.n }, { "tipo", e.tipo }, { "msg", e.msg } };
                    if (e.pila != null) d["pila"] = e.pila;
                    out_.Add(d);
                }
            }
            out_.Reverse();
            return out_;
        }

        public static Dictionary<string, object> Contar(long desde)
        {
            int log = 0, av = 0, err = 0;
            lock (cerrojo)
                foreach (var e in entradas)
                {
                    if (e.n <= desde) continue;
                    if (e.tipo == "log") log++; else if (e.tipo == "aviso") av++; else err++;
                }
            return new Dictionary<string, object> { { "logs", log }, { "avisos", av }, { "errores", err } };
        }

        public static void Limpiar() { lock (cerrojo) entradas.Clear(); }

        public static List<Dictionary<string, object>> MensajesCompilacion() { lock (cerrojo) return new List<Dictionary<string, object>>(Compilacion); }

        public static void Guardar()
        {
            try
            {
                lock (cerrojo)
                {
                    var l = new List<object>();
                    int ini = Math.Max(0, entradas.Count - 1500);
                    for (int i = ini; i < entradas.Count; i++)
                    {
                        var e = entradas[i];
                        l.Add(new Dictionary<string, object> { { "n", e.n }, { "tipo", e.tipo }, { "msg", e.msg }, { "pila", e.pila }, { "t", e.t } });
                    }
                    SessionState.SetString("buho.consola", BuhoJson.Write(l));
                    SessionState.SetString("buho.contador", contador.ToString());
                    SessionState.SetString("buho.compilacion", BuhoJson.Write(Compilacion));
                    SessionState.SetString("buho.compilaciones", CompilacionesHechas.ToString());
                }
            }
            catch { }
        }

        static void Cargar()
        {
            try
            {
                long.TryParse(SessionState.GetString("buho.contador", "0"), out contador);
                long.TryParse(SessionState.GetString("buho.compilaciones", "0"), out CompilacionesHechas);
                if (BuhoJson.Parse(SessionState.GetString("buho.consola", "[]")) is List<object> l)
                    foreach (Dictionary<string, object> d in l)
                        entradas.Add(new Entrada { n = Convert.ToInt64(d["n"]), tipo = (string)d["tipo"], msg = (string)d["msg"], pila = d["pila"] as string, t = Convert.ToDouble(d["t"]) });
                if (BuhoJson.Parse(SessionState.GetString("buho.compilacion", "[]")) is List<object> c)
                    foreach (Dictionary<string, object> d in c) Compilacion.Add(d);
            }
            catch { }
        }
    }
}
