# Unity

Open the project folder in Unity 6 (`6000.0`). The first open rewrites `ProjectSettings`. Play `Assets/Scenes/Main.unity`. Gameplay is `Assets/Scripts/Game.cs` on the `Game` object. The script builds stand-in primitives in `Awake`, moves with `Input.GetKey(KeyCode.A)` (physical keys), and hides the pickup on contact.

2D uses an orthographic camera on XY. 3D moves on XZ and trails a perspective camera. Replace the stub body with imported sprites from `Assets/Game/` or prefabs. Sprite PNG metas are written by `import_asset` for 2d projects (point filter, sprite mode).

Do not add a render-pipeline package unless the user asks. GLB files need glTFast; add that package only when a row imports `.glb`, and use the version that matches the installed editor. FBX imports with the editor's model importer.

Keep `Time.deltaTime` on motion. Store a seed on the `Game` component if anything is random. Player strings move to `design/strings.json` when the HUD grows past the stub label.

Build from File, Build Settings. The scene is already enabled in `EditorBuildSettings`. This skill does not upload the player.
