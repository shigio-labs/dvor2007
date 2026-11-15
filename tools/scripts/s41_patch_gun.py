# Stage 41, one-off: the rifle is raised into the view when taken and reloaded as a motion (DvorCharacter, DvorHands,
# two expects in DvorAutoPilot). Run once; refuses when it is already there.
#   python D:\dvor2007_work\scripts\s41_patch_gun.py
import io

SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'


def patch(name, pairs, guard):
    p = SRC + name
    s = io.open(p, encoding='utf-8').read()
    assert guard not in s, name + ' already patched'
    for a, b in pairs:
        assert s.count(a) == 1, (name, a[:80], s.count(a))
        s = s.replace(a, b)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(name, 'ok')


# ---------------------------------------------------------------- the character: the rifle's pose
patch('DvorCharacter.h', [
    (' FVector2D GunSway=FVector2D::ZeroVector,GunSwayV=FVector2D::ZeroVector,GunLook=FVector2D::ZeroVector;\n',
     ' FVector2D GunSway=FVector2D::ZeroVector,GunSwayV=FVector2D::ZeroVector,GunLook=FVector2D::ZeroVector;\n'
     ' // stage 41: the rifle is raised into the view when it is taken (0..1), and what the reload shows: 0..1 while the\n'
     ' // rifle is held tilted for it (automation reads both)\n'
     ' float GunEquipT=1.f,GunReloadWork=0.f;\n bool bGunWasShown=false;\n'),
], 'GunEquipT')

OLD_POSE = (
    ' const FVector HipL(40,13,-18),AdsL(30,0,-12.7f);   // aimed: the rear sight sits just under the view axis\n'
    ' const float Lower=(ReloadT>0?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);\n'
    ' const float SwayK=1.f-.75f*AdsW,BobK=FMath::Clamp(GetVelocity().Size2D()/430.f,0.f,1.2f)*(1.f-.8f*AdsW);\n'
    ' // on a sprint the rifle is carried low and across the body\n'
    ' const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK)+FVector(-5.f,-4.f,-7.f)*SprintCarryW;\n'
    ' const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK-16.f*SprintCarryW,GunSway.X*SwayK-28.f*SprintCarryW,GunSway.X*.5f*SwayK+10.f*SprintCarryW);\n'
    ' if(Hands)Hands->SetWeaponPose(Show,Recoil,ReloadT>0,GunL-HipL-FVector(-Recoil*4.f,0,-Lower*18.f));\n')
NEW_POSE = (
    ' const FVector HipL(40,13,-18),AdsL(30,0,-12.7f);   // aimed: the rear sight sits just under the view axis\n'
    ' const bool bGunAnim=CVarGunAnim.GetValueOnGameThread()>0;\n'
    ' // stage 41: the rifle comes up into the view when it is taken (it used to appear in place)\n'
    ' if(Show&&!bGunWasShown)GunEquipT=0.f;\n'
    ' bGunWasShown=Show;GunEquipT=FMath::Min(1.f,GunEquipT+Dt/.32f);\n'
    ' const float EquipUp=bGunAnim?FMath::InterpEaseOut(0.f,1.f,GunEquipT,2.4f):1.f;\n'
    ' const float RelP=ReloadT>0?1.f-FMath::Clamp(ReloadT/2.1f,0.f,1.f):-1.f;   // 0..1 through the reload\n'
    ' const float Lower=(ReloadT>0&&!bGunAnim?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);   // the old reload: a dip below the frame\n'
    ' // stage 41, the reload as a motion: the rifle is held tilted for the whole of it (muzzle up and to the left, rolled),\n'
    ' // kicks when the magazine comes out, when the new one goes in and when the bolt is racked and let go\n'
    ' auto GunSm=[](float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);};\n'
    ' auto GunJolt=[](float P,float At,float W){const float B=(P-At)/W;return (B>=0.f&&B<1.f)?FMath::Sin(PI*B)*(1.f-B):0.f;};\n'
    ' const float Work=(bGunAnim&&RelP>=0.f)?GunSm(RelP/.12f)*GunSm((1.f-RelP)/.16f):0.f;\n'
    ' GunReloadWork=Work;\n'
    ' const float JOut=Work>0.f?GunJolt(RelP,.215f,.10f):0.f,JIn=Work>0.f?GunJolt(RelP,.635f,.10f):0.f,JRack=Work>0.f?GunJolt(RelP,.775f,.07f):0.f,JFree=Work>0.f?GunJolt(RelP,.835f,.08f):0.f;\n'
    ' const FVector RelL=FVector(-2.5f,-1.5f,-4.5f)*Work+FVector(-.6f*JIn-2.4f*JRack+1.2f*JFree,0.f,-1.8f*JOut+1.5f*JIn);\n'
    ' const FRotator RelR(13.f*Work-4.f*JOut+3.5f*JIn+2.5f*JRack,-7.f*Work,-26.f*Work);\n'
    ' const float SwayK=1.f-.75f*AdsW,BobK=FMath::Clamp(GetVelocity().Size2D()/430.f,0.f,1.2f)*(1.f-.8f*AdsW);\n'
    ' // on a sprint the rifle is carried low and across the body\n'
    ' const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK)+FVector(-5.f,-4.f,-7.f)*SprintCarryW\n'
    '  +RelL+FVector(-6.f,3.f,-26.f)*(1.f-EquipUp);\n'
    ' const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK-16.f*SprintCarryW+RelR.Pitch-42.f*(1.f-EquipUp),GunSway.X*SwayK-28.f*SprintCarryW+RelR.Yaw+10.f*(1.f-EquipUp),GunSway.X*.5f*SwayK+10.f*SprintCarryW+RelR.Roll);\n'
    ' if(Hands)\n'
    ' {\n'
    '  Hands->SetWeaponPose(Show,Recoil,ReloadT>0&&!bGunAnim,GunL-HipL-FVector(-Recoil*4.f,0,-Lower*18.f));\n'
    '  // stage 41: while the rifle is being raised or reloaded the hands hold it exactly - the right one on the grip of the\n'
    '  // turned rifle, the left one on the fore-end or on its own way: down to the magazine, away below the frame for the\n'
    '  // new one, back, over the top to the bolt handle, back to the fore-end (points in the rifle\'s own space, cm)\n'
    '  const FQuat GQ=FQuat(GunR);\n'
    '  const FVector GripR=GunL+GQ.RotateVector(FVector(-16.f,2.f,-8.f));\n'
    '  FVector LeftCam=GunL+GQ.RotateVector(FVector(16.f,0.f,-5.f));float LeftRoll=0.f,LeftCurl=.65f;\n'
    '  if(Work>0.f)\n'
    '  {\n'
    '   struct FRelKey{float P;bool bCam;FVector V;};\n'
    '   static const FRelKey K[]={{0.f,false,FVector(16,0,-5)},{.11f,false,FVector(7,-1,-15)},{.22f,false,FVector(9,-2,-24)},{.33f,true,FVector(24,-10,-46)},\n'
    '    {.50f,true,FVector(22,-8,-48)},{.59f,false,FVector(9,-2,-24)},{.65f,false,FVector(7,-1,-15)},{.74f,false,FVector(10,4,9)},{.80f,false,FVector(3,4,9)},\n'
    '    {.85f,false,FVector(10,4,9)},{1.f,false,FVector(16,0,-5)}};\n'
    '   const int32 N=UE_ARRAY_COUNT(K);\n'
    '   auto At=[&](int32 I)->FVector{I=FMath::Clamp(I,0,N-1);return K[I].bCam?K[I].V:GunL+GQ.RotateVector(K[I].V);};\n'
    '   auto Tan=[&](int32 J)->FVector{return (J<=0||J>=N-1)?FVector::ZeroVector:(At(J+1)-At(J-1))/FMath::Max(1e-4f,K[J+1].P-K[J-1].P);};\n'
    '   int32 I=0;while(I<N-2&&RelP>K[I+1].P)++I;\n'
    '   const float D=FMath::Max(1e-4f,K[I+1].P-K[I].P),U=FMath::Clamp((RelP-K[I].P)/D,0.f,1.f),U2=U*U,U3=U2*U;\n'
    '   LeftCam=(2.f*U3-3.f*U2+1.f)*At(I)+(U3-2.f*U2+U)*D*Tan(I)+(-2.f*U3+3.f*U2)*At(I+1)+(U3-U2)*D*Tan(I+1);\n'
    '   LeftRoll=PI*GunSm((RelP-.67f)/.06f)*GunSm((.93f-RelP)/.07f);                       // the palm turned over the top of the rifle for the bolt\n'
    '   LeftCurl=FMath::Lerp(.65f,.95f,GunSm((RelP-.08f)/.05f)*GunSm((.68f-RelP)/.04f));   // closed around the magazine\n'
    '  }\n'
    '  Hands->SetWeaponHands(Show?FMath::Max(Work,1.f-EquipUp):0.f,GripR,LeftCam,GQ,LeftRoll,LeftCurl);\n'
    ' }\n')
patch('DvorCharacter.cpp', [
    ('#include "EngineUtils.h"\n',
     '#include "EngineUtils.h"\n#include "HAL/IConsoleManager.h"\n\n'
     'static TAutoConsoleVariable<int32> CVarGunAnim(TEXT("dvor.gun.anim"), 1, TEXT("Stage 41: 1 = the rifle is raised into the view when taken and reloaded as a motion (held tilted, the left hand to the magazine and to the bolt), 0 = the old way (appears in place, dips below the frame to reload)."));\n'),
    (OLD_POSE, NEW_POSE),
], 'CVarGunAnim')

# ---------------------------------------------------------------- the hands
patch('DvorHands.h', [
    ('\tFVector WeaponOffset=FVector::ZeroVector;\n',
     '\tFVector WeaponOffset=FVector::ZeroVector;\n'
     '\t/** Stage 41: the rifle held exactly while it is raised or reloaded - where its grip and the left hand are (camera space),\n'
     '\t *  how it is turned, the left hand\'s roll (0 = under the rifle, PI = palm over it) and curl. W = 0: the old fixed poses. */\n'
     '\tvoid SetWeaponHands(float W,const FVector& R,const FVector& L,const FQuat& Q,float LRoll,float LCurl) { WHandW=W;WHandR=R;WHandL=L;WHandQ=Q;WHandRoll=LRoll;WHandCurl=LCurl; }\n'
     '\tfloat WHandW=0.f,WHandRoll=0.f,WHandCurl=.65f;\n'
     '\tFVector WHandR=FVector::ZeroVector,WHandL=FVector::ZeroVector;\n'
     '\tFQuat WHandQ=FQuat::Identity;\n'),
], 'SetWeaponHands')
patch('DvorHands.cpp', [
    ('                if(bWeaponPose){RP=FVector(24-WeaponRecoil*3,15,-26)+WeaponOffset;LP=bReloadPose?FVector(35,-8,-35):FVector(56-WeaponRecoil*2,13,-23)+WeaponOffset;}\n',
     '                if(bWeaponPose){RP=FVector(24-WeaponRecoil*3,15,-26)+WeaponOffset;LP=bReloadPose?FVector(35,-8,-35):FVector(56-WeaponRecoil*2,13,-23)+WeaponOffset;}\n'
     '                if(bWeaponPose&&WHandW>.001f){RP=FMath::Lerp(RP,WHandR,WHandW);LP=FMath::Lerp(LP,WHandL,WHandW);}   // stage 41: on the raised / reloaded rifle exactly\n'),
    ('                if(bWeaponPose){PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),.65f,.80f,.5f);PL=MakePose(LP,FVector(0,1,0),FVector(0,0,1),.65f,.7f,.45f);}\n',
     '                if(bWeaponPose)\n'
     '                {\n'
     '                    // stage 41: the hands turn with the rifle; on the reload the left one closes around the magazine and goes palm-down over the bolt\n'
     '                    const bool Exact=WHandW>.001f;\n'
     '                    const FQuat Q=Exact?FQuat::Slerp(FQuat::Identity,WHandQ,WHandW):FQuat::Identity;\n'
     '                    const float A=Exact?WHandRoll:0.f,Cl=Exact?WHandCurl:.65f,Ca=FMath::Cos(A),Sa=FMath::Sin(A);\n'
     '                    PR=MakePose(RP,Q.RotateVector(FVector(0,0,1)),Q.RotateVector(FVector(0,-1,0)),.65f,.80f,.5f);\n'
     '                    PL=MakePose(LP,Q.RotateVector(FVector(0,Ca,Sa)),Q.RotateVector(FVector(0,-Sa,Ca)),Cl,Cl+.05f,.45f);\n'
     '                }\n'),
], 'WHandW')

# ---------------------------------------------------------------- the autotest
patch('DvorAutoPilot.cpp', [
    ('else if(K==TEXT("gun_reload"))N=P->ReloadT;',
     'else if(K==TEXT("gun_reload"))N=P->ReloadT;\n'
     '   else if(K==TEXT("gun_equip_t"))N=P->GunEquipT;else if(K==TEXT("gun_reload_work"))N=P->GunReloadWork;   // stage 41\n'
     '   else if(K==TEXT("gun_view_z"))N=P->WeaponView?P->WeaponView->GetRelativeLocation().Z:-999.f;else if(K==TEXT("gun_view_roll"))N=P->WeaponView?P->WeaponView->GetRelativeRotation().Roll:-999.f;'),
], 'gun_equip_t')
print('done')
