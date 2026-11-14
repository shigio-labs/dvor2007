# Stage 37c: source patches for the author's second batch of notes (run once; exact-match, keeps BOM and CRLF).
#   the year and the working title leave the player's sight; the reach of the hand; keys taught one at a time;
#   the monitor as the whole view; the television picture; stroking along the fur; the cigarette hand; warm hands.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub, crlf_file, SRC

def between(name, start, end, new):
    path = SRC + name
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = (raw[3:] if bom else raw).decode('utf-8')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    a = text.index(start); b = text.index(end, a)
    text = text[:a] + new + text[b:]
    if crlf: text = text.replace('\n', '\r\n')
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + text.encode('utf-8'))
    print('rewrote %s between markers' % name)

for f in ('DvorTv.h', 'DvorTv.cpp', 'DvorTitle.h'): crlf_file(f)

# ------------------------------------------------------------------ the year and the title
sub('DvorHUD.cpp', [
    ('#include "DvorHUD.h"\n', '#include "DvorHUD.h"\n#include "DvorTitle.h"\n'),
    ('WordsCentered(TEXT("ДВОР 2007"),SH*.43f', 'WordsCentered(DvorTitle::Game(),SH*.43f'),
    ('TEXT("27.10.2007   %02d:%02d")', 'TEXT("27.10   %02d:%02d")'),
])
sub('DvorScreenFilter.cpp', [
    ('TEXT("Кино-2007"), TEXT("Камера телефона 2007")', 'TEXT("Кино"), TEXT("Камера телефона")'),
    ('0 none, 1 2007 film, 2 2007 camera phone,', '0 none, 1 film, 2 camera phone,'),
])
sub('DvorScreenFilter.h', [('0 none, 1 2007 film, 2 2007 camera phone,', '0 none, 1 film, 2 camera phone,')])
sub('DvorDesktop.cpp', [
    ('(школа № 14, выпуск 1999)', '(школа № 14, параллельный класс)'),
    ('// the mailbox of an evening in 2007, newest first', '// the mailbox of an ordinary evening, newest first'),
    ('void ADvorDesktop::Sit(bool bOn)\n', 'UTexture* ADvorDesktop::Picture() const { return RT; }\n\nvoid ADvorDesktop::Sit(bool bOn)\n'),
])
sub('DvorDesktop.h', [
    ('the mailbox: a few letters of 2007 (', 'the mailbox: a few letters ('),
    (' FVector GetScreenCentre() const { return Centre; }\n', ' FVector GetScreenCentre() const { return Centre; }\n /** Stage 37c: the canvas of the desktop (the HUD shows it as the whole view while the hero sits at it). */\n class UTexture* Picture() const;\n'),
])

# ------------------------------------------------------------------ the prologue: the television, the lines, warm hands
sub('DvorPrologue.h', [
    (' void NoteJoy(const FString& Kind){', ' /** Stage 37c: the television of the flat with its picture (spawned when the set is first switched on). */\n TWeakObjectPtr<class ADvorTvSet> TvSet;\n void NoteJoy(const FString& Kind){'),
])
sub('DvorPrologue.cpp', [
    ('#include "DvorPrologue.h"\n', '#include "DvorPrologue.h"\n#include "DvorTv.h"\n#include "DvorTitle.h"\n'),
    ('SubTitle=TEXT("Двор 2007 · глава 2 «Двор»");', 'SubTitle=FString::Printf(TEXT("%s · глава 2 «Двор»"),DvorTitle::GameSoft());'),
    ('TEXT("Сборник «Шансон-2006». Подарили. Честное слово.")', 'TEXT("Сборник «Шансон. Лучшее». Подарили. Честное слово.")'),
    ('  if(AActor* Glow=TvLight.Get())Glow->SetActorHiddenInGame(!On);\n',
     '  if(AActor* Glow=TvLight.Get())Glow->SetActorHiddenInGame(!On);\n'
     '  // stage 37c: the set shows the match as well (the sheet in front of its glass is in the level)\n'
     '  if(!TvSet.IsValid())if(ADvorTvSet* Set=GetWorld()->SpawnActor<ADvorTvSet>()){if(Set->Attach())TvSet=Set;else Set->Destroy();}\n'
     '  if(ADvorTvSet* Set=TvSet.Get())Set->SetOn(On);\n'),
    ('  PL->PointLightComponent->SetIntensity(9.f*(.62f+.38f*FMath::PerlinNoise1D(PeaceT*7.3f))*(FMath::Fmod(PeaceT,3.7f)<.12f?.45f:1.f));\n',
     '  {\n'
     '   PL->PointLightComponent->SetIntensity(9.f*(.62f+.38f*FMath::PerlinNoise1D(PeaceT*7.3f))*(FMath::Fmod(PeaceT,3.7f)<.12f?.45f:1.f));\n'
     '   if(const ADvorTvSet* Set=TvSet.Get())if(Set->IsOn())PL->PointLightComponent->SetLightColor(Set->Glow());   // the room takes the colour of the picture\n'
     '  }\n'),
    ('   P->Hands->SetStoryPose(FVector(40.f,9.f+1.2f*Rub,-12.f),UDvorHandsComponent::StoryQuat(true,FVector(1.f,-.12f,-.1f),FVector(0,0,-1)),\n'
     '    FVector(40.f,-9.f-1.2f*Rub,-12.f),UDvorHandsComponent::StoryQuat(false,FVector(1.f,.12f,-.1f),FVector(0,0,-1)),.15f,.15f,Wt,0.f);\n',
     '   // stage 37c: open palms turned to the heat, the fingers up (seen from the eyes the old pose read as two fists)\n'
     '   P->Hands->SetStoryPose(FVector(39.f,11.f+1.f*Rub,-19.f),UDvorHandsComponent::StoryQuat(true,FVector(.5f,-.1f,.86f),FVector(.86f,0.f,-.5f)),\n'
     '    FVector(39.f,-11.f-1.f*Rub,-19.f),UDvorHandsComponent::StoryQuat(false,FVector(.5f,.1f,.86f),FVector(.86f,0.f,-.5f)),.06f,.06f,Wt,0.f);\n'),
])

# ------------------------------------------------------------------ the hero: reach, keys one at a time
sub('DvorCharacter.h', [
    (' void ShowLegend(float Seconds){LegendT=FMath::Max(LegendT,Seconds);}\n',
     ' /** Stage 37c: on waking the game no longer lists every key: each is shown when it is first needed (walking on getting up,\n'
     '  *  running after a while in the yard, the bottle when one is taken, the slide after the first sprint). The whole legend\n'
     '  *  still comes when a fight or a car changes all the keys at once, and on Tab. */\n'
     ' enum : uint8 { KeysAll=0, KeysMove=1, KeysRun=2, KeysBeer=3, KeysSlide=4 };\n'
     ' uint8 LegendPart=KeysAll;\n'
     ' void ShowLegend(float Seconds){LegendT=FMath::Max(LegendT,Seconds);LegendPart=KeysAll;}\n'
     ' void ShowKeys(uint8 Part,float Seconds){if(LegendT>0.f&&LegendPart==KeysAll)return;LegendT=Seconds;LegendPart=Part;}\n'
     ' /** Stage 37c: how far the hand reaches, measured flat (cm); InteractDistance stays as the longest ray (looking down at the floor). */\n'
     ' float ReachFlat=135.f,LastReach=0.f,FocusDist=-1.f,OutWalkT=0.f;\n'
     ' bool bTaughtRun=false;\n'),
])
sub('DvorCharacter.cpp', [
    ('\tHint.Empty(); HintTime = 0.f;\n\tShowLegend(7.f);\n', '\tHint.Empty(); HintTime = 0.f;\n\tShowKeys(KeysMove, 6.f);   // stage 37c: only how to walk; the other keys come when they are needed\n'),
    ('\tconst FVector S = Camera->GetComponentLocation();\n\tconst FVector E = S + Camera->GetForwardVector() * InteractDistance;\n',
     '\tconst FVector S = Camera->GetComponentLocation();\n'
     '\t// Stage 37c: things are used from arm\'s length (the prompt used to come from across the room). The reach is measured\n'
     '\t// flat, so what lies on the floor or stands on a shelf is as near as what hangs at the height of the eyes.\n'
     '\tconst FVector LookDir = Camera->GetForwardVector();\n'
     '\tLastReach = FMath::Min(InteractDistance, ReachFlat / FMath::Max(.3f, float(LookDir.Size2D())));\n'
     '\tconst FVector E = S + LookDir * LastReach;\n'
     '\tFocusDist = -1.f;\n'),
    ('\t\tconst FVector Reach = S + Camera->GetForwardVector() * 270.f;\n', '\t\tconst FVector PetEnd = S + LookDir * (LastReach + 45.f);\n'),
    ('\t\t\tif (!FMath::LineBoxIntersection(Body, S, Reach, Reach - S)) continue;\n', '\t\t\tif (!FMath::LineBoxIntersection(Body, S, PetEnd, PetEnd - S)) continue;\n'),
    ('\t\tif (Nearest) { Focused = Nearest; FocusHit = FString::Printf(TEXT("%s (animal)"), *Nearest->GetName()); return; }\n',
     '\t\tif (Nearest) { Focused = Nearest; FocusDist = float(FMath::Sqrt(NearestD)); FocusHit = FString::Printf(TEXT("%s (animal)"), *Nearest->GetName()); return; }\n'),
    ('\t\tif (!Focused && Prologue) Focused = Prologue->JoyOnRay(S, Hit.ImpactPoint + Camera->GetForwardVector() * 12.f);\n',
     '\t\tif (!Focused && Prologue) Focused = Prologue->JoyOnRay(S, Hit.ImpactPoint + Camera->GetForwardVector() * 12.f);\n'
     '\t\tif (Focused) FocusDist = float(Hit.Distance);\n'),
    (' if(!bSlideHint&&SprintRunT>1.2f&&Free){bSlideHint=true;ShowLegend(3.5f);}\n',
     ' if(!bSlideHint&&SprintRunT>1.2f&&Free){bSlideHint=true;ShowKeys(KeysSlide,3.5f);}\n'
     ' // stage 37c: after a while on foot in the yard the game shows how to run (once; never if the player already did)\n'
     ' if(Running)bTaughtRun=true;\n'
     ' else if(!bTaughtRun&&Free&&LastStepFloor==2&&Speed>120.f){OutWalkT+=Dt;if(OutWalkT>3.5f){bTaughtRun=true;ShowKeys(KeysRun,5.f);}}\n'),
])
sub('DvorShop.cpp', [
    (' if(bInside&&!bVisited){bVisited=true;P->ShowLegend(5.f);}\n', ' if(bInside&&!bVisited)bVisited=true;   // stage 37c: no list of keys at the door any more\n'),
])
sub('DvorHUD.cpp', [
    ('   if(P->IsInCar()){Add(KeyW,-1);Add(KeyS,-1);Add(KeyA,-1);Add(KeyD,DvorHud::Car);Add(KeySpace,DvorHud::Ring);Add(KeyV,Eye);Add(KeyE,Door);}\n'
     '   else if(!CombatHud){Add(KeyW,-1);Add(KeyA,-1);Add(KeyS,-1);Add(KeyD,Boot);Add(KeyShift,ArrowUp);Add(KeyE,Hand);Add(KeyC,Cigarette);if(P->Hands&&P->Hands->BeerTotal()>0)Add(KeyB,Bottle);}\n',
     '   // stage 37c: one key at a time when the game teaches it; everything on Tab\n'
     '   const uint8 Part=TabDown?uint8(ADvorCharacter::KeysAll):P->LegendPart;\n'
     '   if(Part==ADvorCharacter::KeysSlide){Add(KeyShift,ArrowUp);Add(KeyCtrl,Slide);}\n'
     '   else if(P->IsInCar()){Add(KeyW,-1);Add(KeyS,-1);Add(KeyA,-1);Add(KeyD,DvorHud::Car);Add(KeySpace,DvorHud::Ring);Add(KeyV,Eye);Add(KeyE,Door);}\n'
     '   else if(!CombatHud&&Part==ADvorCharacter::KeysMove){Add(KeyW,-1);Add(KeyA,-1);Add(KeyS,-1);Add(KeyD,Boot);}\n'
     '   else if(!CombatHud&&Part==ADvorCharacter::KeysRun){Add(KeyShift,ArrowUp);}\n'
     '   else if(!CombatHud&&Part==ADvorCharacter::KeysBeer){Add(KeyB,Bottle);}\n'
     '   else if(!CombatHud){Add(KeyW,-1);Add(KeyA,-1);Add(KeyS,-1);Add(KeyD,Boot);Add(KeyShift,ArrowUp);Add(KeyE,Hand);Add(KeyC,Cigarette);if(P->Hands&&P->Hands->BeerTotal()>0)Add(KeyB,Bottle);}\n'),
    (' if(!(Peace&&Story->HasDialogue()))WordsCentered(P->GetHintString(),SH*.86f,S*.85f,FLinearColor(0.85f,0.85f,0.82f,0.9f),true);   // the hero\'s short thoughts\n',
     ' // ---- stage 37c: at the computer the monitor is the whole view: its picture at full height, the dark case at the sides.\n'
     ' // The view dips to black and comes up as the screen (the canvas has no alpha of its own to cross-fade with).\n'
     ' if(Scn&&Scn->DeskFull>.01f)if(UTexture* Pic=Scn->DeskPicture())if(Pic->GetResource())\n'
     ' {\n'
     '  const float A=Scn->DeskFull;\n'
     '  DrawRect(FLinearColor(0.f,0.f,0.f,FMath::Min(1.f,A*2.f)),0,0,SW,SH);\n'
     '  if(A>.5f)\n'
     '  {\n'
     '   const float PW=FMath::Min(SW,SH*4.f/3.f),PX=(SW-PW)*.5f;\n'
     '   DrawRect(FLinearColor(.012f,.012f,.014f,1.f),0,0,SW,SH);\n'
     '   FCanvasTileItem Tile(FVector2D(PX,0.f),Pic->GetResource(),FVector2D(PW,SH),FLinearColor::White);\n'
     '   Tile.BlendMode=SE_BLEND_Opaque;Canvas->DrawItem(Tile);\n'
     '   if(PX>2.f){DrawRect(FLinearColor(.1f,.105f,.115f,1.f),PX-3.f*U,0,3.f*U,SH);DrawRect(FLinearColor(.1f,.105f,.115f,1.f),PX+PW,0,3.f*U,SH);}   // the inner edge of the case\n'
     '   DrawRect(FLinearColor(0.f,0.f,0.f,FMath::Clamp(1.f-(A-.5f)*2.f,0.f,1.f)),0,0,SW,SH);\n'
     '  }\n'
     ' }\n'
     ' if(!(Peace&&Story->HasDialogue()))WordsCentered(P->GetHintString(),SH*.86f,S*.85f,FLinearColor(0.85f,0.85f,0.82f,0.9f),true);   // the hero\'s short thoughts\n'),
])

# ------------------------------------------------------------------ the hands: where the cigarette rests, the bottle key
sub('DvorHands.h', [
    ('\tbool IsMaleArms() const { return bMaleArms; }\n',
     '\tbool IsMaleArms() const { return bMaleArms; }\n'
     '\t/** Stage 37c: the shoulder joint in the camera\'s space and the length of the arm to the wrist (for scenes that reach for something). */\n'
     '\tFVector ShoulderAt(bool bRight) const { return ShoulderCam[bRight ? 0 : 1]; }\n'
     '\tfloat ArmLength(bool bRight) const { return ArmLen[bRight ? 0 : 1]; }\n'
     '\tfloat ArmLen[2] = { 54.f, 54.f };\n'),
])
sub('DvorHands.cpp', [
    ('\t\tShoulderCam[s] = P(BUpper[s]);\n', '\t\tShoulderCam[s] = P(BUpper[s]);\n\t\tArmLen[s] = float(FVector::Dist(P(BUpper[s]), P(BLower[s])) + FVector::Dist(P(BLower[s]), P(BHand[s])));\n'),
    ('\tconst float cIM = 0.18f, cRP = 0.75f, cT = 0.45f;   // cigarette between index/middle\n',
     '\t// Stage 37c: the two fingers that do not hold the cigarette are only half curled and the thumb is loose (a relaxed hand, not a fist)\n'
     '\tfloat cIM = 0.18f, cRP = 0.5f, cT = 0.3f;   // cigarette between index/middle\n'
     '\t{ TArray<FString> Num; if (HandsSmokeCurl.GetValueOnGameThread().ParseIntoArray(Num, TEXT(" "), true) == 3) { cIM = FCString::Atof(*Num[0]); cRP = FCString::Atof(*Num[1]); cT = FCString::Atof(*Num[2]); } }\n'),
    ('\tconst FVector HoldPos(32, 13, -15), HoldPalm(-0.38f, 0.25f, -0.89f);   // lit end up and a little toward the middle of the view\n',
     '\t// Stage 37c: between drags the hand stays in the picture - further out and higher, the forearm rising from the lower right\n'
     '\t// corner (it hung at the very bottom edge of the frame, where only the knuckles showed: "a fist with a cigarette").\n'
     '\tFVector HoldPos(41, 16, -8), HoldPalm(-0.30f, -0.30f, -0.90f);   // lit end up and a little toward the middle of the view\n'
     '\t{ TArray<FString> Num; if (HandsSmokeHold.GetValueOnGameThread().ParseIntoArray(Num, TEXT(" "), true) == 6) {\n'
     '\t\tHoldPos = FVector(FCString::Atof(*Num[0]), FCString::Atof(*Num[1]), FCString::Atof(*Num[2])); HoldPalm = FVector(FCString::Atof(*Num[3]), FCString::Atof(*Num[4]), FCString::Atof(*Num[5])); } }\n'),
    ('\tif (Fit < Count) Hint(TEXT("Больше трёх бутылок не унести."), 2.f);\n',
     '\tif (Fit < Count) Hint(TEXT("Больше трёх бутылок не унести."), 2.f);\n'
     '\tif (Fit > 0) if (ADvorCharacter* Owner = Char()) Owner->ShowKeys(ADvorCharacter::KeysBeer, 5.f);   // stage 37c: the key of the bottle, when there is a bottle\n'),
])
print('patch 1 done')
