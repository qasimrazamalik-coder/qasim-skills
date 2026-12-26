<p align="center">
  <img src="docs/images/mark.jpg" width="96" alt="Rundes korallenfarbenes Maskottchen auf anthrazitfarbenem Grund">
</p>

<h1 align="center">engine-game-generation</h1>

<p align="center">
  Cursor-Skill und lokaler MCP-Server.<br>
  Aus einem Asset-Lauf wird ein Godot-, Unity- oder Unreal-Projekt.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-c46b4a" alt="MIT-Lizenz"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3d4454" alt="Python 3.11 oder neuer">
  <img src="https://img.shields.io/badge/mcp-engine--games-7dce7a" alt="MCP-Server engine-games">
</p>

<p align="center">
  <img src="docs/images/hero.jpg" width="100%" alt="Korallenfarbene Spielfigur läuft in einer Steinhöhle auf einen grünen Kristall zu. Drei Rahmen zeigen dieselbe Szene als Pixelbild, Blockdiorama und cineastische 3D-Szene.">
</p>

Higgsfield erzeugt Sprites, Texturen, 3D und Ton. Dieses Repo schreibt das Engine-Projekt: Bewegung, ein Pickup, Manifest und Import. Browser-Spiele und `higgsfield website deploy` gehören nicht dazu.

Die Bilder oben und unten sind eigene Illustrationen einer Figur in drei Bildsprachen. Sie sind keine Screenshots aus Godot, Unity oder Unreal und keine offiziellen Logos.

## Drei Engines

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/images/godot-scene.jpg" alt="Seitliche Höhlenbühne mit einer rundlichen Figur und einem grünen Kristall auf einem Felsvorsprung"></td>
    <td width="33%" align="center"><img src="docs/images/unity-scene.jpg" alt="Isometrisches Steindiorama mit einer runden Figur und leuchtenden Kristallen"></td>
    <td width="33%" align="center"><img src="docs/images/unreal-scene.jpg" alt="Cineastische Hallenszene mit einer runden Figur und einem großen grünen Kristall im Nebel"></td>
  </tr>
  <tr>
    <td align="center"><b>Godot 4.4</b><br>PNG, WAV, OGG und GLB direkt</td>
    <td align="center"><b>Unity 6</b><br>Szene <code>Assets/Scenes/Main.unity</code></td>
    <td align="center"><b>Unreal 5.5</b><br>C++-Modul, FBX im Content-Ordner</td>
  </tr>
</table>

## Ablauf

<p align="center">
  <img src="docs/images/pipeline.jpg" width="100%" alt="Vier Schritte in einer Reihe: Konzeptblatt, Sprite-Bogen, Lautsprecher und ein Spielfenster, verbunden durch eine korallenfarbene Linie.">
</p>

1. Engine, 2D oder 3D und eine Style-Formel festlegen.
2. `scaffold_game` legt das Grundprojekt und `design/assets.csv` an.
3. Die Higgsfield-CLI erzeugt die Zeilen mit `source=generate`.
4. `import_asset` legt die Datei in den Engine-Ordner und trägt den Pfad ein.
5. Die Spiellogik ersetzt die Stub-Schleife in der vorhandenen Einstiegsdatei.
6. `validate_game` mit `strict` prüft, ob jede generierte Datei da ist.

## Einbinden

Skill für alle Cursor-Projekte:

```bash
mkdir -p ~/.cursor/skills
ln -sfn "$(pwd)" ~/.cursor/skills/engine-game-generation
```

MCP in `~/.cursor/mcp.json`. Den Pfad auf dieses Repo setzen:

```json
{
  "mcpServers": {
    "engine-games": {
      "command": "python3",
      "args": ["/absoluter/pfad/engine-game-generation/mcp_server.py"]
    }
  }
}
```

Ohne MCP dieselben Schritte über `scripts/scaffold.py`, `scripts/import_asset.py` und `scripts/validate.py`.

Grafik und Ton brauchen einen eigenen Higgsfield-Login:

```bash
higgsfield auth login
```

Schlüssel und Modellgewichte liegen nicht in diesem Repo.

## Beispiel

```bash
python3 scripts/scaffold.py \
  --engine godot \
  --name "Battery Run" \
  --dir ./battery-run \
  --dimension 2d \
  --genre arcade
```

In Cursor: „Bau mit engine-game-generation ein 2D-Godot-Spiel, in dem man Batterien sammelt.“

## Werkzeuge

| Werkzeug | Wirkung |
|---|---|
| `scaffold_game` | Godot-, Unity- oder Unreal-Stub mit `design/profile.json` |
| `import_asset` | Datei in `assets/`, `Assets/Game/` oder `Content/Game/` und Pfad in der CSV |
| `validate_game` | Layout prüfen. `strict` verlangt Formel und vorhandene Dateien |

Öffnen: Godot über `project.godot`, Unity über den Projektordner, Unreal über die `.uproject` mit anschließendem Kompilieren. GLB wird in Unreal erst nach einem FBX-Export ein Mesh.

## Lizenz

[MIT](LICENSE). Die Asset-Befehle leiten sich vom MIT-Projekt `higgsfield-ai/skills` ab, siehe [NOTICE](NOTICE).

Godot, Unity und Unreal sind Marken ihrer jeweiligen Inhaber. Dieses Projekt steht dazu in keiner Verbindung. Der Higgsfield-Dienst, die Credits und die Modellgewichte bleiben bei Higgsfield.
