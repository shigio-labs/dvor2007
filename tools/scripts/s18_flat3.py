# -*- coding: utf-8 -*-
"""Stage 18 / flat pass 3: door skins follow the hinges, mirror glass, lamp shadows, ceiling stain, bottle parts."""
import unreal

LOG.clear()
A = flat()
P = {label(a): a for a in all_actors('L_Dvor2007_P')}
MESHY = '/Game/Dvor2007/ThirdParty/Meshy/'


def comp_named(actor, name, cls=unreal.SceneComponent):
    for c in actor.get_components_by_class(cls):
        if c.get_name() == name:
            return c
    return None


def skin_door(door_lbl, skin_lbl, mesh_path, mesh_w, mesh_h, centered, handle_neg_x, unit=1.0, thick_shift=0.0):
    door = P.get(door_lbl); skin = P.get(skin_lbl)
    if not door or not skin:
        log('door/skin missing', door_lbl, skin_lbl)
        return
    hinge = comp_named(door, 'Hinge')
    leaf = comp_named(door, 'Leaf', unreal.StaticMeshComponent)
    handle = comp_named(door, 'Handle', unreal.StaticMeshComponent)
    ls = door.get_editor_property('leaf_size')
    sm = unreal.load_asset(mesh_path)
    c = skin.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(sm)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    skin.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
    skin.attach_to_component(hinge, '', unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                             unreal.AttachmentRule.KEEP_WORLD, False)
    yaw = -90.0 if handle_neg_x else 90.0
    sx = ls.y / mesh_w * unit
    sz = ls.z / mesh_h * unit
    rel_y = ls.y * 0.5 if centered else (ls.y if handle_neg_x else 0.0)
    skin.root_component.set_relative_location(V(thick_shift, rel_y, 0.0), False, False)
    skin.root_component.set_relative_rotation(R(0, yaw, 0), False, False)
    skin.root_component.set_relative_scale3d(V(sx, unit, sz))
    if handle:
        handle.set_visibility(False, False)
        handle.set_hidden_in_game(True)
    o, e = bb(skin)
    log('door %s <- %s leaf=(%.0f,%.0f,%.0f) open=%s skin=[%.0f..%.0f, %.0f..%.0f, %.0f..%.0f]' % (
        door_lbl, mesh_path.split('/')[-1], ls.x, ls.y, ls.z, door.get_editor_property('start_open'),
        o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z))


# interior meshes: pivot at the hinge edge (x=0), handle at +X, unit 0.01 (authored in mm*10)
skin_door('Door_Room', 'S17_DoorSkin_Room', MESHY + 'DoorsInterior/veneer_80s/SM_veneer_80s', 80.0, 200.0, False, False, 0.01, 2.0)
skin_door('S9_Door_Bathroom', 'S17_DoorSkin_Bathroom', MESHY + 'DoorsInterior/white_solid_brass/SM_white_solid_brass', 80.0, 200.0, False, False, 0.01, 2.0)
# apartment entrance: centred steel door, handle at -X
skin_door('Door_Apartment', 'S17_DoorSkin_Apartment', MESHY + 'Doors/apt_cheap_steel/SM_apt_cheap_steel', 99.0, 210.0, True, True, 1.0, 0.0)

# ---------------------------------------------------------------- hall mirror faces the hall + its glass
mir = A.get('S16K_Mesh_HallMirror')
if mir:
    place(mir, 407, -4970, 782, yaw=-90)
    glass = A.get('S18_HallMirror_Glass')
    if not glass:
        glass = EAS.spawn_actor_from_object(unreal.load_asset(MESHY + 'Room/hallway_mirror/mirror_glass'), mir.get_actor_location(), mir.get_actor_rotation())
        glass.set_actor_label('S18_HallMirror_Glass')
        glass.set_folder_path('Flat/S18/Hall')
    set_xform(glass, mir.get_actor_location(), mir.get_actor_rotation(), mir.get_actor_scale3d())

# ---------------------------------------------------------------- lamp shades must not swallow their own bulb light
for n in ('S16K_Mesh_Chandelier', 'K8_Chandelier01', 'K8_Chandelier01_add01', 'Hall_Light_Socket', 'Hall_Light_Socket_part01'):
    a = A.get(n)
    if a:
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            c.set_editor_property('cast_shadow', False)
        log('no shadow', n)

# ---------------------------------------------------------------- ceiling stain decal: the user's texture
cy = A.get('S16K_Mesh_CeilYellow')
if cy:
    cy.decal.set_decal_material(unreal.load_asset('/Game/Dvor2007/Materials/S18/MI_S18_Dec_decal_ceiling_lamp_yellowing'))
    cy.set_actor_location(V(600, -4710, 945), False, False)
    cy.set_actor_rotation(R(-90, 0, 0), False)
    cy.decal.set_editor_property('decal_size', V(4, 60, 60))

# ---------------------------------------------------------------- stenka back: lacquer instead of the noisy foil mirror
sm_ = A.get('S13_Stenka_Mirror')
if sm_:
    sm_.static_mesh_component.set_material(0, unreal.load_asset('/Game/Dvor2007/Materials/Instances/MI_Col_S13_LacquerDark'))

# ---------------------------------------------------------------- bottles: add label / neck / cap / liquid parts
PARTS = {
    'S16K_Mesh_Soda': ['soda_bottle_1l_zvezdochka/soda_cap', 'soda_bottle_1l_zvezdochka/soda_label2', 'soda_bottle_1l_zvezdochka/soda_liquid'],
    'S16K_Mesh_Beer0': ['beer_bottle_empty/beer_bottle_empty_label', 'beer_bottle_empty/beer_bottle_empty_neck'],
    'S16K_Mesh_Beer2': ['beer_bottle_lying/beer_bottle_lying_label', 'beer_bottle_lying/beer_bottle_lying_neck'],
}
for host, parts in PARTS.items():
    h = A.get(host)
    if not h:
        continue
    for p in parts:
        lbl = host + '__' + p.split('/')[-1]
        a = A.get(lbl)
        if not a:
            a = EAS.spawn_actor_from_object(unreal.load_asset(MESHY + 'Room/' + p), h.get_actor_location(), h.get_actor_rotation())
            a.set_actor_label(lbl)
            a.set_folder_path(str(h.get_folder_path()))
        set_xform(a, h.get_actor_location(), h.get_actor_rotation(), h.get_actor_scale3d())
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    log('parts for', host, len(parts))

# ---------------------------------------------------------------- fridge compare: pack fridge visible, S17B hidden (decided after the shot)
kf = A.get('K8_Refrigerator01'); kfm = A.get('K8_Refrigerator01_Magnites01')
for a in (kf, kfm):
    if a:
        show(a, True)
if kf:
    o, e = bb(kf)
    log('pack fridge bounds', r1(o), r1(e))
for n in ('S17B_Fridge_Body', 'S17B_Fridge_DoorSkin'):
    if P.get(n):
        show(P[n], False)
result = {'log': LOG}
