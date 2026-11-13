# Stage 34b: captivity staging that reads on screen + rewritten captivity lines.
#  - the commander fox stands front-left in view (he used to stand behind the hero), the cat leans by the door, the hyena by the
#    window, the raccoon works at the desk front-right;
#  - pose targets come from the body bones (chest/hips), not from fixed heights, so they fit every fursuit's proportions;
#  - the raccoon stops ~95 cm away so his head stays in frame, the needle comes up from below into view;
#  - dialogue: the commander talks, the doctor prepares; dry, polite, no slogans.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)
p = SRC + 'DvorPrologue.cpp'
s = open(p, encoding='utf-8').read()

s = sub(s, """  FVector Want(640,-4855,ChairSpot.Z);
  if(Pp.Species==TEXT("fox"))Want=FVector(515.75f,-4602.38f,ChairSpot.Z);
  else if(Pp.Species==TEXT("hyena"))Want=FVector(710.51f,-4954.5f,ChairSpot.Z);
  else if(Pp.Species==TEXT("cat_v2_fursuit"))Want=FVector(480,-4770,ChairSpot.Z);""",
"""  // Stage 34: everyone in the tied hero's view (he faces -Y): commander front-left, doctor front-right at the desk,
  // the cat by the door, the hyena by the window.
  FVector Want(655,-4850,ChairSpot.Z);
  if(Pp.Species==TEXT("fox"))Want=FVector(495,-4835,ChairSpot.Z);
  else if(Pp.Species==TEXT("hyena"))Want=FVector(440,-4960,ChairSpot.Z);
  else if(Pp.Species==TEXT("cat_v2_fursuit"))Want=FVector(760,-4930,ChairSpot.Z);""")

# bone-relative pose targets
s = sub(s, """  FVector LH,RH,Look=Eye,PL,PR;
  const FVector Up(0,0,1);""",
"""  FVector LH,RH,Look=Eye,PL,PR;
  const FVector Up(0,0,1);
  // Pose targets hang off the body (chest / hips bones), so they fit each fursuit's proportions.
  const FVector Chest=M->GetBoneIndex(TEXT("Spine02"))!=INDEX_NONE?M->GetBoneLocation(TEXT("Spine02")):Base+Up*120.f;
  const FVector Hips=M->GetBoneIndex(TEXT("Hips"))!=INDEX_NONE?M->GetBoneLocation(TEXT("Hips")):Base+Up*90.f;""")
s = sub(s, """   LH=Base+F*16.f-R*3.f+Up*(96.f+.5f*Breath);RH=Base+F*17.f+R*3.f+Up*(97.f+.5f*Breath);PL=Base-R*42.f-F*6.f+Up*110.f;PR=Base+R*42.f-F*6.f+Up*110.f;""",
"""   LH=Hips+F*22.f-R*4.f+Up*12.f;RH=Hips+F*23.f+R*4.f+Up*14.f;PL=Hips-R*42.f-F*6.f+Up*30.f;PR=Hips+R*42.f-F*6.f+Up*30.f;""")
s = sub(s, """  {   // arms crossed, weight on one leg
   LH=Base+F*19.f+R*10.f+Up*(118.f+.6f*Breath);RH=Base+F*21.f-R*10.f+Up*(121.f+.6f*Breath);PL=Base-R*40.f+F*12.f+Up*100.f;PR=Base+R*40.f+F*12.f+Up*100.f;
  }""",
"""  {   // arms folded low, weight on one leg
   LH=Chest+F*20.f+R*7.f-Up*(14.f-.6f*Breath);RH=Chest+F*22.f-R*7.f-Up*(12.f-.6f*Breath);PL=Chest-R*40.f+F*8.f-Up*20.f;PR=Chest+R*40.f+F*8.f-Up*20.f;
  }""")
s = sub(s, """   LH=Base-R*21.f+F*4.f+Up*98.f;RH=Base+R*21.f+F*4.f+Up*98.f;PL=Base-R*55.f-F*6.f+Up*108.f;PR=Base+R*55.f-F*6.f+Up*108.f;""",
"""   LH=Hips-R*21.f+F*6.f+Up*6.f;RH=Hips+R*21.f+F*6.f+Up*6.f;PL=Hips-R*55.f-F*6.f+Up*16.f;PR=Hips+R*55.f-F*6.f+Up*16.f;""")
s = sub(s, """   PL=Base-R*43.f+Up*107.f;PR=Base+R*43.f+Up*107.f;
   LH=Base+F*26.f-R*9.f+Up*116.f;                      // vial at the chest
   RH=Base+F*28.f+R*2.f+Up*122.f;                      // drawing the serum
   Look=(LH+RH)*.5f;
   if(T>8.f){RH=Base+F*30.f+R*8.f+Up*134.f;            // syringe up, two deliberate flicks, a test squirt
    RH.Z+=3.f*(Bump(T,8.6f,8.9f)+Bump(T,9.3f,9.6f));Look=RH;}
   if(T>11.f){LH=Base+F*10.f-R*20.f+Up*96.f;Look=Eye;} // vial away, attention on the hero
   if(T>19.f){RH=Base+F*26.f+R*12.f+Up*128.f;}         // carried in front while walking in""",
"""   PL=Chest-R*43.f-Up*14.f;PR=Chest+R*43.f-Up*14.f;
   LH=Chest+F*22.f-R*8.f-Up*6.f;                       // vial at the chest
   RH=Chest+F*24.f+R*2.f-Up*1.f;                       // drawing the serum
   Look=(LH+RH)*.5f;
   if(T>8.f){RH=Chest+F*26.f+R*8.f+Up*12.f;            // syringe up, two deliberate flicks, a test squirt
    RH.Z+=3.f*(Bump(T,8.6f,8.9f)+Bump(T,9.3f,9.6f));Look=RH;}
   if(T>11.f){LH=Hips+F*8.f-R*18.f;Look=Eye;}          // vial away, attention on the hero
   if(T>19.f){RH=Chest+F*22.f+R*10.f-Up*8.f;}          // carried low in front while walking in""")
s = sub(s, """   const FVector Close(ChairSpot.X-ToChair.X*75.f,ChairSpot.Y-ToChair.Y*75.f,Pp.Stand.Z);""",
"""   const FVector Close(ChairSpot.X-ToChair.X*95.f,ChairSpot.Y-ToChair.Y*95.f,Pp.Stand.Z);""")
s = sub(s, """    RH=FMath::Lerp(RH,Neck+Side*8.f-(Neck-Base).GetSafeNormal2D()*20.f,N);
    LH=FMath::Lerp(LH,ChairSpot-Side*20.f+Up*112.f,N*.85f);""",
"""    RH=FMath::Lerp(RH,Neck+Side*10.f-(Neck-Base).GetSafeNormal2D()*22.f-Up*6.f,N);   // the needle rises into view under the chin
    LH=FMath::Lerp(LH,Chest+F*30.f-R*6.f,N*.6f);""")

# rewritten captivity lines: the commander talks, the doctor prepares
s = sub(s, """  {1.8f,TEXT("Енот"),TEXT("Поздравляем! Ты последний человек в этом доме. Сегодня для тебя великий день."),5.2f},
  {7.2f,TEXT("Серёга"),TEXT("Где… моё пиво?.."),2.6f},
  {10.f,TEXT("Енот"),TEXT("Пиво тебе больше не понадобится. Скоро ты станешь одним из нас — добрым, пушистым и счастливым."),5.6f},
  {15.8f,TEXT("Енот"),TEXT("Не дёргайся, человечек. Это просто вакцина гармонии. Будет чуть-чуть щекотно."),5.f},
  {21.2f,TEXT("Серёга"),TEXT("Развяжите меня, придурки."),2.6f},
  {24.5f,TEXT("Енот"),TEXT("Так. Всё готово. Не дёргайся."),2.2f}};""",
"""  {1.8f,TEXT("Лис"),TEXT("Очнулся. Не волнуйтесь, гражданин, вы дома. Просто у нас тут выездная процедура."),4.8f},
  {7.0f,TEXT("Серёга"),TEXT("Это мой стул. Кто вам разрешил меня к моему стулу привязывать?"),3.6f},
  {11.0f,TEXT("Лис"),TEXT("Стул мы вернём. Вас — тоже. Чуть позже и немного другим."),4.f},
  {15.5f,TEXT("Енот"),TEXT("Два часа ждали, пока вы протрезвеете. На спирт вакцина не ложится, а у нас план по подъезду."),5.4f},
  {21.2f,TEXT("Серёга"),TEXT("Какой ещё, нахрен, план по подъезду?"),2.8f},
  {24.2f,TEXT("Лис"),TEXT("Девятый этаж — готов, восьмой — готов. Вы последний. Не портите нам статистику."),4.3f},
  {28.0f,TEXT("Енот"),TEXT("Сейчас будет комарик. Пушистый."),1.6f}};""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
