# Unreal

Open the `.uproject` with Unreal 5.5, or change `EngineAssociation` to the installed editor before generating project files. The module name is the PascalCase `module` field in `design/profile.json`.

`Source/<Module>/<Module>GameMode` sets the default pawn and spawns one pickup at play. The pawn uses legacy axis mappings in `Config/DefaultInput.ini` (`MoveForward`, `MoveRight`) and `UFloatingPawnMovement`. 2D locks an orthographic camera to the side and maps forward onto world up. 3D uses a chase camera. Overlap with the pickup prints `You win` and destroys the pickup.

Startup map is `/Engine/Maps/Entry` so Play works before a custom map exists. When the user wants a saved level, create it in the editor and point `GameDefaultMap` at it. Do not hand-author binary `.uasset` files.

Place PNG, WAV, and FBX under `Content/Game/` via `import_asset`. The editor imports them on open. GLB is not a native Unreal asset; keep it next to the project and tell the user an FBX is required for a static mesh.

Compile through the editor prompt or:

```bash
"<Unreal>/Engine/Build/BatchFiles/Linux/Build.sh" <Module>Editor Linux Development -project="<path>/<Module>.uproject"
```

Use the platform folder that matches the machine (`Linux` or `Win64`). This skill does not cook or upload a packaged build unless the user asks for the package command.
