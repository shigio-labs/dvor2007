# Stage 37c, third source patch (run once): stroking is seen from the animal's side and from closer (the arm reaches),
# the run key is taught in the peaceful chapter too.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorCharacter.cpp', [
    (' if(Running)bTaughtRun=true;\n'
     ' else if(!bTaughtRun&&Free&&LastStepFloor==2&&Speed>120.f){OutWalkT+=Dt;if(OutWalkT>3.5f){bTaughtRun=true;ShowKeys(KeysRun,5.f);}}\n',
     ' if(bSprinting&&Speed>120.f)bTaughtRun=true;\n'
     ' else if(!bTaughtRun&&PC&&CombatHealth>0&&!IsLying()&&!IsInCar()&&!IsInSeat()&&!(Prologue&&Prologue->MoveLocked())&&LastStepFloor==2&&Speed>120.f)\n'
     ' {OutWalkT+=Dt;if(OutWalkT>3.5f){bTaughtRun=true;ShowKeys(KeysRun,5.f);}}\n'),
])
sub('DvorScenes.cpp', [
    (' TAutoConsoleVariable<float> ScPetD(TEXT("dvor.pet.d"),40.f,', ' TAutoConsoleVariable<float> ScPetD(TEXT("dvor.pet.d"),31.f,'),
    (' TAutoConsoleVariable<float> ScPetH(TEXT("dvor.pet.h"),34.f,', ' TAutoConsoleVariable<float> ScPetH(TEXT("dvor.pet.h"),25.f,'),
    (' TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.35f,TEXT("Stroking: how much the fingers follow the back instead of the view (0..1)."));\n',
     ' TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.35f,TEXT("Stroking: how much the fingers follow the back instead of the view (0..1)."));\n'
     ' TAutoConsoleVariable<float> ScPetSide(TEXT("dvor.pet.side"),.8f,TEXT("Stroking: how much the eyes go to the animal\'s side instead of staying on the hero\'s line (0..1)."));\n'
     ' TAutoConsoleVariable<float> ScPetLean(TEXT("dvor.pet.lean"),.55f,TEXT("Stroking: how far the shoulder leans into the reach (0..1)."));\n'),
    (' // the eyes: over the middle of the stroke, on the hero\'s side of the animal, never higher than he stands\n'
     ' FVector Side=Stand-Mid;Side.Z=0.;Side=Side.GetSafeNormal();if(Side.IsNearlyZero())Side=-P->GetActorForwardVector();\n',
     ' // the eyes: beside the animal, so that its head is on the left and its back runs to the right - the right hand then\n'
     ' // strokes away from the head without the forearm crossing the view; never higher than the hero stands\n'
     ' FVector ToHero=Stand-Mid;ToHero.Z=0.;ToHero=ToHero.GetSafeNormal();if(ToHero.IsNearlyZero())ToHero=-P->GetActorForwardVector();\n'
     ' FVector HeadAt,BackAt,Skip;Pet2->StrokeAt(0.f,HeadAt,Skip);Pet2->StrokeAt(Span,BackAt,Skip);\n'
     ' FVector Spine=BackAt-HeadAt;Spine.Z=0.;Spine=Spine.GetSafeNormal();\n'
     ' FVector Beside=Spine.IsNearlyZero()?ToHero:-(Spine^FVector::UpVector);\n'
     ' if((Beside|ToHero)<-.35)Beside=-Beside;            // the hero does not walk round the animal\n'
     ' const float SideW=FMath::Clamp(ScPetSide.GetValueOnGameThread(),0.f,1.f);\n'
     ' FVector Side=(Beside*double(SideW)+ToHero*double(1.f-SideW)).GetSafeNormal();if(Side.IsNearlyZero())Side=ToHero;\n'),
    (' const FRotator ViewRot=((Mid-FVector(0.,0.,2.))-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);\n',
     ' const FRotator ViewRot=((Mid-Spine*4.-FVector(0.,0.,1.))-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);\n'),
    (' for(int32 Try=0;Try<8&&FVector::Dist(Shoulder,On)>double(Reach-6.f);++Try){Along*=.82f;Pet2->StrokeAt(Along*Span,On,Out);}\n',
     ' for(int32 Try=0;Try<8&&FVector::Dist(Shoulder,On)>double(Reach-1.5f);++Try){Along*=.82f;Pet2->StrokeAt(Along*Span,On,Out);}\n'),
    (' float Reach=58.f;FVector ShoulderCam(-4.,19.,-16.);\n if(P->Hands){Reach=P->Hands->ArmLength(true)*.97f;ShoulderCam=P->Hands->ShoulderAt(true);}\n',
     ' const float LeanIn=FMath::Clamp(ScPetLean.GetValueOnGameThread(),0.f,1.f);\n'
     ' float Reach=58.f;FVector ShoulderCam(-4.,19.,-16.);\n'
     ' if(P->Hands){Reach=P->Hands->ArmLength(true)*.97f;ShoulderCam=P->Hands->ShoulderAt(true)+FVector(12.,0.,14.)*double(LeanIn);}   // the hands lean the shoulder the same way\n'),
    ('UDvorHandsComponent::StoryQuat(false,FVector(1.,.1,-.2),FVector(0.,0.,-1.)),Curl,.2f,HandW,0.f);\n', 'UDvorHandsComponent::StoryQuat(false,FVector(1.,.1,-.2),FVector(0.,0.,-1.)),Curl,.2f,HandW,LeanIn);\n'),
])
print('patch 3 done')
