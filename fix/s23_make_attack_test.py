from pathlib import Path
roles=['fox','raccoon','hyena','bear_v2_fursuit','hare','skunk','cat_v1','cat_v2_fursuit','bear_v1']
names=['S21_Enemy_'+r if i<4 else 'S23_Enemy_'+r for i,r in enumerate(roles)]
steps=['warm','press;E','release;E','wait_stand']
steps += [f'enemy_place;{n};-10000;{8000+i*350};95' for i,n in enumerate(names)]
for i,(r,n) in enumerate(zip(roles,names)):
    steps += ['tp;140;6500;1600;90','look;;90;0','press;RightMouseButton',f'enemy_place;{n};6500;1697;95',
              f'shot;s23_attack_{r}_prepare;.4',f'shot;s23_attack_{r}_contact;.35','sleep;;1.2',f'expect;enemy_hits:{n};1;2',
              'release;RightMouseButton',f'enemy_place;{n};-10000;{8000+i*350};95','sleep;;1.6']
steps += ['expect;blocks;9;12','expect;health;65;100','end']
Path(r'E:\dvor2007\fix\s23_enemy_attack_test.txt').write_text('\n'.join(steps)+'\n',encoding='utf-8')
