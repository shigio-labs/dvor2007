from pathlib import Path
import hashlib,json,datetime
root=Path('E:/dvor2007/Dvor2007')
backup=Path('D:/dvor2007_work/backups/stage25_pre_20261111_063215')
out=Path('D:/dvor2007_work/auto/s25')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p and p.exists() else None
entries=[]
def add(p,b,kind):
 if sha(p)==sha(b):return
 entries.append(dict(path=str(p),backup=str(b) if b and b.exists() else None,kind=kind,after_sha256=sha(p),before_sha256=sha(b)))
for p in (root/'Source/Dvor2007').glob('*'):
 if p.is_file():add(p,backup/'Source/Dvor2007'/p.name,'source')
for p in (root/'Config').glob('*'):
 if p.is_file():add(p,backup/'Config'/p.name,'config')
for p in (root/'Content/Dvor2007/Maps').glob('*.umap'):add(p,backup/'Maps'/p.name,'map')
for folder in ['Characters/Player/S25','Geometry/S25','Materials/S25','Textures/S25']:
 for p in (root/'Content/Dvor2007'/folder).glob('*.uasset'):add(p,None,'new_asset')
add(root/'Content/SovietKitchen/Meshes/Objects/Knife03.uasset',backup/'Assets/Knife03.uasset','asset_resave')
for p in (backup/'Mirror').glob('*'):
 add(Path('C:/Users/pauul/source/Dvor2007')/p.name,p,'source_mirror')
for e in list(entries):
 if e['kind']=='source' and not e['backup']:
  add(Path('C:/Users/pauul/source/Dvor2007')/Path(e['path']).name,None,'new_source_mirror')
(out/'change_manifest.json').write_text(json.dumps({'project':str(root),'backup':str(backup),'entries':entries},ensure_ascii=False,indent=2),encoding='utf8')
print('Manifest:',len(entries),'changed files; source/maps/assets plus synchronized mirror.')
