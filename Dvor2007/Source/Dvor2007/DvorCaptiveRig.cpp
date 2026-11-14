#include "DvorCaptiveRig.h"
#include "DvorCharacter.h"
#include "DvorHands.h"
#include "DvorBlendAnim.h"
#include "ProceduralMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

static_assert(UDvorCaptiveRig::LashCount==6,"UDvorCaptiveRig::Rope holds one component per lashing");

namespace
{
 // ---- the pose, fitted by looking (cm, degrees). f = forward of the middle of the seat, z = above the floor.
 TAutoConsoleVariable<float> CvHipBack(TEXT("dvor.captive.hipback"),-2.f,TEXT("Captive: the hip joints behind the middle of the seat, cm."));
 TAutoConsoleVariable<float> CvHipUp(TEXT("dvor.captive.hipup"),10.5f,TEXT("Captive: the hip joints above the seat, cm."));
 TAutoConsoleVariable<float> CvLean(TEXT("dvor.captive.lean"),-12.f,TEXT("Captive: lean of the trunk, degrees (negative = against the chair back)."));
 TAutoConsoleVariable<float> CvEyeBack(TEXT("dvor.captive.eyeback"),-5.f,TEXT("Captive: the eye point behind the body's eye, cm (negative = in front of it: the collar of the jacket stays out of the frame)."));
 TAutoConsoleVariable<float> CvEyeUp(TEXT("dvor.captive.eyeup"),0.f,TEXT("Captive: the eye point above the body's eye, cm."));
 TAutoConsoleVariable<float> CvAnkleF(TEXT("dvor.captive.anklef"),28.5f,TEXT("Captive: the ankles in front of the middle of the seat, cm (the calves lie against the front legs)."));
 TAutoConsoleVariable<float> CvLapF(TEXT("dvor.captive.lapf"),21.f,TEXT("Captive: the tied wrists in front of the hip joints, cm."));
 TAutoConsoleVariable<float> CvLapGap(TEXT("dvor.captive.lapgap"),.6f,TEXT("Captive: the wrists above the thighs, cm."));
 TAutoConsoleVariable<float> CvWristSep(TEXT("dvor.captive.wristsep"),7.8f,TEXT("Captive: distance between the wrist joints, cm."));
 TAutoConsoleVariable<float> CvRopeR(TEXT("dvor.captive.roper"),.42f,TEXT("Captive: radius of the rope, cm."));
 TAutoConsoleVariable<float> CvThighF(TEXT("dvor.captive.thighf"),15.f,TEXT("Captive: the lashing over the thighs in front of the middle of the seat, cm."));
 TAutoConsoleVariable<float> CvBellyZ(TEXT("dvor.captive.bellyz"),71.f,TEXT("Captive: height of the lashing round the belly and the chair back, cm."));
 TAutoConsoleVariable<float> CvChestZ(TEXT("dvor.captive.chestz"),86.f,TEXT("Captive: height of the lashing round the chest and the chair back, cm (0 = none)."));
 TAutoConsoleVariable<float> CvChestHalf(TEXT("dvor.captive.chesthalf"),20.5f,TEXT("Captive: half width of the chest lashing, cm."));
 TAutoConsoleVariable<float> CvShinZ(TEXT("dvor.captive.shinz"),27.f,TEXT("Captive: height of the lashings of the shins to the front legs, cm."));
 TAutoConsoleVariable<float> CvCurl(TEXT("dvor.captive.curl"),.42f,TEXT("Captive: how closed the tied hands are (0..1)."));
 TAutoConsoleVariable<float> CvFingers(TEXT("dvor.captive.fingers"),-.38f,TEXT("Captive: the fingers of the tied hands point this much down (tangent)."));
 // ---- the desk chair (measured on the model, cm): seat 42 x 40 at 45, front legs 3.6 square at 17.5 / 16.5, the back posts
 // lean from 15 to 24 behind the middle, slats at 62-67 and 80-89, the aprons end at 36.2
 constexpr float ChSeatTop=45.f,ChApron=36.2f,ChLegX=17.5f,ChLegF=16.5f,ChLegHalf=1.8f,ChPostOuter=19.2f;
 inline float ChPostBack(float Z){return 18.4f+.063f*Z;}
 // ---- the body where the ropes lie (measured on the model, cm from the bone)
 constexpr float BoThighUp=10.4f,BoThighSide=9.8f,BoBellyFront=17.4f,BoChestFront=16.4f,BoTrunkHalf=20.f,BoShinFront=3.8f,BoShinBack=11.4f,BoShinIn=8.5f,BoShinOut=6.9f;
 constexpr float ArmThin=3.25f,ArmWide=4.2f;   // the sleeve at the wrist: across the palm 8.3, through it 6.5
 const TCHAR* const RigHidden[]={TEXT("Head"),TEXT("LeftArm"),TEXT("RightArm")};
 inline float RigSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
}

UDvorCaptiveRig::UDvorCaptiveRig()
{
 PrimaryComponentTick.bCanEverTick=true;
 PrimaryComponentTick.bStartWithTickEnabled=false;
}

void UDvorCaptiveRig::ReadRig()
{
 ADvorCharacter* C=Hero.Get();USkeletalMeshComponent* M=C?C->GetMesh():nullptr;
 const USkeletalMesh* Asset=M?M->GetSkeletalMeshAsset():nullptr;if(!Asset)return;
 const FReferenceSkeleton& RS=Asset->GetRefSkeleton();
 auto CS=[&RS](const TCHAR* Bone,FVector& Out)->bool
 {
  int32 I=RS.FindBoneIndex(FName(Bone));if(I<0)return false;
  FTransform T=FTransform::Identity;
  for(;I>=0;I=RS.GetParentIndex(I))T=T*RS.GetRefBonePose()[I];
  Out=T.GetLocation();return true;
 };
 FVector HipL,HipR,KneeL,AnkleL,Top,Neck;
 if(CS(TEXT("LeftUpLeg"),HipL)&&CS(TEXT("RightUpLeg"),HipR)&&CS(TEXT("LeftLeg"),KneeL)&&CS(TEXT("LeftFoot"),AnkleL))
 {
  Rig.Hip=(HipL+HipR)*.5f;Rig.Hip.X=0.f;Rig.HipX=float(FMath::Abs(HipL.X));
  Rig.Knee=FVector(FMath::Abs(KneeL.X),KneeL.Y,KneeL.Z);Rig.Ankle=FVector(FMath::Abs(AnkleL.X),AnkleL.Y,AnkleL.Z);
  const FVector HipSide(FMath::Abs(HipL.X),HipL.Y,HipL.Z);
  // lengths in the plane the legs fold in (the sideways spread of the legs stays as it is)
  Rig.Thigh=float(FVector2D(Rig.Knee.Y-HipSide.Y,Rig.Knee.Z-HipSide.Z).Size());
  Rig.Shin=float(FVector2D(Rig.Ankle.Y-Rig.Knee.Y,Rig.Ankle.Z-Rig.Knee.Z).Size());
  Rig.bOk=Rig.Thigh>15.f&&Rig.Shin>15.f;
 }
 if(CS(TEXT("head_end"),Top))Rig.Eye=FVector(0.f,9.f,Top.Z*.854f);
 if(CS(TEXT("neck"),Neck))Rig.Neck=FVector(0.f,Neck.Y,Neck.Z);
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE rig ok=%d hip=%s knee=%s ankle=%s thigh=%.1f shin=%.1f eye=%s"),Rig.bOk?1:0,*Rig.Hip.ToCompactString(),*Rig.Knee.ToCompactString(),*Rig.Ankle.ToCompactString(),Rig.Thigh,Rig.Shin,*Rig.Eye.ToCompactString());
}

bool UDvorCaptiveRig::Begin(ADvorCharacter* InHero,const FTransform& Upright,float FacingYaw)
{
 End();
 Hero=InHero;ADvorCharacter* C=Hero.Get();if(!C||!C->Camera||!C->GetMesh())return false;
 ReadRig();if(!Rig.bOk)return false;
 Facing=FacingYaw;
 Chair0=FTransform(Upright.GetRotation(),Upright.GetLocation());Move=FTransform::Identity;
 FloorZ=float(Chair0.GetLocation().Z);
 FrontDir=FRotator(0.f,Facing,0.f).Vector();
 SideDir=FVector(FrontDir.Y,-FrontDir.X,0.f);          // the sitter's left (+X of his mesh)
 const FVector Centre=Chair0.GetLocation(),Up=FVector::UpVector;
 auto Wp=[&](float F,float S,float Z){return Centre+FrontDir*F+SideDir*S+Up*Z;};
 // ---- the body: hips on the seat, the knee where the thigh and the shin meet between the hip and the ankle
 const float Lean=CvLean.GetValueOnGameThread();
 const FVector2D HipP(-CvHipBack.GetValueOnGameThread(),ChSeatTop+CvHipUp.GetValueOnGameThread());
 const FVector2D AnkP(CvAnkleF.GetValueOnGameThread(),Rig.Ankle.Z);
 FVector2D KneeP;
 {
  const FVector2D D=AnkP-HipP;const float Dist=FMath::Min(float(D.Size()),Rig.Thigh+Rig.Shin-.5f);
  const FVector2D Dir=D.GetSafeNormal();
  const float A=(Rig.Thigh*Rig.Thigh-Rig.Shin*Rig.Shin+Dist*Dist)/(2.f*Dist);
  const float H=FMath::Sqrt(FMath::Max(0.f,Rig.Thigh*Rig.Thigh-A*A));
  FVector2D Perp(-Dir.Y,Dir.X);if(Perp.X<0.f)Perp=-Perp;      // the knee is the forward one of the two answers
  KneeP=HipP+Dir*A+Perp*H;
 }
 const float ThighWorld=FMath::RadiansToDegrees(FMath::Atan2(KneeP.X-HipP.X,HipP.Y-KneeP.Y));
 const float ShinWorld=FMath::RadiansToDegrees(FMath::Atan2(AnkP.X-KneeP.X,KneeP.Y-AnkP.Y));
 // the same angles of the model as it stands (0 = straight down, forward is positive)
 const float ThighRest=FMath::RadiansToDegrees(FMath::Atan2(Rig.Knee.Y-Rig.Hip.Y,Rig.Hip.Z-Rig.Knee.Z));
 const float ShinRest=FMath::RadiansToDegrees(FMath::Atan2(Rig.Ankle.Y-Rig.Knee.Y,Rig.Knee.Z-Rig.Ankle.Z));
 ThighTurn=ThighWorld-ThighRest+Lean;
 ShinTurn=(ShinWorld-ShinRest)-(ThighWorld-ThighRest);
 const FQuat MeshQ=FRotator(0.f,Facing-90.f,0.f).Quaternion()*FQuat(FVector(1,0,0),FMath::DegreesToRadians(-Lean));
 const FVector HipW=Wp(HipP.X,0.f,HipP.Y);
 Body0=FTransform(MeshQ,HipW-MeshQ.RotateVector(Rig.Hip));
 Eye0=Body0.TransformPosition(Rig.Eye+FVector(0.f,-CvEyeBack.GetValueOnGameThread(),CvEyeUp.GetValueOnGameThread()));
 Neck0=Eye0-Up*17.f-FrontDir*2.f;Eye=Eye0;
 // ---- the body as the player sees it
 USkeletalMeshComponent* M=C->GetMesh();
 M->SetOwnerNoSee(false);M->SetVisibility(true);
 for(const TCHAR* B:RigHidden)M->HideBoneByName(FName(B),EPhysBodyOp::PBO_None);
 bBonesHidden=true;bHeadHidden=true;C->bBodyArmsHidden=true;
 if(UDvorBlendAnim* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))
 {
  const FVector Ax(1,0,0);
  TArray<UDvorBlendAnim::FBoneTurn> T;
  T.Add({TEXT("LeftUpLeg"),Ax,ThighTurn});T.Add({TEXT("RightUpLeg"),Ax,ThighTurn});
  T.Add({TEXT("LeftLeg"),Ax,ShinTurn});T.Add({TEXT("RightLeg"),Ax,ShinTurn});
  A->SetTurns(T);
 }
 M->SetWorldLocationAndRotation(Body0.GetLocation(),Body0.GetRotation());
 // the wrists lie on the thighs in front of the belly
 const float LapF=HipP.X+CvLapF.GetValueOnGameThread();
 const float ThighZ=HipP.Y+(KneeP.Y-HipP.Y)*FMath::Clamp((LapF-HipP.X)/FMath::Max(1.f,KneeP.X-HipP.X),0.f,1.f);
 Lap0=Wp(LapF,0.f,ThighZ+BoThighUp+ArmWide+CvLapGap.GetValueOnGameThread());
 bBound=true;bWristsLaid=false;Clock=0.f;StrainSm=0.f;
 for(float& S:SeenSeconds)S=0.f;
 BodySeenSeconds=0.f;WristRopeError=MaxWristRopeError=0.f;LooseCoils=0;
 for(FLoose& L:Loose)L=FLoose();
 // ---- the ropes
 const float R=CvRopeR.GetValueOnGameThread(),Pitch=2.f*R*1.07f;
 RopeLength=0.f;Lashings=0;
 UMaterialInterface* Mat=DvorRope::Material();
 auto Make=[&](int32 K,const TCHAR* Name){Rope[K]=DvorRope::MakeComponent(C,nullptr,Name);};
 Make(Wrists,TEXT("RopeWrists"));
 auto Lay=[&](int32 K,const TCHAR* Name,const FTransform& Frame,float HalfY,float HalfZ,float Corner,float Turns,const FVector& KnotAt,const FVector& KnotOut,const FVector& TailDir)
 {
  // built in the lashing's own frame (X = the axis the turns step along); the component carries the frame
  Make(K,Name);Lash0[K]=Frame;
  FDvorRopeMesh Mesh;TArray<FVector> Pts;
  DvorRope::Coil(Pts,FTransform::Identity,HalfY,HalfZ,Corner,Turns,Pitch,R,.07f*K,3+K,.4f,40);
  Mesh.AddTube(Pts,R,8);
  const FVector Down=Frame.InverseTransformVectorNoScale(FVector(0.f,0.f,-1.f));
  DvorRope::Knot(Mesh,KnotAt,FVector(1,0,0),KnotOut,R);
  for(int32 E=0;E<2;++E)
  {
   TArray<FVector> Tl;
   DvorRope::Tail(Tl,KnotAt+KnotOut.GetSafeNormal()*R*1.6f+FVector(E?R:-R,0.f,0.f),TailDir+FVector(E?.5f:-.4f,0.f,0.f),E?12.f:8.f,Down,.75f,10);
   Mesh.AddTube(Tl,R*.94f,7);
  }
  Mesh.Apply(Rope[K],0,Mat);
  if(Rope[K])Rope[K]->SetWorldTransform(Frame);
  RopeLength+=Mesh.Length;++Lashings;
 };
 // over the thighs and under the seat (the turns step forward): Y = left, Z = up
 {
  const float F=CvThighF.GetValueOnGameThread();
  const float AxisZ=HipP.Y+(KneeP.Y-HipP.Y)*FMath::Clamp((F-HipP.X)/FMath::Max(1.f,KneeP.X-HipP.X),0.f,1.f);
  const float Top=AxisZ+BoThighUp,Bottom=ChApron-.4f;
  const float AxisX=Rig.HipX+(Rig.Knee.X-Rig.HipX)*FMath::Clamp((F-HipP.X)/FMath::Max(1.f,KneeP.X-HipP.X),0.f,1.f);
  const float Half=FMath::Max(21.4f,AxisX+BoThighSide);     // the edge of the seat, or the outside of the thighs if they are wider
  const FQuat Q=FRotationMatrix::MakeFromXY(FrontDir,SideDir).ToQuat();
  Lay(Thighs,TEXT("RopeThighs"),FTransform(Q,Wp(F,0.f,.5f*(Top+Bottom))),Half,.5f*(Top-Bottom),5.5f,4.f,
   FVector(0.f,-Half*.55f,.5f*(Top-Bottom)),FVector(0,0,1),FVector(.2f,-1.f,.1f));
 }
 // round the belly and the chair back, round the chest and the chair back (the turns step up): Y = left, Z = forward
 for(int32 Which=0;Which<2;++Which)
 {
  const float Z=Which==0?CvBellyZ.GetValueOnGameThread():CvChestZ.GetValueOnGameThread();
  if(Z<=1.f)continue;
  const float Above=Z-HipP.Y;float Sn,Cs;FMath::SinCos(&Sn,&Cs,FMath::DegreesToRadians(Lean));
  const float Front=HipP.X+(Which==0?BoBellyFront:BoChestFront)*Cs+Above*Sn;      // the leaning trunk carries its front with it
  const float Back=-(ChPostBack(Z)+.5f);
  const float Half=Which==0?FMath::Max(BoTrunkHalf+.4f,ChPostOuter+.3f):CvChestHalf.GetValueOnGameThread();
  const FQuat Q=FRotationMatrix::MakeFromXY(Up,SideDir).ToQuat();
  Lay(Which==0?Belly:Chest,Which==0?TEXT("RopeBelly"):TEXT("RopeChest"),FTransform(Q,Wp(.5f*(Front+Back),0.f,Z)),Half,.5f*(Front-Back),Which==0?9.f:8.f,Which==0?4.f:3.f,
   FVector(0.f,-Half,.5f*(Front-Back)*.2f),FVector(0,-1,0),FVector(-.6f,-.5f,.3f));
 }
 // each shin with its front leg of the chair (the turns step up)
 for(int32 Side=0;Side<2;++Side)
 {
  const float Sg=Side==0?1.f:-1.f,Z=CvShinZ.GetValueOnGameThread();
  const float K=FMath::Clamp((Z-AnkP.Y)/FMath::Max(1.f,KneeP.Y-AnkP.Y),0.f,1.f);
  const float AxisF=AnkP.X+(KneeP.X-AnkP.X)*K,AxisX=Rig.Ankle.X+(Rig.Knee.X-Rig.Ankle.X)*K;
  const float Front=AxisF+BoShinFront,Back=FMath::Min(ChLegF-ChLegHalf,AxisF-BoShinBack);
  const float In=FMath::Min(AxisX-BoShinIn,ChLegX-ChLegHalf),Out=FMath::Max(AxisX+BoShinOut,ChLegX+ChLegHalf);
  const FQuat Q=FRotationMatrix::MakeFromXY(Up,SideDir).ToQuat();
  const float HalfY=.5f*(Out-In),HalfZ=.5f*(Front-Back);
  Lay(Side==0?ShinL:ShinR,Side==0?TEXT("RopeShinL"):TEXT("RopeShinR"),FTransform(Q,Wp(.5f*(Front+Back),Sg*.5f*(Out+In),Z)),HalfY,HalfZ,3.6f,5.f,
   FVector(0.f,Sg*HalfY,HalfZ*.3f),FVector(0.f,Sg,0.f),FVector(-.7f,Sg*.5f,.4f));
 }
 // the rig builds the lashing of the wrists after the hands have been solved for the frame
 if(C->Hands)AddTickPrerequisiteComponent(C->Hands);
 SetComponentTickEnabled(true);
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE bound facing=%.0f hip=%s eye=%s knee=(%.1f,%.1f) thigh=%.1f shin=%.1f turns=(%.1f,%.1f) lashings=%d rope_cm=%.0f"),
  Facing,*HipW.ToCompactString(),*Eye0.ToCompactString(),KneeP.X,KneeP.Y,ThighWorld,ShinWorld,ThighTurn,ShinTurn,Lashings,RopeLength);
 return true;
}

void UDvorCaptiveRig::Update(float Dt,const FTransform& Now,const FRotator& Look,bool bCamera,float Strain)
{
 ADvorCharacter* C=Hero.Get();if(!bBound||!C||!C->Camera)return;
 Clock+=Dt;StrainSm=FMath::FInterpTo(StrainSm,FMath::Clamp(Strain,0.f,1.f),Dt,Strain>StrainSm?18.f:5.f);
 // how the chair has moved since it stood upright: everything tied to it goes the same way
 Move=Chair0.Inverse()*FTransform(Now.GetRotation(),Now.GetLocation());
 const FTransform Body=Body0*Move;
 // a tied man breathes: the trunk rises a little
 const float Breath=FMath::Sin(Clock*1.35f);
 C->GetMesh()->SetWorldLocationAndRotation(Body.GetLocation()+FVector(0.f,0.f,.25f*Breath),Body.GetRotation());
 {
  // his own eyes never see his head (they are inside it); a camera that looks at him from outside does
  const APlayerController* PC=Cast<APlayerController>(C->GetController());
  const bool bOutside=PC&&PC->GetViewTarget()!=C;
  if(bOutside==bHeadHidden)
  {
   bHeadHidden=!bOutside;
   if(bHeadHidden)C->GetMesh()->HideBoneByName(TEXT("Head"),EPhysBodyOp::PBO_None);else C->GetMesh()->UnHideBoneByName(TEXT("Head"));
  }
 }
 Eye=Move.TransformPosition(Eye0)+FVector(0.f,0.f,.3f*Breath);
 if(bCamera)
 {
  C->Camera->bUsePawnControlRotation=false;
  const FQuat View=Move.GetRotation()*FRotator(Look.Pitch,Facing+Look.Yaw,0.f).Quaternion();
  C->Camera->SetWorldLocationAndRotation(Eye,View);
 }
 // the hands: wrists together in the lap, palms to each other, fingers forward and down; pulling at the ropes twists them
 if(C->Hands)
 {
  const FTransform Cam=C->Camera->GetComponentTransform();
  const FVector F=Move.TransformVectorNoScale(FrontDir),S=Move.TransformVectorNoScale(SideDir),U=Move.TransformVectorNoScale(FVector::UpVector);
  const float Pull=StrainSm+.06f*FMath::Sin(Clock*.7f);
  const float Sep=CvWristSep.GetValueOnGameThread()*(1.f+.07f*Pull);
  const FVector Mid=Move.TransformPosition(Lap0)+U*(.5f*StrainSm);
  const float Twist=FMath::DegreesToRadians(9.f*Pull);
  const FVector Fing=(F+U*CvFingers.GetValueOnGameThread()).GetSafeNormal();
  const float Curl=CvCurl.GetValueOnGameThread()+.45f*StrainSm;
  FVector Pos[2];FQuat Rot[2];
  for(int32 H=0;H<2;++H)
  {
   const bool bRight=H==0;const float Sg=bRight?-1.f:1.f;      // the right wrist lies on the right
   const FVector Wrist=Mid+S*(Sg*.5f*Sep);
   const FVector Palm=FQuat(F,Sg*Twist).RotateVector(S*-Sg);   // palms face each other
   const FVector Fd=(Fing+S*(-Sg*.1f)).GetSafeNormal();        // the fingers close toward the middle a little
   Pos[H]=Cam.InverseTransformPosition(Wrist);
   Rot[H]=UDvorHandsComponent::StoryQuat(bRight,Cam.InverseTransformVectorNoScale(Fd),Cam.InverseTransformVectorNoScale(Palm));
  }
  C->Hands->SetStoryPose(Pos[0],Rot[0],Pos[1],Rot[1],Curl,Curl,1.f,0.f);
 }
 for(int32 K=Thighs;K<LashCount;++K)if(Rope[K])Rope[K]->SetWorldTransform(Lash0[K]*Move);
}

void UDvorCaptiveRig::BuildWrists()
{
 ADvorCharacter* C=Hero.Get();if(!C||!C->Hands||!Rope[Wrists])return;
 const FVector Wr=C->Hands->GetBoneWorld(TEXT("hand_r")),Wl=C->Hands->GetBoneWorld(TEXT("hand_l"));
 const FVector Er=C->Hands->GetBoneWorld(TEXT("lowerarm_r")),El=C->Hands->GetBoneWorld(TEXT("lowerarm_l"));
 if(Wr.IsNearlyZero()||Wl.IsNearlyZero())return;
 // the frame of the lashing: X = along the forearms toward the hands, Y = from the right wrist to the left one
 const FVector A=((Wr-Er).GetSafeNormal()+(Wl-El).GetSafeNormal()).GetSafeNormal();
 FVector Y=(Wl-Wr);Y=(Y-A*(Y|A));
 WristGap=float(Y.Size());Y=Y.GetSafeNormal();
 if(A.IsNearlyZero()||Y.IsNearlyZero())return;
 const float R=CvRopeR.GetValueOnGameThread(),Pitch=2.f*R*1.06f,Turns=5.f;
 const FTransform Frame(FRotationMatrix::MakeFromXY(A,Y).ToQuat(),(Wr+Wl)*.5f-A*1.4f);
 const FVector Down=Frame.InverseTransformVectorNoScale(FVector(0.f,0.f,-1.f));
 const FVector Top=Down.Z>0.f?FVector(0,0,-1):FVector(0,0,1);     // the side of the frame's Z that looks up
 const float HalfY=.5f*WristGap+ArmThin,HalfZ=ArmWide;
 WristMesh.Reset();
 TArray<FVector> Pts;
 DvorRope::Coil(Pts,FTransform::Identity,HalfY,HalfZ,3.f,Turns,Pitch,R,.03f,11,.45f,32);
 WristMesh.AddTube(Pts,R,8,true);
 // the cinch turns: between the wrists, across the lashing (they pull it tight)
 Pts.Reset();
 const float Along=.5f*Turns*Pitch+R*1.2f;
 DvorRope::Coil(Pts,FTransform(FRotationMatrix::MakeFromXY(FVector(0,1,0),FVector(1,0,0)).ToQuat()),Along,HalfZ+2.f*R,2.f*R,2.4f,R*.9f,R,.11f,5,.3f,28);
 WristMesh.AddTube(Pts,R,8,true);
 // the knot on top and two free ends
 const FVector KnotAt=Top*(HalfZ+3.f*R)+FVector(.4f,0.f,0.f);
 for(int32 E=0;E<2;++E)
 {
  Pts.Reset();
  DvorRope::Tail(Pts,KnotAt+FVector(E?.5f:-.5f,E?.6f:-.6f,0.f)+Top*R,FVector(E?.7f:-.3f,E?1.f:-1.f,0.f)+Top*.5f,E?9.5f:6.5f,Down,.8f,9);
  WristMesh.AddTube(Pts,R*.94f,7,true);
 }
 {
  // the knot itself: a short tight turn over the cinch
  Pts.Reset();
  DvorRope::Coil(Pts,FTransform(FRotationMatrix::MakeFromXY(Top,FVector(1,0,0)).ToQuat(),KnotAt),R*.9f,R*.9f,R*.6f,1.6f,R*1.3f,R,.2f,9,.2f,16);
  WristMesh.AddTube(Pts,R,7,true);
 }
 WristMesh.Apply(Rope[Wrists],0,DvorRope::Material());
 Rope[Wrists]->SetWorldTransform(Frame);
 Lash0[Wrists]=Frame;
 // how well the lashing sits on the hands: its middle against the middle between the wrist joints
 WristRopeError=float(FVector::Dist(Frame.GetLocation()+A*1.4f,(Wr+Wl)*.5f));
 MaxWristRopeError=FMath::Max(MaxWristRopeError,WristRopeError);
}

FVector UDvorCaptiveRig::LashCentre(int32 Lash) const
{
 if(Lash<0||Lash>=LashCount)return FVector::ZeroVector;
 if(Lash==Wrists||Loose[Lash].bOn)return Rope[Lash]?Rope[Lash]->GetComponentLocation():FVector::ZeroVector;
 return (Lash0[Lash]*Move).GetLocation();
}

bool UDvorCaptiveRig::InView(int32 Lash) const
{
 const ADvorCharacter* C=Hero.Get();if(!C||!C->Camera||Lash<0||Lash>=LashCount||!Rope[Lash]||!Rope[Lash]->IsVisible())return false;
 // the frame of a 16:9 view of 90 degrees: 45 to each side, 29.4 up and down
 const FVector D=C->Camera->GetComponentTransform().InverseTransformPosition(LashCentre(Lash));
 return D.X>4.f&&FMath::Abs(D.Y)<D.X*.96f&&FMath::Abs(D.Z)<D.X*.54f;
}

void UDvorCaptiveRig::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
 Super::TickComponent(Dt,Type,Fn);
 if(bBound)
 {
  BuildWrists();
  if(!bWristsLaid&&!WristMesh.V.IsEmpty()){bWristsLaid=true;RopeLength+=WristMesh.Length;++Lashings;}
  for(int32 K=0;K<LashCount;++K)if(InView(K))SeenSeconds[K]+=Dt;
  if(const ADvorCharacter* C=Hero.Get())if(C->Camera)
  {
   const FVector D=C->Camera->GetComponentTransform().InverseTransformPosition((Body0*Move).TransformPosition(Rig.Hip+FVector(0.f,18.f,4.f)));
   if(D.X>4.f&&FMath::Abs(D.Y)<D.X&&FMath::Abs(D.Z)<D.X*.5625f)BodySeenSeconds+=Dt;
  }
 }
 // slack ropes drop to the floor and stay there
 bool bAnyLoose=false;
 for(int32 K=0;K<LashCount;++K)
 {
  FLoose& L=Loose[K];if(!L.bOn||!Rope[K])continue;
  if(L.T>=L.Len+L.Delay)continue;
  bAnyLoose=true;L.T+=Dt;
  const float U=FMath::Clamp((L.T-L.Delay)/L.Len,0.f,1.f);
  // it falls (faster and faster), lands, gives once
  const float Fall=FMath::Min(1.f,U*U*1.5625f),Give=(U>.8f&&U<1.f)?FMath::Sin((U-.8f)*5.f*PI):0.f;
  FTransform X;
  X.SetLocation(FMath::Lerp(L.From.GetLocation(),L.To.GetLocation(),Fall)+FVector(0.f,0.f,1.2f*Give));
  X.SetRotation(FQuat::Slerp(L.From.GetRotation(),L.To.GetRotation(),RigSm(U)));
  X.SetScale3D(FMath::Lerp(L.From.GetScale3D(),L.To.GetScale3D(),RigSm(U)));
  Rope[K]->SetWorldTransform(X);
 }
 if(!bBound&&!bAnyLoose)SetComponentTickEnabled(false);
}

void UDvorCaptiveRig::Release()
{
 ADvorCharacter* C=Hero.Get();if(!bBound)return;
 bBound=false;
 if(C)
 {
  USkeletalMeshComponent* M=C->GetMesh();
  if(bBonesHidden)M->UnHideBoneByName(TEXT("Head"));     // the arms stay folded away: the character shows them when the first-person arms go
  bBonesHidden=false;
  if(UDvorBlendAnim* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))A->ClearTurns();
  M->SetRelativeLocationAndRotation(FVector(-C->BodyBackFor(0.f),0.f,-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),FRotator(0.f,-90.f,0.f));
 }
 // every lashing is left where the chair went down: flat on the floor, its turns loosened
 FRandomStream Rs(41);
 const float R=CvRopeR.GetValueOnGameThread();
 for(int32 K=0;K<LashCount;++K)
 {
  if(!Rope[K])continue;
  FLoose& L=Loose[K];
  L.From=Rope[K]->GetComponentTransform();
  const FVector At=L.From.GetLocation();
  // the axis the turns step along comes to stand upright: the coil lies flat
  const FQuat Flat=FQuat::FindBetweenNormals(L.From.GetRotation().GetAxisX(),FVector::UpVector)*L.From.GetRotation();
  L.To.SetRotation(FQuat(FVector::UpVector,FMath::DegreesToRadians(Rs.FRandRange(-40.f,40.f)))*Flat);
  L.To.SetLocation(FVector(At.X+Rs.FRandRange(-9.f,9.f),At.Y+Rs.FRandRange(-9.f,9.f),FloorZ+R*(K==Wrists?4.f:3.2f)));
  L.To.SetScale3D(FVector(.62f,1.08f,1.05f));
  L.T=0.f;L.Len=FMath::Clamp(FMath::Sqrt(FMath::Max(1.f,float(At.Z)-FloorZ)/490.f),.18f,.6f);L.Delay=K==Wrists?.05f:Rs.FRandRange(0.f,.06f);L.bOn=true;
  ++LooseCoils;
 }
 SetComponentTickEnabled(true);
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE released loose=%d seen wrists=%.1f thighs=%.1f belly=%.1f chest=%.1f shins=%.1f/%.1f body=%.1f wrist_gap=%.1f rope_err=%.2f"),
  LooseCoils,SeenSeconds[Wrists],SeenSeconds[Thighs],SeenSeconds[Belly],SeenSeconds[Chest],SeenSeconds[ShinL],SeenSeconds[ShinR],BodySeenSeconds,WristGap,MaxWristRopeError);
}

void UDvorCaptiveRig::End()
{
 if(bBound)Release();
 for(int32 K=0;K<LashCount;++K)
 {
  if(Rope[K])Rope[K]->DestroyComponent();
  Rope[K]=nullptr;Loose[K]=FLoose();
 }
 WristMesh.Reset();Lashings=0;LooseCoils=0;RopeLength=0.f;
 SetComponentTickEnabled(false);
}
