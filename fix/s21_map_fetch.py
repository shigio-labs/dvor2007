import urllib.request,xml.etree.ElementTree as ET,json
u='https://api.openstreetmap.org/api/0.6/map?bbox=49.295,53.523,49.302,53.528'
try:
 data=urllib.request.urlopen(u,timeout=40).read();open(r'E:\dvor2007\fix\s21_togliatti.osm','wb').write(data)
 root=ET.fromstring(data);nodes={n.attrib['id']:(float(n.attrib['lon']),float(n.attrib['lat'])) for n in root.findall('node')};ways=[]
 for w in root.findall('way'):
  tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')}
  if 'building' in tags or 'highway' in tags:ways.append({'tags':tags,'points':[nodes[n.attrib['ref']] for n in w.findall('nd') if n.attrib['ref'] in nodes]})
 open(r'E:\dvor2007\fix\s21_map.json','w',encoding='utf8').write(json.dumps(ways,ensure_ascii=False))
 print('Ways',len(ways));print([(w['tags'],len(w['points'])) for w in ways][:35])
except Exception as e:print(e)
