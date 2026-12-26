---
name: buho-unity
description: "Trabajar con el editor de Unity ABIERTO desde la terminal con el CLI `buho-unity`: ver el estado, refrescar y compilar con los errores de la consola, ejecutar métodos estáticos de editor o C# suelto, entrar en Play con argumentos de prueba y salir, sacar capturas de la Game view y de la Scene view (también en Play), abrir y guardar escenas, listar y buscar GameObjects y componentes, leer o cambiar propiedades, seleccionar y encuadrar, importar assets (p. ej. un .glb de buho-blender), compilar el build y leer el log del jugador. Úsala SIEMPRE que haya que tocar, probar, compilar o mirar un proyecto de Unity (Búho Zombies u otro) y el editor esté o pueda estar abierto, en lugar de `Unity.exe -batchmode` (que falla si el proyecto ya está abierto), aunque no se nombre el CLI. Vale para cualquier agente con terminal (Claude, Codex, Copilot, Gemini, scripts)."
---

# buho-unity

CLI para que un agente maneje el **editor de Unity abierto**. Un puente dentro del proyecto (`Assets/BuhoBridge/Editor`, solo editor, no entra en el build) escucha en `127.0.0.1:47360` y ejecuta las órdenes en el hilo principal. Lo que hace el agente se ve en la ventana de Unity.

- Repo: `C:\Users\jferc\Documents\Bussines\BUHO\repo auxiliar\BuhoAI-Unity-CLI` (público: github.com/julianfdz/BuhoAI-Unity-CLI).
- Todas las órdenes devuelven JSON (`--json` en una línea). Error = mensaje en stderr y código 1; compilación o build fallidos = código 2.
- Funciona aunque Unity no tenga el foco. Sobrevive a recompilaciones y recargas de dominio: el CLI reintenta solo.

## Antes de nada

```bash
buho-unity ping                      # ¿hay un Unity con el puente? (rápido, contesta aunque esté compilando)
buho-unity estado                    # proyecto, escena, Play, compilando, errores, selección, sin guardar
```

- Si no contesta: `buho-unity instalar <proyecto>` (copia el puente) y `buho-unity abrir <proyecto>` (abre Unity con ventana y espera a que el puente conteste). **No uses `-batchmode` si el proyecto puede estar abierto**: Unity no deja abrir el mismo proyecto dos veces.
- El proyecto se toma de `--proyecto`, de `BUHO_UNITY_PROJECT` o de la carpeta actual. El puerto real queda en `<proyecto>/Library/BuhoBridge/puerto.json` (si el 47360 está ocupado usa el siguiente).
- Si Julián tiene Unity abierto, trabaja con cuidado: nada que borre o regenere sin pedírselo; **no dejes el editor en Play ni escenas sin guardar** (mira `sinGuardar` en `estado`).

## Compilar y consola

```bash
buho-unity refrescar                 # importa cambios, espera a que compile y recargue; da errores y avisos
buho-unity refrescar --compilar      # fuerza recompilar scripts aunque no haya cambios
buho-unity compilacion               # mensajes de la última compilación (archivo, línea, columna)
buho-unity consola --tipos error,excepcion --max 30 [--filtro BZ]
buho-unity consola --unity [--pila]  # lo que enseña la ventana Console (también lo de antes del puente)
buho-unity limpiar-consola
```

Después de editar un `.cs`, `refrescar` y mirar `errores`. Si `fallo` es true no se puede entrar en Play.

## Ejecutar

```bash
buho-unity ejecutar BZMaps.WriteAll                     # método estático de editor (con o sin namespace)
buho-unity ejecutar MiClase.Metodo "texto" 3 true       # argumentos: números, true/false, texto
buho-unity menu "Buho Zombies/Regenerar todo"           # una opción de menú
buho-unity cs "Selection.activeGameObject.name"         # una expresión devuelve su valor
buho-unity cs "var n = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Length; return n;"
buho-unity cs script.cs --completo                       # clase propia con static Run() o Main()
```

- `cs` compila con el Roslyn que trae Unity contra los ensamblados cargados y lo ejecuta en memoria: **no toca Assets ni provoca recompilación** (~1–2 s). Usings incluidos: System, Linq, Collections.Generic, IO, UnityEngine, UnityEditor, SceneManagement (y `Object` = UnityEngine.Object). Más con `--usings "Unity.Netcode,BuhoZombies"`.
- Devuelven `resultado`, `ms`, la `consola` que salió durante la ejecución y `sinGuardar`.
- Para cambiar cosas grandes, mejor un método de editor en el proyecto + `refrescar` + `ejecutar`.

## Play con argumentos de prueba

```bash
buho-unity play --args "-host -bot -map callejon -startwave 3" --segundos 15 --captura C:/tmp/play.png
buho-unity play --args "-host -bot" --capturas 3 --cada 5 --captura C:/tmp/p.png   # p_01.png, p_02.png…
buho-unity play --args "-host -bot" --esperar-log "Partida creada" --segundos 5
buho-unity play --args "..." --sin-salir          # se queda en Play; luego: captura, buscar, objeto…, stop
buho-unity stop | pausa | paso
```

- Entra en Play, espera, captura la **Game view tal cual (con interfaz)**, sale y devuelve `errores` (errores y excepciones del Play, con pila), `totalErrores`, `avisos` y `logs`. Los mensajes repetidos o parecidos (mismo texto salvo nombres con `_` o números) se agrupan: `{msg, veces, ejemplos}`.
- La captura de Play sale al tamaño de la Game view (si está pequeña, la imagen también). Entrar en Play tarda ~5 s.
- Los argumentos llegan al juego por la variable de entorno `BUHO_UNITY_ARGS` (en el editor `Environment.GetCommandLineArgs()` son los de Unity). El juego tiene que leerla en el editor; en Búho Zombies ya lo hace `GameBootstrap.ParseArgs`:

```csharp
var args = Environment.GetCommandLineArgs();
#if UNITY_EDITOR
var buhoArgs = Environment.GetEnvironmentVariable("BUHO_UNITY_ARGS");
if (!string.IsNullOrEmpty(buhoArgs)) args = buhoArgs.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
#endif
```

- Durante el Play se activa `runInBackground` si no lo estaba (y se restaura al salir), para que siga corriendo sin foco.
- `-autoquit` no cierra el editor (`Application.Quit` no hace nada en el editor): usa `--segundos`.

## Ver

```bash
buho-unity captura C:/tmp/game.png                      # Game view (en Play) o render de la cámara principal
buho-unity captura C:/tmp/scene.png --vista scene       # desde donde mira la Scene view (sin gizmos)
buho-unity captura C:/tmp/obj.png --vista scene --objeto Player --ancho 1600 --alto 900
buho-unity captura C:/tmp/x.png --vista scene --desde "0,10,-10" --mirar "0,0,0"
buho-unity captura C:/tmp/c.png --camara "CamaraSeguridad"   # una cámara concreta (también en Play, sin interfaz)
```

Mira siempre las capturas (Read) antes de dar algo por bueno.

## Escena y objetos

```bash
buho-unity escenas                                      # abiertas, todas las del proyecto y las del build
buho-unity abrir-escena Main [--guardar | --descartar]  # para si hay cambios sin guardar
buho-unity guardar
buho-unity jerarquia --profundidad 2 --componentes [--raiz "GameManager"]
buho-unity buscar zombie --componente NavMeshAgent --activos
buho-unity objeto "Player/Camera" [--componente Camera] # transform, caja, prefab y propiedades serializadas
buho-unity propiedad "Directional Light" Light m_Intensity        # leer
buho-unity propiedad "Directional Light" Light m_Intensity 1.5    # cambiar (con deshacer; marca la escena)
buho-unity seleccionar "Player" --encuadrar
```

- Objeto = ruta (`Padre/Hijo`), nombre, parte del nombre o `#id`. En Play también ve los de DontDestroyOnLoad.
- `propiedad` usa los nombres serializados (`m_Intensity`, `m_LocalPosition`, campos públicos tal cual). Vector: `"1,2,3"`; color: `"1,0,0,1"`; referencia: ruta de asset.

## Assets, build y jugador

```bash
buho-unity importar C:/ruta/raygun.glb --en Assets/ThirdParty/Custom/raygun   # copia + importa + caja y triángulos
buho-unity assets "t:Prefab zombie" [--carpeta Assets/BuhoZombies]
buho-unity build [--salida Build/BuhoZombies.exe] [--escenas Assets/X.unity] [--desarrollo] [--guardar]
buho-unity jugar --args "-host -bot -map callejon -autoquit 25" --capturas C:/tmp/shots --segundos 40
buho-unity log-jugador --lineas 80 [--filtro "[BZ]"] [--previo]
buho-unity log-editor --lineas 80 [--filtro error]
```

- `build` usa las escenas del build (o la activa si no hay) y para si hay escenas sin guardar (`--guardar`). Devuelve resultado, errores, avisos, MB y segundos. Puede tardar minutos (timeout 3600 s).
- `jugar` **no molesta al usuario**: lanza el .exe en una ventana de 640×360 (`--ventana 1280x720`) en la esquina inferior derecha, detrás del resto y **sin quitarle el foco** (CreateProcess con SW_SHOWNOACTIVATE; si el juego se adelanta en los primeros 15 s, lo vuelve a mandar detrás). Las capturas salen bien aunque esté detrás. `--primer-plano` = como antes (pantalla completa). En Búho Zombies, con `-bot` el juego tampoco captura el ratón.
- `jugar` espera a que el juego salga y devuelve las capturas nuevas, los errores, la cola del `Player.log` y el código de salida (`codigoHex`; `0xC0000005` = el jugador se cerró con un fallo).
- buho-blender → Unity: `buho-blender exportar x.glb --coleccion X --unir` y luego `buho-unity importar x.glb --en Assets/...`.

## Búho Zombies (`D:\Unity\Proyectos\BuhoZombies`)

- Contenido generado por código: `BZSetup.BuildAll` (regenera todo y reescribe `Main.unity`), `BZMaps.WriteAll` (mapas JSON), `BZContent.BuildSkies` / `BuildSurfaces` / …, `BZProps.BuildMissing`. **`BZSetup.BatchAll` cierra Unity: el puente lo bloquea**; con el editor abierto: `ejecutar BZSetup.BuildAll` y `build`.
- Argumentos de prueba: `-host -bot -map <mapa> -startwave N -giveweapon X -droprate N -aim -day/-night -screenshot <dir> -autoquit N`.
- Ciclo típico: editar `.cs` → `refrescar` → `play --args "-host -bot -map callejon" --segundos 12 --captura …` → Read de la captura → `build` → `jugar`.

## Búho Zombies: fallos arreglados (09/11/2026)

- NavMesh: los FBX de Poly Haven ya se importan con Read/Write (`BZProps.BuildProp`); antes salían ~200 errores «does not allow read access» en cada partida.
- Un solo AudioListener: el de MenuCamera se apaga cuando aparece el jugador (`GameBootstrap.Update`).
- Icono del arma: se guarda como Texture2D (un RenderTexture podía perder el contenido en el editor).
- Cierre con 0xC0000005: era Direct3D 12 al cerrar (intermitente). Windows usa ahora D3D11 primero (D3D12 de respaldo) y `-autoquit` apaga la red antes de salir.

## Problemas

- «no hay ningún Unity con el puente»: Unity cerrado, el puente sin instalar o Unity con un diálogo modal (términos, «Safe Mode» por errores de compilación). Mira `log-editor`.
- Errores de compilación del propio proyecto al abrir: Unity puede ofrecer Safe Mode y el puente no arranca hasta que compile. Arréglalos y vuelve a abrir.
- La captura en Play no aparece: la Game view tiene que existir (no minimizada). Alternativa: `--camara`.
- Opciones comunes: `--proyecto`, `--puerto`, `--json`, `--timeout <s>` (600), `--reintentar <s>` (10, espera a que vuelva el puente tras una recarga).
