# Stage 37: line-up pictures of the imported animals (which way they face, how they sit on the ground, colours).
import unreal
EA = unreal.EditorAssetLibrary
S37_LOOK = []
for n in ('cat_sit', 'cat_loaf', 'crow', 'dog_lying', 'doghouse'):
    for p in EA.list_assets('/Game/Dvor2007/Environment/S37/Animals/' + n, True, False) or []:
        if isinstance(EA.load_asset(p), unreal.StaticMesh): S37_LOOK.append(p.split('.')[0])
exec(open(r'D:\dvor2007_work\scripts\s37_look_assets.py', encoding='utf-8').read())
