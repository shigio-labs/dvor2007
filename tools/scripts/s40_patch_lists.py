# Stage 40: strike lists after the reach was measured in the game (the bear's hook and chop, 180-200 cm, fit no distance
# a blow starts from; they stay for the slam), a looser fit (a paw may go 30 cm into him), root motion flag after a retarget.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


P = 'E:/dvor2007/Dvor2007/Source/Dvor2007/DvorMoves.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''return TEXT("charged,chop,hook");               // slow and heavy''', '''return TEXT("charged,lefthook,cross");          // slow and heavy''')
s = sub(s, '''return TEXT("hook,scratch,lefthook");          // low lunges''', '''return TEXT("hook,scratch,lefthook,cross");    // low lunges''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = 'E:/dvor2007/Dvor2007/Source/Dvor2007/DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+14.f)Fit.Add(I);''', '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+30.f)Fit.Add(I);''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = 'D:/dvor2007_work/scripts/s40_retarget.py'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''            made = [str(a.package_name) for a in out]
            info['made'] += made
''', '''            made = [str(a.package_name) for a in out]
            info['made'] += made
            # клипы Quaternius приходят без флага корневого движения: игра играет их на месте и двигает тело сама
            for p in made:
                a = unreal.load_asset(p)
                if isinstance(a, unreal.AnimSequence):
                    a.set_editor_property('enable_root_motion', True)
''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('lists ok')
