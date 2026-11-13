import xml.etree.ElementTree as ET,math,json
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=ET.parse('E:/dvor2007/fix/s22_reference_chertanovo.osm').getroot()
nodes={n.attrib['id']:((float(n.attrib['lon'])-37.5975)*111320*math.cos(math.radians(55.629)),(float(n.attrib['lat'])-55.629)*111320) for n in root.findall('node')}
fig,ax=plt.subplots(figsize=(8,9));info=[]
for w in root.findall('way'):
 tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')};p=[nodes[n.attrib['ref']] for n in w.findall('nd') if n.attrib['ref'] in nodes]
 if not p:continue
 x,y=zip(*p)
 if 'building' in tags:
  ax.fill(x,y,color='#9b9285',edgecolor='#443b32',linewidth=.6)
  if tags.get('addr:housenumber'):ax.text(sum(x)/len(x),sum(y)/len(y),tags['addr:housenumber'],fontsize=6)
  info.append({'osm_id':w.attrib['id'],'tags':tags,'width_m':round(max(x)-min(x),1),'depth_m':round(max(y)-min(y),1)})
 elif 'highway' in tags:ax.plot(x,y,color='#c7b783' if tags['highway'] in ['footway','path'] else '#707070',lw=1.5)
ax.set(xlim=(-155,155),ylim=(-222,222),aspect='equal',xlabel='Метры',ylabel='Метры',title='Чертаново: дворовые проезды и корпуса\nИсточник: OpenStreetMap contributors, ODbL')
ax.grid(alpha=.2);fig.tight_layout();fig.savefig('E:/dvor2007/fix/s22_map_reference.png',dpi=120)
json.dump(info,open('E:/dvor2007/fix/s22_map_reference.json','w'),ensure_ascii=False,indent=2)
print('Reference buildings',len(info))
