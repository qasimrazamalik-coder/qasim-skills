// Órdenes del puente. Todas se ejecutan en el hilo principal del editor.
#pragma warning disable 0618 // InstanceID: se mantiene por compatibilidad con Unity 2022–6.3
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEditorInternal;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace BuhoBridge
{
    public static class BuhoComandos
    {
        const string VarArgs = "BUHO_UNITY_ARGS";

        public static object Ejecutar(string cmd, Dictionary<string, object> a)
        {
            switch (cmd)
            {
                case "estado": return Estado();
                case "refrescar": return Refrescar(a);
                case "compilacion": return Compilacion();
                case "consola": return Consola(a);
                case "limpiar-consola": return LimpiarConsola();
                case "ejecutar": return EjecutarMetodo(a);
                case "menu": return Menu(a);
                case "cs": return BuhoCSharp.Ejecutar(a);
                case "play": return Play(a);
                case "stop": return Stop();
                case "pausa": EditorApplication.isPaused = B(a, "on", !EditorApplication.isPaused); return new Dictionary<string, object> { { "pausado", EditorApplication.isPaused } };
                case "paso": EditorApplication.Step(); return new Dictionary<string, object> { { "frame", Time.frameCount } };
                case "captura": return Captura(a);
                case "escenas": return Escenas();
                case "abrir-escena": return AbrirEscena(a);
                case "guardar": return Guardar(a);
                case "jerarquia": return Jerarquia(a);
                case "buscar": return Buscar(a);
                case "objeto": return Detalle(Encontrar(S(a, "objeto")), a);
                case "propiedad": return Propiedad(a);
                case "seleccionar": return Seleccionar(a);
                case "importar": return Importar(a);
                case "assets": return Assets(a);
                case "build": return Build(a);
                case "ultimo-build": return BuhoJson.Parse(SessionState.GetString("buho.build", "null"));
                case "cerrar": return Cerrar(a);
                default: throw new BuhoError("orden desconocida: " + cmd);
            }
        }

        // ---------- utilidades ----------

        static string S(Dictionary<string, object> a, string k, string def = null) => a.TryGetValue(k, out var v) && v != null ? Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture) : def;
        static bool B(Dictionary<string, object> a, string k, bool def = false) => a.TryGetValue(k, out var v) && v != null ? (v is bool b ? b : Convert.ToString(v) == "true" || Convert.ToString(v) == "1") : def;
        static int I(Dictionary<string, object> a, string k, int def) => a.TryGetValue(k, out var v) && v != null ? Convert.ToInt32(v, System.Globalization.CultureInfo.InvariantCulture) : def;
        static double D(Dictionary<string, object> a, string k, double def) => a.TryGetValue(k, out var v) && v != null ? Convert.ToDouble(v, System.Globalization.CultureInfo.InvariantCulture) : def;

        public static string Ruta(Transform t)
        {
            if (t == null) return null;
            var partes = new List<string>();
            for (var x = t; x != null; x = x.parent) partes.Add(x.name);
            partes.Reverse();
            return string.Join("/", partes);
        }

        static string Proyecto => Directory.GetCurrentDirectory().Replace('\\', '/');

        static string Absoluta(string p) => string.IsNullOrEmpty(p) ? p : Path.GetFullPath(Path.IsPathRooted(p) ? p : Path.Combine(Proyecto, p));

        static List<string> Sucias()
        {
            var l = new List<string>();
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                var s = SceneManager.GetSceneAt(i);
                if (s.isDirty) l.Add(string.IsNullOrEmpty(s.path) ? "(sin guardar) " + s.name : s.path);
            }
            return l;
        }

        // ---------- estado ----------

        public static Dictionary<string, object> EstadoRapido()
        {
            var s = SceneManager.GetActiveScene();
            return new Dictionary<string, object> {
                { "puente", BuhoServidor.Version }, { "puerto", BuhoServidor.Puerto }, { "proyecto", Proyecto },
                { "escena", s.path }, { "play", EditorApplication.isPlaying }, { "cambiandoPlay", EditorApplication.isPlayingOrWillChangePlaymode != EditorApplication.isPlaying },
                { "pausado", EditorApplication.isPaused }, { "compilando", EditorApplication.isCompiling || BuhoConsola.Compilando },
                { "actualizando", EditorApplication.isUpdating }, { "erroresCompilacion", EditorUtility.scriptCompilationFailed },
                { "compilaciones", BuhoConsola.CompilacionesHechas }, { "consola", BuhoConsola.Ultimo }, { "ocupado", BuhoServidor.Ocupado },
                { "foco", InternalEditorUtility.isApplicationActive }, { "t", Math.Round(EditorApplication.timeSinceStartup, 2) },
            };
        }

        static object Estado()
        {
            var d = EstadoRapido();
            d["unity"] = Application.unityVersion;
            d["producto"] = PlayerSettings.productName;
            d["empresa"] = PlayerSettings.companyName;
            d["pid"] = System.Diagnostics.Process.GetCurrentProcess().Id;
            d["pipeline"] = GraphicsSettings.currentRenderPipeline != null ? GraphicsSettings.currentRenderPipeline.name : "Built-in";
            d["objetivo"] = EditorUserBuildSettings.activeBuildTarget.ToString();
            d["runInBackground"] = PlayerSettings.runInBackground;
            var escenas = new List<object>();
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                var s = SceneManager.GetSceneAt(i);
                escenas.Add(new Dictionary<string, object> { { "ruta", s.path }, { "nombre", s.name }, { "cargada", s.isLoaded }, { "cambios", s.isDirty }, { "raices", s.isLoaded ? s.rootCount : 0 } });
            }
            d["escenas"] = escenas;
            d["sinGuardar"] = Sucias();
            d["seleccion"] = Selection.gameObjects.Select(g => (object)Ruta(g.transform)).ToList();
            d["contadores"] = BuhoConsola.Contar(SessionStateLong("buho.limpiada"));
            var errs = BuhoConsola.MensajesCompilacion().Where(m => (string)m["tipo"] == "error").Take(10).ToList();
            if (errs.Count > 0) d["ultimosErroresCompilacion"] = errs;
            d["argsPlay"] = Environment.GetEnvironmentVariable(VarArgs);
            d["buildsEnEscenas"] = EditorBuildSettings.scenes.Where(x => x.enabled).Select(x => (object)x.path).ToList();
            return d;
        }

        static long SessionStateLong(string k) { long.TryParse(SessionState.GetString(k, "0"), out var v); return v; }

        // ---------- compilar ----------

        static object Refrescar(Dictionary<string, object> a)
        {
            long antes = BuhoConsola.CompilacionesHechas;
            AssetDatabase.Refresh(B(a, "forzar") ? ImportAssetOptions.ForceUpdate : ImportAssetOptions.Default);
            if (B(a, "compilar")) UnityEditor.Compilation.CompilationPipeline.RequestScriptCompilation();
            return new Dictionary<string, object> {
                { "compilaciones", antes }, { "compilando", EditorApplication.isCompiling }, { "consola", BuhoConsola.Ultimo } };
        }

        static object Compilacion()
        {
            var m = BuhoConsola.MensajesCompilacion();
            return new Dictionary<string, object> {
                { "compilaciones", BuhoConsola.CompilacionesHechas }, { "compilando", EditorApplication.isCompiling },
                { "fallo", EditorUtility.scriptCompilationFailed },
                { "errores", m.Where(x => (string)x["tipo"] == "error").ToList() },
                { "avisos", m.Where(x => (string)x["tipo"] == "aviso").Take(60).ToList() },
                { "totalAvisos", m.Count(x => (string)x["tipo"] == "aviso") } };
        }

        // ---------- consola ----------

        static object Consola(Dictionary<string, object> a)
        {
            if (B(a, "unity")) return ConsolaUnity(a);
            long desde = (long)D(a, "desde", SessionStateLong("buho.limpiada"));
            return new Dictionary<string, object> {
                { "ultimo", BuhoConsola.Ultimo },
                { "entradas", BuhoConsola.Leer(desde, I(a, "max", 100), S(a, "tipos"), S(a, "filtro")) } };
        }

        // Lo que enseña la ventana Console de Unity (incluye lo de antes de cargar el puente), por reflexión.
        static object ConsolaUnity(Dictionary<string, object> a)
        {
            var asm = typeof(EditorWindow).Assembly;
            var le = asm.GetType("UnityEditor.LogEntries");
            var entT = asm.GetType("UnityEditor.LogEntry");
            if (le == null || entT == null) throw new BuhoError("esta versión de Unity no expone LogEntries");
            var bf = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
            int max = I(a, "max", 100);
            string tipos = S(a, "tipos"), filtro = S(a, "filtro");
            var out_ = new List<object>();
            int total = (int)le.GetMethod("StartGettingEntries", bf).Invoke(null, null);
            try
            {
                var ent = Activator.CreateInstance(entT);
                var get = le.GetMethod("GetEntryInternal", bf);
                var fMsg = entT.GetField("message"); var fMode = entT.GetField("mode");
                var fFile = entT.GetField("file"); var fLine = entT.GetField("line");
                for (int i = total - 1; i >= 0 && out_.Count < max; i--)
                {
                    get.Invoke(null, new object[] { i, ent });
                    string msg = (string)fMsg.GetValue(ent);
                    int mode = Convert.ToInt32(fMode.GetValue(ent));
                    string tipo = (mode & (1 | 2 | 16 | 64 | 256 | 2048 | 131072 | 1048576)) != 0 ? "error" : (mode & (128 | 512 | 4096 | 524288)) != 0 ? "aviso" : "log";
                    if (tipos != null && !tipos.Contains(tipo)) continue;
                    if (filtro != null && msg.IndexOf(filtro, StringComparison.OrdinalIgnoreCase) < 0) continue;
                    var nl = msg.IndexOf('\n');
                    out_.Add(new Dictionary<string, object> { { "tipo", tipo }, { "msg", B(a, "pila") || nl < 0 ? msg : msg.Substring(0, nl) }, { "archivo", fFile.GetValue(ent) }, { "linea", fLine.GetValue(ent) } });
                }
            }
            finally { le.GetMethod("EndGettingEntries", bf).Invoke(null, null); }
            out_.Reverse();
            return new Dictionary<string, object> { { "total", total }, { "entradas", out_ } };
        }

        static object LimpiarConsola()
        {
            var le = typeof(EditorWindow).Assembly.GetType("UnityEditor.LogEntries");
            le?.GetMethod("Clear", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)?.Invoke(null, null);
            SessionState.SetString("buho.limpiada", BuhoConsola.Ultimo.ToString());
            return new Dictionary<string, object> { { "limpiada", true }, { "consola", BuhoConsola.Ultimo } };
        }

        // ---------- ejecutar ----------

        static object EjecutarMetodo(Dictionary<string, object> a)
        {
            var nombre = S(a, "metodo") ?? throw new BuhoError("falta el método (Tipo.Metodo)");
            int punto = nombre.LastIndexOf('.');
            if (punto < 1) throw new BuhoError("escribe Tipo.Metodo, p. ej. BZSetup.BuildAll");
            string tipo = nombre.Substring(0, punto), metodo = nombre.Substring(punto + 1);
            var argsL = a.TryGetValue("args", out var av) && av is List<object> l ? l : new List<object>();
            var tipos = AppDomain.CurrentDomain.GetAssemblies().Where(x => !x.IsDynamic).SelectMany(x => { try { return x.GetTypes(); } catch (ReflectionTypeLoadException e) { return e.Types.Where(t => t != null); } })
                .Where(t => t.FullName == tipo || t.Name == tipo).ToList();
            if (tipos.Count == 0) throw new BuhoError("no encuentro el tipo " + tipo + " (¿compila el proyecto?)");
            var bf = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
            var ms = tipos.SelectMany(t => t.GetMethods(bf)).Where(m => m.Name == metodo && m.GetParameters().Length >= argsL.Count
                && m.GetParameters().Skip(argsL.Count).All(p => p.HasDefaultValue)).ToList();
            if (ms.Count == 0) throw new BuhoError("no encuentro el método estático " + nombre + " con " + argsL.Count + " argumentos. Hay: " +
                string.Join(", ", tipos.SelectMany(t => t.GetMethods(bf)).Where(m => m.DeclaringType == tipos[0]).Select(m => m.Name).Distinct().Take(40)));
            var mi = ms.OrderBy(m => m.GetParameters().Length).First();
            if (tipo.EndsWith("BZSetup") && metodo == "BatchAll")
                throw new BuhoError("BatchAll cierra Unity (EditorApplication.Exit): con el editor abierto usa BZSetup.BuildAll y después 'buho-unity build'");
            var ps = mi.GetParameters();
            var vals = new object[ps.Length];
            for (int i = 0; i < ps.Length; i++)
                vals[i] = i < argsL.Count ? Convertir(argsL[i], ps[i].ParameterType) : ps[i].DefaultValue;
            long antes = BuhoConsola.Ultimo;
            var sw = System.Diagnostics.Stopwatch.StartNew();
            object r;
            try { r = mi.Invoke(null, vals); }
            catch (TargetInvocationException e)
            {
                throw new BuhoError(BuhoServidor.Excepcion(e.InnerException ?? e) + "\nconsola:\n" + string.Join("\n", BuhoConsola.Leer(antes, 30, "error,excepcion", null).Select(x => x["msg"])));
            }
            return new Dictionary<string, object> {
                { "metodo", mi.DeclaringType.FullName + "." + mi.Name }, { "resultado", r }, { "ms", sw.ElapsedMilliseconds },
                { "consola", BuhoConsola.Leer(antes, I(a, "max", 80), null, null) }, { "sinGuardar", Sucias() } };
        }

        static object Convertir(object v, Type t)
        {
            if (v == null) return null;
            if (t == typeof(string)) return Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture);
            if (t.IsEnum) return Enum.Parse(t, Convert.ToString(v), true);
            if (t == typeof(string[]) && v is List<object> l) return l.Select(x => Convert.ToString(x)).ToArray();
            return Convert.ChangeType(v, t, System.Globalization.CultureInfo.InvariantCulture);
        }

        static object Menu(Dictionary<string, object> a)
        {
            var ruta = S(a, "ruta") ?? throw new BuhoError("falta la ruta del menú");
            long antes = BuhoConsola.Ultimo;
            bool ok = EditorApplication.ExecuteMenuItem(ruta);
            if (!ok) throw new BuhoError("no existe el menú «" + ruta + "» o no se puede usar ahora");
            return new Dictionary<string, object> { { "menu", ruta }, { "consola", BuhoConsola.Leer(antes, 80, null, null) } };
        }

        // ---------- Play ----------

        static object Play(Dictionary<string, object> a)
        {
            if (EditorApplication.isCompiling) throw new BuhoError("Unity está compilando; espera (buho-unity refrescar)");
            if (EditorUtility.scriptCompilationFailed) throw new BuhoError("hay errores de compilación: no se puede entrar en Play");
            if (EditorApplication.isPlaying) return new Dictionary<string, object> { { "play", true }, { "yaEstaba", true } };
            var args = S(a, "args") ?? "";
            Environment.SetEnvironmentVariable(VarArgs, args.Length > 0 ? args : null);
            SessionState.SetString("buho.play.args", args);
            if (!PlayerSettings.runInBackground)
            {
                SessionState.SetBool("buho.play.restaurarRib", true);
                PlayerSettings.runInBackground = true;
            }
            SessionState.SetInt("buho.play.consola", (int)BuhoConsola.Ultimo);
            EditorApplication.isPaused = false;
            EditorApplication.EnterPlaymode();
            return new Dictionary<string, object> { { "entrando", true }, { "args", args }, { "consola", BuhoConsola.Ultimo } };
        }

        static object Stop()
        {
            bool estaba = EditorApplication.isPlaying;
            if (estaba) EditorApplication.ExitPlaymode();
            return new Dictionary<string, object> { { "saliendo", estaba } };
        }

        public static void CambioPlay(PlayModeStateChange s)
        {
            if (s == PlayModeStateChange.EnteredEditMode)
            {
                Environment.SetEnvironmentVariable(VarArgs, null);
                if (SessionState.GetBool("buho.play.restaurarRib", false))
                {
                    PlayerSettings.runInBackground = false;
                    SessionState.SetBool("buho.play.restaurarRib", false);
                }
            }
        }

        static readonly List<Action> pendientes = new List<Action>();
        public static void Tic()
        {
            if (pendientes.Count == 0) return;
            var l = pendientes.ToArray();
            pendientes.Clear();
            foreach (var x in l) try { x(); } catch (Exception e) { Debug.LogException(e); }
        }

        // ---------- capturas ----------

        static object Captura(Dictionary<string, object> a)
        {
            var vista = S(a, "vista", "game");
            var salida = Absoluta(S(a, "salida") ?? Path.Combine("Temp", "BuhoBridge", "captura_" + vista + ".png"));
            Directory.CreateDirectory(Path.GetDirectoryName(salida));
            if (File.Exists(salida)) File.Delete(salida);
            int ancho = I(a, "ancho", 1280), alto = I(a, "alto", 720);

            // En Play, la Game view tal cual (con la interfaz): la escribe Unity al final del fotograma.
            if (vista == "game" && EditorApplication.isPlaying && !B(a, "camara"))
            {
                ScreenCapture.CaptureScreenshot(salida, Math.Max(1, I(a, "escala", 1)));
                var gv = typeof(EditorWindow).Assembly.GetType("UnityEditor.GameView");
                if (gv != null) foreach (var w in Resources.FindObjectsOfTypeAll(gv)) ((EditorWindow)w).Repaint();
                return new Dictionary<string, object> { { "salida", salida }, { "pendiente", true }, { "modo", "game-view" } };
            }

            Camera fuente;
            Camera temporal = null;
            if (vista == "scene")
            {
                var sv = SceneView.lastActiveSceneView ?? (SceneView.sceneViews.Count > 0 ? (SceneView)SceneView.sceneViews[0] : null);
                temporal = new GameObject("_buho_captura") { hideFlags = HideFlags.HideAndDontSave }.AddComponent<Camera>();
                if (sv != null) { temporal.CopyFrom(sv.camera); temporal.cameraType = CameraType.Game; }
                var obj = S(a, "objeto");
                if (obj != null)
                {
                    var go = Encontrar(obj);
                    var bounds = Caja(go);
                    float r = Mathf.Max(bounds.extents.magnitude, 0.5f);
                    var dir = sv != null ? sv.camera.transform.forward : new Vector3(-0.5f, -0.4f, 0.75f).normalized;
                    temporal.fieldOfView = 50;
                    temporal.transform.position = bounds.center - dir.normalized * r / Mathf.Sin(25 * Mathf.Deg2Rad) * 1.1f;
                    temporal.transform.rotation = Quaternion.LookRotation(dir);
                    temporal.nearClipPlane = 0.05f; temporal.farClipPlane = Mathf.Max(1000, r * 20);
                }
                if (S(a, "desde") != null)
                {
                    temporal.transform.position = V3(S(a, "desde"));
                    if (S(a, "mirar") != null) temporal.transform.LookAt(V3(S(a, "mirar")));
                }
                if (sv == null && obj == null && S(a, "desde") == null) throw new BuhoError("no hay ninguna Scene view abierta: usa --objeto o --desde");
                fuente = temporal;
            }
            else
            {
                var nombre = S(a, "camara");
                fuente = nombre != null && nombre != "true" ? Encontrar(nombre).GetComponent<Camera>() : Camera.main;
                if (fuente == null) fuente = Object.FindObjectsByType<Camera>(FindObjectsSortMode.None).Where(c => c.enabled && c.gameObject.activeInHierarchy).OrderByDescending(c => c.depth).FirstOrDefault();
                if (fuente == null) throw new BuhoError("no hay ninguna cámara activa en la escena (usa --vista scene)");
            }
            string nombreCam = temporal != null ? "Scene view" : fuente.name;
            try
            {
                Renderizar(fuente, ancho, alto, salida);
            }
            finally { if (temporal != null) Object.DestroyImmediate(temporal.gameObject); }
            return new Dictionary<string, object> { { "salida", salida }, { "camara", nombreCam }, { "ancho", ancho }, { "alto", alto }, { "bytes", new FileInfo(salida).Length } };
        }

        static Vector3 V3(string s)
        {
            var p = s.Split(',').Select(x => float.Parse(x.Trim(), System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            return new Vector3(p[0], p[1], p[2]);
        }

        static Bounds Caja(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.one);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        static void Renderizar(Camera cam, int w, int h, string salida)
        {
            var rt = RenderTexture.GetTemporary(new RenderTextureDescriptor(w, h, RenderTextureFormat.ARGB32, 24) { sRGB = true, msaaSamples = 1 });
            var anteriorDestino = cam.targetTexture;
            var anteriorActiva = RenderTexture.active;
            try
            {
                var req = new RenderPipeline.StandardRequest { destination = rt };
                if (GraphicsSettings.currentRenderPipeline != null && RenderPipeline.SupportsRenderRequest(cam, req))
                    RenderPipeline.SubmitRenderRequest(cam, req);
                else
                {
                    cam.targetTexture = rt;
                    cam.Render();
                }
                RenderTexture.active = rt;
                var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                tex.Apply();
                File.WriteAllBytes(salida, tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
            }
            finally
            {
                cam.targetTexture = anteriorDestino;
                RenderTexture.active = anteriorActiva;
                RenderTexture.ReleaseTemporary(rt);
            }
        }

        // ---------- escenas ----------

        static object Escenas()
        {
            var abiertas = new List<object>();
            for (int i = 0; i < SceneManager.sceneCount; i++) { var s = SceneManager.GetSceneAt(i); abiertas.Add(new Dictionary<string, object> { { "ruta", s.path }, { "cambios", s.isDirty }, { "activa", s == SceneManager.GetActiveScene() } }); }
            var todas = AssetDatabase.FindAssets("t:Scene", new[] { "Assets" }).Select(g => (object)AssetDatabase.GUIDToAssetPath(g)).ToList();
            return new Dictionary<string, object> { { "abiertas", abiertas }, { "proyecto", todas }, { "build", EditorBuildSettings.scenes.Select(x => (object)new Dictionary<string, object> { { "ruta", x.path }, { "activa", x.enabled } }).ToList() } };
        }

        static object AbrirEscena(Dictionary<string, object> a)
        {
            if (EditorApplication.isPlaying) throw new BuhoError("sal de Play antes de abrir otra escena");
            var ruta = S(a, "ruta") ?? throw new BuhoError("falta la escena");
            if (!ruta.EndsWith(".unity")) ruta += ".unity";
            if (!File.Exists(ruta))
            {
                var g = AssetDatabase.FindAssets(Path.GetFileNameWithoutExtension(ruta) + " t:Scene").Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => Path.GetFileNameWithoutExtension(p) == Path.GetFileNameWithoutExtension(ruta));
                ruta = g ?? throw new BuhoError("no existe la escena " + ruta);
            }
            var sucias = Sucias();
            if (sucias.Count > 0)
            {
                if (B(a, "guardar")) EditorSceneManager.SaveOpenScenes();
                else if (!B(a, "descartar")) throw new BuhoError("hay escenas con cambios sin guardar (" + string.Join(", ", sucias) + "): usa --guardar o --descartar");
            }
            var s = EditorSceneManager.OpenScene(ruta, B(a, "sumar") ? OpenSceneMode.Additive : OpenSceneMode.Single);
            return new Dictionary<string, object> { { "abierta", s.path }, { "raices", s.rootCount } };
        }

        static object Guardar(Dictionary<string, object> a)
        {
            if (EditorApplication.isPlaying) throw new BuhoError("en Play no se guarda (los cambios de Play se pierden al salir)");
            var sucias = Sucias();
            bool ok = EditorSceneManager.SaveOpenScenes();
            AssetDatabase.SaveAssets();
            return new Dictionary<string, object> { { "guardadas", sucias }, { "ok", ok } };
        }

        // ---------- objetos ----------

        static IEnumerable<GameObject> Raices()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                var s = SceneManager.GetSceneAt(i);
                if (!s.isLoaded) continue;
                foreach (var g in s.GetRootGameObjects()) yield return g;
            }
            if (EditorApplication.isPlaying)
            {
                var t = new GameObject("_buho_ddol");
                Object.DontDestroyOnLoad(t);
                var raices = t.scene.GetRootGameObjects();
                Object.DestroyImmediate(t);
                foreach (var g in raices) if (g != t) yield return g;
            }
        }

        static IEnumerable<Transform> Todos() => Raices().SelectMany(r => r.GetComponentsInChildren<Transform>(true));

        public static GameObject Encontrar(string q)
        {
            if (string.IsNullOrEmpty(q)) throw new BuhoError("falta el objeto (ruta, nombre o #id)");
            if (q.StartsWith("#") && int.TryParse(q.Substring(1), out var id))
            {
                var o = EditorUtility.InstanceIDToObject(id);
                if (o is GameObject g) return g;
                if (o is Component c) return c.gameObject;
                throw new BuhoError("no hay ningún GameObject con id " + id);
            }
            var todos = Todos().ToList();
            var porRuta = todos.FirstOrDefault(t => Ruta(t) == q);
            if (porRuta != null) return porRuta.gameObject;
            var porNombre = todos.Where(t => t.name == q).ToList();
            if (porNombre.Count >= 1) return porNombre[0].gameObject;
            var parecido = todos.FirstOrDefault(t => t.name.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0);
            if (parecido != null) return parecido.gameObject;
            throw new BuhoError("no encuentro el objeto «" + q + "»");
        }

        static Dictionary<string, object> Resumen(GameObject g, bool componentes)
        {
            var d = new Dictionary<string, object> { { "ruta", Ruta(g.transform) }, { "id", g.GetInstanceID() }, { "activo", g.activeInHierarchy } };
            if (componentes) d["componentes"] = g.GetComponents<Component>().Where(c => c != null && !(c is Transform)).Select(c => (object)c.GetType().Name).ToList();
            return d;
        }

        static object Jerarquia(Dictionary<string, object> a)
        {
            int prof = I(a, "profundidad", 2), max = I(a, "max", 400);
            bool comps = B(a, "componentes");
            string raiz = S(a, "raiz");
            var out_ = new List<object>();
            int n = 0;
            void Rec(Transform t, int nivel)
            {
                if (n++ >= max) return;
                var d = new Dictionary<string, object> { { "n", t.name }, { "id", t.gameObject.GetInstanceID() } };
                if (!t.gameObject.activeSelf) d["inactivo"] = true;
                if (comps) d["c"] = t.GetComponents<Component>().Where(c => c != null && !(c is Transform)).Select(c => (object)c.GetType().Name).ToList();
                if (t.childCount > 0)
                {
                    if (nivel < prof) { var hijos = new List<object>(); d["hijos"] = hijos; foreach (Transform h in t) { if (n >= max) break; hijos.Add(RecD(h, nivel + 1)); } }
                    else d["nHijos"] = t.childCount;
                }
                out_.Add(d);
            }
            Dictionary<string, object> RecD(Transform t, int nivel)
            {
                Rec(t, nivel);
                var d = (Dictionary<string, object>)out_[out_.Count - 1];
                out_.RemoveAt(out_.Count - 1);
                return d;
            }
            var raices = raiz != null ? new[] { Encontrar(raiz) } : Raices().ToArray();
            foreach (var g in raices) { if (n >= max) break; Rec(g.transform, 0); }
            return new Dictionary<string, object> { { "escena", SceneManager.GetActiveScene().path }, { "objetos", out_ }, { "cortado", n >= max } };
        }

        static object Buscar(Dictionary<string, object> a)
        {
            string texto = S(a, "texto"), comp = S(a, "componente"), tag = S(a, "tag"), capa = S(a, "capa");
            int max = I(a, "max", 100);
            bool inactivos = B(a, "inactivos", true);
            var res = new List<object>();
            int total = 0;
            foreach (var t in Todos())
            {
                var g = t.gameObject;
                if (!inactivos && !g.activeInHierarchy) continue;
                if (texto != null && g.name.IndexOf(texto, StringComparison.OrdinalIgnoreCase) < 0) continue;
                if (tag != null && !g.CompareTag(tag)) continue;
                if (capa != null && LayerMask.LayerToName(g.layer) != capa) continue;
                if (comp != null && !g.GetComponents<Component>().Any(c => c != null && (c.GetType().Name.Equals(comp, StringComparison.OrdinalIgnoreCase) || c.GetType().FullName == comp))) continue;
                total++;
                if (res.Count < max)
                {
                    var d = Resumen(g, true);
                    d["pos"] = BuhoJson.Vec(t.position);
                    res.Add(d);
                }
            }
            return new Dictionary<string, object> { { "total", total }, { "objetos", res } };
        }

        static object Detalle(GameObject g, Dictionary<string, object> a)
        {
            var t = g.transform;
            var d = Resumen(g, false);
            d["tag"] = g.tag; d["capa"] = LayerMask.LayerToName(g.layer); d["estatico"] = g.isStatic;
            d["pos"] = BuhoJson.Vec(t.position); d["rot"] = BuhoJson.Vec(t.eulerAngles); d["escala"] = BuhoJson.Vec(t.localScale);
            d["padre"] = t.parent != null ? Ruta(t.parent) : null;
            d["hijos"] = t.Cast<Transform>().Take(50).Select(h => (object)h.name).ToList();
            if (g.GetComponentInChildren<Renderer>() != null) d["caja"] = Caja(g);
            var prefab = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(g);
            if (!string.IsNullOrEmpty(prefab)) d["prefab"] = prefab;
            string solo = S(a, "componente");
            int maxP = I(a, "max", 60);
            var comps = new List<object>();
            foreach (var c in g.GetComponents<Component>())
            {
                if (c == null) { comps.Add(new Dictionary<string, object> { { "tipo", "(script perdido)" } }); continue; }
                if (solo != null && !c.GetType().Name.Equals(solo, StringComparison.OrdinalIgnoreCase)) continue;
                var cd = new Dictionary<string, object> { { "tipo", c.GetType().Name } };
                if (c is Behaviour bh) cd["activo"] = bh.enabled;
                if (!(c is Transform) && B(a, "propiedades", true)) cd["props"] = Props(c, maxP);
                comps.Add(cd);
            }
            d["componentes"] = comps;
            return d;
        }

        static Dictionary<string, object> Props(Object o, int max)
        {
            var d = new Dictionary<string, object>();
            var so = new SerializedObject(o);
            var it = so.GetIterator();
            bool entrar = true;
            while (it.NextVisible(entrar) && d.Count < max)
            {
                entrar = false;
                if (it.name == "m_Script") continue;
                d[it.propertyPath] = Valor(it);
            }
            return d;
        }

        static object Valor(SerializedProperty p)
        {
            switch (p.propertyType)
            {
                case SerializedPropertyType.Integer: return p.longValue;
                case SerializedPropertyType.Boolean: return p.boolValue;
                case SerializedPropertyType.Float: return Math.Round(p.doubleValue, 5);
                case SerializedPropertyType.String: return p.stringValue;
                case SerializedPropertyType.Enum: return p.enumValueIndex >= 0 && p.enumValueIndex < p.enumDisplayNames.Length ? p.enumDisplayNames[p.enumValueIndex] : (object)p.intValue;
                case SerializedPropertyType.Vector2: return p.vector2Value;
                case SerializedPropertyType.Vector3: return p.vector3Value;
                case SerializedPropertyType.Vector4: return p.vector4Value;
                case SerializedPropertyType.Quaternion: return p.quaternionValue;
                case SerializedPropertyType.Color: return p.colorValue;
                case SerializedPropertyType.LayerMask: return p.intValue;
                case SerializedPropertyType.ObjectReference: return p.objectReferenceValue != null ? BuhoJson.Obj(p.objectReferenceValue) : null;
                case SerializedPropertyType.Bounds: return p.boundsValue;
                default:
                    if (p.isArray) return "[" + p.arraySize + " elementos]";
                    return "(" + p.propertyType + ")";
            }
        }

        static object Propiedad(Dictionary<string, object> a)
        {
            var g = Encontrar(S(a, "objeto"));
            var compN = S(a, "componente") ?? throw new BuhoError("falta el componente");
            var comp = g.GetComponents<Component>().FirstOrDefault(c => c != null && c.GetType().Name.Equals(compN, StringComparison.OrdinalIgnoreCase))
                ?? (compN.Equals("GameObject", StringComparison.OrdinalIgnoreCase) ? null : throw new BuhoError(g.name + " no tiene " + compN));
            Object destino = comp != null ? comp : (Object)g;
            var so = new SerializedObject(destino);
            var campo = S(a, "campo") ?? throw new BuhoError("falta el campo");
            var p = so.FindProperty(campo) ?? so.FindProperty("m_" + char.ToUpper(campo[0]) + campo.Substring(1));
            if (p == null) throw new BuhoError("no existe el campo «" + campo + "». Hay: " + string.Join(", ", Props(destino, 80).Keys));
            if (!a.ContainsKey("valor")) return new Dictionary<string, object> { { "campo", p.propertyPath }, { "valor", Valor(p) } };
            if (EditorApplication.isPlaying == false) Undo.RecordObject(destino, "buho-unity propiedad");
            var v = S(a, "valor");
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            switch (p.propertyType)
            {
                case SerializedPropertyType.Integer: case SerializedPropertyType.LayerMask: p.longValue = long.Parse(v, inv); break;
                case SerializedPropertyType.Boolean: p.boolValue = v == "true" || v == "1"; break;
                case SerializedPropertyType.Float: p.doubleValue = double.Parse(v, inv); break;
                case SerializedPropertyType.String: p.stringValue = v; break;
                case SerializedPropertyType.Enum:
                    int idx = Array.FindIndex(p.enumNames, x => x.Equals(v, StringComparison.OrdinalIgnoreCase));
                    if (idx < 0) idx = Array.FindIndex(p.enumDisplayNames, x => x.Equals(v, StringComparison.OrdinalIgnoreCase));
                    p.enumValueIndex = idx >= 0 ? idx : int.Parse(v, inv); break;
                case SerializedPropertyType.Vector3: p.vector3Value = V3(v); break;
                case SerializedPropertyType.Vector2: { var x = V3(v + ",0"); p.vector2Value = new Vector2(x.x, x.y); break; }
                case SerializedPropertyType.Color:
                    { var c = v.Split(',').Select(s => float.Parse(s, inv)).ToArray(); p.colorValue = new Color(c[0], c[1], c[2], c.Length > 3 ? c[3] : 1); break; }
                case SerializedPropertyType.ObjectReference:
                    p.objectReferenceValue = string.IsNullOrEmpty(v) || v == "null" ? null : (AssetDatabase.LoadMainAssetAtPath(v) ?? (Object)Encontrar(v)); break;
                default: throw new BuhoError("no sé escribir campos de tipo " + p.propertyType + " (usa buho-unity cs)");
            }
            so.ApplyModifiedProperties();
            if (!EditorApplication.isPlaying && destino is Component cc) EditorSceneManager.MarkSceneDirty(cc.gameObject.scene);
            return new Dictionary<string, object> { { "campo", p.propertyPath }, { "valor", Valor(p) } };
        }

        static object Seleccionar(Dictionary<string, object> a)
        {
            var nombres = (S(a, "objeto") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
            var gs = nombres.Select(n => (Object)Encontrar(n.Trim())).ToArray();
            Selection.objects = gs;
            bool encuadrado = false;
            if (B(a, "encuadrar") && SceneView.lastActiveSceneView != null)
            {
                encuadrado = SceneView.lastActiveSceneView.FrameSelected();
                SceneView.lastActiveSceneView.Repaint();
            }
            if (gs.Length > 0) EditorGUIUtility.PingObject(gs[0]);
            return new Dictionary<string, object> { { "seleccion", gs.Select(g => (object)Ruta(((GameObject)g).transform)).ToList() }, { "encuadrado", encuadrado } };
        }

        // ---------- assets ----------

        static object Importar(Dictionary<string, object> a)
        {
            var origen = S(a, "origen") ?? throw new BuhoError("falta el archivo");
            if (!File.Exists(origen) && !Directory.Exists(origen)) throw new BuhoError("no existe " + origen);
            var destino = (S(a, "destino") ?? "Assets/Importado").Replace('\\', '/').TrimEnd('/');
            if (!destino.StartsWith("Assets")) throw new BuhoError("el destino tiene que estar dentro de Assets/");
            Directory.CreateDirectory(destino);
            var lista = new List<string>();
            if (Directory.Exists(origen))
                foreach (var f in Directory.GetFiles(origen, "*", SearchOption.AllDirectories))
                {
                    if (f.EndsWith(".meta")) continue;
                    var rel = f.Substring(origen.Length).TrimStart('\\', '/').Replace('\\', '/');
                    var d = destino + "/" + Path.GetFileName(origen.TrimEnd('\\', '/')) + "/" + rel;
                    Directory.CreateDirectory(Path.GetDirectoryName(d));
                    File.Copy(f, d, true); lista.Add(d);
                }
            else
            {
                var d = destino + "/" + Path.GetFileName(origen);
                if (Path.GetFullPath(d) != Path.GetFullPath(origen)) File.Copy(origen, d, true);
                lista.Add(d);
            }
            long antes = BuhoConsola.Ultimo;
            foreach (var d in lista) AssetDatabase.ImportAsset(d, ImportAssetOptions.ForceUpdate);
            var res = lista.Select(d =>
            {
                var o = AssetDatabase.LoadMainAssetAtPath(d);
                var info = new Dictionary<string, object> { { "asset", d }, { "tipo", o != null ? o.GetType().Name : null } };
                if (o is GameObject go)
                {
                    info["mallas"] = go.GetComponentsInChildren<MeshFilter>(true).Length + go.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length;
                    info["triangulos"] = go.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null).Sum(m => (long)m.sharedMesh.triangles.Length / 3);
                    if (go.GetComponentInChildren<Renderer>(true) != null) info["caja"] = CajaAsset(go);
                }
                return (object)info;
            }).ToList();
            return new Dictionary<string, object> { { "importados", res }, { "consola", BuhoConsola.Leer(antes, 30, "aviso,error,excepcion", null) } };
        }

        static object CajaAsset(GameObject go)
        {
            var mf = go.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null).ToList();
            if (mf.Count == 0) return null;
            Bounds b = default; bool ini = false;
            foreach (var m in mf)
            {
                var mb = m.sharedMesh.bounds;
                var c = m.transform.localToWorldMatrix.MultiplyPoint3x4(mb.center);
                var e = m.transform.lossyScale; var tam = Vector3.Scale(mb.size, new Vector3(Mathf.Abs(e.x), Mathf.Abs(e.y), Mathf.Abs(e.z)));
                var bb = new Bounds(c, tam);
                if (!ini) { b = bb; ini = true; } else b.Encapsulate(bb);
            }
            return b;
        }

        static object Assets(Dictionary<string, object> a)
        {
            var filtro = S(a, "filtro") ?? "";
            var carpeta = S(a, "carpeta") ?? "Assets";
            int max = I(a, "max", 100);
            var guids = AssetDatabase.FindAssets(filtro, new[] { carpeta });
            return new Dictionary<string, object> {
                { "total", guids.Length },
                { "assets", guids.Take(max).Select(g => { var p = AssetDatabase.GUIDToAssetPath(g); return (object)new Dictionary<string, object> { { "ruta", p }, { "tipo", AssetDatabase.GetMainAssetTypeAtPath(p)?.Name } }; }).ToList() } };
        }

        // ---------- build ----------

        static object Build(Dictionary<string, object> a)
        {
            if (EditorApplication.isPlaying) throw new BuhoError("sal de Play antes de compilar el build");
            if (EditorApplication.isCompiling) throw new BuhoError("Unity está compilando; espera");
            var objetivoS = S(a, "objetivo", "win64");
            BuildTarget objetivo = objetivoS == "win64" ? BuildTarget.StandaloneWindows64 : objetivoS == "linux64" ? BuildTarget.StandaloneLinux64 : objetivoS == "mac" ? BuildTarget.StandaloneOSX
                : objetivoS == "webgl" ? BuildTarget.WebGL : objetivoS == "android" ? BuildTarget.Android : (BuildTarget)Enum.Parse(typeof(BuildTarget), objetivoS, true);
            string[] escenas = S(a, "escenas") != null ? S(a, "escenas").Split(',').Select(x => x.Trim()).ToArray()
                : EditorBuildSettings.scenes.Where(x => x.enabled).Select(x => x.path).ToArray();
            if (escenas.Length == 0) escenas = new[] { SceneManager.GetActiveScene().path };
            var salida = S(a, "salida") ?? Path.Combine("Build", PlayerSettings.productName.Replace(" ", "") + (objetivo == BuildTarget.StandaloneWindows64 ? ".exe" : ""));
            var sucias = Sucias();
            if (sucias.Count > 0 && !B(a, "guardar")) throw new BuhoError("hay escenas con cambios sin guardar (" + string.Join(", ", sucias) + "): el build usa lo guardado. Usa --guardar o guarda antes");
            if (sucias.Count > 0) EditorSceneManager.SaveOpenScenes();
            var opciones = BuildOptions.None;
            if (B(a, "desarrollo")) opciones |= BuildOptions.Development;
            long antes = BuhoConsola.Ultimo;
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = escenas, locationPathName = salida, target = objetivo, options = opciones });
            var s = report.summary;
            var dir = Path.GetDirectoryName(Path.GetFullPath(salida));
            long disco = 0;
            try { if (Directory.Exists(dir)) disco = new DirectoryInfo(dir).GetFiles("*", SearchOption.AllDirectories).Sum(f => f.Length); } catch { }
            var mensajes = report.steps.SelectMany(st => st.messages).Where(m => m.type == LogType.Error || m.type == LogType.Exception || m.type == LogType.Warning)
                .Select(m => (object)new Dictionary<string, object> { { "tipo", m.type == LogType.Warning ? "aviso" : "error" }, { "msg", m.content.Length > 600 ? m.content.Substring(0, 600) + "…" : m.content } }).Take(60).ToList();
            var r = new Dictionary<string, object> {
                { "resultado", s.result.ToString() }, { "ok", s.result == BuildResult.Succeeded }, { "salida", Path.GetFullPath(salida) },
                { "objetivo", objetivo.ToString() }, { "escenas", escenas }, { "errores", s.totalErrors }, { "avisos", s.totalWarnings },
                { "mb", Math.Round(s.totalSize / 1048576.0, 1) }, { "mbCarpeta", Math.Round(disco / 1048576.0, 1) },
                { "segundos", Math.Round(s.totalTime.TotalSeconds, 1) }, { "mensajes", mensajes }, { "fin", DateTime.Now.ToString("s") } };
            SessionState.SetString("buho.build", BuhoJson.Write(r));
            return r;
        }

        static object Cerrar(Dictionary<string, object> a)
        {
            var sucias = Sucias();
            if (sucias.Count > 0)
            {
                if (B(a, "guardar")) { EditorSceneManager.SaveOpenScenes(); AssetDatabase.SaveAssets(); }
                else if (!B(a, "descartar")) throw new BuhoError("hay escenas con cambios sin guardar (" + string.Join(", ", sucias) + "): usa --guardar o --descartar");
            }
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            EditorApplication.delayCall += () => EditorApplication.Exit(0);
            return new Dictionary<string, object> { { "cerrando", true } };
        }
    }
}
