import os,wave,math,random,struct
out=r'E:\dvor2007\fix\s24_generated'
os.makedirs(out,exist_ok=True)
random.seed(24)
def sound(name,seconds,fn):
 rate=22050;data=[]
 for i in range(int(seconds*rate)):
  t=i/rate;v=max(-.95,min(.95,fn(t)))
  data.append(int(v*32767))
 with wave.open(out+'/'+name+'.wav','wb') as f:
  f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(struct.pack('<'+'h'*len(data),*data))
sound('S_BottleBreak',.65,lambda t: (random.uniform(-1,1)*.32+sum(math.sin(2*math.pi*f*t)*.06 for f in [2310,3167,4170,5780]))*math.exp(-t*10)*(1 if t<.04 else .6))
sound('S_HordeCall',1.1,lambda t: (sum(math.sin(2*math.pi*(91+9*math.sin(t*4))*k*t)*(.24/k) for k in range(1,10))+random.uniform(-1,1)*.08)*min(1,t/.09)*max(0,1-t/1.1)**.5*(.8+.2*math.sin(t*35)))
print(out)
if __name__=='__main__':
 try:import bpy
 except ImportError:raise SystemExit(0)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 mesh=bpy.data.meshes.new('Shard')
 mesh.from_pydata([(-.018,-.008,0),(.021,-.006,0),(.007,.012,.001),(-.018,-.008,.002),(.021,-.006,.002),(.007,.012,.003)],[],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)])
 ob=bpy.data.objects.new('SM_GlassShard',mesh);bpy.context.collection.objects.link(ob);ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.fbx(filepath=out+'/SM_GlassShard.fbx',use_selection=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y')
