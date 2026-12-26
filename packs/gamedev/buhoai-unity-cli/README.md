# buho-unity

CLI para que un agente de IA (Claude Code, Codex, Gemini, scripts) **trabaje con el editor de Unity abierto** desde la terminal. Hecho por [Búho AI](https://buhoai.es).

- **Con el editor abierto, no en `-batchmode`**: Unity no deja abrir el mismo proyecto dos veces, así que el modo batch falla si ya lo tienes abierto. Un puente dentro del proyecto escucha en `127.0.0.1:47360` y lo que hace el agente se ve en la ventana.
- **Rápido**: `ping` en ~70 ms, C# suelto en ~0,6 s sin recompilar, refrescar y compilar con errores en 3–5 s, Play con bots y capturas en ~20 s.
- **Aguanta**: funciona sin foco, sobrevive a recompilaciones y recargas de dominio (el CLI reintenta solo) y contesta `ping` aunque Unity esté dentro de un build.
- Node 18+ sin dependencias. El puente es una carpeta de editor con su asmdef: **no entra en el build**. Probado con Unity 6.3 (6000.3.26f1, URP, Netcode) en Windows.

## Qué sabe hacer

| Área | Comandos |
|---|---|
| Estado | `ping`, `estado`, `abrir`, `cerrar`, `instalar` |
| Compilar | `refrescar` (espera a que compile y da errores con archivo y línea), `compilacion`, `consola`, `limpiar-consola` |
| Ejecutar | `ejecutar Tipo.Metodo args…`, `menu "Menú/Opción"`, `cs "<C#>"` (Roslyn de Unity, en memoria) |
| Play | `play --args "-host -bot" --segundos N --captura x.png`, `stop`, `pausa`, `paso` |
| Ver | `captura` (Game view con interfaz en Play; render de cámara o de la Scene view, con `--objeto` o `--desde/--mirar`) |
| Escena | `escenas`, `abrir-escena`, `guardar`, `jerarquia`, `buscar`, `objeto`, `propiedad` (leer y cambiar), `seleccionar --encuadrar` |
| Assets y build | `importar x.glb --en Assets/…`, `assets "t:Prefab"`, `build`, `jugar` (lanza el build detrás, en una ventana pequeña y sin quitarte el foco, y lee su log), `log-jugador`, `log-editor` |

Todas devuelven JSON (`--json` en una línea). Una compilación o un build fallidos salen con código 2.

## Capturas reales

`buho-unity play --args "-host -bot -map callejon -startwave 2" --segundos 14 --capturas 2 --cada 6 --captura play.png` en Búho Zombies: entra en Play con argumentos de prueba, el bot juega, saca dos capturas de la Game view y sale.

| | |
|---|---|
| ![Oleada 2 en Play](capturas/play_oleada2.png) | ![El bot dispara](capturas/play_bot_dispara.png) |

`buho-unity captura scene.png --vista scene --objeto "Player(Clone)"` durante el Play (render desde la Scene view, sin gizmos):

![Scene view en Play](capturas/scene_view_en_play.png)

`buho-unity build` (784 MB en 18,7 s) y `buho-unity jugar --args "-host -bot -map callejon -autoquit 20" --capturas shots`:

![Build jugando](capturas/build_jugar.png)

Lo que devuelve `play` (resumido; los mensajes repetidos o parecidos se agrupan):

```json
{
  "play": false, "args": "-host -bot -map callejon -startwave 3", "entrar": 4.7,
  "capturas": [{ "salida": "…/play3.png", "bytes": 382970, "modo": "game-view" }],
  "errores": [{ "msg": "RuntimeNavMeshBuilder: Source mesh … does not allow read access…", "veces": 200,
                "ejemplos": ["…metal_trash_can_rust_handle_left…", "…"], "pila": "…MapLoader:Load…" }],
  "logs": [{ "msg": "There are 2 audio listeners in the scene…", "veces": 998 }, "[BZ] Empieza la oleada 3: 18 zombis"]
}
```

## Instalación

```bash
git clone https://github.com/julianfdz/BuhoAI-Unity-CLI
cd BuhoAI-Unity-CLI
npm run instalar                         # shim en %LOCALAPPDATA%\Programs\BuhoUnity\cli y PATH del usuario (Windows)
buho-unity instalar "D:\Unity\Proyectos\MiJuego"   # copia el puente a Assets/BuhoBridge/Editor
buho-unity abrir "D:\Unity\Proyectos\MiJuego"      # o ábrelo tú; el puente arranca solo
buho-unity estado
```

- El editor se busca en `D:\Unity\Editors\<versión>` y en `C:\Program Files\Unity\Hub\Editor\<versión>` (la versión sale de `ProjectSettings/ProjectVersion.txt`); si no, `BUHO_UNITY_PATH` o `BUHO_UNITY_EDITORS`.
- Para agentes: copia `SKILL.md` a la carpeta de skills de tu agente (en Claude Code, `~/.claude/skills/buho-unity/SKILL.md`).

### Argumentos de prueba en Play

En el editor, `Environment.GetCommandLineArgs()` devuelve los argumentos de Unity, no los tuyos. `play --args "…"` los deja en la variable de entorno `BUHO_UNITY_ARGS` mientras dura el Play. Para que tu juego los lea, añade esto donde leas los argumentos:

```csharp
var args = Environment.GetCommandLineArgs();
#if UNITY_EDITOR
var buhoArgs = Environment.GetEnvironmentVariable("BUHO_UNITY_ARGS");
if (!string.IsNullOrEmpty(buhoArgs)) args = buhoArgs.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
#endif
```

## Ejemplos

```bash
buho-unity refrescar                                   # tras editar un .cs: errores con archivo, línea y columna
buho-unity ejecutar BZMaps.WriteAll                    # cualquier método estático de editor
buho-unity cs "Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Length"
buho-unity buscar --componente Camera
buho-unity objeto Moon --componente Light
buho-unity propiedad Moon Light m_Intensity 1.25       # con deshacer; marca la escena
buho-unity importar raygun.glb --en Assets/ThirdParty/Custom/raygun   # p. ej. lo que exporta buho-blender
buho-unity build --salida Build/MiJuego.exe
```

## Cómo funciona

- **Puente** (`puente/BuhoBridge/Editor`): `[InitializeOnLoad]`, servidor TCP en loopback con una línea JSON de ida y otra de vuelta. Las órdenes se encolan y se ejecutan en el hilo principal desde `EditorApplication.update`. Si Unity no tiene el foco, se le despierta con un mensaje a su ventana.
- **Recargas**: cierra el puerto antes de cada recarga de dominio y lo reabre después. La consola y los mensajes de compilación se guardan en `SessionState`.
- **C# suelto**: se compila con el `csc` que trae Unity contra los ensamblados cargados y se carga en memoria. No toca `Assets/`.
- Inspirado en la idea de [MCP for Unity](https://github.com/CoplayDev/unity-mcp) y [mcp-unity](https://github.com/CoderGamester/mcp-unity) (paquete en el editor + cola en el hilo principal), pero sin MCP ni servidor intermedio, y sin su código.

Las decisiones están en [ia_context/decisiones.md](ia_context/decisiones.md) y lo que viene en [ia_context/futuras-mejoras.md](ia_context/futuras-mejoras.md).

## Licencia

MIT.
