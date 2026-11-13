"""Run after s26_layout.py in the same editor Python context. Existing downloaded food meshes, no new external assets."""
import unreal,json,random
rng=random.Random(2607)
milk='/Game/Dvor2007/ThirdParty/long_life_food/long_life_food_milk'
fish='/Game/Dvor2007/ThirdParty/long_life_food/long_life_food_sardines'
apple='/Game/Dvor2007/ThirdParty/PolyHaven/food_apple_01/food_apple_01_1k/StaticMeshes/food_apple_01_1k'
bread='/Game/SovietFlat/Meshes/Objects/SM_Bread01'
soda='/Game/Dvor2007/ThirdParty/Products/Soda/Пищевая_Сода'
beerroot='/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_full/beer_bottle_full_'
def prop(n,path,p,height=None,scale=1,yaw=0):
 m=EA.load_asset(path);assert m,path;b=m.get_bounding_box();sz=b.max-b.min
 return mesh(n,path,p,scale=(height/sz.z if height else scale),rot=R(yaw=yaw),ground=True,col=False)
# Refrigerated rows, with different heights and a few honest gaps.
for bay,y0 in enumerate([-3070,-2850,-2630]):
 for row,z in enumerate([62.5,102.5,142.5,182.5]):
  for j in range(9):
   if (bay+row+j)%9==7:continue
   x,y=-5878+(j%2)*18,y0-88+j*21
   if bay==0:
    for part in ['glass','liquid','label','neck','cap']:mesh('Beer%d_%d_%s'%(row,j,part),beerroot+part,(x,y,z),scale=.01)
   else:prop('Milk%d_%d_%d'%(bay,row,j),milk,(x,y,z),height=23,yaw=90)
# Metal gondolas: existing scans plus the project's generated food-packaging textures.
packmats=['Groc_Grechka','Groc_Makarony','Groc_Tea','Groc_Sugar','Groc_Cookies','Groc_Chips','Groc_Choco','Groc_Juice']
for gi,x in enumerate([-5400,-5650]):
 for side in [-1,1]:
  for row,z in enumerate([58,96,134,172]):
   for j in range(13):
    if (gi+side+row+j)%11==0:continue
    y=-2978+j*46;xx=x+side*22;n='Pack%d_%d_%d_%d'%(gi,side,row,j)
    if gi==1 and side==1 and j in [6,7]:prop(n,soda,(xx,y,z),height=16,yaw=90)
    elif gi==0 and side==-1 and j<5:
     for layer in range(3):prop(n+'_%d'%layer,fish,(xx,y,z+layer*3),height=2.8,yaw=90)
    else:
     kind=packmats[(j//3+row//2+gi*2+(1 if side==1 else 0))%len(packmats)]
     mat='/Game/Dvor2007/Materials/Instances/MI_Sign_'+kind
     cube(n,(xx,y,z+10),(18,22,20),mat,False)
# Bread is laid lengthwise in the rack; apples fit inside the actual wooden crates.
for row,z in enumerate([58,96,134]):
 for j in range(4):prop('Bread%d_%d'%(row,j),bread,(-5130,-3260+j*29,z),height=9.5,yaw=90)
for row in range(4):
 for j in range(6):prop('Apple%d_%d'%(row,j),apple,(-5234+row*28,-3048+j*20,102+rng.uniform(0,3)),height=rng.uniform(7.4,8.5),yaw=rng.uniform(0,360))
# Readable purchase points are anchored to the physical product groups, not global key shortcuts.
products=[
 ('beer','Пиво «Дворовое», 0,5 л',4000,(-5840,-3070,155),(30,65,30),beerroot+'glass',.01,0),
 ('milk','Молоко, 1 л',2500,(-5840,-2850,154),(30,65,27),milk,.97,90),
 ('bread','Хлеб пшеничный',1400,(-5098,-3210,146),(30,48,24),bread,1,90),
 ('fish','Сардины, 240 г',3500,(-5440,-2910,151),(28,48,25),fish,1,90),
 ('apple','Яблоки, 500 г',1800,(-5132,-3000,119),(20,58,28),apple,1,0),
 ('juice','Сок, 1 л',3000,(-5357,-2510,151),(26,48,25),None,1,0),
 ('soda','Сода пищевая',700,(-5607,-2650,151),(26,48,25),soda,1,90)]
for pid,title,price,p,extent,path,sc,yaw in products:
 a=actor('Product_'+pid,unreal.load_class(None,'/Script/Dvor2007.DvorShopItem'));a.set_actor_location(V(*p),False,True);a.set_actor_enable_collision(True)
 for k,v in [('product_id',unreal.Name(pid)),('product_name',title),('price_kopeks',price),('stock',12)]:a.set_editor_property(k,v)
 a.get_editor_property('selection').set_box_extent(V(*extent))
 # Display meshes already stand on the shelf. The selection actor adds no duplicate geometry.
 a.get_editor_property('display').set_visibility(False)
 parts=[EA.load_asset(beerroot+suffix) for suffix in ['glass','liquid','label','neck','cap']] if pid=='beer' else [EA.load_asset(path or cube_path)]
 a.set_editor_property('checkout_meshes',parts);a.set_editor_property('checkout_height',{'beer':26.6,'milk':23,'bread':9.5,'fish':2.8,'apple':8,'juice':20,'soda':16}[pid])
 if pid=='juice':a.set_editor_property('checkout_material',EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Sign_Groc_Juice'))
 front=0 if pid in ['beer','milk','bread','apple','juice','soda'] else 180
 sign('Price_'+pid,'Price_'+pid,(p[0]+(1 if front==0 else -1)*2,p[1],p[2]-16),18,7.5,front)
# Small physical details at the checkout: impulse shelf, divider, shopping bags, desk stool.
for j in range(6):
 cube('CheckoutCandy%d'%j,(-5095+j*13,-2105,103),(10,14,3),'/Game/Dvor2007/Materials/Instances/MI_Sign_Groc_Choco',False)
cube('ImpulseShelf',(-5063,-2105,99),(87,29,4),white)
for z in [125,148]:
 cube('ImpulseBoard%d'%z,(-5063,-2105,z),(87,29,2),white)
 for j in range(6):cube('ImpulsePack%d_%d'%(z,j),(-5095+j*13,-2105,z+8),(10,12,14),'/Game/Dvor2007/Materials/Instances/MI_Sign_Groc_Tea',False)
cube('StockDoorJamb',(-5570,-2025,118),(10,50,208),cream)
# Badge follows the animated chest socket instead of hanging in the air during scanning.
a=sign('CashierBadge','Cashier',(-5209,-1970,142),8.4,4.2,-90)
cash=till.get_editor_property('cashier')
a.attach_to_component(cash,'spine_03',unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
clock='/Game/SovietFlat/Meshes/Objects/SM_Clock04'
prop('WallClock',clock,(-4972,-1880,245),height=30,yaw=180)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump({'products':[{'id':x[0],'name':x[1],'price_kopeks':x[2],'point':x[3]} for x in products],'cashier':till.get_actor_location().to_tuple(),'starting_wallet':20000},open('D:/dvor2007_work/auto/s26/shop.json','w'),ensure_ascii=False,indent=2)
print('PRODUCTS',len(products),'CHECKOUT',till.get_path_name())
