# Stage 37c, fourth source patch (run once): the stroking view stands still (it followed the animal's head), a soft light
# for the scene (the yard at night is too dark to see one's own hand on a cat).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorAnimal.h', [
    (' bool HasStrokePath() const { return bHasPath; }\n',
     ' bool HasStrokePath() const { return bHasPath; }\n'
     ' /** The line of the body from the head towards the tail, flat, in the world (it does not turn with the head). */\n'
     ' FVector BodyBack() const { return -GetActorTransform().TransformVectorNoScale(Fwd).GetSafeNormal2D(); }\n'),
])
sub('DvorScenes.h', [
    (' float FromFov=90.f,TransitYaw=0.f,LookYaw=0.f,LookPitch=0.f,LeaveT=-1.f,AttachT=0.f,HandW=0.f;\n',
     ' float FromFov=90.f,TransitYaw=0.f,LookYaw=0.f,LookPitch=0.f,LeaveT=-1.f,AttachT=0.f,HandW=0.f;\n'
     ' // stage 37c: where the eyes settle for a stroke (follows the animal slowly), and a soft light for the scene\n'
     ' FVector PetEye=FVector::ZeroVector,PetAim=FVector::ZeroVector;\n'
     ' bool bPetView=false;\n'
     ' UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> PetFill;\n'),
])
sub('DvorScenes.cpp', [
    ('#include "Camera/CameraComponent.h"\n', '#include "Camera/CameraComponent.h"\n#include "Components/PointLightComponent.h"\n'),
    (' TAutoConsoleVariable<float> ScPetLean(TEXT("dvor.pet.lean"),.55f,TEXT("Stroking: how far the shoulder leans into the reach (0..1)."));\n',
     ' TAutoConsoleVariable<float> ScPetLean(TEXT("dvor.pet.lean"),.55f,TEXT("Stroking: how far the shoulder leans into the reach (0..1)."));\n'
     ' TAutoConsoleVariable<float> ScPetLight(TEXT("dvor.pet.light"),2.4f,TEXT("Stroking: the soft light at the eyes (candelas; 0 = none)."));\n'),
    (' Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;StrokeGap=StrokeFar=0.f;LastResult=TEXT("pet");\n',
     ' Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;StrokeGap=StrokeFar=0.f;bPetView=false;LastResult=TEXT("pet");\n'),
    (' FVector HeadAt,BackAt,Skip;Pet2->StrokeAt(0.f,HeadAt,Skip);Pet2->StrokeAt(Span,BackAt,Skip);\n'
     ' FVector Spine=BackAt-HeadAt;Spine.Z=0.;Spine=Spine.GetSafeNormal();\n',
     ' FVector Spine=Pet2->BodyBack();              // the body, not the head: the head turns under the hand and the view must not swing with it\n'),
    (' const float Near=ScPetD.GetValueOnGameThread()*(Big?1.12f:1.f),High=ScPetH.GetValueOnGameThread()*(Big?1.15f:1.f);\n'
     ' FVector Eye=Mid+Side*double(Near)+FVector(0.,0.,double(High));\n'
     ' Eye.Z=FMath::Min(Eye.Z,Stand.Z);\n'
     ' const FVector Lean=Eye-Stand;\n'
     ' if(Lean.Size2D()>130.){const FVector Flat=FVector(Lean.X,Lean.Y,0.).GetSafeNormal();Eye.X=Stand.X+Flat.X*130.;Eye.Y=Stand.Y+Flat.Y*130.;}\n',
     ' const float Near=ScPetD.GetValueOnGameThread()*(Big?1.08f:1.f),High=ScPetH.GetValueOnGameThread()*(Big?1.1f:1.f);\n'
     ' FVector EyeWant=Mid+Side*double(Near)+FVector(0.,0.,double(High));\n'
     ' EyeWant.Z=FMath::Min(EyeWant.Z,Stand.Z);\n'
     ' const FVector Lean=EyeWant-Stand;\n'
     ' if(Lean.Size2D()>130.){const FVector Flat=FVector(Lean.X,Lean.Y,0.).GetSafeNormal();EyeWant.X=Stand.X+Flat.X*130.;EyeWant.Y=Stand.Y+Flat.Y*130.;}\n'
     ' const FVector AimWant=Mid-Spine*5.+FVector(0.,0.,5.);     // the stroke sits a little right of and below the middle of the view: nearer to the shoulder\n'
     ' if(!bPetView){bPetView=true;PetEye=EyeWant;PetAim=AimWant;}\n'
     ' else{PetEye=FMath::VInterpTo(PetEye,EyeWant,Dt,1.1f);PetAim=FMath::VInterpTo(PetAim,AimWant,Dt,1.8f);}\n'
     ' const FVector Eye=PetEye;\n'),
    (' // the stroke sits a little right of and below the middle of the view: nearer to the shoulder the hand comes from\n'
     ' const FRotator ViewRot=((Mid-Spine*5.+FVector(0.,0.,5.))-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);\n',
     ' const FRotator ViewRot=(PetAim-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);\n'),
    (' P->Camera->SetWorldLocationAndRotation(CamAt,CamRot);\n // ---- one stroke:',
     ' P->Camera->SetWorldLocationAndRotation(CamAt,CamRot);\n'
     ' // a soft light at the eyes: the yard at night is too dark to see a hand on a cat\n'
     ' if(!PetFill)\n'
     ' {\n'
     '  PetFill=NewObject<UPointLightComponent>(P,TEXT("DvorPetFill"));\n'
     '  PetFill->SetupAttachment(P->Camera);PetFill->SetMobility(EComponentMobility::Movable);PetFill->RegisterComponent();\n'
     '  PetFill->SetIntensityUnits(ELightUnits::Candelas);PetFill->SetAttenuationRadius(170.f);PetFill->SetSourceRadius(22.f);PetFill->SetSoftSourceRadius(30.f);\n'
     '  PetFill->SetCastShadows(false);PetFill->SetLightColor(FLinearColor(1.f,.9f,.78f));PetFill->SetRelativeLocation(FVector(-6.f,-14.f,10.f));\n'
     ' }\n'
     ' PetFill->SetIntensity(ScPetLight.GetValueOnGameThread()*In);PetFill->SetVisibility(In>.01f);\n'
     ' // ---- one stroke:'),
    (' PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;DeskFull=0.f;\n}\n', ' PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;DeskFull=0.f;\n if(PetFill){PetFill->SetIntensity(0.f);PetFill->SetVisibility(false);}\n}\n'),
])
print('patch 4 done')
