# -*- coding: utf-8 -*-
"""Stage 18 helper library, exec'd inside the live editor through dvor_agent_tools.run_python_file.
Everything lands in the shared agent globals (no imports needed by later snippets)."""
import base64
import json
import math
import os
import re

import unreal

S18_OUT = r'D:\dvor2007_work\auto\s18'
os.makedirs(S18_OUT, exist_ok=True)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary


def W():
    return UES.get_editor_world()


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def R(pitch, yaw, roll=0.0):
    # NB: unreal.Rotator positional order is (roll, pitch, yaw); always use keywords.
    return unreal.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll))


def lvl_name(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return '?'


def all_actors(level=None):
    acts = EAS.get_all_level_actors()
    if level:
        acts = [a for a in acts if lvl_name(a) == level]
    return acts


def label(a):
    return a.get_actor_label()


def find(pattern, level=None):
    rx = re.compile(pattern, re.I)
    return [a for a in all_actors(level) if rx.search(a.get_actor_label())]


def one(lbl, level=None):
    for a in all_actors(level):
        if a.get_actor_label() == lbl:
            return a
    return None


def bnds(a, only_colliding=False):
    o, e = a.get_actor_bounds(only_colliding, False)
    return o, e


def r1(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]


def rot3(r):
    return [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)]


def smc(a):
    """Root static-mesh component of an actor, or None."""
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    return c


def mesh_path(a):
    c = smc(a)
    if c and c.static_mesh:
        return c.static_mesh.get_path_name()
    return None


def mats(a):
    c = smc(a)
    if not c:
        return []
    out = []
    for i in range(c.get_num_materials()):
        m = c.get_material(i)
        out.append(m.get_path_name() if m else None)
    return out


def info(a):
    o, e = bnds(a)
    c = smc(a)
    d = {
        'label': a.get_actor_label(), 'name': a.get_name(), 'cls': a.get_class().get_name(), 'lvl': lvl_name(a),
        'loc': r1(a.get_actor_location()), 'rot': rot3(a.get_actor_rotation()), 'scl': [round(s, 3) for s in a.get_actor_scale3d().to_tuple()],
        'bo': r1(o), 'be': r1(e),
        'hid': bool(a.is_hidden_ed()), 'hidg': bool(a.hidden), 'folder': str(a.get_folder_path()),
        'tags': [str(t) for t in a.tags],
    }
    if c:
        d['mesh'] = c.static_mesh.get_path_name().split('.')[0] if c.static_mesh else None
        d['mats'] = [(m.split('.')[0] if m else None) for m in mats(a)]
        d['vis'] = bool(c.is_visible())
        d['mob'] = str(c.mobility).split('.')[-1]
        d['col'] = str(c.get_collision_enabled()).split('.')[-1]
    p = a.get_attach_parent_actor()
    if p:
        d['parent'] = p.get_actor_label()
    return d


def dump(level, fname):
    rows = [info(a) for a in all_actors(level)]
    p = os.path.join(S18_OUT, fname)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False)
    return p, len(rows)


def game_view(on=True):
    try:
        LES.editor_set_game_view(on)
    except Exception as ex:
        print('game_view failed', ex)


def cap(name, x, y, z, pitch, yaw, fov=None, grid=None, labels=0, label_dist=600.0, grid_h=0.0, grid_ext=2000.0):
    """Capture the level viewport from a pose into S18_OUT/<name>.png. Returns the path."""
    args = {
        'captureTransform': {'location': {'x': x, 'y': y, 'z': z}, 'rotation': {'pitch': pitch, 'yaw': yaw, 'roll': 0},
                             'scale': {'x': 1, 'y': 1, 'z': 1}},
        'annotations': None, 'bShowUI': False,
    }
    if grid or labels:
        args['annotations'] = {'gridSpacing': float(grid or 0), 'gridExtent': float(grid_ext), 'gridHeight': float(grid_h),
                               'maxLabelDistance': float(label_dist if labels else 0), 'classFilter': None, 'maxLabels': int(labels)}
    r = unreal.ToolsetRegistry.execute_tool('EditorToolset.EditorAppToolset', 'CaptureViewport', json.dumps(args))
    if not r.is_complete or r.error:
        raise RuntimeError('capture failed: %s' % str(r.error)[:400])
    rv = json.loads(r.value)['returnValue']
    p = os.path.join(S18_OUT, name + '.png')
    with open(p, 'wb') as f:
        f.write(base64.b64decode(rv['image']['data']))
    return p


def look(name, eye, target, **kw):
    """cap() with the camera at eye looking at target (both 3-tuples)."""
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return cap(name, eye[0], eye[1], eye[2], pitch, yaw, **kw)


print('s18_lib loaded; world=%s' % W().get_name())
