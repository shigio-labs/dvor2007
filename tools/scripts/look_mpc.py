# Realism trial (read-only): the weather parameters the surface materials read (how wet the ground is).
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\look_mpc.py -Mark LOOK_
import unreal

mpc = unreal.load_asset('/Game/Dvor2007/Materials/Master/MPC_Dvor_Weather')
if mpc is None:
    unreal.log('LOOK_ no MPC_Dvor_Weather')
else:
    for p in mpc.get_editor_property('scalar_parameters'):
        unreal.log('LOOK_ scalar %s = %.3f' % (p.get_editor_property('parameter_name'), p.get_editor_property('default_value')))
    for p in mpc.get_editor_property('vector_parameters'):
        v = p.get_editor_property('default_value')
        unreal.log('LOOK_ vector %s = %.3f %.3f %.3f %.3f' % (p.get_editor_property('parameter_name'), v.r, v.g, v.b, v.a))
