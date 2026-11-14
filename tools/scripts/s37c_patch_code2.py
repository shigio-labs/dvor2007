# Stage 37c, second source patch (run once): the monitor as the whole view, stroking along the fur with real fur models,
# automation values.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub, SRC
from s37c_patch_code_lib import between

# ------------------------------------------------------------------ the animals: fur models, the path of a palm
sub('DvorAnimal.h', [
    (' FVector HeadTop();\n FVector BackDir();\n',
     ' FVector HeadTop();\n FVector BackDir();\n'
     ' /** Stage 37c: where a stroking palm goes over the fur: S = 0 on the top of the head .. 1 at the end of the back, with the\n'
     '  *  outward normal there (marker bones pet0..pet4 and pet0n..pet4n of the stage 37c skeletons; they move with the pose). */\n'
     ' bool StrokeAt(float S,FVector& OnFur,FVector& Normal);\n'
     ' /** How much of that path one stroke covers: a sitting cat is stroked down to the shoulders, a standing one to the tail. */\n'
     ' float StrokeSpan() const { return Kind==Dog?.5f:(Kind==CatWalk?.85f:.55f); }\n'
     ' bool HasStrokePath() const { return bHasPath; }\n'),
    (' bool bHasAway=false,bGreeted=false,bTrot=false,bSniffed=false,bWhined=false;\n', ' bool bHasAway=false,bGreeted=false,bTrot=false,bSniffed=false,bWhined=false,bHasPath=false;\n'),
])
sub('DvorAnimal.cpp', [
    (' const TCHAR* AnMeshPath(uint8 Kind)\n {\n  switch(Kind)\n  {\n',
     ' // stage 37c: the same animals with their fur as a texture and one welded skin (the stage 37b ones carried the colour in\n'
     ' // the vertices: every triangle corner was its own vertex, the surface looked like shards and split when it moved)\n'
     ' const TCHAR* AnFurPath(uint8 Kind)\n {\n  switch(Kind)\n  {\n'
     '   case ADvorAnimal::CatWalk:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_cat_walk.SK_S37C_cat_walk");\n'
     '   case ADvorAnimal::Dog:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_dog.SK_S37C_dog");\n'
     '   default:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_cat_sit.SK_S37C_cat_sit");\n'
     '  }\n }\n'
     ' const FName AnPet[5]={TEXT("pet0"),TEXT("pet1"),TEXT("pet2"),TEXT("pet3"),TEXT("pet4")};\n'
     ' const FName AnPetOut[5]={TEXT("pet0n"),TEXT("pet1n"),TEXT("pet2n"),TEXT("pet3n"),TEXT("pet4n")};\n'
     ' const TCHAR* AnMeshPath(uint8 Kind)\n {\n  switch(Kind)\n  {\n'),
    (' BNeck=Find(TEXT("neck"));BHead=Find(TEXT("head"));BNose=Find(TEXT("nose"));\n',
     ' BNeck=Find(TEXT("neck"));BHead=Find(TEXT("head"));BNose=Find(TEXT("nose"));\n'
     ' bHasPath=true;\n'
     ' for(int32 I=0;I<5;++I)if(Ref.FindBoneIndex(AnPet[I])==INDEX_NONE||Ref.FindBoneIndex(AnPetOut[I])==INDEX_NONE)bHasPath=false;\n'),
    (' USkeletalMesh* Mesh=LoadObject<USkeletalMesh>(nullptr,AnMeshPath(Kind));\n if(!Mesh||!StandIn)return false;\n',
     ' USkeletalMesh* Mesh=LoadObject<USkeletalMesh>(nullptr,AnFurPath(Kind));\n'
     ' const bool bFur=Mesh!=nullptr;\n'
     ' if(!Mesh)Mesh=LoadObject<USkeletalMesh>(nullptr,AnMeshPath(Kind));\n'
     ' if(!Mesh||!StandIn)return false;\n'),
    (' // the colours of the rigged meshes came through FBX as sRGB bytes: the vertex-colour material has to linearise them\n {\n',
     ' // the colours of the rigged meshes came through FBX as sRGB bytes: the vertex-colour material has to linearise them\n if(!bFur)\n {\n'),
    ('  RefLocal.Num(),Legs.Num(),BTail.Num(),BEar[0],BEar[1],BNose,*Home.ToCompactString(),HomeYaw,Near,bHasAway?1:0);\n return true;\n',
     '  RefLocal.Num(),Legs.Num(),BTail.Num(),BEar[0],BEar[1],BNose,*Home.ToCompactString(),HomeYaw,Near,bHasAway?1:0);\n'
     ' UE_LOG(LogTemp,Display,TEXT("DVOR_ANIMAL %s fur=%d stroke_path=%d mesh=%s"),*StandIn->GetActorNameOrLabel(),bFur?1:0,bHasPath?1:0,*Mesh->GetName());\n return true;\n'),
    ('bool ADvorAnimal::CanPet(const FVector& HeroAt,float HeroSpeed)\n',
     'bool ADvorAnimal::StrokeAt(float S,FVector& OnFur,FVector& Normal)\n'
     '{\n'
     ' if(!bHasPath)\n'
     ' {\n'
     '  OnFur=HeadTop()+BackDir()*double(14.f*FMath::Clamp(S,0.f,1.f));Normal=FVector::UpVector;\n'
     '  return false;\n'
     ' }\n'
     ' FVector Pt[5],Out[5];\n'
     ' for(int32 I=0;I<5;++I)\n'
     ' {\n'
     '  Pt[I]=Body->GetBoneLocationByName(AnPet[I],EBoneSpaces::WorldSpace);\n'
     '  Out[I]=(Body->GetBoneLocationByName(AnPetOut[I],EBoneSpaces::WorldSpace)-Pt[I]).GetSafeNormal();\n'
     ' }\n'
     ' // a smooth line through the five marks\n'
     ' const float X=FMath::Clamp(S,0.f,1.f)*4.f;const int32 K=FMath::Min(3,int32(X));const double T=double(X-float(K));\n'
     ' const FVector& P0=Pt[FMath::Max(0,K-1)];const FVector& P1=Pt[K];const FVector& P2=Pt[K+1];const FVector& P3=Pt[FMath::Min(4,K+2)];\n'
     ' OnFur=.5*((2.*P1)+(P2-P0)*T+(2.*P0-5.*P1+4.*P2-P3)*(T*T)+(3.*P1-P0-3.*P2+P3)*(T*T*T));\n'
     ' Normal=FMath::Lerp(Out[K],Out[K+1],T).GetSafeNormal();\n'
     ' if(Normal.IsNearlyZero())Normal=FVector::UpVector;\n'
     ' return true;\n'
     '}\n\n'
     'bool ADvorAnimal::CanPet(const FVector& HeroAt,float HeroSpeed)\n'),
    (' return FVector::Dist2D(Head,HeroAt)<(Kind==Dog?250.f:215.f)&&HeroSpeed<270.f&&Rise>-165.f&&Rise<40.f;\n',
     ' // stage 37c: from a step away, not from across the path (the prompt came too early)\n'
     ' return FVector::Dist2D(Head,HeroAt)<(Kind==Dog?190.f:165.f)&&HeroSpeed<270.f&&Rise>-165.f&&Rise<40.f;\n'),
])

# ------------------------------------------------------------------ the scenes
sub('DvorScenes.h', [
    (' int32 PromptKey=-1,PromptIcon=-1,CornerKey=-1,CornerIcon=-1;\n',
     ' int32 PromptKey=-1,PromptIcon=-1,CornerKey=-1,CornerIcon=-1;\n'
     ' /** Stage 37c: at the computer the monitor becomes the whole view (0..1; the HUD shows the canvas of the desktop itself). */\n'
     ' float DeskFull=0.f;\n'
     ' class UTexture* DeskPicture() const;\n'
     ' /** Stage 37c, automation: how far the wrist is from where the stroke wants it (cm), the longest reach from the shoulder. */\n'
     ' float StrokeGap=0.f,StrokeFar=0.f;\n'),
])
sub('DvorScenes.cpp', [
    ('#include "EngineUtils.h"\n', '#include "EngineUtils.h"\n#include "Engine/Texture.h"\n#include "HAL/IConsoleManager.h"\n'),
    (' const float ScTransitSeconds=2.05f,ScPetMin=2.8f,ScPetMax=14.f;\n',
     ' const float ScTransitSeconds=2.05f,ScPetMin=3.4f,ScPetMax=14.f;\n'
     ' // stage 37c: the stroking can be tuned from the console while looking at it\n'
     ' TAutoConsoleVariable<float> ScPetD(TEXT("dvor.pet.d"),40.f,TEXT("Stroking: the eyes\' distance from the stroked place, flat (cm)."));\n'
     ' TAutoConsoleVariable<float> ScPetH(TEXT("dvor.pet.h"),34.f,TEXT("Stroking: the eyes\' height over the stroked place (cm)."));\n'
     ' TAutoConsoleVariable<float> ScPetPeriod(TEXT("dvor.pet.period"),1.9f,TEXT("Stroking: seconds per stroke."));\n'
     ' TAutoConsoleVariable<float> ScPetOff(TEXT("dvor.pet.off"),1.9f,TEXT("Stroking: the wrist joint above the fur (cm)."));\n'
     ' TAutoConsoleVariable<float> ScPetBack(TEXT("dvor.pet.back"),7.5f,TEXT("Stroking: the wrist joint behind the middle of the palm (cm)."));\n'
     ' TAutoConsoleVariable<float> ScPetCurl(TEXT("dvor.pet.curl"),.14f,TEXT("Stroking: curl of the fingers (0..1)."));\n'
     ' TAutoConsoleVariable<float> ScPetLift(TEXT("dvor.pet.lift"),4.5f,TEXT("Stroking: how high the hand goes on its way back (cm)."));\n'
     ' TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.35f,TEXT("Stroking: how much the fingers follow the back instead of the view (0..1)."));\n'),
    (' PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;\n}\n', ' PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;DeskFull=0.f;\n}\n\nUTexture* UDvorScenes::DeskPicture() const\n{\n const ADvorDesktop* Pc=DeskActor.Get();\n return Pc?Pc->Picture():nullptr;\n}\n'),
    ('  const float In=ScSm(SceneT/.9f);\n', '  const float In=ScSm(SceneT/.9f);\n  DeskFull=ScSm((SceneT-.5f)/.45f);   // stage 37c: once the eyes are at the screen, the screen is all there is\n'),
    ('  const float Out=ScSm(LeaveT/.7f);\n', '  const float Out=ScSm(LeaveT/.7f);\n  DeskFull=1.f-ScSm(LeaveT/.25f);\n'),
])
NEW_PET = r'''void UDvorScenes::TickPet(float Dt)
{
 ADvorCharacter* P=Ch();ADvorAnimal* Pet2=Animal.Get();
 if(!P||!Pet2||Pet2->bGone)
 {
  if(P){if(P->Hands){P->Hands->ClearStoryPose();P->Hands->CombatPoseWeight=0.f;}GiveCameraBack(P->GetActorRotation());}
  EndScene();return;
 }
 SceneT+=Dt;
 // Stage 37c. The hero crouches beside the animal and strokes it the way a hand does: the palm lies flat on the fur, the
 // fingers point away from him, the hand glides from the top of the head back along the neck and the back, lifts and
 // returns through the air. The path is on the animal itself (marker bones on its fur), so the palm neither hovers
 // nor sinks into the body whatever the animal does with its head.
 const FVector Stand=P->GetActorLocation()+FVector(0.f,0.f,P->EyeHeight);
 const bool Big=Pet2->Kind==ADvorAnimal::Dog;
 const float Span=Pet2->StrokeSpan();
 FVector Mid,MidN;Pet2->StrokeAt(Span*.5f,Mid,MidN);
 // the eyes: over the middle of the stroke, on the hero's side of the animal, never higher than he stands
 FVector Side=Stand-Mid;Side.Z=0.;Side=Side.GetSafeNormal();if(Side.IsNearlyZero())Side=-P->GetActorForwardVector();
 const float Near=ScPetD.GetValueOnGameThread()*(Big?1.12f:1.f),High=ScPetH.GetValueOnGameThread()*(Big?1.15f:1.f);
 FVector Eye=Mid+Side*double(Near)+FVector(0.,0.,double(High));
 Eye.Z=FMath::Min(Eye.Z,Stand.Z);
 const FVector Lean=Eye-Stand;
 if(Lean.Size2D()>130.){const FVector Flat=FVector(Lean.X,Lean.Y,0.).GetSafeNormal();Eye.X=Stand.X+Flat.X*130.;Eye.Y=Stand.Y+Flat.Y*130.;}
 const FRotator Turned=ReadLook();
 LookYaw=FMath::Clamp(LookYaw+Turned.Yaw*.5f,-14.f,14.f);LookPitch=FMath::Clamp(LookPitch+Turned.Pitch*.5f,-9.f,10.f);
 const FRotator ViewRot=((Mid-FVector(0.,0.,2.))-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);
 APlayerController* PC=Cast<APlayerController>(P->Controller);
 const bool Held=PC&&PC->IsInputKeyDown(EKeys::E);
 if(LeaveT<0.f&&((SceneT>ScPetMin&&!Held)||SceneT>ScPetMax))LeaveT=0.f;
 float In=ScSm(SceneT/.7f);
 if(LeaveT>=0.f){LeaveT+=Dt;In=1.f-ScSm(LeaveT/.55f);}
 const FVector CamAt=FMath::Lerp(LeaveT>=0.f?Stand:FromLoc,Eye,double(In));
 OutRot=(Mid-Stand).Rotation();
 const FQuat CamRot=FQuat::Slerp(LeaveT>=0.f?OutRot.Quaternion():FromRot,ViewRot.Quaternion(),In);
 P->Camera->SetWorldLocationAndRotation(CamAt,CamRot);
 // ---- one stroke: the palm settles on the head, glides back, lifts, comes back through the air
 const float Period=ScPetPeriod.GetValueOnGameThread()*(Big?1.1f:1.f),Since=SceneT-.6f,LiftMax=ScPetLift.GetValueOnGameThread();
 const float Phase=Since>0.f?FMath::Frac(Since/Period):0.f;
 float Along,Lift;
 if(Since<=0.f){Along=0.f;Lift=LiftMax*1.6f*(1.f-ScSm(SceneT/.6f));}            // the hand comes down for the first time
 else if(Phase<.07f){Along=0.f;Lift=0.f;}
 else if(Phase<.6f){Along=ScSm((Phase-.07f)/.53f);Lift=0.f;}
 else{const float Back=(Phase-.6f)/.4f;Along=1.f-ScSm(Back);Lift=LiftMax*FMath::Sin(PI*Back);}
 const FTransform CamXf(CamRot,CamAt);
 FVector On,Out;Pet2->StrokeAt(Along*Span,On,Out);
 float Reach=58.f;FVector ShoulderCam(-4.,19.,-16.);
 if(P->Hands){Reach=P->Hands->ArmLength(true)*.97f;ShoulderCam=P->Hands->ShoulderAt(true);}
 const FVector Shoulder=CamXf.TransformPosition(ShoulderCam);
 // what the arm cannot reach is not stroked: the stroke ends earlier rather than the hand hovering short of the fur
 for(int32 Try=0;Try<8&&FVector::Dist(Shoulder,On)>double(Reach-6.f);++Try){Along*=.82f;Pet2->StrokeAt(Along*Span,On,Out);}
 FVector Ahead,Behind,Unused;Pet2->StrokeAt(FMath::Min(1.f,Along*Span+.06f),Ahead,Unused);Pet2->StrokeAt(FMath::Max(0.f,Along*Span-.06f),Behind,Unused);
 // the fingers: away from the hero over the fur, turned a little along the back; never back at him
 FVector View=CamRot.GetForwardVector();View=(View-Out*(View|Out)).GetSafeNormal();
 FVector Down=(Ahead-Behind);Down=(Down-Out*(Down|Out)).GetSafeNormal();
 if((Down|View)<0.)Down=-Down;
 const float Tilt=FMath::Clamp(ScPetTilt.GetValueOnGameThread(),0.f,1.f);
 FVector Fingers=(View*double(1.f-Tilt)+Down*double(Tilt)).GetSafeNormal();if(Fingers.IsNearlyZero())Fingers=View;
 const FVector WristAt=On+Out*double(ScPetOff.GetValueOnGameThread()+Lift)-Fingers*double(ScPetBack.GetValueOnGameThread());
 HandW=FMath::FInterpTo(HandW,(LeaveT<0.f&&SceneT>.15f)?1.f:0.f,Dt,LeaveT<0.f?4.5f:7.f);
 if(P->Hands)
 {
  const FVector WristCam=CamXf.InverseTransformPosition(WristAt);
  const FVector FingersCam=CamXf.InverseTransformVectorNoScale(Fingers),PalmCam=CamXf.InverseTransformVectorNoScale(-Out);
  const float Curl=ScPetCurl.GetValueOnGameThread()+(Lift>.5f?.06f:0.f);
  P->Hands->SetStoryPose(WristCam,UDvorHandsComponent::StoryQuat(true,FingersCam,PalmCam),FVector(14.,-24.,-62.),UDvorHandsComponent::StoryQuat(false,FVector(1.,.1,-.2),FVector(0.,0.,-1.)),Curl,.2f,HandW,0.f);
  if(HandW>.95f){StrokeGap=FMath::Max(StrokeGap,P->Hands->StoryHandTargetError);StrokeFar=FMath::Max(StrokeFar,float(FVector::Dist(Shoulder,WristAt)));}
 }
 Pet2->SetHand(On+Out*double(Lift),Phase);
 PetSeconds+=Dt;
 PromptKey=LeaveT<0.f?DvorHud::KeyE:-1;PromptIcon=LeaveT<0.f?DvorHud::Hand:-1;CornerKey=CornerIcon=-1;
 if(LeaveT>=.55f)
 {
  if(P->Hands){P->Hands->ClearStoryPose();P->Hands->CombatPoseWeight=0.f;}
  Pet2->EndPet();++PetsDone;
  GiveCameraBack(OutRot);
  if(P->Prologue)
  {
   const bool Dog=Pet2->Kind==ADvorAnimal::Dog,Walker=Pet2->Kind==ADvorAnimal::CatWalk;
   P->Prologue->NoteJoy(Dog?TEXT("dog"):TEXT("cat"));
   if(Dog&&!bDogLine){bDogLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Хороший пёс. Просто цепь короткая."),3.6f);}
   else if(Walker&&!bWalkerLine){bWalkerLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Этот хотя бы не убежал."),3.f);}
   else if(!Dog&&!Walker&&!bCatLine){bCatLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Мурчит. Хоть кому-то сегодня хорошо."),3.6f);}
  }
  EndScene();
 }
}

'''
between('DvorScenes.cpp', 'void UDvorScenes::TickPet(float Dt)\n', 'void UDvorScenes::OnInteract()\n', NEW_PET)
sub('DvorScenes.cpp', [
    (' Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;LastResult=TEXT("pet");\n', ' Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;StrokeGap=StrokeFar=0.f;LastResult=TEXT("pet");\n'),
])

# ------------------------------------------------------------------ automation
sub('DvorAutoPilot.cpp', [
    ('\t\telse if(K.StartsWith(TEXT("s37b_"))){\n',
     '\t\telse if(K.StartsWith(TEXT("s37c_"))){\n'
     '   // stage 37c: the television picture, the monitor as the whole view, keys taught one at a time, the reach, the stroking hand\n'
     '   float N=-1.f;const UDvorScenes* Sc=P->Scenes.Get();auto* S=P->Prologue.Get();ADvorTvSet* Tv=S?S->TvSet.Get():nullptr;\n'
     '   ADvorYardLife* Yard=S?S->YardLife.Get():nullptr;ADvorAnimal* Beast=Yard&&!X.X.IsEmpty()?Yard->FindAnimal(X.X):nullptr;\n'
     '   if(K==TEXT("s37c_tv_on"))N=Tv&&Tv->IsOn()?1:0;else if(K==TEXT("s37c_tv_draws"))N=Tv?Tv->Draws:-1;else if(K==TEXT("s37c_tv_ready"))N=Tv&&Tv->IsReady()?1:0;\n'
     '   else if(K==TEXT("s37c_desk_full"))N=Sc?Sc->DeskFull:-1;else if(K==TEXT("s37c_keys_part"))N=P->LegendT>0.f?P->LegendPart:-1;\n'
     '   else if(K==TEXT("s37c_reach"))N=P->LastReach;else if(K==TEXT("s37c_focus_dist"))N=P->FocusDist;\n'
     '   else if(K==TEXT("s37c_stroke_gap"))N=Sc?Sc->StrokeGap:-1;else if(K==TEXT("s37c_stroke_far"))N=Sc?Sc->StrokeFar:-1;else if(K==TEXT("s37c_path"))N=Beast&&Beast->HasStrokePath()?1:0;\n'
     '   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);\n'
     '  }\n'
     '\t\telse if(K.StartsWith(TEXT("s37b_"))){\n'),
    ('#include "DvorAutoPilot.h"\n', '#include "DvorAutoPilot.h"\n#include "DvorTv.h"\n'),
])
print('patch 2 done')
