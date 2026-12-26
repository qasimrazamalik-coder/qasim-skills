// Ejecutar C# arbitrario en el editor abierto, sin tocar Assets/ ni provocar recompilaciones:
// el fragmento se compila con el Roslyn que trae Unity (Data/DotNetSdkRoslyn/csc.dll con su dotnet) contra los
// ensamblados ya cargados, y el .dll se carga en memoria (Assembly.Load(bytes)). Se descarga en la siguiente recarga.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;

namespace BuhoBridge
{
    public static class BuhoCSharp
    {
        static string contenidos;   // EditorApplication.applicationContentsPath (se lee en el hilo principal)
        static int numero;

        public static void Iniciar(string applicationContentsPath) { contenidos = applicationContentsPath; }

        public class Resultado { public byte[] bytes; public string error; }

        const string Usings = "using System; using System.IO; using System.Linq; using System.Collections; using System.Collections.Generic; " +
            "using UnityEngine; using UnityEditor; using UnityEngine.SceneManagement; using UnityEditor.SceneManagement; using Object = UnityEngine.Object;\n";

        public static Resultado Compilar(Dictionary<string, object> args)
        {
            var codigo = args.TryGetValue("codigo", out var c) ? c as string : null;
            if (string.IsNullOrWhiteSpace(codigo)) return new Resultado { error = "falta el código" };
            bool completo = args.TryGetValue("completo", out var k) && k is bool b && b;
            string extra = "";
            if (args.TryGetValue("usings", out var u) && u is string us)
                foreach (var x in us.Split(new[] { ',', ';' }, StringSplitOptions.RemoveEmptyEntries)) extra += "using " + x.Trim() + "; ";
            int n = Interlocked.Increment(ref numero);
            string clase = "BuhoFragmento" + n + "_" + DateTime.Now.Ticks;
            string fuente;
            if (completo)
            {
                fuente = Usings + extra + "\n#line 1\n" + codigo;
            }
            else
            {
                var t = codigo.Trim();
                bool expresion = !t.Contains(";") && !t.Contains("{") && !t.StartsWith("return");
                string cuerpo = expresion ? "return (object)(" + t + ");" : codigo + "\nreturn null;";
                fuente = Usings + extra + "public static class " + clase + " { public static object Run() {\n#line 1\n" + cuerpo + "\n} }";
            }

            if (contenidos == null) return new Resultado { error = "el puente aún no ha arrancado del todo" };
            var dotnet = Path.Combine(contenidos, "NetCoreRuntime", "dotnet.exe");
            var csc = Path.Combine(contenidos, "DotNetSdkRoslyn", "csc.dll");
            if (!File.Exists(dotnet) || !File.Exists(csc)) return new Resultado { error = "no encuentro el compilador de Unity en " + contenidos };

            var dir = Path.Combine(Path.GetTempPath(), "BuhoBridge");
            Directory.CreateDirectory(dir);
            var cs = Path.Combine(dir, clase + ".cs");
            var dll = Path.Combine(dir, clase + ".dll");
            var rsp = Path.Combine(dir, clase + ".rsp");
            File.WriteAllText(cs, fuente, Encoding.UTF8);

            var refs = new StringBuilder();
            var vistos = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    if (asm.IsDynamic) continue;
                    var loc = asm.Location;
                    if (string.IsNullOrEmpty(loc) || !File.Exists(loc)) continue;
                    if (!vistos.Add(asm.GetName().Name)) continue;
                    refs.Append("/r:\"").Append(loc).Append("\"\n");
                }
                catch { }
            }
            File.WriteAllText(rsp, "/nologo /target:library /nostdlib+ /noconfig /langversion:9 /nowarn:0162,1701,1702,0618 /utf8output /optimize-\n" +
                "/out:\"" + dll + "\"\n" + refs + "\"" + cs + "\"\n");

            var psi = new ProcessStartInfo(dotnet, "\"" + csc + "\" @\"" + rsp + "\"")
            {
                UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
            };
            psi.EnvironmentVariables["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1";
            string salida;
            int codigoSalida;
            using (var p = Process.Start(psi))
            {
                var err = p.StandardError.ReadToEndAsync();
                salida = p.StandardOutput.ReadToEnd();
                p.WaitForExit(120000);
                salida += err.Result;
                codigoSalida = p.HasExited ? p.ExitCode : -1;
            }
            try
            {
                if (codigoSalida != 0 || !File.Exists(dll))
                {
                    var errores = salida.Split('\n').Where(l => l.Contains(": error ")).Select(l => Regex.Replace(l.Trim(), @"^.*?\.cs\(", "línea (")).Take(20);
                    var msg = string.Join("\n", errores);
                    return new Resultado { error = "no compila:\n" + (msg.Length > 0 ? msg : salida.Trim()) };
                }
                return new Resultado { bytes = File.ReadAllBytes(dll) };
            }
            finally
            {
                try { File.Delete(cs); File.Delete(dll); File.Delete(rsp); } catch { }
            }
        }

        // En el hilo principal.
        public static object Ejecutar(Dictionary<string, object> args)
        {
            var bytes = (byte[])args["_ensamblado"];
            var asm = Assembly.Load(bytes);
            MethodInfo m = null;
            foreach (var t in asm.GetTypes())
            {
                m = t.GetMethod("Run", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static, null, Type.EmptyTypes, null)
                    ?? t.GetMethod("Main", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static, null, Type.EmptyTypes, null);
                if (m != null) break;
            }
            if (m == null) throw new BuhoError("el código completo necesita un método estático Run() o Main() sin parámetros");
            long antes = BuhoConsola.Ultimo;
            var sw = Stopwatch.StartNew();
            object r;
            try { r = m.Invoke(null, null); }
            catch (TargetInvocationException e) { throw new BuhoError(BuhoServidor.Excepcion(e.InnerException ?? e)); }
            return new Dictionary<string, object> {
                { "resultado", r }, { "ms", sw.ElapsedMilliseconds }, { "consola", BuhoConsola.Leer(antes, 200, null, null) } };
        }
    }

    static class Interlocked
    {
        static readonly object c = new object();
        public static int Increment(ref int x) { lock (c) return ++x; }
    }
}
