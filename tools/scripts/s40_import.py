# Этап 40: загрузка наборов движений Quaternius (CC0) в проект через редактор без окна.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s40_import.py -Mark S40I_
# Кладёт манекен, его скелет и клипы в /Game/Dvor2007/Anim/Src/Quat/<UAL1|UAL2>. Эти ассеты в игру не попадают
# (на них ничто не ссылается), с них делается перенос на скелеты видов (s40_retarget.py).
import json
import os
import traceback
import unreal

ROOT = r'D:\dvor2007_work\quaternius\src'
SRC = {
    'UAL1': ROOT + r'\UAL1\Universal Animation Library[Standard]\Unreal-Godot\UAL1_Standard_RM.glb',
    'UAL2': ROOT + r'\UAL2\Universal Animation Library 2[Standard]\Unreal-Godot\UAL2_Standard_RM.glb',
}
DEST = '/Game/Dvor2007/Anim/Src/Quat'
ONLY = [s for s in os.environ.get('S40_SETS', '').split(',') if s] or list(SRC)
res = {'errors': [], 'sets': {}}


def log(s):
    unreal.log('S40I_ ' + str(s))


def tryset(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as e:
        log('no property %s on %s: %s' % (name, obj.get_class().get_name() if obj else None, str(e).splitlines()[0]))
        return False


def assets_in(path):
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    ar.scan_paths_synchronous([path], True)
    out = []
    for a in ar.get_assets_by_path(path, recursive=True):
        out.append([str(a.asset_class_path.asset_name), str(a.package_name)])
    return out


def run():
    eal = unreal.EditorAssetLibrary
    mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
    for key in ONLY:
        f = SRC[key]
        dest = DEST + '/' + key
        if not os.path.isfile(f):
            log('missing file ' + f)
            continue
        before = assets_in(dest)
        if any(c == 'AnimSequence' for c, _ in before):
            log('%s: already imported (%d assets), skipped' % (key, len(before)))
            res['sets'][key] = {'assets': before, 'skipped': True}
            continue
        pipe = unreal.InterchangeGenericAssetsPipeline()
        tryset(pipe, 'use_source_name_for_asset', True)
        cs = pipe.get_editor_property('common_skeletal_meshes_and_animations_properties')
        tryset(cs, 'import_only_animations', False)
        mp = pipe.get_editor_property('mesh_pipeline')
        tryset(mp, 'import_skeletal_meshes', True)
        tryset(mp, 'create_physics_asset', False)
        tryset(mp, 'import_morph_targets', False)
        ap = pipe.get_editor_property('animation_pipeline')
        tryset(ap, 'import_animations', True)
        tryset(ap, 'import_bone_tracks', True)
        tryset(ap, 'use30_hz_to_bake_bone_animation', True)
        try:
            matp = pipe.get_editor_property('material_pipeline')
            tryset(matp, 'import_materials', False)
            tp = matp.get_editor_property('texture_pipeline')
            tryset(tp, 'import_textures', False)
        except Exception as e:
            log('material pipeline: %s' % str(e).splitlines()[0])
        params = unreal.ImportAssetParameters()
        tryset(params, 'is_automated', True)
        tryset(params, 'replace_existing', True)
        try:
            lst = params.get_editor_property('override_pipelines')
            lst.append(unreal.SoftObjectPath(pipe.get_path_name()))
            params.set_editor_property('override_pipelines', lst)
        except Exception as e:
            log('override_pipelines: %s' % str(e).splitlines()[0])
        src = unreal.InterchangeManager.create_source_data(f)
        ok = None
        try:
            ok = mgr.import_asset(dest, src, params)
        except Exception as e:
            log('import_asset raised: %s' % str(e).splitlines()[0])
        log('%s import_asset -> %s' % (key, ok))
        made = assets_in(dest)
        if not any(c == 'AnimSequence' for c, _ in made):
            log('%s: no clips after the Interchange call, trying AssetImportTask' % key)
            task = unreal.AssetImportTask()
            task.set_editor_property('filename', f)
            task.set_editor_property('destination_path', dest)
            task.set_editor_property('automated', True)
            task.set_editor_property('save', True)
            task.set_editor_property('replace_existing', True)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            made = assets_in(dest)
        eal.save_directory(dest, only_if_is_dirty=False, recursive=True)
        kinds = {}
        for c, _ in made:
            kinds[c] = kinds.get(c, 0) + 1
        log('%s assets: %s' % (key, kinds))
        info = {'assets': made, 'kinds': kinds}
        for c, p in made:
            if c == 'Skeleton':
                sk = unreal.load_asset(p)
                info['skeleton'] = p
            if c == 'SkeletalMesh':
                mesh = unreal.load_asset(p)
                info['mesh'] = p
                try:
                    names = [str(n) for n in unreal.SkeletalMeshLibrary.get_all_bones_names(mesh)] if hasattr(unreal, 'SkeletalMeshLibrary') and hasattr(unreal.SkeletalMeshLibrary, 'get_all_bones_names') else []
                except Exception:
                    names = []
                info['bones'] = names
                log('%s mesh %s bones=%d first=%s' % (key, p, len(names), names[:6]))
        clips = [p for c, p in made if c == 'AnimSequence']
        info['clips'] = {}
        for p in clips:
            a = unreal.load_asset(p)
            info['clips'][p.split('/')[-1]] = {'len': a.get_play_length(), 'root_motion': bool(a.get_editor_property('enable_root_motion'))}
        log('%s clips=%d e.g. %s' % (key, len(clips), sorted(info['clips'])[:6]))
        res['sets'][key] = info


try:
    run()
except Exception:
    res['errors'].append(traceback.format_exc())
    log('ERR ' + traceback.format_exc().strip().splitlines()[-1])
with open(r'D:\dvor2007_work\auto\s40_import.json', 'w', encoding='utf-8') as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
log('done errors=%d' % len(res['errors']))
