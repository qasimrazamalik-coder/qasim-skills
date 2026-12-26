"""Scaffold, import, and validate Godot, Unity, and Unreal game projects."""

from __future__ import annotations

import csv
import json
import re
import shutil
import struct
import textwrap
import uuid
import zlib
from pathlib import Path

ENGINES = ("godot", "unity", "unreal")
DIMENSIONS = ("2d", "3d")
CSV_HEADER = [
    "id",
    "role",
    "type",
    "description",
    "size",
    "style_line_ref",
    "source",
    "path",
]


class GameError(Exception):
    pass


def pascal(name: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", name)
    token = "".join(part[:1].upper() + part[1:] for part in parts) or "Game"
    if token[0].isdigit():
        token = "G" + token
    return token


def slug(name: str) -> str:
    token = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return token or "game"


def new_guid() -> str:
    return uuid.uuid4().hex


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def indent_block(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line else "" for line in text.splitlines())


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def scaffold_game(
    engine: str,
    name: str,
    directory: str | Path,
    dimension: str = "2d",
    genre: str = "arcade",
    force: bool = False,
) -> dict:
    engine = engine.lower().strip()
    dimension = dimension.lower().strip()
    if engine not in ENGINES:
        raise GameError(f"engine must be one of {', '.join(ENGINES)}")
    if dimension not in DIMENSIONS:
        raise GameError("dimension must be 2d or 3d")
    if not name.strip():
        raise GameError("name is required")

    root = Path(directory).expanduser().resolve()
    if root.exists() and any(root.iterdir()) and not force:
        raise GameError(f"{root} is not empty; pass force to overwrite")
    root.mkdir(parents=True, exist_ok=True)

    module = pascal(name)
    profile = {
        "name": name.strip(),
        "slug": slug(name),
        "engine": engine,
        "dimension": dimension,
        "genre": genre.strip() or "arcade",
        "module": module,
        "style_formula": "",
        "style_token": "",
    }
    write(root / "design" / "profile.json", json.dumps(profile, indent=2) + "\n")
    with (root / "design" / "assets.csv").open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerow(CSV_HEADER)

    if engine == "godot":
        _scaffold_godot(root, profile)
    elif engine == "unity":
        _scaffold_unity(root, profile)
    else:
        _scaffold_unreal(root, profile)

    write(
        root / "README.md",
        f"""
        # {profile["name"]}

        {engine} {dimension} project. Gameplay entry and asset folders are in
        design/profile.json. Fill design/assets.csv, generate files, then import
        them before replacing the stub loop.
        """,
    )
    return {"project": str(root), "engine": engine, "dimension": dimension, "module": module}


def _scaffold_godot(root: Path, profile: dict) -> None:
    features = 'PackedStringArray("4.4", "Forward Plus")'
    texture_filter = "textures/canvas_textures/default_texture_filter=0\n" if profile["dimension"] == "2d" else ""
    safe_name = profile["name"].replace('"', "")
    write(
        root / "project.godot",
        f"""
        ; Engine configuration file.
        config_version=5

        [application]

        config/name="{safe_name}"
        run/main_scene="res://scenes/main.tscn"
        config/features={features}
        config/icon="res://icon.svg"

        [display]

        window/size/viewport_width=1280
        window/size/viewport_height=720
        window/stretch/mode="canvas_items"
        window/stretch/aspect="expand"

        [rendering]
        {texture_filter}
        """,
    )
    write(
        root / "icon.svg",
        """
        <svg xmlns="http://www.w3.org/2000/svg" width="128" height="128">
          <rect width="128" height="128" fill="#1b1f2a"/>
          <circle cx="64" cy="64" r="28" fill="#e36a4a"/>
        </svg>
        """,
    )
    (root / "assets").mkdir(parents=True, exist_ok=True)
    if profile["dimension"] == "2d":
        _godot_2d(root)
    else:
        _godot_3d(root)


def _godot_2d(root: Path) -> None:
    write(
        root / "scenes" / "main.tscn",
        """
        [gd_scene load_steps=2 format=3]

        [ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

        [node name="Main" type="Node2D"]
        script = ExtResource("1_main")

        [node name="Player" type="CharacterBody2D" parent="."]
        position = Vector2(180, 360)

        [node name="Body" type="Polygon2D" parent="Player"]
        color = Color(0.89, 0.42, 0.29, 1)
        polygon = PackedVector2Array(-18, -18, 18, -18, 18, 18, -18, 18)

        [node name="Pickup" type="Node2D" parent="."]
        position = Vector2(980, 280)

        [node name="Body" type="Polygon2D" parent="Pickup"]
        color = Color(0.35, 0.85, 0.55, 1)
        polygon = PackedVector2Array(-14, -14, 14, -14, 14, 14, -14, 14)

        [node name="Hud" type="CanvasLayer" parent="."]

        [node name="Score" type="Label" parent="Hud"]
        offset_left = 16.0
        offset_top = 12.0
        offset_right = 640.0
        offset_bottom = 48.0
        theme_override_font_sizes/font_size = 28
        text = "Collect the pickup"
        """,
    )
    write(
        root / "scripts" / "main.gd",
        """
        extends Node2D

        @onready var player: CharacterBody2D = $Player
        @onready var pickup: Node2D = $Pickup
        @onready var score_label: Label = $Hud/Score
        var won := false

        func _physics_process(_delta: float) -> void:
            var direction := Vector2.ZERO
            if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
                direction.x -= 1.0
            if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
                direction.x += 1.0
            if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
                direction.y -= 1.0
            if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
                direction.y += 1.0
            player.velocity = direction.normalized() * 320.0
            player.move_and_slide()
            if not won and player.global_position.distance_to(pickup.global_position) < 36.0:
                won = true
                pickup.visible = false
                score_label.text = "You win"
        """,
    )


def _godot_3d(root: Path) -> None:
    write(
        root / "scenes" / "main.tscn",
        """
        [gd_scene load_steps=3 format=3]

        [ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

        [sub_resource type="BoxMesh" id="BoxMesh_player"]
        size = Vector3(0.8, 1.2, 0.8)

        [node name="Main" type="Node3D"]
        script = ExtResource("1_main")

        [node name="Player" type="CharacterBody3D" parent="."]
        position = Vector3(0, 1, 0)

        [node name="Body" type="MeshInstance3D" parent="Player"]
        mesh = SubResource("BoxMesh_player")

        [node name="Camera" type="Camera3D" parent="Player"]
        transform = Transform3D(1, 0, 0, 0, 0.94, 0.34, 0, -0.34, 0.94, 0, 3.2, 6.5)
        current = true

        [node name="Pickup" type="Node3D" parent="."]
        position = Vector3(4, 0.5, -2)

        [node name="Body" type="MeshInstance3D" parent="Pickup"]

        [node name="Hud" type="CanvasLayer" parent="."]

        [node name="Score" type="Label" parent="Hud"]
        offset_left = 16.0
        offset_top = 12.0
        offset_right = 640.0
        offset_bottom = 48.0
        theme_override_font_sizes/font_size = 28
        text = "Collect the pickup"
        """,
    )
    write(
        root / "scripts" / "main.gd",
        """
        extends Node3D

        @onready var player: CharacterBody3D = $Player
        @onready var pickup: Node3D = $Pickup
        @onready var score_label: Label = $Hud/Score
        var won := false

        func _ready() -> void:
            var box := BoxMesh.new()
            box.size = Vector3(0.6, 0.6, 0.6)
            $Pickup/Body.mesh = box

        func _physics_process(_delta: float) -> void:
            var direction := Vector3.ZERO
            if Input.is_physical_key_pressed(KEY_A):
                direction.x -= 1.0
            if Input.is_physical_key_pressed(KEY_D):
                direction.x += 1.0
            if Input.is_physical_key_pressed(KEY_W):
                direction.z -= 1.0
            if Input.is_physical_key_pressed(KEY_S):
                direction.z += 1.0
            player.velocity = direction.normalized() * 6.0
            player.move_and_slide()
            if not won and player.global_position.distance_to(pickup.global_position) < 1.2:
                won = true
                pickup.visible = false
                score_label.text = "You win"
        """,
    )


def _scaffold_unity(root: Path, profile: dict) -> None:
    script_guid = new_guid()
    scene_guid = new_guid()
    write(
        root / "Packages" / "manifest.json",
        json.dumps({"dependencies": {}}, indent=2) + "\n",
    )
    write(
        root / "ProjectSettings" / "ProjectVersion.txt",
        """
        m_EditorVersion: 6000.0.58f2
        m_EditorVersionWithRevision: 6000.0.58f2
        """,
    )
    write(
        root / "ProjectSettings" / "EditorBuildSettings.asset",
        f"""
        %YAML 1.1
        %TAG !u! tag:unity3d.com,2011:
        --- !u!1045 &1
        EditorBuildSettings:
          m_ObjectHideFlags: 0
          serializedVersion: 2
          m_Scenes:
          - enabled: 1
            path: Assets/Scenes/Main.unity
            guid: {scene_guid}
          m_configObjects: {{}}
        """,
    )
    write(root / "Assets" / "Scenes" / "Main.unity.meta", _default_meta(scene_guid))
    write(root / "Assets" / "Scripts" / "Game.cs.meta", _script_meta(script_guid))
    (root / "Assets" / "Game").mkdir(parents=True, exist_ok=True)
    write(root / "Assets" / "Scripts" / "Game.cs", _unity_script(profile))
    write(root / "Assets" / "Scenes" / "Main.unity", _unity_scene(script_guid, profile["dimension"]))


def _default_meta(guid: str) -> str:
    return f"""
    fileFormatVersion: 2
    guid: {guid}
    DefaultImporter:
      externalObjects: {{}}
      userData: 
      assetBundleName: 
      assetBundleVariant: 
    """


def _script_meta(guid: str) -> str:
    return f"""
    fileFormatVersion: 2
    guid: {guid}
    MonoImporter:
      externalObjects: {{}}
      serializedVersion: 2
      defaultReferences: []
      executionOrder: 0
      icon: {{instanceID: 0}}
      userData: 
      assetBundleName: 
      assetBundleVariant: 
    """


def _unity_script(profile: dict) -> str:
    if profile["dimension"] == "2d":
        body = """
            _body = GameObject.CreatePrimitive(PrimitiveType.Quad);
            _body.transform.SetParent(transform, false);
            _pickup = GameObject.CreatePrimitive(PrimitiveType.Quad);
            _pickup.transform.position = new Vector3(6f, 2f, 0f);
            _pickup.transform.localScale = Vector3.one * 0.6f;
            var camera = Camera.main;
            if (camera != null)
            {
                camera.orthographic = true;
                camera.orthographicSize = 5f;
                camera.transform.position = new Vector3(0f, 0f, -10f);
            }
        """
        move = """
            var direction = Vector3.zero;
            if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) direction.x -= 1f;
            if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) direction.x += 1f;
            if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) direction.y += 1f;
            if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) direction.y -= 1f;
            if (direction.sqrMagnitude > 1f) direction.Normalize();
            transform.position += direction * (5f * Time.deltaTime);
        """
    else:
        body = """
            _body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            _body.transform.SetParent(transform, false);
            _pickup = GameObject.CreatePrimitive(PrimitiveType.Cube);
            _pickup.transform.position = new Vector3(4f, 0.5f, 3f);
            _pickup.transform.localScale = Vector3.one * 0.6f;
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            floor.transform.position = Vector3.zero;
            floor.transform.localScale = new Vector3(2f, 1f, 2f);
        """
        move = """
            var direction = Vector3.zero;
            if (Input.GetKey(KeyCode.A)) direction.x -= 1f;
            if (Input.GetKey(KeyCode.D)) direction.x += 1f;
            if (Input.GetKey(KeyCode.W)) direction.z += 1f;
            if (Input.GetKey(KeyCode.S)) direction.z -= 1f;
            if (direction.sqrMagnitude > 1f) direction.Normalize();
            transform.position += direction * (5f * Time.deltaTime);
            var camera = Camera.main;
            if (camera != null)
            {
                camera.transform.position = transform.position + new Vector3(0f, 6f, -8f);
                camera.transform.LookAt(transform.position);
            }
        """
    return f"""
    using UnityEngine;

    public class Game : MonoBehaviour
    {{
        GameObject _body;
        GameObject _pickup;
        bool _won;

        void Awake()
        {{
{indent_block(textwrap.dedent(body).strip(), 12)}
        }}

        void Update()
        {{
{indent_block(textwrap.dedent(move).strip(), 12)}
            if (!_won && _pickup != null && Vector3.Distance(transform.position, _pickup.transform.position) < 0.8f)
            {{
                _won = true;
                _pickup.SetActive(false);
            }}
        }}

        void OnGUI()
        {{
            GUI.Label(new Rect(16, 16, 320, 32), _won ? "You win" : "Collect the pickup");
        }}
    }}
    """


def _unity_scene(script_guid: str, dimension: str) -> str:
    cam_y = "0" if dimension == "2d" else "4"
    cam_z = "-10" if dimension == "2d" else "-8"
    ortho = "1" if dimension == "2d" else "0"
    return f"""
    %YAML 1.1
    %TAG !u! tag:unity3d.com,2011:
    --- !u!29 &1
    OcclusionCullingSettings:
      m_ObjectHideFlags: 0
      serializedVersion: 2
      m_OcclusionBakeSettings:
        smallestOccluder: 5
        smallestHole: 0.25
        backfaceThreshold: 100
      m_SceneGUID: 00000000000000000000000000000000
      m_OcclusionCullingData: {{fileID: 0}}
    --- !u!104 &2
    RenderSettings:
      m_ObjectHideFlags: 0
      serializedVersion: 9
      m_Fog: 0
      m_FogColor: {{r: 0.5, g: 0.5, b: 0.5, a: 1}}
      m_FogMode: 3
      m_FogDensity: 0.01
      m_AmbientSkyColor: {{r: 0.212, g: 0.227, b: 0.259, a: 1}}
      m_AmbientEquatorColor: {{r: 0.114, g: 0.125, b: 0.133, a: 1}}
      m_AmbientGroundColor: {{r: 0.047, g: 0.043, b: 0.035, a: 1}}
      m_AmbientIntensity: 1
      m_AmbientMode: 0
      m_SkyboxMaterial: {{fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}}
      m_HaloStrength: 0.5
      m_DefaultReflectionMode: 0
      m_DefaultReflectionResolution: 128
      m_ReflectionIntensity: 1
      m_CustomReflection: {{fileID: 0}}
      m_Sun: {{fileID: 0}}
    --- !u!157 &3
    LightmapSettings:
      m_ObjectHideFlags: 0
      serializedVersion: 12
      m_GIWorkflowMode: 1
      m_EnableBakedLightmaps: 0
      m_EnableRealtimeLightmaps: 0
    --- !u!196 &4
    NavMeshSettings:
      serializedVersion: 2
      m_ObjectHideFlags: 0
      m_NavMeshData: {{fileID: 0}}
    --- !u!1 &100
    GameObject:
      m_Component:
      - component: {{fileID: 101}}
      - component: {{fileID: 102}}
      m_Layer: 0
      m_Name: Main Camera
      m_TagString: MainCamera
      m_IsActive: 1
    --- !u!4 &101
    Transform:
      m_GameObject: {{fileID: 100}}
      m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
      m_LocalPosition: {{x: 0, y: {cam_y}, z: {cam_z}}}
      m_LocalScale: {{x: 1, y: 1, z: 1}}
      m_ConstrainProportionsScale: 0
      m_Children: []
      m_Father: {{fileID: 0}}
    --- !u!20 &102
    Camera:
      m_GameObject: {{fileID: 100}}
      m_Enabled: 1
      m_ClearFlags: 1
      m_BackGroundColor: {{r: 0.1, g: 0.12, b: 0.16, a: 1}}
      m_projectionMatrixMode: 1
      orthographic: {ortho}
      orthographic size: 5
      m_Orthographic: {ortho}
      field of view: 60
      near clip plane: 0.3
      far clip plane: 1000
      m_Depth: -1
      m_CullingMask:
        serializedVersion: 2
        m_Bits: 4294967295
    --- !u!1 &200
    GameObject:
      m_Component:
      - component: {{fileID: 201}}
      - component: {{fileID: 202}}
      m_Layer: 0
      m_Name: Light
      m_TagString: Untagged
      m_IsActive: 1
    --- !u!4 &201
    Transform:
      m_GameObject: {{fileID: 200}}
      m_LocalRotation: {{x: 0.4, y: -0.1, z: 0.2, w: 0.9}}
      m_LocalPosition: {{x: 0, y: 3, z: 0}}
      m_LocalScale: {{x: 1, y: 1, z: 1}}
      m_Children: []
      m_Father: {{fileID: 0}}
    --- !u!108 &202
    Light:
      m_GameObject: {{fileID: 200}}
      m_Enabled: 1
      m_Type: 1
      m_Color: {{r: 1, g: 0.96, b: 0.9, a: 1}}
      m_Intensity: 1.2
    --- !u!1 &300
    GameObject:
      m_Component:
      - component: {{fileID: 301}}
      - component: {{fileID: 302}}
      m_Layer: 0
      m_Name: Game
      m_TagString: Untagged
      m_IsActive: 1
    --- !u!4 &301
    Transform:
      m_GameObject: {{fileID: 300}}
      m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
      m_LocalPosition: {{x: 0, y: 0, z: 0}}
      m_LocalScale: {{x: 1, y: 1, z: 1}}
      m_Children: []
      m_Father: {{fileID: 0}}
    --- !u!114 &302
    MonoBehaviour:
      m_GameObject: {{fileID: 300}}
      m_Enabled: 1
      m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}
      m_Name:
      m_EditorClassIdentifier:
    """


def _scaffold_unreal(root: Path, profile: dict) -> None:
    module = profile["module"]
    api = module.upper() + "_API"
    side = "true" if profile["dimension"] == "2d" else "false"
    write(
        root / f"{module}.uproject",
        json.dumps(
            {
                "FileVersion": 3,
                "EngineAssociation": "5.5",
                "Category": "",
                "Description": profile["name"],
                "Modules": [
                    {"Name": module, "Type": "Runtime", "LoadingPhase": "Default"}
                ],
            },
            indent=2,
        )
        + "\n",
    )
    write(root / "Source" / f"{module}.Target.cs", _unreal_target(module, "Game"))
    write(root / "Source" / f"{module}Editor.Target.cs", _unreal_target(module, "Editor"))
    write(
        root / "Source" / module / f"{module}.Build.cs",
        f"""
        using UnrealBuildTool;

        public class {module} : ModuleRules
        {{
            public {module}(ReadOnlyTargetRules Target) : base(Target)
            {{
                PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
                PublicDependencyModuleNames.AddRange(new string[] {{ "Core", "CoreUObject", "Engine", "InputCore" }});
            }}
        }}
        """,
    )
    write(
        root / "Source" / module / f"{module}.h",
        f"""
        #pragma once
        #include "CoreMinimal.h"
        """,
    )
    write(
        root / "Source" / module / f"{module}.cpp",
        f"""
        #include "{module}.h"
        #include "Modules/ModuleManager.h"

        IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {module}, "{module}");
        """,
    )
    write(root / "Source" / module / f"{module}GameMode.h", _unreal_gamemode_h(module, api))
    write(root / "Source" / module / f"{module}GameMode.cpp", _unreal_gamemode_cpp(module))
    write(root / "Source" / module / f"{module}Pawn.h", _unreal_pawn_h(module, api))
    write(root / "Source" / module / f"{module}Pawn.cpp", _unreal_pawn_cpp(module, side))
    write(root / "Source" / module / f"{module}Pickup.h", _unreal_pickup_h(module, api))
    write(root / "Source" / module / f"{module}Pickup.cpp", _unreal_pickup_cpp(module))
    write(
        root / "Config" / "DefaultEngine.ini",
        f"""
        [/Script/EngineSettings.GameMapsSettings]
        GameDefaultMap=/Engine/Maps/Entry
        EditorStartupMap=/Engine/Maps/Entry
        GlobalDefaultGameMode=/Script/{module}.{module}GameMode

        [/Script/Engine.Engine]
        +ActiveGameNameRedirects=(OldGameName="TP_Blank",NewGameName="/Script/{module}")
        """,
    )
    write(
        root / "Config" / "DefaultInput.ini",
        """
        [/Script/Engine.InputSettings]
        DefaultPlayerInputClass=/Script/Engine.PlayerInput
        DefaultInputComponentClass=/Script/Engine.InputComponent
        +AxisMappings=(AxisName="MoveForward",Scale=1.000000,Key=W)
        +AxisMappings=(AxisName="MoveForward",Scale=-1.000000,Key=S)
        +AxisMappings=(AxisName="MoveRight",Scale=1.000000,Key=D)
        +AxisMappings=(AxisName="MoveRight",Scale=-1.000000,Key=A)
        +AxisMappings=(AxisName="MoveForward",Scale=1.000000,Key=Up)
        +AxisMappings=(AxisName="MoveForward",Scale=-1.000000,Key=Down)
        +AxisMappings=(AxisName="MoveRight",Scale=-1.000000,Key=Left)
        +AxisMappings=(AxisName="MoveRight",Scale=1.000000,Key=Right)
        """,
    )
    write(
        root / "Config" / "DefaultGame.ini",
        f"""
        [/Script/EngineSettings.GeneralProjectSettings]
        ProjectName={profile["name"]}
        """,
    )
    (root / "Content" / "Game").mkdir(parents=True, exist_ok=True)


def _unreal_target(module: str, kind: str) -> str:
    class_name = module + ("Target" if kind == "Game" else "EditorTarget")
    return f"""
    using UnrealBuildTool;
    using System.Collections.Generic;

    public class {class_name} : TargetRules
    {{
        public {class_name}(TargetInfo Target) : base(Target)
        {{
            Type = TargetType.{kind};
            DefaultBuildSettings = BuildSettingsVersion.V5;
            IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
            ExtraModuleNames.AddRange(new string[] {{ "{module}" }});
        }}
    }}
    """


def _unreal_gamemode_h(module: str, api: str) -> str:
    return f"""
    #pragma once

    #include "CoreMinimal.h"
    #include "GameFramework/GameModeBase.h"
    #include "{module}GameMode.generated.h"

    UCLASS()
    class {api} A{module}GameMode : public AGameModeBase
    {{
        GENERATED_BODY()

    public:
        A{module}GameMode();
        virtual void StartPlay() override;
    }};
    """


def _unreal_gamemode_cpp(module: str) -> str:
    return f"""
    #include "{module}GameMode.h"
    #include "{module}Pawn.h"
    #include "{module}Pickup.h"

    A{module}GameMode::A{module}GameMode()
    {{
        DefaultPawnClass = A{module}Pawn::StaticClass();
    }}

    void A{module}GameMode::StartPlay()
    {{
        Super::StartPlay();
        GetWorld()->SpawnActor<A{module}Pickup>(FVector(400.f, 0.f, 120.f), FRotator::ZeroRotator);
    }}
    """


def _unreal_pawn_h(module: str, api: str) -> str:
    return f"""
    #pragma once

    #include "CoreMinimal.h"
    #include "GameFramework/Pawn.h"
    #include "{module}Pawn.generated.h"

    class UFloatingPawnMovement;
    class UStaticMeshComponent;
    class UCameraComponent;

    UCLASS()
    class {api} A{module}Pawn : public APawn
    {{
        GENERATED_BODY()

    public:
        A{module}Pawn();
        virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

    private:
        void MoveForward(float Value);
        void MoveRight(float Value);

        UPROPERTY()
        TObjectPtr<UFloatingPawnMovement> Movement;

        UPROPERTY()
        TObjectPtr<UStaticMeshComponent> Body;

        UPROPERTY()
        TObjectPtr<UCameraComponent> Camera;

        bool bSideView = false;
    }};
    """


def _unreal_pawn_cpp(module: str, side: str) -> str:
    return f"""
    #include "{module}Pawn.h"

    #include "Camera/CameraComponent.h"
    #include "Components/StaticMeshComponent.h"
    #include "GameFramework/FloatingPawnMovement.h"
    #include "UObject/ConstructorHelpers.h"

    A{module}Pawn::A{module}Pawn()
    {{
        PrimaryActorTick.bCanEverTick = false;
        AutoPossessPlayer = EAutoReceiveInput::Player0;
        bSideView = {side};

        Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
        RootComponent = Body;
        static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
        if (Cube.Succeeded())
        {{
            Body->SetStaticMesh(Cube.Object);
            Body->SetRelativeScale3D(FVector(0.4f));
        }}

        Movement = CreateDefaultSubobject<UFloatingPawnMovement>(TEXT("Movement"));
        Movement->MaxSpeed = 800.f;

        Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
        Camera->SetupAttachment(RootComponent);
        if (bSideView)
        {{
            Camera->SetRelativeLocation(FVector(0.f, 800.f, 0.f));
            Camera->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
            Camera->SetProjectionMode(ECameraProjectionMode::Orthographic);
            Camera->SetOrthoWidth(1600.f);
        }}
        else
        {{
            Camera->SetRelativeLocation(FVector(-500.f, 0.f, 280.f));
            Camera->SetRelativeRotation(FRotator(-15.f, 0.f, 0.f));
        }}
    }}

    void A{module}Pawn::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
    {{
        Super::SetupPlayerInputComponent(PlayerInputComponent);
        PlayerInputComponent->BindAxis("MoveForward", this, &A{module}Pawn::MoveForward);
        PlayerInputComponent->BindAxis("MoveRight", this, &A{module}Pawn::MoveRight);
    }}

    void A{module}Pawn::MoveForward(float Value)
    {{
        if (bSideView)
        {{
            AddMovementInput(FVector::UpVector, Value);
        }}
        else
        {{
            AddMovementInput(GetActorForwardVector(), Value);
        }}
    }}

    void A{module}Pawn::MoveRight(float Value)
    {{
        AddMovementInput(FVector::RightVector, Value);
    }}
    """


def _unreal_pickup_h(module: str, api: str) -> str:
    return f"""
    #pragma once

    #include "CoreMinimal.h"
    #include "GameFramework/Actor.h"
    #include "{module}Pickup.generated.h"

    class USphereComponent;

    UCLASS()
    class {api} A{module}Pickup : public AActor
    {{
        GENERATED_BODY()

    public:
        A{module}Pickup();

    private:
        UFUNCTION()
        void OnOverlap(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& Sweep);

        UPROPERTY()
        TObjectPtr<USphereComponent> Sphere;
    }};
    """


def _unreal_pickup_cpp(module: str) -> str:
    return f"""
    #include "{module}Pickup.h"

    #include "Components/SphereComponent.h"
    #include "{module}Pawn.h"

    A{module}Pickup::A{module}Pickup()
    {{
        Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
        Sphere->InitSphereRadius(60.f);
        Sphere->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
        RootComponent = Sphere;
        Sphere->OnComponentBeginOverlap.AddDynamic(this, &A{module}Pickup::OnOverlap);
    }}

    void A{module}Pickup::OnOverlap(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& Sweep)
    {{
        if (Cast<A{module}Pawn>(Other))
        {{
            if (GEngine)
            {{
                GEngine->AddOnScreenDebugMessage(-1, 2.f, FColor::Green, TEXT("You win"));
            }}
            Destroy();
        }}
    }}
    """


def load_profile(project: Path) -> dict:
    path = project / "design" / "profile.json"
    if not path.is_file():
        raise GameError(f"missing {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def asset_root(project: Path, profile: dict) -> Path:
    engine = profile["engine"]
    if engine == "godot":
        return project / "assets"
    if engine == "unity":
        return project / "Assets" / "Game"
    return project / "Content" / "Game"


def read_assets(project: Path) -> tuple[list[str], list[dict[str, str]]]:
    path = project / "design" / "assets.csv"
    if not path.is_file():
        raise GameError(f"missing {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = list(reader)
    return header, rows


def write_assets(project: Path, rows: list[dict[str, str]]) -> None:
    path = project / "design" / "assets.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_HEADER)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in CSV_HEADER})


def import_asset(project: str | Path, asset_id: str, file: str | Path) -> dict:
    root = Path(project).expanduser().resolve()
    profile = load_profile(root)
    source = Path(file).expanduser().resolve()
    if not source.is_file():
        raise GameError(f"file not found: {source}")
    header, rows = read_assets(root)
    if header != CSV_HEADER:
        raise GameError("assets.csv header does not match the required columns")
    match = next((row for row in rows if row.get("id") == asset_id), None)
    if match is None:
        raise GameError(f"assets.csv has no id {asset_id}")

    destination_dir = asset_root(root, profile)
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / f"{asset_id}{source.suffix.lower()}"
    shutil.copyfile(source, destination)
    if profile["engine"] == "unity":
        guid = new_guid()
        meta = _unity_import_meta(guid, source.suffix.lower(), profile["dimension"])
        write(Path(str(destination) + ".meta"), meta)
    match["path"] = destination.relative_to(root).as_posix()
    write_assets(root, rows)
    return {"id": asset_id, "path": match["path"]}


def _unity_import_meta(guid: str, suffix: str, dimension: str) -> str:
    if suffix in {".png", ".jpg", ".jpeg", ".webp"} and dimension == "2d":
        return f"""
        fileFormatVersion: 2
        guid: {guid}
        TextureImporter:
          serializedVersion: 13
          mipmaps:
            enableMipMap: 0
            sRGBTexture: 1
          textureType: 8
          spriteMode: 1
          spritePixelsToUnits: 100
          alphaIsTransparency: 1
          textureSettings:
            serializedVersion: 2
            filterMode: 0
            wrapU: 1
            wrapV: 1
          spriteSheet:
            serializedVersion: 2
            sprites: []
        """
    if suffix in {".wav", ".ogg", ".mp3"}:
        return f"""
        fileFormatVersion: 2
        guid: {guid}
        AudioImporter:
          externalObjects: {{}}
          serializedVersion: 7
          defaultSettings:
            loadType: 0
            sampleRateSetting: 0
            compressionFormat: 1
            quality: 0.8
          forceToMono: 0
          normalize: 1
          preloadAudioData: 1
        """
    return _default_meta(guid)


def detect_engine(project: Path) -> str | None:
    if (project / "project.godot").is_file():
        return "godot"
    if (project / "Packages" / "manifest.json").is_file() and (project / "Assets").is_dir():
        return "unity"
    if list(project.glob("*.uproject")):
        return "unreal"
    return None


def validate_game(project: str | Path, strict: bool = False) -> dict:
    root = Path(project).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    if not root.is_dir():
        return {"ok": False, "engine": None, "errors": [f"not a directory: {root}"], "warnings": []}

    detected = detect_engine(root)
    profile: dict = {}
    try:
        profile = load_profile(root)
    except GameError as exc:
        errors.append(str(exc))
    except json.JSONDecodeError as exc:
        errors.append(f"profile.json is not valid JSON: {exc}")

    if profile:
        if profile.get("engine") not in ENGINES:
            errors.append("profile.engine is missing or invalid")
        elif detected and profile["engine"] != detected:
            errors.append(f"profile.engine is {profile['engine']} but files look like {detected}")
        if profile.get("dimension") not in DIMENSIONS:
            errors.append("profile.dimension must be 2d or 3d")
        formula = (profile.get("style_formula") or "").strip()
        if strict and len(formula) < 40:
            errors.append("style_formula is empty; approve one before generating visuals")
        elif not formula:
            warnings.append("style_formula is empty")

    try:
        header, rows = read_assets(root)
        if header != CSV_HEADER:
            errors.append("assets.csv columns must be " + ",".join(CSV_HEADER))
        else:
            ids = [row.get("id", "") for row in rows]
            if len(ids) != len(set(ids)):
                errors.append("assets.csv ids must be unique")
            for row in rows:
                if not row.get("id"):
                    errors.append("assets.csv row missing id")
                    continue
                if row.get("source") not in {"generate", "file", "primitive"}:
                    errors.append(f"{row['id']}: source must be generate, file, or primitive")
                if strict and row.get("source") == "generate":
                    relative = row.get("path") or ""
                    target = root / relative if relative else None
                    if target is None or not target.is_file():
                        errors.append(f"{row['id']}: generated file missing at path")
    except GameError as exc:
        errors.append(str(exc))

    engine = profile.get("engine") or detected
    if engine == "godot":
        for relative in ("scenes/main.tscn", "scripts/main.gd", "assets"):
            if not (root / relative).exists():
                errors.append(f"missing {relative}")
    elif engine == "unity":
        for relative in ("Assets/Scenes/Main.unity", "Assets/Scripts/Game.cs", "Assets/Game"):
            if not (root / relative).exists():
                errors.append(f"missing {relative}")
    elif engine == "unreal":
        module = profile.get("module") or ""
        if not list(root.glob("*.uproject")):
            errors.append("missing uproject")
        if module and not (root / "Source" / module / f"{module}.Build.cs").is_file():
            errors.append(f"missing Source/{module}/{module}.Build.cs")
        if not (root / "Content" / "Game").is_dir():
            errors.append("missing Content/Game")

    return {"ok": not errors, "engine": engine, "errors": errors, "warnings": warnings}


def tiny_png(path: Path, rgba: tuple[int, int, int, int] = (227, 106, 74, 255), size: int = 8) -> None:
    raw = b"".join(b"\x00" + bytes(rgba) * size for _ in range(size))
    payload = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    payload += _png_chunk(b"IDAT", zlib.compress(raw)) + _png_chunk(b"IEND", b"")
    write_bytes(path, payload)


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
