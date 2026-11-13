import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
fig,axs=plt.subplots(1,2,figsize=(16,9));a=axs[0]
for w in json.load(open(r'E:\dvor2007\fix\s21_map.json',encoding='utf8')):
 p=[((x-49.298)*66400,(y-53.525)*111200) for x,y in w['points']];t=w['tags']
 if not p:continue
 if 'building' in t:a.add_patch(Polygon(p,fc='#9b8973',ec='#584b3b',alpha=.8))
 else:a.plot([q[0] for q in p],[q[1] for q in p],color='#888' if t.get('highway')=='footway' else '#333',lw=1 if t.get('highway')=='footway' else 3)
a.set_xlim(-250,250);a.set_ylim(-250,350);a.set_aspect('equal');a.set_title('Togliatti reference | OpenStreetMap contributors')
a=axs[1]
for o in json.load(open(r'E:\dvor2007\fix\s21_occupancy.json')):
 lo,hi=o['lo'],o['hi'];n=o['name'];w,h=hi[0]-lo[0],hi[1]-lo[1]
 if 'Ground' in n or w>25000 or h>25000:continue
 tall=hi[2]-lo[2]>1000
 a.add_patch(Rectangle((lo[0]/100,lo[1]/100),w/100,h/100,fc='#8a7968' if tall else '#426148',alpha=.6))
 if tall and w*h>400000:a.text((lo[0]+hi[0])/200,(lo[1]+hi[1])/200,n[:22],fontsize=5)
a.set_xlim(-125,150);a.set_ylim(-120,150);a.set_aspect('equal');a.set_title('Existing Dvor2007 geometry, metres');a.grid(alpha=.2)
fig.tight_layout();fig.savefig(r'E:\dvor2007\fix\s21_layout_reference.png',dpi=110)
