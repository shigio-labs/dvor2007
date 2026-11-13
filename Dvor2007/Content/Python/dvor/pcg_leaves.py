# -*- coding: utf-8 -*-
"""PCG leaf scatter (UE 5.8 PCG plugin must be enabled).
Graph: CreatePointsGrid (cell 70 cm, local-volume) -> AttributeNoise (density) -> DensityFilter
       -> TransformPoints (jitter XY, random yaw, scale 0.09-0.16) -> StaticMeshSpawner (4 leaf variants).
A PCGVolume per area (courtyard, street, shop forecourt). Later (GUI/graph editor): add
'Difference' with puddle/road splines, wind-pile bias along curbs, Get Landscape/Surface sampler on Nanite ground."""
import unreal
from . import config as C
from . import core as K
from . import materials as M

GRAPH_PATH = C.ROOT + "/PCG/PCG_LeafScatter"

def _node(graph, cls, **props):
    node, settings = graph.add_node_of_type(cls)
    for k, v in props.items():
        try:
            settings.set_editor_property(k, v)
        except Exception as e:
            K.warn("PCG %s.%s: %s" % (cls.__name__, k, e))
    return node, settings

def build_graph(suffix, sx, sy, spacing_cm=70.0):
    """One graph per volume: the grid is generated in the volume's LOCAL space (brush half-size = 100uu),
    so local cell size = spacing / volume scale; TransformPoints uses ABSOLUTE scale/rotation so the
    volume scale does not leak into the leaf size."""
    path = GRAPH_PATH + "_" + suffix
    if K.EAL.does_asset_exist(path):
        return K.EAL.load_asset(path)
    folder, name = path.rsplit("/", 1)
    graph = K.asset_tools().create_asset(name, folder, unreal.PCGGraph, unreal.PCGGraphFactory())
    grid, _ = _node(graph, unreal.PCGCreatePointsGridSettings, grid_extents=K.V(100, 100, 1), cell_size=K.V(spacing_cm / float(sx), spacing_cm / float(sy), 10),
                    coordinate_space=unreal.PCGCoordinateSpace.LOCAL_COMPONENT, cull_points_outside_volume=True)
    noise, _ = _node(graph, unreal.PCGAttributeNoiseSettings)
    filt, _ = _node(graph, unreal.PCGDensityFilterSettings, lower_bound=0.55, upper_bound=1.0)
    xf, _ = _node(graph, unreal.PCGTransformPointsSettings, offset_min=K.V(-30, -30, 0.8), offset_max=K.V(30, 30, 1.4),
                  rotation_min=K.R(pitch=-4, yaw=0, roll=-4), rotation_max=K.R(pitch=4, yaw=360, roll=4),
                  scale_min=K.V(0.09, 0.09, 1), scale_max=K.V(0.16, 0.16, 1), uniform_scale=False,
                  absolute_scale=True, absolute_rotation=True)
    spawn, sp = _node(graph, unreal.PCGStaticMeshSpawnerSettings)
    try:
        sp.set_mesh_selector_type(unreal.PCGMeshSelectorWeighted)
        sel = sp.get_editor_property("mesh_selector_parameters")
        entries = []
        for i in range(4):
            e = unreal.PCGMeshSelectorWeightedEntry()
            d = e.get_editor_property("descriptor")
            d.set_editor_property("static_mesh", K.mesh(C.PLANE))
            try:
                d.set_editor_property("override_materials", [M.leaf_mi(i)])
            except Exception as ex:
                K.warn("PCG override_materials: %s" % ex)
            d.set_editor_property("cast_shadow", False)
            e.set_editor_property("descriptor", d)
            e.set_editor_property("weight", 1)
            entries.append(e)
        sel.set_editor_property("mesh_entries", entries)
    except Exception as e:
        K.warn("PCG mesh selector: %s" % e)
    for a, b in ((grid, noise), (noise, filt), (filt, xf), (xf, spawn)):
        graph.add_edge(a, "Out", b, "In")
    K.EAL.save_loaded_asset(graph)
    K.log("PCG graph created: " + path)
    return graph

def place_volumes(s):
    areas = [("PCG_Leaves_Courtyard", (2300, 1000, 0), (110, 100, 2)), ("PCG_Leaves_Street", (C.STREET_X, 0, 0), (20, 150, 2)),
             ("PCG_Leaves_Shop", (-8800, 0, 0), (12, 40, 2))]
    n = 0
    for label, loc, scale in areas:
        vol = K.actor_sub().spawn_actor_from_class(unreal.PCGVolume, K.V(*loc), K.R())
        if vol is None:
            continue
        vol.set_actor_scale3d(K.V(*scale))           # PCGVolume brush 200uu -> scale*2 m
        comp = vol.get_editor_property("pcg_component")
        comp.set_graph(build_graph(label.replace("PCG_Leaves_", ""), scale[0], scale[1]))
        comp.set_editor_property("seed", C.SEED + n)
        s.finish_actor(vol, label, "PCG")
        try:
            comp.generate_local(True)
        except Exception as e:
            K.warn("PCG generate %s: %s" % (label, e))
        n += 1
    return n > 0
