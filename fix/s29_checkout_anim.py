# Custom cashier checkout loop for the Meshy auto-rig.
# Blender IK cannot be used: bone tails are 10–35 m long, so the solver aims the wrong axis.
# We swing each bone around its head so the *child joint* reaches a two-bone IK target.
# blender -b -P make_cashier_anim.py -- rigged.glb outdir
import bpy, sys, os, math, mathutils

args = sys.argv[sys.argv.index('--')+1:]
src, outdir = args[0], args[1]
os.makedirs(outdir, exist_ok=True)

FPS = 30
START, END = 1, 151
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start = START
sc.frame_end = END

arm = [o for o in sc.objects if o.type=='ARMATURE'][0]
meshes = [o for o in sc.objects if o.type=='MESH']
if arm.animation_data:
    for t in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(t)
    arm.animation_data.action = None
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'

def reset_pose():
    for pb in arm.pose.bones:
        pb.matrix_basis = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()

def wh(n):
    return (arm.matrix_world @ arm.pose.bones[n].matrix).to_translation()

def set_world_matrix(pb, Mw):
    pb.matrix = arm.matrix_world.inverted() @ Mw
    bpy.context.view_layer.update()

def swing_child_to(pb, child, target):
    bpy.context.view_layer.update()
    Mw = arm.matrix_world @ pb.matrix
    s = Mw.to_translation()
    c = (arm.matrix_world @ child.matrix).to_translation()
    v0 = c-s
    v1 = mathutils.Vector(target)-s
    if v0.length < 1e-8 or v1.length < 1e-8:
        return
    rot = v0.normalized().rotation_difference(v1.normalized())
    T = mathutils.Matrix.Translation(s)
    Mw_new = T @ rot.to_matrix().to_4x4() @ T.inverted() @ Mw
    set_world_matrix(pb, Mw_new)

def two_bone(S, T, L1, L2, pole):
    dvec = T-S
    d = dvec.length
    dcl = min(max(d, abs(L1-L2)+1e-4), L1+L2-1e-4)
    n = dvec.normalized()
    a = (L1*L1 - L2*L2 + dcl*dcl) / (2*dcl)
    h = math.sqrt(max(L1*L1 - a*a, 0.0))
    p = pole-S
    p = p - n*p.dot(n)
    if p.length < 1e-6:
        p = mathutils.Vector((0,1,0))
        p = p - n*p.dot(n)
    p.normalize()
    T2 = S + n*dcl
    E = S + n*a + p*h
    return E, T2

# rest lengths (constant)
reset_pose()
LEN = {}
for side in ('Left','Right'):
    S,E,W = wh(f'{side}Arm'), wh(f'{side}ForeArm'), wh(f'{side}Hand')
    LEN[side] = ((E-S).length, (W-E).length)
    print(side, 'rest S', tuple(round(c,3) for c in S), 'E', tuple(round(c,3) for c in E), 'W', tuple(round(c,3) for c in W), 'L', LEN[side])

def arm_ik(side, target, pole):
    b_sh = arm.pose.bones[f'{side}Arm']
    b_el = arm.pose.bones[f'{side}ForeArm']
    b_h  = arm.pose.bones[f'{side}Hand']
    S = wh(f'{side}Arm')
    L1,L2 = LEN[side]
    E,T2 = two_bone(S, mathutils.Vector(target), L1, L2, mathutils.Vector(pole))
    swing_child_to(b_sh, b_el, E)
    swing_child_to(b_el, b_h, T2)

def look_at(target, neck_w=0.12, head_w=0.28):
    # swing neck/head so a point in front of the face aims toward target
    # use headfront if present, else a virtual point -Y from Head
    bpy.context.view_layer.update()
    head_b = arm.pose.bones['Head']
    neck_b = arm.pose.bones['neck']
    if 'headfront' in arm.pose.bones:
        aim_child = arm.pose.bones['headfront']
    else:
        aim_child = None
    Ht = wh('Head')
    if aim_child:
        # only apply a fraction of the swing
        c = (arm.matrix_world @ aim_child.matrix).to_translation()
        v0 = (c-Ht).normalized()
        v1 = (mathutils.Vector(target)-Ht).normalized()
        rot = v0.rotation_difference(v1)
        # scale rotation
        axis, ang = rot.to_axis_angle()
        rot_h = mathutils.Quaternion(axis, ang*head_w)
        rot_n = mathutils.Quaternion(axis, ang*neck_w)
        # apply around Head / neck heads
        for pb, r in ((neck_b, rot_n), (head_b, rot_h)):
            Mw = arm.matrix_world @ pb.matrix
            s = Mw.to_translation()
            T = mathutils.Matrix.Translation(s)
            set_world_matrix(pb, T @ r.to_matrix().to_4x4() @ T.inverted() @ Mw)

def lean_forward(cm=0.04):
    # slight chest lean toward -Y via Spine02 / Spine01 swings
    target_spine = wh('Spine') + mathutils.Vector((0.0, -cm, -cm*0.3))
    swing_child_to(arm.pose.bones['Spine02'], arm.pose.bones['Spine01'],
                   wh('Spine01') + mathutils.Vector((0.0, -cm*0.5, -cm*0.15)))
    swing_child_to(arm.pose.bones['Spine01'], arm.pose.bones['Spine'],
                   target_spine)

# -------- key poses (reachable: ~0.45 m from shoulder) --------
POLE_L = mathutils.Vector(( 0.18,  0.32, 1.08))
POLE_R = mathutils.Vector((-0.18,  0.32, 1.08))
L_REST = ( 0.16, -0.10, 0.98)
R_REST = (-0.14, -0.10, 0.98)
PICK   = ( 0.26, -0.43, 1.03)
LIFT   = ( 0.22, -0.42, 1.15)
HOLD   = ( 0.00, -0.40, 1.13)
SLIDE  = ( 0.02, -0.38, 1.04)
KEYS   = (-0.18, -0.31, 1.06)

# look points
LOOK_REST  = ( 0.05, -0.25, 0.95)
LOOK_ITEM  = ( 0.26, -0.22, 0.92)
LOOK_REG   = (-0.18, -0.22, 1.05)
LOOK_SLIDE = (-0.15, -0.22, 0.94)

def pose_cashier(L, R, look, lean=0.04):
    reset_pose()
    rest_hand=arm.matrix_world @ arm.pose.bones['RightHand'].matrix
    finger_local=rest_hand.to_3x3().inverted() @ mathutils.Vector((-.55,.03,-.83)).normalized()
    normal_local=rest_hand.to_3x3().inverted() @ mathutils.Vector((0,-1,0))
    if lean:
        lean_forward(lean)
    look_at(look)
    arm_ik('Left',  L, POLE_L)
    arm_ik('Right', R, POLE_R)
    if R[1]<-.20:
        # The generated rig has no finger joints: orient the whole palm over the
        # keys instead of letting its fingertips hang through the counter.
        hand=arm.pose.bones['RightHand'];mw=arm.matrix_world @ hand.matrix
        origin=mw.to_translation();forward=mathutils.Vector((0,-1,-.12)).normalized()
        q=(mw.to_3x3() @ finger_local).normalized().rotation_difference(forward)
        mw=mathutils.Matrix.Translation(origin) @ q.to_matrix().to_4x4() @ mathutils.Matrix.Translation(-origin) @ mw
        n=mw.to_3x3() @ normal_local;n=(n-forward*n.dot(forward)).normalized()
        up=mathutils.Vector((0,0,1));up=(up-forward*up.dot(forward)).normalized()
        q=n.rotation_difference(up)
        set_world_matrix(hand,mathutils.Matrix.Translation(origin) @ q.to_matrix().to_4x4() @ mathutils.Matrix.Translation(-origin) @ mw)
    bpy.context.view_layer.update()

def insert_keys(f, how='BEZIER'):
    for pb in arm.pose.bones:
        pb.keyframe_insert(data_path='location', frame=f)
        pb.keyframe_insert(data_path='rotation_quaternion', frame=f)
        pb.keyframe_insert(data_path='scale', frame=f)
    act = arm.animation_data.action
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            if abs(kp.co[0]-f)<0.01:
                kp.interpolation = how
                if how=='BEZIER':
                    kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

def stamp(f, L, R, look, lean=0.04, how='BEZIER', tag=''):
    pose_cashier(L, R, look, lean)
    errL = (wh('LeftHand')-mathutils.Vector(L)).length
    errR = (wh('RightHand')-mathutils.Vector(R)).length
    print(f'  key f{f:03d} {tag:8s} Lerr={errL:.3f} Rerr={errR:.3f}  L={tuple(round(c,3) for c in wh("LeftHand"))} R={tuple(round(c,3) for c in wh("RightHand"))}')
    insert_keys(f, how)

# Timeline 5.0 s
# 1-12 rest; 12-30 reach+pick; 30-38 lift; 38-52 to register;
# 52-108 hold + 5 key presses; 108-132 slide; 132-151 return
print('KEYING')
stamp(1,   L_REST, R_REST, LOOK_REST,  0.03, tag='rest')
stamp(12,  L_REST, R_REST, LOOK_REST,  0.03, tag='rest')
stamp(22,  (PICK[0], PICK[1]+0.02, PICK[2]+0.06), R_REST, LOOK_ITEM, 0.045, tag='approach')
stamp(30,  PICK,  R_REST, LOOK_ITEM, 0.05, tag='pick')
stamp(38,  LIFT,  R_REST, LOOK_ITEM, 0.045, tag='lift')
stamp(52,  HOLD,  (KEYS[0], KEYS[1], KEYS[2]+0.05), LOOK_REG, 0.045, tag='hold')

presses = [
    (56, 63,  0.00,  0.00),
    (67, 74,  0.035,-0.01),
    (78, 84, -0.03,  0.00),
    (88, 95,  0.04,  0.01),
    (99,106, -0.02, -0.01),
]
for dn,up,dx,dy in presses:
    hover = (KEYS[0]+dx, KEYS[1]+dy, KEYS[2]+0.05)
    down  = (KEYS[0]+dx, KEYS[1]+dy, KEYS[2]-0.01)
    stamp(dn-3, HOLD, hover, LOOK_REG, 0.045, tag='hover', how='BEZIER')
    stamp(dn,   HOLD, down,  LOOK_REG, 0.045, tag='press', how='LINEAR')
    stamp(up,   HOLD, hover, LOOK_REG, 0.045, tag='release', how='BEZIER')

stamp(112, HOLD, (KEYS[0], KEYS[1], KEYS[2]+0.05), LOOK_REG, 0.045, tag='hold')
stamp(122, (SLIDE[0]+0.08, SLIDE[1], SLIDE[2]+0.04), R_REST, LOOK_SLIDE, 0.04, tag='to_slide')
stamp(132, SLIDE,  R_REST, LOOK_SLIDE, 0.04, tag='slide')
stamp(142, L_REST, R_REST, LOOK_REST, 0.03, tag='return')
stamp(151, L_REST, R_REST, LOOK_REST, 0.03, tag='loop')

act = arm.animation_data.action
act.name = 'anim_cashier_checkout'
print('ACTION', act.name, 'fcurves', len(act.fcurves), 'range', tuple(act.frame_range))

# Clean NLA / leftover actions
if arm.animation_data:
    for t in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(t)
    arm.animation_data.action = act
for a in list(bpy.data.actions):
    if a != act:
        bpy.data.actions.remove(a)

# Export (no preview props yet)
bpy.ops.object.mode_set(mode='OBJECT')
for o in sc.objects:
    o.select_set(o in meshes or o==arm)
bpy.context.view_layer.objects.active = arm
glb = os.path.join(outdir, 'anim_cashier_checkout.glb')
fbx = os.path.join(outdir, 'anim_cashier_checkout.fbx')
bpy.ops.export_scene.gltf(
    filepath=glb, export_format='GLB', use_selection=True,
    export_animations=True, export_animation_mode='ACTIONS',
    export_nla_strips=False, export_anim_single_armature=True,
    export_apply=False, export_skins=True,
    export_force_sampling=True, export_frame_range=True, export_frame_step=1,
)
print('exported glb', os.path.getsize(glb))
bpy.ops.export_scene.fbx(
    filepath=fbx, use_selection=True, add_leaf_bones=False,
    bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
    bake_anim_simplify_factor=0.0, armature_nodetype='NULL',
    apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE',
    path_mode='COPY', embed_textures=True,
)
print('exported fbx', os.path.getsize(fbx))
sys.exit(0)

# ----- preview props -----
def box(name, loc, scale, color):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color,1)
    o.data.materials.append(mat)
    return o
box('preview_counter', (0.0, -0.22, 0.885), (0.95, 0.36, 0.03), (0.42,0.34,0.24))
box('preview_register', (-0.22, -0.18, 0.99), (0.16, 0.14, 0.12), (0.62,0.62,0.60))
box('preview_item', (0.26, -0.18, 0.91), (0.06, 0.045, 0.035), (0.78,0.55,0.25))

mnz = min((arm.matrix_world @ mathutils.Vector(c)).z for o in meshes for c in o.bound_box)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=28; sc.cycles.use_denoising=True
sc.render.resolution_x=960; sc.render.resolution_y=720
sc.render.film_transparent=False
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.30,0.31,0.33,1)
w.node_tree.nodes['Background'].inputs[1].default_value=0.55
def light(name,loc,energy,size=2.5):
    l=bpy.data.lights.new(name,'AREA'); l.energy=energy; l.size=size
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=loc
    d=mathutils.Vector((0,-0.15,1.0))-o.location
    o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
light('key',(-1.3,-2.5,2.0),850)
light('fill',( 2.1,-1.3,1.3),320)
light('rim',( 0.3, 2.1,2.0),480)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,mnz-0.001))
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=40
sc.view_settings.exposure=-0.45
target=mathutils.Vector((0.0, -0.12, 0.95))
cam.location=mathutils.Vector((1.05, -1.80, 1.50))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()

frames_dir=os.path.join(outdir,'cashier_raw_frames')
os.makedirs(frames_dir, exist_ok=True)
# clear old
for fn in os.listdir(frames_dir):
    if fn.endswith('.png'):
        os.remove(os.path.join(frames_dir, fn))
shot_frames=[1,22,30,38,52,56,67,78,88,99,122,132,151]
for f in shot_frames:
    sc.frame_set(f)
    bpy.context.view_layer.update()
    sc.render.filepath=os.path.join(frames_dir, f'f{f:03d}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered frame',f, flush=True)
print('CASHIER ANIM DONE', flush=True)
