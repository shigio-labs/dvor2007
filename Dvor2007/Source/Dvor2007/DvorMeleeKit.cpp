#include "DvorMeleeKit.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorPedestrian.h"
#include "DvorKnockable.h"
#include "DvorBloodFX.h"
#include "DvorGore.h"
#include "DvorDismember.h"
#include "DvorHands.h"
#include "DvorHeroMovesData.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<float> CVarKitFinishHp(TEXT("dvor.kit.finishhp"), .4f, TEXT("The knife finisher (F) opens when the enemy has this share of its health left, or less."));
static TAutoConsoleVariable<int32> CVarKitVis(TEXT("dvor.kit.vis"), 1, TEXT("Stage 41: 1 = a swing is shown by the keys laid out for the eye (DvorHeroMovesData.h), 0 = by the old keyed path. The hits are the same either way."));
static TAutoConsoleVariable<FString> CVarKitRest(TEXT("dvor.kit.rest"), TEXT(""), TEXT("Review: rest pose of the held weapon \"x y z pitch yaw roll\" (camera space). Empty = authored."));
#include "Components/PoseableMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "HAL/PlatformTime.h"

namespace
{
 inline float KitSmooth(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 inline FVector CatmullRom(const FVector& P0,const FVector& P1,const FVector& P2,const FVector& P3,float T)
 {
  const float T2=T*T,T3=T2*T;
  return 0.5f*((2.f*P1)+(-P0+P2)*T+(2.f*P0-5.f*P1+4.f*P2-P3)*T2+(-P0+3.f*P1-3.f*P2+P3)*T3);
 }
 // Spring step (semi-implicit): x'' = -k x - c x'
 inline void Spring(float& X,float& V,float Target,float K,float Ratio,float Dt)
 {
  const float C=2.f*FMath::Sqrt(K)*Ratio;
  V+=(-K*(X-Target)-C*V)*Dt;X+=V*Dt;
 }
 // Grip -> tip distance along the weapon (+X of the pivot).
 constexpr float LegReach=33.f,KnifeReach=17.f;
}

UDvorMeleeKit::UDvorMeleeKit(){PrimaryComponentTick.bCanEverTick=false;}

ADvorCharacter* UDvorMeleeKit::Owner() const {return Cast<ADvorCharacter>(GetOwner());}

void UDvorMeleeKit::BeginPlay()
{
 Super::BeginPlay();
 Pivot=NewObject<USceneComponent>(GetOwner(),TEXT("KitPivot"));Pivot->SetupAttachment(this);Pivot->RegisterComponent();
 auto MakeMesh=[&](const TCHAR* Name,const TCHAR* Path)->UStaticMeshComponent*{
  auto* M=NewObject<UStaticMeshComponent>(GetOwner(),Name);M->SetupAttachment(Pivot);M->RegisterComponent();
  M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Path));M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
  M->SetCastShadow(false);M->SetBoundsScale(4.f);M->SetVisibility(false);M->bOnlyOwnerSee=false;
  return M;
 };
 // Broken chair leg from the user's Meshy set: 43 cm along +Z (authored x100) -> along +X of the pivot, grip 9 cm from the end.
 LegMesh=MakeMesh(TEXT("KitChairLeg"),TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/weapon_chair_leg/SM_weapon_chair_leg.SM_weapon_chair_leg"));
 LegMesh->SetRelativeScale3D(FVector(.01f));LegMesh->SetRelativeRotation(FRotator(-90.f,0.f,0.f));LegMesh->SetRelativeLocation(FVector(-9.f,0.f,0.f));
 // Stage 36: the hero's own kitchen knife (SM_DvorKnife: +X tip, +Z spine, origin in the middle of the handle). The moves were
 // keyed for a mesh with the spine on +Y, hence the quarter roll. Fallback: the table knife of the kitchen pack.
 KnifeMesh=MakeMesh(TEXT("KitKnife"),TEXT("/Game/Dvor2007/Weapons/SM_DvorKnife.SM_DvorKnife"));
 if(KnifeMesh->GetStaticMesh())KnifeMesh->SetRelativeRotation(FRotator(0.f,0.f,90.f));
 else if(UStaticMesh* K=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/SovietKitchen/Meshes/Objects/Knife03.Knife03")))
 {
  KnifeMesh->SetStaticMesh(K);
  const FBox B=K->GetBoundingBox();const FVector S=B.GetSize();
  const int32 Axis=(S.X>=S.Y&&S.X>=S.Z)?0:((S.Y>=S.Z)?1:2);
  const float Long=S[Axis],Scale=25.f/FMath::Max(1.f,Long);
  const FRotator ToX=Axis==0?FRotator::ZeroRotator:(Axis==1?FRotator(0.f,-90.f,0.f):FRotator(-90.f,0.f,0.f));
  // Handle = min end of the long axis in the pack meshes; grip 22% in from it.
  FVector GripLocal=B.GetCenter();GripLocal[Axis]=B.Min[Axis]+Long*.22f;
  KnifeMesh->SetRelativeScale3D(FVector(Scale));KnifeMesh->SetRelativeRotation(ToX);
  KnifeMesh->SetRelativeLocation(-ToX.RotateVector(GripLocal*Scale));
 }
 BuildMoves();
}

void UDvorMeleeKit::EnsureSounds()
{
 if(SwingSound&&FleshSound&&HardSound)return;
 if(auto* C=Owner()){if(!SwingSound)SwingSound=C->MeleeSwing;if(!FleshSound)FleshSound=C->MeleeFlesh;if(!HardSound)HardSound=C->MeleeHard;}
}

void UDvorMeleeKit::EndPlay(const EEndPlayReason::Type Reason)
{
 if(bHitStop){UGameplayStatics::SetGlobalTimeDilation(this,1.f);bHitStop=false;}
 Super::EndPlay(Reason);
}

void UDvorMeleeKit::BuildMoves()
{
 Moves.SetNum(MoveCount);
 FVector L;FRotator R;
 RestPose(EDvorKitWeapon::ChairLeg,L,R);
 // Forehand diagonal: over the right shoulder -> across to lower left.
 {auto& M=Moves[LegA];M.Keys={{0.f,L,R},{.075f,FVector(23,30,-4),FRotator(78,38,-38)},{.135f,FVector(47,6,-13),FRotator(8,-28,-24)},
  {.20f,FVector(35,-21,-27),FRotator(-28,-72,8)},{.40f,L,R}};M.From=.085f;M.To=.18f;M.Damage=34;M.Push=230;M.Cleave=2;M.Pitch=.95f;M.Radius=10;M.Reach=LegReach;}
 // Backhand: from the left back to the right.
 {auto& M=Moves[LegB];M.Keys={{0.f,L,R},{.075f,FVector(26,-15,-6),FRotator(70,-58,42)},{.135f,FVector(46,13,-11),FRotator(4,26,28)},
  {.20f,FVector(35,31,-21),FRotator(-22,62,18)},{.42f,L,R}};M.From=.085f;M.To=.18f;M.Damage=34;M.Push=230;M.Cleave=2;M.Pitch=1.02f;M.Radius=10;M.Reach=LegReach;}
 // Overhead smash after a charge: starts from the raised pose.
 {auto& M=Moves[LegHeavy];M.Keys={{0.f,FVector(19,12,5),FRotator(118,8,-12)},{.09f,FVector(50,4,-23),FRotator(-34,-4,-6)},
  {.16f,FVector(41,0,-33),FRotator(-58,-10,0)},{.48f,L,R}};M.From=.025f;M.To=.13f;M.Damage=78;M.Push=520;M.Cleave=3;M.bHeavy=true;M.Pitch=.8f;M.Radius=12;M.Reach=LegReach;}
 // Right-click smash without a held charge: quick raise, then down.
 {auto& M=Moves[LegHeavyQuick];M.Keys={{0.f,L,R},{.12f,FVector(19,12,5),FRotator(116,8,-12)},{.21f,FVector(50,4,-23),FRotator(-34,-4,-6)},
  {.28f,FVector(41,0,-33),FRotator(-58,-10,0)},{.58f,L,R}};M.From=.15f;M.To=.25f;M.Damage=70;M.Push=480;M.Cleave=3;M.bHeavy=true;M.Pitch=.82f;M.Radius=12;M.Reach=LegReach;}
 RestPose(EDvorKitWeapon::Knife,L,R);
 {auto& M=Moves[KnifeSlash];M.Keys={{0.f,L,R},{.05f,FVector(25,27,-9),FRotator(12,48,-120)},{.11f,FVector(41,-4,-12),FRotator(4,-36,-100)},
  {.17f,FVector(32,-22,-20),FRotator(-2,-70,-90)},{.30f,L,R}};M.From=.06f;M.To=.15f;M.Damage=26;M.Push=90;M.Cleave=1;M.Pitch=1.25f;M.Radius=6;M.Reach=KnifeReach;}
 {auto& M=Moves[KnifeStab];M.Keys={{0.f,L,R},{.08f,FVector(20,14,-14),FRotator(6,-6,-85)},{.14f,FVector(58,3,-9),FRotator(2,-4,-85)},
  {.20f,FVector(54,3,-10),FRotator(2,-4,-85)},{.36f,L,R}};M.From=.11f;M.To=.19f;M.Damage=50;M.Push=140;M.Cleave=1;M.Pitch=1.1f;M.Radius=6;M.Reach=KnifeReach;}
 // Throat finisher (timing driven by TickFinisher; contact at .20).
 {auto& M=Moves[Finisher];M.Keys={{0.f,L,R},{.10f,FVector(30,14,1),FRotator(68,-12,-80)},{.20f,FVector(52,2,-2),FRotator(4,-4,-80)},
  {.42f,FVector(54,1,-3),FRotator(2,-4,-80)},{.58f,FVector(38,-22,-12),FRotator(-14,-60,-80)},{.85f,L,R}};M.From=.19f;M.To=.21f;M.Damage=999;M.Push=180;M.Pitch=.9f;M.Radius=6;M.Reach=KnifeReach;}
 // Stage 35: third hit of the leg combo - "табуретный вальс": wound up far right, a flat wide sweep across the whole view.
 RestPose(EDvorKitWeapon::ChairLeg,L,R);
 {auto& M=Moves[LegC];M.Keys={{0.f,L,R},{.10f,FVector(18,38,4),FRotator(22,84,-70)},{.17f,FVector(50,10,-6),FRotator(2,-6,-84)},
  {.25f,FVector(32,-36,-16),FRotator(-12,-82,-72)},{.52f,L,R}};M.From=.11f;M.To=.24f;M.Damage=46;M.Push=420;M.Cleave=3;M.Pitch=.88f;M.Radius=12;M.Reach=LegReach;}
 // Shove (both weapons): the weapon held flat with both hands, a short push forward. No sweep - DoShove hits the cone.
 {auto& M=Moves[ShoveMove];M.Keys={{0.f,L,R},{.06f,FVector(26,6,-8),FRotator(6,-70,-12)},{.12f,FVector(46,4,-9),FRotator(4,-76,-10)},
  {.30f,L,R}};M.From=-1.f;M.To=-1.f;M.Damage=0;M.Push=0;M.Cleave=0;M.Pitch=1.15f;M.Radius=0;M.Reach=0;}
 // Stage 35 takedown: three low stabs, the knife goes up, down into the neck, a twist, ripped out to the left.
 RestPose(EDvorKitWeapon::Knife,L,R);
 {auto& M=Moves[Takedown];M.Keys={{0.f,L,R},{.16f,FVector(22,17,-22),FRotator(-18,-12,-70)},{.30f,FVector(52,7,-21),FRotator(-6,-8,-84)},
  {.40f,FVector(24,17,-20),FRotator(-14,-14,-72)},{.52f,FVector(53,5,-16),FRotator(-2,-6,-84)},{.62f,FVector(25,16,-16),FRotator(-8,-14,-72)},
  {.74f,FVector(54,3,-11),FRotator(2,-4,-84)},{.88f,FVector(30,15,-6),FRotator(20,-10,-78)},{1.10f,FVector(24,13,6),FRotator(52,-8,-82)},
  {1.22f,FVector(54,1,-1),FRotator(-14,-2,-84)},{1.50f,FVector(55,0,-2),FRotator(-10,4,-112)},{1.60f,FVector(36,-20,-8),FRotator(-6,-62,-80)},
  {2.05f,L,R}};M.From=-1.f;M.To=-1.f;M.Damage=0;M.Push=0;M.Cleave=0;M.Pitch=.9f;M.Radius=0;M.Reach=KnifeReach;}
 for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;
 BuildVis();
}

void UDvorMeleeKit::RestPose(EDvorKitWeapon W,FVector& L,FRotator& R) const
{
 // Grip points sit ~25 deg right / ~24 deg down of the view axis so the fist is in frame at FOV 90.
 // Stage 36: the knife points up-left across the view (blade in sight, the flat catches the light), not straight ahead.
 if(W==EDvorKitWeapon::Knife){L=FVector(33,16,-17);R=FRotator(24,-32,-78);}
 else{L=FVector(38,19,-19);R=FRotator(70,-8,-14);}   // stage 36: more upright - a club is carried across the forearm, not along it
 // review override: dvor.kit.rest "x y z pitch yaw roll" (empty = authored)
 static const auto* Ov=IConsoleManager::Get().FindConsoleVariable(TEXT("dvor.kit.rest"));
 if(Ov&&!Ov->GetString().IsEmpty())
 {
  TArray<FString> T;Ov->GetString().ParseIntoArrayWS(T);
  if(T.Num()>=6){L=FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2]));R=FRotator(FCString::Atof(*T[3]),FCString::Atof(*T[4]),FCString::Atof(*T[5]));}
 }
}

void UDvorMeleeKit::SamplePose(int32 Id,float T,FVector& L,FRotator& R) const
{
 const auto& K=Moves[Id].Keys;
 if(K.Num()==0){RestPose(Weapon,L,R);return;}
 if(T<=K[0].T){L=K[0].L;R=K[0].R;return;}
 if(T>=K.Last().T){L=K.Last().L;R=K.Last().R;return;}
 int32 I=0;while(I<K.Num()-2&&T>K[I+1].T)++I;
 const float U=(T-K[I].T)/FMath::Max(1e-4f,K[I+1].T-K[I].T);
 auto At=[&](int32 J)->FVector{return K[FMath::Clamp(J,0,K.Num()-1)].L;};
 // The first key is replaced by the pose the swing actually started from (no pops when chaining).
 const FVector P0=I==0?MoveStartL:At(I-1),P1=I==0?MoveStartL:At(I),P2=At(I+1),P3=At(I+2);
 L=CatmullRom(I==0?MoveStartL:P0,P1,P2,P3,U);
 const FQuat A=(I==0?MoveStartR:K[I].R).Quaternion(),B=K[I+1].R.Quaternion();
 R=FQuat::Slerp(A,B,KitSmooth(U)).Rotator();
}

// ---------- stage 41: the picture of a swing ----------
void UDvorMeleeKit::BuildVis()
{
 Vis.Reset();Vis.SetNum(MoveCount);
 for(const FDvorVisKeyData& K:GDvorVisKeys)
 {
  if(K.Move<0||K.Move>=MoveCount)continue;
  const FRotationMatrix M(FRotator(K.Pitch,K.Yaw,K.Roll));
  Vis[K.Move].Add({K.T,FVector(K.X,K.Y,K.Z),M.GetUnitAxis(EAxis::X),M.GetUnitAxis(EAxis::Z)});
 }
 // every picture ends in the rest pose of its weapon and (but the blow that starts raised) begins in it; the pose can be
 // overridden for review (dvor.kit.rest), so it is taken from RestPose, not from the table
 for(int32 Id=0;Id<MoveCount;++Id)
 {
  auto& K=Vis[Id];if(K.Num()<2)continue;
  FVector L;FRotator R;RestPose(Id==KnifeSlash||Id==KnifeStab?EDvorKitWeapon::Knife:EDvorKitWeapon::ChairLeg,L,R);
  const FRotationMatrix M(R);
  const FVisKey Rest{0.f,L,M.GetUnitAxis(EAxis::X),M.GetUnitAxis(EAxis::Z)};
  const float End=K.Last().T;K.Last()=Rest;K.Last().T=End;
  if(Id!=LegHeavy){K[0]=Rest;}
 }
}

void UDvorMeleeKit::StartVis(int32 Id)
{
 if(CVarKitVis.GetValueOnGameThread()<=0||!Vis.IsValidIndex(Id)||Vis[Id].Num()<2)return;   // no picture for this move: TickVis lets the old path show
 const bool Have=!ShowL.IsNearlyZero();
 const FRotationMatrix M(Have?ShowR:CurR);
 VisStartL=Have?ShowL:CurL;VisStartV=ShowV.GetClampedToMaxSize(400.f);
 VisStartX=M.GetUnitAxis(EAxis::X);VisStartZ=M.GetUnitAxis(EAxis::Z);
 VisId=Id;VisT=0.f;ShowFade=1.f;++VisMoves;
}

bool UDvorMeleeKit::SampleVis(int32 Id,float T,FVector& L,FQuat& Q) const
{
 if(!Vis.IsValidIndex(Id)||Vis[Id].Num()<2)return false;
 const auto& K=Vis[Id];const int32 N=K.Num();
 const float Tc=FMath::Clamp(T,K[0].T,K[N-1].T);
 int32 I=0;while(I<N-2&&Tc>K[I+1].T)++I;
 const float Dt=FMath::Max(1e-4f,K[I+1].T-K[I].T),U=(Tc-K[I].T)/Dt;
 const float U2=U*U,U3=U2*U,H00=2.f*U3-3.f*U2+1.f,H10=U3-2.f*U2+U,H01=-2.f*U3+3.f*U2,H11=U3-U2;
 // Hermite through the keys with tangents that know the time between keys (no jump of speed at a key, no stop of the
 // turn at every key as the old path had); the first key is the pose and the speed the hand really has
 auto Herm=[&](auto&& F,const FVector& V0)->FVector
 {
  auto Tan=[&](int32 J)->FVector{return J<=0?V0:(J>=N-1?FVector::ZeroVector:(F(J+1)-F(J-1))/FMath::Max(1e-4f,K[J+1].T-K[J-1].T));};
  return H00*F(I)+H10*Dt*Tan(I)+H01*F(I+1)+H11*Dt*Tan(I+1);
 };
 L=Herm([&](int32 J)->FVector{return J==0?VisStartL:K[J].L;},VisStartV);
 const FVector Xv=Herm([&](int32 J)->FVector{return J==0?VisStartX:K[J].X;},FVector::ZeroVector).GetSafeNormal();
 FVector Zv=Herm([&](int32 J)->FVector{return J==0?VisStartZ:K[J].Z;},FVector::ZeroVector);
 Zv=(Zv-Xv*(Zv|Xv)).GetSafeNormal();
 if(Xv.IsNearlyZero()||Zv.IsNearlyZero())return false;
 Q=FRotationMatrix::MakeFromXZ(Xv,Zv).ToQuat();
 return true;
}

void UDvorMeleeKit::TickVis(float Dt)
{
 const FVector PrevShow=ShowL;
 FVector TL=CurL;FQuat TQ=CurR.Quaternion();          // what is shown without a picture: the kit's own pose
 if(VisId>=0)
 {
  // the picture gives way at once to anything that is not its own swing: a held wind-up, the guard, the takedown,
  // a move that has no picture (the shove) - with a short blend from where the weapon was
  const bool Drop=CVarKitVis.GetValueOnGameThread()<=0||FinT>=0.f||!IsArmed()||bCharging||GuardW>.2f||(MoveT>=0.f&&MoveId!=VisId);
  if(Drop){VisId=-1;FadeL=ShowL;FadeQ=ShowR.Quaternion();ShowFade=0.f;}
  else
  {
   VisT+=Dt;
   FVector VL;FQuat VQ;
   if(SampleVis(VisId,VisT,VL,VQ)){TL=VL;TQ=VQ;}
   if(VisT>=Vis[VisId].Last().T)VisId=-1;
  }
 }
 if(ShowFade<1.f)
 {
  ShowFade=FMath::Min(1.f,ShowFade+Dt/.09f);const float W=KitSmooth(ShowFade);
  TL=FMath::Lerp(FadeL,TL,W);TQ=FQuat::Slerp(FadeQ,TQ,W);
 }
 ShowL=TL;ShowR=TQ.Rotator();
 ShowV=Dt>1e-4f?(ShowL-PrevShow)/Dt:FVector::ZeroVector;
}

void UDvorMeleeKit::MeasureSwing(float Dt)
{
 if(MeasId<0||!Pivot)return;
 const auto& M=Moves[MeasId];
 const bool bOver=Dt<0.f||(MoveT<0.f&&VisId<0)||(MoveT>=0.f&&MoveId!=MeasId);
 if(!bOver)
 {
  const FTransform P=Pivot->GetRelativeTransform();
  const FVector A=P.TransformPosition(FVector(Weapon==EDvorKitWeapon::Knife?-6.f:-9.f,0.f,0.f)),B=P.TransformPosition(FVector(M.Reach,0.f,0.f)),Mid=(A+B)*.5f;
  // the frame at 90 degrees, 16:9: |y| <= x and |z| <= 0.5625 x
  if(Mid.X<5.f||FMath::Abs(Mid.Y)>Mid.X||FMath::Abs(Mid.Z)>.5625f*Mid.X)MeasOut+=Dt;
  if(MeasT>=M.From&&MeasT<=M.To)
  {
   // the part of the weapon inside the frame, as a share of the frame's width
   auto S=[](const FVector& V){const float X=FMath::Max(float(V.X),5.f);return FVector2D(V.Y/X,V.Z/X);};
   const FVector2D A2=S(A),B2=S(B),D2=B2-A2;float T0=0.f,T1=1.f;bool bIn=true;
   const float Pp[4]={-float(D2.X),float(D2.X),-float(D2.Y),float(D2.Y)},Qq[4]={float(A2.X)+1.f,1.f-float(A2.X),float(A2.Y)+.5625f,.5625f-float(A2.Y)};
   for(int32 I=0;I<4&&bIn;++I)
   {
    if(FMath::Abs(Pp[I])<1e-6f){if(Qq[I]<0.f)bIn=false;continue;}
    const float R=Qq[I]/Pp[I];
    if(Pp[I]<0.f)T0=FMath::Max(T0,R);else T1=FMath::Min(T1,R);
    if(T0>T1)bIn=false;
   }
   MeasSeen+=(bIn?float(D2.Size())*(T1-T0)*.5f:0.f)*Dt;MeasSeenT+=Dt;
  }
  MeasT+=Dt;
  return;
 }
 LastSwingOut=MeasOut;LastSwingSeen=MeasSeenT>0.f?MeasSeen/MeasSeenT:0.f;
 UE_LOG(LogTemp,Display,TEXT("DVOR_KITVIS swing=%d vis=%d out=%.3f seen=%.3f len=%.2f"),MeasId,CVarKitVis.GetValueOnGameThread(),LastSwingOut,LastSwingSeen,MeasT);
 MeasId=-1;
}

void UDvorMeleeKit::Give(EDvorKitWeapon W,bool bEquip)
{
 if(W==EDvorKitWeapon::ChairLeg)bHasLeg=true;
 if(W==EDvorKitWeapon::Knife)bHasKnife=true;
 if(bEquip)Equip(W);
}
void UDvorMeleeKit::TakeAll()
{
 bHasLeg=bHasKnife=false;Equip(EDvorKitWeapon::None);
 // The story can suspend TickKit immediately after disarming the player.
 // Hide the old weapon and clear the equip recoil in this frame, not on the next gameplay tick.
 SetCinematicGrip(CurL,CurR);
}
void UDvorMeleeKit::Lose(EDvorKitWeapon W)
{
 if(W==EDvorKitWeapon::ChairLeg)bHasLeg=false;
 if(W==EDvorKitWeapon::Knife)bHasKnife=false;
 if(Weapon==W){Weapon=EDvorKitWeapon::None;MoveT=-1.f;MoveId=-1;bCharging=false;Buffered=-1;bPrevTip=false;}
 if(LegMesh)LegMesh->SetVisibility(Weapon==EDvorKitWeapon::ChairLeg);
 if(KnifeMesh)KnifeMesh->SetVisibility(Weapon==EDvorKitWeapon::Knife);
 Shown=Weapon;LastEvent=TEXT("lost");
}
void UDvorMeleeKit::SetCinematicGrip(const FVector& Location,const FRotator& Rotation)
{
 CurL=Location;CurR=Rotation;EquipT=1.f;MoveT=-1.f;MoveId=-1;Buffered=-1;bCharging=false;bPrevTip=false;
 ShowL=Location;ShowR=Rotation;ShowV=FVector::ZeroVector;VisId=-1;ShowFade=1.f;MeasId=-1;
 KickRot=FRotator::ZeroRotator;KickLoc=KickRotX=KickRotV=KickLocV=FVector::ZeroVector;
 Sway=SwayV=LookIn=FVector2D::ZeroVector;BobW=SprintW=LandZ=LandV=0.f;
 if(Pivot)Pivot->SetRelativeLocationAndRotation(Location,Rotation);
 if(LegMesh)LegMesh->SetVisibility(Weapon==EDvorKitWeapon::ChairLeg);
 if(KnifeMesh)KnifeMesh->SetVisibility(Weapon==EDvorKitWeapon::Knife);
 Shown=Weapon;
}
void UDvorMeleeKit::Equip(EDvorKitWeapon W)
{
 if(W==EDvorKitWeapon::ChairLeg&&!bHasLeg)return;
 if(W==EDvorKitWeapon::Knife&&!bHasKnife)return;
 if(W==Weapon)return;
 Weapon=W;MoveT=-1;MoveId=-1;bCharging=false;Buffered=-1;EquipT=0;ComboStep=0;bPrevTip=false;
 VisId=-1;ShowFade=1.f;MeasId=-1;   // stage 41: the picture of a swing does not carry over to the other weapon
 LastEvent=FString::Printf(TEXT("equip_%d"),int32(W));
 Kick(-1.2f,0,1.f);
}

float UDvorMeleeKit::SpeedMul() const
{
 if(FinT>=0)return 0.f;
 if(bCharging)return .72f;
 if(MoveT>=0&&MoveId>=0)return Moves[MoveId].bHeavy?.7f:.92f;
 return 1.f;
}

void UDvorMeleeKit::Kick(float Pitch,float Yaw,float Roll,float Back)
{
 // Impulses in deg/s (rotation) and cm/s (location); the spring returns them.
 KickRotV+=FVector(Pitch,Yaw,Roll)*40.f;KickLocV.X+=-Back*60.f;
}

bool UDvorMeleeKit::TryStart(int32 Id)
{
 if(FinT>=0)return false;
 if(MoveT>=0&&MoveId>=0)
 {
  const auto& M=Moves[MoveId];
  // Cancel window: the recovery can be cut by the next swing.
  if(MoveT<M.To+.02f){Buffered=Id;BufferT=.35f;return false;}
 }
 StartMove(Id);return true;
}

void UDvorMeleeKit::StartMove(int32 Id)
{
 MoveStartL=CurL.IsNearlyZero()?Moves[Id].Keys[0].L:CurL;MoveStartR=CurL.IsNearlyZero()?Moves[Id].Keys[0].R:CurR;
 // Sway/bob are additive on top, keep only the base pose difference small: start from the sampled base, not the swayed one.
 if(MeasId>=0)MeasureSwing(-1.f);   // stage 41, a chained swing: the measure of the one before ends here
 MoveId=Id;MoveT=0;MoveCleaved=0;MoveHit.Reset();bPrevTip=false;++Swings;Buffered=-1;
 const auto& M=Moves[Id];
 StartVis(Id);
 if(M.From>=0.f){MeasId=Id;MeasT=0.f;MeasOut=0.f;MeasSeen=0.f;MeasSeenT=0.f;}
 if(SwingSound)UGameplayStatics::PlaySoundAtLocation(this,SwingSound,GetComponentLocation(),M.bHeavy?.5f:.33f,M.Pitch*FMath::FRandRange(.94f,1.06f));
 const float Side=(Id==LegB)?1.f:-1.f;
 if(Id==LegC){Kick(-.3f,-2.4f,-1.2f,.4f);++ComboSpins;}
 else if(Id==ShoveMove){Kick(-.5f,0,0,-.8f);bShoveFired=false;++ShoveMoves;}
 else Kick(M.bHeavy?-.6f:-.25f,Side*(M.bHeavy?.2f:.6f),Side*.4f);
 if(Id==LegA||Id==LegB||Id==LegC)ComboGrace=M.Len+.35f;
 LastEvent=FString::Printf(TEXT("swing_%d"),Id);
}

bool UDvorMeleeKit::TestAttack(int32 Kind)
{
 if(!IsArmed())return false;
 if(Kind==3){Buffered=-1;MoveT=-1;MoveId=-1;FinT=-1;}
 switch(Kind)
 {
 case 0:return TryStart(Weapon==EDvorKitWeapon::Knife?KnifeSlash:(ComboStep++%2?LegB:LegA));
 case 1:if(Weapon==EDvorKitWeapon::ChairLeg){bCharging=false;return TryStart(LegHeavyQuick);}return TryStart(KnifeStab);
 case 2:return TryStart(Weapon==EDvorKitWeapon::Knife?KnifeStab:LegHeavyQuick);
 case 4:return TryStart(ShoveMove);
 default:
  if(ADvorEnemy* E=FindFinisherTarget())
  {
   FinTarget=E;FinT=0;bFinContact=false;FinReturn=Weapon;if(bHasKnife)Weapon=EDvorKitWeapon::Knife;MoveId=Takedown;MoveStartL=CurL;MoveStartR=CurR;
   FinFrom=E->GetActorLocation();Wounds.Reset();BleedT=0.f;TakeLW=0.f;++Takedowns;
   if(const ADvorCharacter* C=Owner())E->BeginHeld(C->GetActorLocation()-E->GetActorLocation());
   UE_LOG(LogTemp,Display,TEXT("DVOR_KIT takedown start target=%s"),*E->GetName());
   return true;
  }
  return false;
 }
}

ADvorEnemy* UDvorMeleeKit::FrontEnemy(float Reach) const
{
 const ADvorCharacter* C=Owner();if(!C||!C->Camera)return nullptr;
 const FVector Eye=C->Camera->GetComponentLocation(),Fwd=C->Camera->GetForwardVector().GetSafeNormal2D();
 ADvorEnemy* Best=nullptr;float BestD=Reach;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
 {
  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden()||E->IsHeld())continue;
  const FVector To=E->GetActorLocation()-Eye;const float D=To.Size2D();
  if(D>BestD||FMath::Abs(To.Z)>170.f)continue;
  if(FVector::DotProduct(To.GetSafeNormal2D(),Fwd)<.55f)continue;
  Best=E;BestD=D;
 }
 return Best;
}
float UDvorMeleeKit::FrontEnemyHealth() const
{
 const ADvorEnemy* E=FrontEnemy();return E&&E->MaxHealth>0.f?E->Health/E->MaxHealth:-1.f;
}

ADvorEnemy* UDvorMeleeKit::FindFinisherTarget() const
{
 const ADvorCharacter* C=Owner();if(!C||!C->Camera)return nullptr;
 const FVector Eye=C->Camera->GetComponentLocation(),Fwd=C->Camera->GetForwardVector().GetSafeNormal2D();
 ADvorEnemy* Best=nullptr;float BestD=180.f;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
 {
  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden())continue;
  const FVector To=E->GetActorLocation()-Eye;const float D=To.Size2D();
  if(D>BestD||FMath::Abs(To.Z)>170.f)continue;
  if(FVector::DotProduct(To.GetSafeNormal2D(),Fwd)<.55f)continue;
  // stage 38b: the finisher ends a fight with a furry, it does not start one. It used to open after any hit (0.9 s), any
  // stun and from the side; now only when most of the health is gone. A furry that has not noticed the hero at all can
  // still be taken from behind.
  const bool Weak=E->Health<=E->MaxHealth*FMath::Clamp(CVarKitFinishHp.GetValueOnGameThread(),.05f,1.f);
  const bool Unseen=!E->IsAlerted();
  if(!(Weak||Unseen)||E->IsHeld())continue;
  if(E->IsHeavy()&&E->Health>E->MaxHealth*.25f)continue;   // a bear shrugs the grab off until it is nearly done
  Best=E;BestD=D;
 }
 return Best;
}

void UDvorMeleeKit::StartHitStop(float RealSeconds,float Dilation)
{
 const double Now=FPlatformTime::Seconds();
 HitStopEnd=FMath::Max(HitStopEnd,Now+RealSeconds);
 UGameplayStatics::SetGlobalTimeDilation(this,Dilation);bHitStop=true;
}

void UDvorMeleeKit::TickSprings(float Dt)
{
 const float D=FMath::Min(Dt,1.f/30.f);
 // Camera kick (deg) and push-back (cm).
 for(int32 A=0;A<3;++A){float X=KickRotX[A],V=KickRotV[A];Spring(X,V,0.f,240.f,.55f,D);KickRotX[A]=X;KickRotV[A]=V;}
 {float X=KickLoc.X,V=KickLocV.X;Spring(X,V,0.f,260.f,.6f,D);KickLoc.X=X;KickLocV.X=V;}
 KickRot=FRotator(KickRotX.X,KickRotX.Y,KickRotX.Z);
 // Mouse sway: the weapon lags behind the look direction, heavier for the leg.
 const float K=Weapon==EDvorKitWeapon::Knife?210.f:125.f;
 const FVector2D Target(FMath::Clamp(-LookIn.X*.85f,-7.f,7.f),FMath::Clamp(LookIn.Y*.85f,-5.f,5.f));LookIn=FVector2D::ZeroVector;
 {float SX=Sway.X,SVX=SwayV.X,SY=Sway.Y,SVY=SwayV.Y;Spring(SX,SVX,float(Target.X),K,.62f,D);Spring(SY,SVY,float(Target.Y),K,.62f,D);Sway=FVector2D(SX,SY);SwayV=FVector2D(SVX,SVY);}
 // Bob, landing and sprint carry.
 if(const ADvorCharacter* C=Owner())
 {
  const auto* Mv=C->GetCharacterMovement();const float Speed=C->GetVelocity().Size2D();
  const bool Falling=Mv&&Mv->IsFalling();
  if(bWasFalling&&!Falling){LandV-=FMath::Clamp(-PrevVz*.012f,1.f,7.f)*25.f;Kick(-FMath::Clamp(-PrevVz*.004f,.3f,2.2f),0,0);}
  bWasFalling=Falling;PrevVz=C->GetVelocity().Z;
  Spring(LandZ,LandV,0.f,170.f,.5f,D);
  BobW=FMath::FInterpTo(BobW,Falling?0.f:FMath::Clamp(Speed/430.f,0.f,1.4f),D,9.f);
  BobPhase+=D*(Speed/100.f)*1.75f;
  SprintW=FMath::FInterpTo(SprintW,C->IsSprinting()&&Speed>300&&!IsAttacking()?1.f:0.f,D,10.f);
 }
}

void UDvorMeleeKit::ApplyVisual()
{
 const bool Show=Weapon!=EDvorKitWeapon::None;
 if(Shown!=Weapon||!Show)
 {
  LegMesh->SetVisibility(Show&&Weapon==EDvorKitWeapon::ChairLeg);
  KnifeMesh->SetVisibility(Show&&Weapon==EDvorKitWeapon::Knife);
  Shown=Weapon;
 }
 if(!Show)return;
 // Additive layers on top of the base (rest / swing) pose.
 const float Bs=BobW;
 FVector Add(0.f,FMath::Sin(BobPhase)*.9f*Bs+Sway.X*.35f,-FMath::Abs(FMath::Cos(BobPhase))*.75f*Bs+.35f*Bs+LandZ+FMath::Sin(Time*1.7f)*.22f-Sway.Y*.25f);
 FRotator AddR(FMath::Abs(FMath::Cos(BobPhase))*.6f*Bs+Sway.Y+FMath::Sin(Time*1.7f+.5f)*.35f,Sway.X,FMath::Sin(BobPhase)*1.2f*Bs+Sway.X*.6f);
 // Sprint: carried low and to the side. Equip: raised from below.
 Add+=FVector(-3,4,-7)*SprintW;AddR+=FRotator(-22,12,0)*SprintW;
 const float Up=KitSmooth(EquipT);Add.Z-=24.f*(1.f-Up);AddR.Pitch-=50.f*(1.f-Up);
 const FVector L=ShowL+Add;const FRotator R=(FQuat(AddR)*FQuat(ShowR)).Rotator();   // stage 41: the picture (TickVis), not the pose the hits are tested on
 Pivot->SetRelativeLocationAndRotation(L,R);
}

bool UDvorMeleeKit::GetGrip(FVector& RPos,FQuat& RRot,FVector& LPos,FQuat& LRot) const
{
 if(Weapon==EDvorKitWeapon::None||!Pivot)return false;
 const FTransform P=Pivot->GetRelativeTransform();
 RRot=P.GetRotation();
 RPos=P.GetLocation();   // stage 36: the grip point itself - the hands put the middle of the fist on it
 bLeftOnShaft=false;
 const bool TwoHands=Weapon==EDvorKitWeapon::ChairLeg&&(((MoveId==LegHeavy||MoveId==LegHeavyQuick)&&MoveT>=0)||bCharging);
 if(FinT>=0.f&&TakeLW>.01f)
 {
  // stage 35 takedown: the free hand holds the victim by the collar, then shoves the body away
  const float Breath=FMath::Sin(Time*2.1f)*.25f;
  LPos=FMath::Lerp(FVector(33,-16,-14+Breath),TakeL,TakeLW);LRot=TakeLQ;
  return true;
 }
 const bool Flat=(MoveId==ShoveMove&&MoveT>=0)||GuardW>.5f;
 if(Flat&&Weapon==EDvorKitWeapon::ChairLeg){LPos=P.TransformPosition(FVector(24.f,0.f,0.f));LRot=RRot;bLeftOnShaft=true;}   // both hands on the leg, held across
 else if(Flat){LPos=P.TransformPosition(FVector(2.f,-12.f,-3.f));LRot=RRot;}                                       // knife: the free palm pushes beside it
 else if(TwoHands){LPos=P.TransformPosition(FVector(-7.5f,0.f,0.f));LRot=RRot;bLeftOnShaft=true;}
 else
 {
  const float Breath=FMath::Sin(Time*2.1f)*.25f;
  LPos=Weapon==EDvorKitWeapon::Knife?FVector(30,-20,-21+Breath):FVector(29,-21,-22+Breath);   // stage 36: lower and wider, out of the middle of the view
  LPos+=FVector(0,Sway.X*.3f,-Sway.Y*.2f);LRot=FQuat::Identity;
  if(CVarKitVis.GetValueOnGameThread()>0&&!ShowL.IsNearlyZero())
  {
   // stage 41: the free hand answers the swing - comes up a little as a guard while the weapon is wound up on its own
   // side, is drawn back, out and down while the weapon crosses over to its side
   FVector RL;FRotator RR;RestPose(Weapon,RL,RR);
   const float Dy=float(ShowL.Y-RL.Y),Over=FMath::Clamp(-Dy/38.f,0.f,1.f),Up=FMath::Clamp(Dy/12.f,0.f,1.f);
   LPos+=FVector(-4.f,-7.f,-5.f)*KitSmooth(Over)+FVector(3.f,1.5f,3.f)*KitSmooth(Up);
  }
 }
 return true;
}

FString UDvorMeleeKit::HintLine() const
{
 if(!HasAny())return FString();
 FString S=Weapon==EDvorKitWeapon::Knife?TEXT("НОЖ   ЛКМ — полоснуть  ·  держать ЛКМ / R — ткнуть"):(Weapon==EDvorKitWeapon::ChairLeg?TEXT("НОЖКА   ЛКМ — удар (3 подряд — вальс)  ·  держать ЛКМ — с размаху"):TEXT("Кулаки"));
 S+=TEXT("  ·  ПКМ — толчок, держать — блок  ·  Q — пинок  ·  F — добить  ·  1/2 — ножка/нож");
 if(const ADvorCharacter* C=Owner())if(C->bHasWeapon)S+=TEXT("  ·  4 — АКМ");
 return S;
}
int32 UDvorMeleeKit::FinisherPrompt() const
{
 if(IsArmed()&&FinT<0&&bHasKnife)if(ADvorEnemy* E=FindFinisherTarget())
 {
  if(!E->IsAlerted())return 3;
  if(E->IsStunned())return 2;
  return 1;
 }
 return 0;
}
FString UDvorMeleeKit::PromptLine() const
{
 // the text stays for the automation; the HUD draws the F key cap (FinisherPrompt)
 switch(FinisherPrompt())
 {
 case 2:return FString(TEXT("Открылся!  F — зарезать"));
 case 3:return FString(TEXT("Не видит.  F — зарезать со спины"));
 case 1:return FString(TEXT("F — зарезать"));
 default:return FString();
 }
}

void UDvorMeleeKit::TickKit(float Dt,APlayerController* PC,bool bActive)
{
 Time+=Dt;EnsureSounds();
 {const FString Ov=CVarKitRest.GetValueOnGameThread();if(Ov!=RestOverride){RestOverride=Ov;BuildMoves();}}   // review override changed: re-key the moves
 if(bHitStop&&FPlatformTime::Seconds()>=HitStopEnd){UGameplayStatics::SetGlobalTimeDilation(this,1.f);bHitStop=false;}
 ScreenBlood=FMath::Max(0.f,ScreenBlood-Dt*.5f);ScreenFlash=FMath::Max(0.f,ScreenFlash-Dt*4.f);
 // stage 37: a spray on the screen is gone in SplatLife seconds
 for(int32 I=Splats.Num()-1;I>=0;--I){Splats[I].Age+=Dt;SplatMaxAge=FMath::Max(SplatMaxAge,Splats[I].Age);if(Splats[I].Age>SplatLife)Splats.RemoveAt(I);}
 for(auto It=RecentHit.CreateIterator();It;++It)if(!It.Key().IsValid()||Time-It.Value()>2.f)It.RemoveCurrent();
 if(!bActive){MoveT=-1;MoveId=-1;bCharging=false;FinT=-1;LegMesh->SetVisibility(false);KnifeMesh->SetVisibility(false);Shown=EDvorKitWeapon::None;bWasInactive=true;VisId=-1;ShowFade=1.f;ShowL=FVector::ZeroVector;MeasId=-1;return;}
 if(bWasInactive){bWasInactive=false;EquipT=0.f;}   // stage 35: comes back up from below (after a smoke / a bottle / a cutscene)
 // ---------- input ----------
 if(PC&&FinT<0)
 {
  if(PC->WasInputKeyJustPressed(EKeys::One)&&bHasLeg)Equip(EDvorKitWeapon::ChairLeg);
  if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasKnife)Equip(EDvorKitWeapon::Knife);
  if(PC->WasInputKeyJustPressed(EKeys::Three))Equip(EDvorKitWeapon::None);
  if(IsArmed()&&EquipT>.35f)
  {
   const bool Leg=Weapon==EDvorKitWeapon::ChairLeg;
   if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))
   {
    HoldT=0;bHoldConsumed=false;bKnifeHoldUsed=false;
    if(Leg)
    {
     // Stage 35: three in a row - forehand, backhand, the wide "waltz" sweep; a pause resets the count.
     if(ComboGrace<=0.f&&MoveT<0)ComboStep=0;
     const int32 Id=ComboStep%3==0?LegA:(ComboStep%3==1?LegB:LegC);
     if(TryStart(Id)||Buffered==Id)ComboStep=(ComboStep+1)%3;
    }
    else TryStart(KnifeSlash);
   }
   if(PC->IsInputKeyDown(EKeys::LeftMouseButton))
   {
    HoldT+=Dt;
    // Hold after the swing: wind up an overhead smash.
    if(Leg&&!bHoldConsumed&&HoldT>.30f&&MoveT<0&&!bCharging){bCharging=true;ChargeT=0;MoveStartL=CurL;MoveStartR=CurR;Kick(-.4f,0,0);}
    // Knife: holding turns the slash into a stab.
    if(!Leg&&!bKnifeHoldUsed&&HoldT>.24f){bKnifeHoldUsed=true;TryStart(KnifeStab);}
   }
   if(PC->WasInputKeyJustReleased(EKeys::LeftMouseButton)&&bCharging){bCharging=false;bHoldConsumed=true;if(ChargeT>.08f)StartMove(LegHeavy);}
   if(PC->WasInputKeyJustPressed(EKeys::R))TryStart(Leg?LegHeavyQuick:KnifeStab);
   // Stage 35: right mouse - the press shoves (and opens the parry window in the character), holding keeps the guard up.
   if(PC->WasInputKeyJustPressed(EKeys::RightMouseButton)){bCharging=false;TryStart(ShoveMove);}
  }
  if(PC->WasInputKeyJustPressed(EKeys::F)&&IsArmed()&&bHasKnife)TestAttack(3);
 }
 if(BufferT>0){BufferT-=Dt;if(BufferT<=0)Buffered=-1;}
 EquipT=FMath::Min(1.f,EquipT+Dt/.24f);ComboGrace=FMath::Max(0.f,ComboGrace-Dt);
 // ---------- base pose ----------
 FVector BaseL;FRotator BaseR;RestPose(Weapon,BaseL,BaseR);
 if(FinT>=0)TickFinisher(Dt,PC);
 else if(bCharging)
 {
  ChargeT+=Dt;const float A=KitSmooth(ChargeT/.22f);
  const FVector CL(19,12,5);const FRotator CR(118,8,-12);
  BaseL=FMath::Lerp(MoveStartL,CL,A)+FVector(0,0,FMath::Sin(Time*24.f)*.25f*A);
  BaseR=FQuat::Slerp(MoveStartR.Quaternion(),CR.Quaternion(),A).Rotator();
 }
 if(MoveT>=0&&MoveId>=0&&FinT<0)
 {
  const float Prev=MoveT;MoveT+=Dt;const auto& M=Moves[MoveId];
  SamplePose(MoveId,MoveT,BaseL,BaseR);
  if(M.From>=0.f&&MoveT>=M.From&&Prev<=M.To)SweepHits(FMath::Max(Prev,M.From),FMath::Min(MoveT,M.To));
  if(MoveId==ShoveMove&&!bShoveFired&&MoveT>=.09f){bShoveFired=true;if(ADvorCharacter* C=Owner())C->DoShove();}
  // Next swing may start as soon as the strike is over (buffered input) -> fluid combos.
  if(Buffered>=0&&MoveT>M.To+.03f){const int32 B=Buffered;CurL=BaseL;CurR=BaseR;StartMove(B);}
  else if(MoveT>=M.Len){MoveT=-1;MoveId=-1;}
 }
 else if(FinT>=0&&MoveId==Takedown)SamplePose(Takedown,FinT,BaseL,BaseR);
 FovZoom=FMath::FInterpTo(FovZoom,FinT>=0.f&&FinT<1.7f?5.f:0.f,Dt,FinT>=0.f?9.f:5.f);
 // Stage 35 guard: the weapon held flat across the chest while the right button is down (block; parry on the press).
 {
  const ADvorCharacter* C=Owner();
  const bool Guard=C&&C->GuardHeldT>=0.f&&MoveT<0&&!bCharging&&FinT<0;
  GuardW=FMath::FInterpTo(GuardW,Guard?1.f:0.f,Dt,Guard?20.f:12.f);
  if(GuardW>.001f)
  {
   const bool Leg=Weapon==EDvorKitWeapon::ChairLeg;
   const FVector GL=Leg?FVector(36,8,-7):FVector(31,10,-9);const FRotator GR=Leg?FRotator(10,-78,-12):FRotator(24,-18,-84);
   BaseL=FMath::Lerp(BaseL,GL,GuardW);BaseR=FQuat::Slerp(BaseR.Quaternion(),GR.Quaternion(),GuardW).Rotator();
  }
 }
 CurL=BaseL;CurR=BaseR;
 TickVis(Dt);
 TickSprings(Dt);
 ApplyVisual();
 MeasureSwing(Dt);
}

void UDvorMeleeKit::SweepHits(float From,float To)
{
 ADvorCharacter* C=Owner();if(!C||!C->Camera||MoveId<0)return;
 const auto& M=Moves[MoveId];
 const FTransform View=C->Camera->GetComponentTransform();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorKitSweep),false,C);Q.bReturnPhysicalMaterial=false;
 const int32 Steps=FMath::Max(1,FMath::CeilToInt((To-From)/.006f));
 for(int32 I=0;I<=Steps;++I)
 {
  if(MoveCleaved>=M.Cleave)return;
  const float T=FMath::Lerp(From,To,float(I)/Steps);
  FVector L;FRotator R;SamplePose(MoveId,T,L,R);
  const FVector Grip=View.TransformPosition(L),Tip=View.TransformPosition(L+R.RotateVector(FVector(M.Reach,0,0)));
  const FVector Swing=bPrevTip?(Tip-PrevTip):C->Camera->GetForwardVector();
  const FVector Dir=(Swing.GetSafeNormal()*.55f+C->Camera->GetForwardVector()*.45f).GetSafeNormal();
  TArray<FHitResult> Hs;
  // Edge (grip->tip) + travel of the tip since the last sample.
  GetWorld()->SweepMultiByChannel(Hs,Grip,Tip,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(M.Radius),Q);
  if(bPrevTip){TArray<FHitResult> H2;GetWorld()->SweepMultiByChannel(H2,PrevTip,Tip,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(M.Radius),Q);Hs.Append(H2);}
  PrevTip=Tip;bPrevTip=true;
  for(const FHitResult& H:Hs)
  {
   AActor* A=H.GetActor();if(!A||A==C)continue;
   bool Seen=false;for(auto& W:MoveHit)if(W.Get()==A){Seen=true;break;}
   if(Seen)continue;MoveHit.Add(A);
   ResolveHit(H,Dir);
   if(MoveCleaved>=M.Cleave)return;
  }
  // Stage 36: the swing also goes into what is lying or flying around - dead bodies and severed parts.
  {
   TArray<FHitResult> Hl;FCollisionObjectQueryParams OQ;OQ.AddObjectTypesToQuery(ECC_PhysicsBody);
   GetWorld()->SweepMultiByObjectType(Hl,Grip,Tip,FQuat::Identity,OQ,FCollisionShape::MakeSphere(M.Radius+2.f),Q);
   for(const FHitResult& H:Hl)
   {
    AActor* A=H.GetActor();if(!A||A==C)continue;
    bool Seen=false;for(auto& W:MoveHit)if(W.Get()==A){Seen=true;break;}
    if(Seen)continue;
    const bool Knife=Weapon==EDvorKitWeapon::Knife,Big=M.bHeavy||MoveId==LegC;
    if(auto* Pd=Cast<ADvorPedestrian>(A))
    {
     if(!Pd->CorpseHit(H,Dir,M.Damage,Knife?2:(Big?3:0)))continue;
     MoveHit.Add(A);++CorpseHits;
     StainKit(H.ImpactPoint,Knife?4.f:6.f,.05f,0.f);StartHitStop(.03f,.2f);Kick(Big?-1.4f:-.7f,0,.5f,.4f);
     if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,H.ImpactPoint,.6f,FMath::FRandRange(.78f,.9f)*(Knife?1.15f:.92f));
     LastEvent=FString::Printf(TEXT("corpse_%s"),*Pd->GetName());
    }
    else if(auto* Gb=Cast<ADvorGib>(A))
    {
     MoveHit.Add(A);++GibHits;
     Gb->Hit(H.ImpactPoint,Dir*(Big?620.f:360.f)+FVector(0,0,Big?260.f:120.f));
     if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,H.ImpactPoint,.45f,FMath::FRandRange(1.f,1.2f));
    }
   }
  }
 }
}

void UDvorMeleeKit::ExtraBlood(const FVector& At,const FVector& Dir,int32 Count,float Reach)
{
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorKitBlood),false,GetOwner());
 for(int32 I=0;I<Count;++I)
 {
  const FVector D=(Dir+FVector(FMath::FRandRange(-.45f,.45f),FMath::FRandRange(-.45f,.45f),FMath::FRandRange(-.55f,.25f))).GetSafeNormal();
  FHitResult H;
  if(GetWorld()->LineTraceSingleByChannel(H,At,At+D*Reach,ECC_Visibility,Q)&&!(H.GetActor()&&H.GetActor()->IsA<ADvorPedestrian>()))
   ADvorBloodFX::SplatAt(this,H,FMath::FRandRange(28.f,74.f),true);
 }
 FHitResult G;// a fresh mark on the floor under the impact
 if(GetWorld()->LineTraceSingleByChannel(G,At,At-FVector(0,0,260),ECC_Visibility,Q))ADvorBloodFX::SplatAt(this,G,FMath::FRandRange(45.f,80.f),true);
}

UStaticMeshComponent* UDvorMeleeKit::GetWeaponMesh(EDvorKitWeapon W) const
{
 return W==EDvorKitWeapon::Knife?KnifeMesh.Get():(W==EDvorKitWeapon::ChairLeg?LegMesh.Get():nullptr);
}

void UDvorMeleeKit::StainKit(const FVector& Impact,float Radius,float Amount,float HandRadius)
{
 // Weapon: the point of the weapon nearest to the impact (the edge / tip that went in), in the weapon's own space.
 if(UStaticMeshComponent* Wm=GetWeaponMesh(Weapon))if(UStaticMesh* Sm=Wm->GetStaticMesh())
 {
  const FTransform X=Wm->GetComponentTransform();
  const FVector L=Sm->GetBoundingBox().GetClosestPointTo(X.InverseTransformPosition(Impact));
  FDvorGore::AddBlood(Wm,X.TransformPosition(L),Radius,Amount,22.f);
 }
 // Hands: the gripping hand gets the spray, the sleeve cuff a little.
 ADvorCharacter* C=Owner();
 if(HandRadius>0.f&&C&&C->Hands)if(auto* Arms=Cast<UPoseableMeshComponent>(C->Hands->GetArmsMesh()))
 {
  if(Arms->GetBoneIndex(TEXT("hand_r"))!=INDEX_NONE)
  {
   const FVector Hand=Arms->GetBoneLocation(TEXT("hand_r"));
   const FVector Toward=(Impact-Hand).GetSafeNormal();
   // capped spots: a few splashes on the knuckles / back of the hand, never a red glove
   FDvorGore::AddBlood(Arms,Hand+Toward*4.f+FMath::VRand()*2.f,HandRadius,Amount*.5f,7.f);
   if(HandRadius>=6.f&&Arms->GetBoneIndex(TEXT("lowerarm_r"))!=INDEX_NONE)
    FDvorGore::AddBlood(Arms,FMath::Lerp(Arms->GetBoneLocation(TEXT("lowerarm_r")),Hand,.8f),HandRadius*.6f,0.f,6.f);
  }
 }
}

void UDvorMeleeKit::ResolveHit(const FHitResult& H,const FVector& Dir)
{
 ADvorCharacter* C=Owner();AActor* T=H.GetActor();UPrimitiveComponent* Comp=H.GetComponent();if(!C||!T||!Comp)return;
 const auto& M=Moves[MoveId];
 if(auto* E=Cast<ADvorEnemy>(T))
 {
  if(E->IsDown())return;
  ++MoveCleaved;++Hits;C->HitMarkerTime=.15f;
  const float Dmg=M.Damage*C->MeleeDamageMul();   // stage 35: buzz / rage / hangover
  const bool Kill=E->Health-Dmg<=0.f;
  FDvorDismember::PendingKind=Weapon==EDvorKitWeapon::Knife?2:((M.bHeavy||MoveId==LegC)?3:0);   // stage 36: what the blow can take off
  UGameplayStatics::ApplyPointDamage(E,Dmg,Dir,H,C->GetController(),C,nullptr);
  RecentHit.Add(E,Time);
  if(Kill||E->IsDown()){++Kills;C->CombatHealth=FMath::Min(100.f,C->CombatHealth+6.f);}
  ExtraBlood(H.ImpactPoint,Dir,M.bHeavy||Kill?5:3,M.bHeavy?320.f:230.f);
  {
   const bool Close=(H.ImpactPoint-C->Camera->GetComponentLocation()).Size()<165.f;
   const bool Knife=Weapon==EDvorKitWeapon::Knife;
   StainKit(H.ImpactPoint,Knife?4.5f:(M.bHeavy?8.f:6.f),Kill?.14f:.08f,Close?(Knife?6.f:(Kill||M.bHeavy?5.f:0.f)):0.f);
  }
  if((H.ImpactPoint-C->Camera->GetComponentLocation()).Size()<165.f){ScreenBlood=FMath::Max(ScreenBlood,M.bHeavy||Kill?.62f:.32f);AddScreenSplat(M.bHeavy||Kill?.9f:.55f,M.bHeavy||Kill?2:1);}
  StartHitStop(Kill?.11f:(M.bHeavy?.085f:.055f),Kill?.03f:.06f);
  Kick(M.bHeavy?-3.2f:-1.6f,0,(MoveId==LegB?1.f:-1.f)*(M.bHeavy?2.f:1.1f),M.bHeavy?1.4f:.7f);
  if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,H.ImpactPoint,M.bHeavy?.95f:.72f,FMath::FRandRange(.9f,1.06f)*(Weapon==EDvorKitWeapon::Knife?1.15f:.92f)*(C->IsKawaii()?1.9f:1.f));
  LastEvent=FString::Printf(TEXT("hit_%s%s"),*E->GetName(),Kill?TEXT("_kill"):TEXT(""));
  UE_LOG(LogTemp,Display,TEXT("DVOR_KIT hit move=%d target=%s dmg=%.0f hp=%.0f kill=%d"),MoveId,*E->GetName(),M.Damage,E->Health,Kill?1:0);
  return;
 }
 if(auto* P=Cast<ADvorPedestrian>(T)){if(!P->IsDown()){++MoveCleaved;P->Knockdown(Dir*260+FVector(0,0,70));}return;}
 if(auto* K=Cast<ADvorKnockable>(T))
 {
  const float Speed=FMath::Clamp(M.Push*6.f/FMath::Max(K->GetMass(),3.f),25.f,650.f);
  K->Push(Dir*Speed+FVector(0,0,Speed*.15f),FVector(0,60,0),GetWorld()->GetTimeSeconds(),0);
  if(HardSound)UGameplayStatics::PlaySoundAtLocation(this,HardSound,H.ImpactPoint,.5f,1.1f);
  return;
 }
 if(Comp->IsSimulatingPhysics(H.BoneName)){Comp->AddImpulseAtLocation(Dir*FMath::Min(M.Push*12.f,Comp->GetMass()*300.f),H.ImpactPoint,H.BoneName);return;}
 // Wall / furniture: a dull knock, a short kick, no hit-stop spam.
 if(MoveCleaved==0&&WallHits<100000)
 {
  ++WallHits;MoveCleaved=M.Cleave;// the weapon stops in the wall
  if(HardSound)UGameplayStatics::PlaySoundAtLocation(this,HardSound,H.ImpactPoint,.42f,Weapon==EDvorKitWeapon::Knife?1.35f:.85f);
  Kick(-.7f,0,.5f,.5f);StartHitStop(.03f,.15f);
 }
}

void UDvorMeleeKit::OnParry(ADvorEnemy* E)
{
 StartHitStop(.16f,.12f);Kick(-1.6f,0,FMath::RandBool()?1.4f:-1.4f,.9f);ScreenFlash=FMath::Max(ScreenFlash,.35f);
 if(E)RecentHit.Add(E,Time);
 LastEvent=FString::Printf(TEXT("parry_%s"),*GetNameSafe(E));
 UE_LOG(LogTemp,Display,TEXT("DVOR_KIT parry target=%s"),*GetNameSafe(E));
}

void UDvorMeleeKit::AddScreenSplat(float Strength,int32 Count)
{
 for(int32 N=0;N<Count;++N)
 {
  FScreenSplat S;S.Seed=FMath::Rand();S.Strength=Strength;
  // Stage 37: a small spray of drops in a narrow band along an edge (more often the sides and the corners); the HUD keeps
  // every drop out of the middle of the frame.
  const int32 Side=FMath::RandRange(0,5)%4;const float Along=FMath::FRandRange(.04f,.96f),In=FMath::FRandRange(.012f,.065f);
  S.Pos=Side==0?FVector2D(In,Along):Side==1?FVector2D(1.f-In,Along):Side==2?FVector2D(Along,In*1.4f):FVector2D(Along,1.f-In*1.4f);
  S.Size=FMath::FRandRange(.028f,.05f)*(.8f+.4f*Strength);
  if(Splats.Num()>=10)Splats.RemoveAt(0);
  Splats.Add(S);++SplatsAdded;
 }
}

FVector UDvorMeleeKit::WoundPoint(const ADvorEnemy* E,int32 Index) const
{
 // belly, ribs, chest, neck - on the surface that faces the hero
 const ADvorCharacter* C=Owner();
 static const TCHAR* Bones[4]={TEXT("Hips"),TEXT("Spine01"),TEXT("Spine02"),TEXT("neck")};
 static const float Up[4]={10.f,4.f,6.f,2.f},Fallback[4]={-5.f,18.f,38.f,58.f};
 const int32 I=FMath::Clamp(Index,0,3);
 FVector P=E->BoneWorld(Bones[I],Fallback[I])+FVector(0,0,Up[I]);
 if(C&&C->Camera)P+=(C->Camera->GetComponentLocation()-P).GetSafeNormal2D()*(I==3?7.f:13.f);
 return P;
}

void UDvorMeleeKit::Stab(ADvorEnemy* E,int32 Index,bool bFinal)
{
 ADvorCharacter* C=Owner();if(!C||!E||!C->Camera)return;
 const FVector Fwd=C->Camera->GetForwardVector(),Right=C->Camera->GetRightVector();
 const FVector P=WoundPoint(E,Index);
 ++Stabs;++Hits;C->HitMarkerTime=.15f;
 // the wound stays and keeps bleeding (bone-relative, so it follows the body)
 if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))
 {
  static const TCHAR* Bones[4]={TEXT("Hips"),TEXT("Spine01"),TEXT("Spine02"),TEXT("neck")};
  const FName B(Bones[FMath::Clamp(Index,0,3)]);
  if(Sk->GetBoneIndex(B)!=INDEX_NONE)Wounds.Add({B,Sk->GetSocketTransform(B).InverseTransformPosition(P)});
  FDvorGore::AddBlood(Sk,P,bFinal?13.f:8.f,bFinal?.2f:.1f);
 }
 const float Side=(Index%2)?1.f:-1.f;
 if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))
  FX->Burst(bFinal?(-Fwd*90.f+Right*Side*60.f+FVector(0,0,250)):(-Fwd*130.f+Right*Side*90.f+FVector(0,0,70)),nullptr,bFinal?40:12,E);
 if(bFinal)ExtraBlood(P,Fwd,5,300.f);
 StainKit(P,bFinal?6.f:4.5f,bFinal?.25f:.12f,bFinal?8.f:6.f);
 E->AddFlinch(Fwd,bFinal?26.f:15.f);
 ScreenBlood=FMath::Max(ScreenBlood,bFinal?.85f:.3f);AddScreenSplat(bFinal?1.f:.5f,bFinal?3:1);
 Kick(bFinal?-3.6f:-1.5f,Side*.7f,Side*(bFinal?2.2f:.9f),bFinal?1.5f:.9f);
 StartHitStop(bFinal?.34f:.045f,bFinal?.2f:.08f);   // the last one in slow motion
 if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,P,bFinal?1.f:.8f,bFinal?.8f:(1.12f+.07f*Index)*(C->IsKawaii()?1.9f:1.f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_KIT stab %d final=%d target=%s"),Index,bFinal?1:0,*E->GetName());
}

void UDvorMeleeKit::TickFinisher(float Dt,APlayerController* PC)
{
 // Stage 35: the takedown (see BuildMoves for the knife path). Event times in seconds of the sequence.
 constexpr float TGrab=.10f,TStab[3]={.30f,.52f,.74f},TFinal=1.22f,TRip=1.56f,TShove=1.62f;
 ADvorCharacter* C=Owner();ADvorEnemy* E=FinTarget.Get();
 const float Prev=FinT;FinT+=Dt;
 auto Cross=[&](float T){return Prev<T&&FinT>=T;};
 const FVector Eye=C->Camera->GetComponentLocation();
 FVector Fwd=C->GetActorForwardVector();Fwd.Z=0;Fwd.Normalize();
 const bool Holding=E&&!E->IsDown()&&FinT<TShove;
 if(Holding)
 {
  // the victim is pulled in and kept chest to chest, facing the hero
  FVector Want=C->GetActorLocation()+Fwd*88.f;Want.Z=FinFrom.Z;   // an arm's length: the whole upper body and the knife work stay in frame
  E->SetActorLocation(FMath::Lerp(FinFrom,Want,KitSmooth(FinT/.18f)),false,nullptr,ETeleportType::TeleportPhysics);
  FRotator Face=(-Fwd).Rotation();Face.Pitch=0;Face.Roll=0;
  E->SetActorRotation(FMath::RInterpTo(E->GetActorRotation(),Face,Dt,16.f));
 }
 if(E&&PC)
 {
  // eyes on the work: the chest for the body stabs, the neck for the last one
  const FVector LookAt=FinT<.95f?FMath::Lerp(WoundPoint(E,2),WoundPoint(E,3),.45f):WoundPoint(E,3);
  if(FinT<TShove)
  {
   const FRotator Want=(LookAt-Eye).Rotation();
   PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),FRotator(FMath::Clamp(Want.Pitch,-42.f,28.f),Want.Yaw,0.f),Dt,13.f));
  }
  // the free hand: onto the collar, and at the end a shove
  const FTransform Cam=C->Camera->GetComponentTransform();
  FVector Collar=Cam.InverseTransformPosition(E->BoneWorld(TEXT("Spine02"),38.f)+FVector(0,0,14))+FVector(-10,-9,0);
  Collar.X=FMath::Clamp(Collar.X,30.f,56.f);Collar.Y=FMath::Clamp(Collar.Y,-22.f,2.f);Collar.Z=FMath::Clamp(Collar.Z,-20.f,4.f);
  if(FinT>=TShove)Collar=FMath::Lerp(Collar,FVector(54,-7,-9),KitSmooth((FinT-TShove)/.09f));
  TakeL=Collar;
  TakeLQ=FRotationMatrix::MakeFromXY(FVector(-.14f,.97f,-.06f),FinT>=TShove?FVector(1.f,.05f,-.1f):FVector(.9f,.1f,-.4f)).ToQuat();
  TakeLW=FinT<TShove+.12f?KitSmooth(FinT/TGrab):FMath::Max(0.f,1.f-KitSmooth((FinT-TShove-.12f)/.25f));
 }
 else TakeLW=0.f;
 if(Holding)
 {
  for(int32 I=0;I<3;++I)if(Cross(TStab[I]))Stab(E,I,false);
  if(Cross(TFinal)){Stab(E,3,true);bFinContact=true;}
  // every wound keeps running until the body is let go
  BleedT-=Dt;
  if(BleedT<=0.f&&Wounds.Num()>0)
  {
   BleedT=.11f;
   if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))for(const FWound& Wd:Wounds)
   {
    const FVector P=Sk->GetSocketTransform(Wd.Bone).TransformPosition(Wd.Local);
    FDvorGore::AddBlood(Sk,P+FVector(0,0,-3.f),6.f,.015f);
    if(FMath::FRand()<.6f)if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))
     FX->Burst(-Fwd*FMath::FRandRange(15.f,45.f)+FVector(FMath::FRandRange(-20.f,20.f),FMath::FRandRange(-20.f,20.f),-40.f),nullptr,5,E);
   }
  }
  if(Cross(TRip))
  {
   // ripped out sideways: an arc of blood across the view
   const FVector P=WoundPoint(E,3);
   if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))FX->Burst(-C->Camera->GetRightVector()*260.f+FVector(0,0,150)-Fwd*40.f,nullptr,30,E);
   AddScreenSplat(.9f,2);Kick(-1.f,-1.4f,-1.8f,.6f);
   if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,P,.9f,1.25f);
  }
 }
 if(Cross(TShove))
 {
  ++Finishers;
  if(E&&!E->IsDown())
  {
   E->EndHeld();
   const FVector Neck=WoundPoint(E,3);
   FHitResult H;H.ImpactPoint=Neck;H.Location=Neck;H.ImpactNormal=-Fwd;
   FDvorDismember::PendingKind=4;   // the takedown is a clean kill: the body stays whole (for the gun and the kicks later)
   UGameplayStatics::ApplyPointDamage(E,999.f,Fwd,H,C->GetController(),C,nullptr);
   if(E->IsDown()){++Kills;C->CombatHealth=FMath::Min(100.f,C->CombatHealth+18.f);}   // aggression pays
  }
  Kick(1.2f,0,0,-1.2f);
  LastEvent=TEXT("finisher");
  UE_LOG(LogTemp,Display,TEXT("DVOR_KIT finisher target=%s stabs=%d"),*GetNameSafe(E),Wounds.Num());
 }
 if(FinT>=Moves[Takedown].Len||(!E&&FinT<TShove))
 {
  if(E)E->EndHeld();
  FinT=-1;MoveId=-1;FinTarget.Reset();TakeLW=0.f;Wounds.Reset();
  if(FinReturn!=EDvorKitWeapon::None&&FinReturn!=Weapon){Weapon=FinReturn;EquipT=.4f;}
 }
}

// Stage 38b (tests): leaves the enemy in front of the hero with a share of its health, so the finisher can be tried on a
// weak one without a fight before it.
static FAutoConsoleCommandWithWorldAndArgs GKitWeaken(TEXT("dvor.kit.weaken"), TEXT("dvor.kit.weaken [share 0..1]: leave the enemy in front of the hero with this share of its health (default 0.3)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || !C->MeleeKit) return;
		const float Share = FMath::Clamp(Args.Num() > 0 ? FCString::Atof(*Args[0]) : .3f, .01f, 1.f);
		if (ADvorEnemy* E = C->MeleeKit->FrontEnemy(260.f))
		{
			E->Health = FMath::Max(1.f, E->MaxHealth * Share);
			UE_LOG(LogTemp, Display, TEXT("DVOR_KIT weaken %s health=%.0f of %.0f"), *E->GetName(), E->Health, E->MaxHealth);
		}
		else UE_LOG(LogTemp, Display, TEXT("DVOR_KIT weaken: nobody in front"));
	}));
