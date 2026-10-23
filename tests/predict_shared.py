# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from tests.module_files import load
from tests.native_module import native as _native


ObjectAnalyser = _native.ObjectAnalyser
EditMeshAnalyser = _native.EditMeshAnalyser
EditCurveAnalyser = _native.EditCurveAnalyser
EditArmatureAnalyser = _native.EditArmatureAnalyser
EditLatticeAnalyser = _native.EditLatticeAnalyser
EditUvAnalyser = _native.EditUvAnalyser
PoseArmatureAnalyser = _native.PoseArmatureAnalyser
strip_common_affixes = _native.strip_common_affixes
levenshtein_distance = _native.levenshtein_distance

_tokens = load("modules/predict/tokens.py")
SELECTION = _tokens.SELECTION
SCENE = _tokens.SCENE
OBJECTS = _tokens.OBJECTS
HIERARCHY = _tokens.HIERARCHY
MESH = _tokens.MESH
VERTICES = _tokens.VERTICES
EDGES = _tokens.EDGES
FACES = _tokens.FACES
CURVES = _tokens.CURVES
LATTICE = _tokens.LATTICE
UV = _tokens.UV
BONES = _tokens.BONES

MODE_VERT = 1
MODE_EDGE = 2
MODE_FACE = 4
