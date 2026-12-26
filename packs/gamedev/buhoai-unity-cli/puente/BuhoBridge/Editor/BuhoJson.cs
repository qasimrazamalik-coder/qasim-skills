#pragma warning disable 0618
// JSON mínimo para el puente (sin dependencias): objetos -> Dictionary<string, object>, listas -> List<object>,
// números -> double, y serialización de tipos de Unity habituales.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace BuhoBridge
{
    public static class BuhoJson
    {
        // ---------- lectura ----------

        public static object Parse(string s)
        {
            int i = 0;
            var v = Value(s, ref i);
            return v;
        }

        static void Ws(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }

        static object Value(string s, ref int i)
        {
            Ws(s, ref i);
            if (i >= s.Length) throw new FormatException("JSON incompleto");
            char c = s[i];
            if (c == '{')
            {
                var d = new Dictionary<string, object>();
                i++; Ws(s, ref i);
                if (s[i] == '}') { i++; return d; }
                while (true)
                {
                    Ws(s, ref i);
                    var k = Str(s, ref i);
                    Ws(s, ref i);
                    if (s[i] != ':') throw new FormatException("se esperaba ':'");
                    i++;
                    d[k] = Value(s, ref i);
                    Ws(s, ref i);
                    if (s[i] == ',') { i++; continue; }
                    if (s[i] == '}') { i++; return d; }
                    throw new FormatException("se esperaba ',' o '}'");
                }
            }
            if (c == '[')
            {
                var l = new List<object>();
                i++; Ws(s, ref i);
                if (s[i] == ']') { i++; return l; }
                while (true)
                {
                    l.Add(Value(s, ref i));
                    Ws(s, ref i);
                    if (s[i] == ',') { i++; continue; }
                    if (s[i] == ']') { i++; return l; }
                    throw new FormatException("se esperaba ',' o ']'");
                }
            }
            if (c == '"') return Str(s, ref i);
            if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (s.Length - i >= 5 && string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
            int st = i;
            while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            if (st == i) throw new FormatException("carácter inesperado '" + c + "'");
            return double.Parse(s.Substring(st, i - st), CultureInfo.InvariantCulture);
        }

        static string Str(string s, ref int i)
        {
            if (s[i] != '"') throw new FormatException("se esperaba una cadena");
            i++;
            var sb = new StringBuilder();
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                char e = s[i++];
                switch (e)
                {
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'u': sb.Append((char)Convert.ToInt32(s.Substring(i, 4), 16)); i += 4; break;
                    default: sb.Append(e); break;
                }
            }
            throw new FormatException("cadena sin cerrar");
        }

        // ---------- escritura ----------

        public static string Write(object v)
        {
            var sb = new StringBuilder();
            W(sb, v, 0);
            return sb.ToString();
        }

        static void W(StringBuilder sb, object v, int depth)
        {
            if (depth > 12) { Q(sb, "…"); return; }
            switch (v)
            {
                case null: sb.Append("null"); return;
                case string s: Q(sb, s); return;
                case bool b: sb.Append(b ? "true" : "false"); return;
                case float f: Num(sb, f); return;
                case double d: Num(sb, d); return;
                case int or long or short or byte or uint or ulong or ushort or sbyte:
                    sb.Append(Convert.ToString(v, CultureInfo.InvariantCulture)); return;
                case decimal m: sb.Append(m.ToString(CultureInfo.InvariantCulture)); return;
                case Enum en: Q(sb, en.ToString()); return;
                case Vector2 v2: W(sb, new List<object> { R(v2.x), R(v2.y) }, depth); return;
                case Vector3 v3: W(sb, new List<object> { R(v3.x), R(v3.y), R(v3.z) }, depth); return;
                case Vector4 v4: W(sb, new List<object> { R(v4.x), R(v4.y), R(v4.z), R(v4.w) }, depth); return;
                case Quaternion q: W(sb, Vec(q.eulerAngles), depth); return;
                case Color col: W(sb, new List<object> { R(col.r), R(col.g), R(col.b), R(col.a) }, depth); return;
                case Bounds bo: W(sb, new Dictionary<string, object> { { "centro", Vec(bo.center) }, { "tam", Vec(bo.size) } }, depth); return;
                case UnityEngine.Object uo: W(sb, Obj(uo), depth); return;
                case IDictionary dict:
                    sb.Append('{');
                    bool first = true;
                    foreach (DictionaryEntry kv in dict)
                    {
                        if (!first) sb.Append(',');
                        first = false;
                        Q(sb, Convert.ToString(kv.Key, CultureInfo.InvariantCulture));
                        sb.Append(':');
                        W(sb, kv.Value, depth + 1);
                    }
                    sb.Append('}');
                    return;
                case IEnumerable en2:
                    sb.Append('[');
                    bool f2 = true;
                    int n = 0;
                    foreach (var x in en2)
                    {
                        if (n++ > 5000) break;
                        if (!f2) sb.Append(',');
                        f2 = false;
                        W(sb, x, depth + 1);
                    }
                    sb.Append(']');
                    return;
            }
            // Struct o clase cualquiera: JsonUtility si da algo; si no, sus campos y propiedades públicos (tipos anónimos).
            try
            {
                var j = JsonUtility.ToJson(v);
                if (!string.IsNullOrEmpty(j) && j != "{}") { sb.Append(j); return; }
            }
            catch { }
            var t = v.GetType();
            var miembros = new Dictionary<string, object>();
            foreach (var p in t.GetProperties(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance))
            {
                if (miembros.Count >= 60 || p.GetIndexParameters().Length > 0) continue;
                try { miembros[p.Name] = p.GetValue(v); } catch { }
            }
            foreach (var f in t.GetFields(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance))
                if (miembros.Count < 60) try { miembros[f.Name] = f.GetValue(v); } catch { }
            if (miembros.Count > 0 && depth < 6) { W(sb, miembros, depth + 1); return; }
            Q(sb, v.ToString());
        }

        public static object R(float f) => Math.Round(f, 4);
        public static List<object> Vec(Vector3 v) => new List<object> { R(v.x), R(v.y), R(v.z) };

        public static Dictionary<string, object> Obj(UnityEngine.Object o)
        {
            if (o == null) return null;
            var d = new Dictionary<string, object> { { "nombre", o.name }, { "tipo", o.GetType().Name }, { "id", o.GetInstanceID() } };
            var p = UnityEditor.AssetDatabase.GetAssetPath(o);
            if (!string.IsNullOrEmpty(p)) d["asset"] = p;
            else if (o is GameObject go) d["ruta"] = BuhoComandos.Ruta(go.transform);
            else if (o is Component c && c != null) d["ruta"] = BuhoComandos.Ruta(c.transform);
            return d;
        }

        static void Num(StringBuilder sb, double d)
        {
            if (double.IsNaN(d) || double.IsInfinity(d)) { sb.Append("null"); return; }
            sb.Append(d.ToString("R", CultureInfo.InvariantCulture));
        }

        static void Q(StringBuilder sb, string s)
        {
            sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                        break;
                }
            }
            sb.Append('"');
        }
    }
}
