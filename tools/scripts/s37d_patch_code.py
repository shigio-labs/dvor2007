# Stage 37d, source patch (run once): the cigarette the right way round; a better stroking hand (it continues the
# forearm, cups the head, scratches behind the ear every third time, no two strokes alike).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorHands.cpp', [
    ('\t\t\tif(DetailedCig){const float Sc=(2.4f+Lp)/8.4f;DetailedCig->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(Ax).ToQuat(),Fl-Ax*((2.4f+Lp)*.5f-.7715f*Sc),FVector(1,1,Sc)));}\n',
     '\t\t\t// Stage 37d: the model has its filter at -Z and the burning end at +Z, and Ax points from the tip to the mouth end:\n'
     '\t\t\t// it stood the wrong way round (the hero smoked the filter side out). Its +Z now looks away from the mouth.\n'
     '\t\t\tif(DetailedCig){const float Sc=(2.4f+Lp)/8.4f;DetailedCig->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(-Ax).ToQuat(),Fl-Ax*((2.4f+Lp)*.5f+.7715f*Sc),FVector(1,1,Sc)));}\n'),
])
sub('DvorScenes.cpp', [
    (' TAutoConsoleVariable<float> ScPetCurl(TEXT("dvor.pet.curl"),.14f,', ' TAutoConsoleVariable<float> ScPetCurl(TEXT("dvor.pet.curl"),.07f,'),
    (' TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.35f,', ' TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.15f,'),
    (' TAutoConsoleVariable<float> ScPetLight(TEXT("dvor.pet.light"),2.4f,TEXT("Stroking: the soft light at the eyes (candelas; 0 = none)."));\n',
     ' TAutoConsoleVariable<float> ScPetLight(TEXT("dvor.pet.light"),2.4f,TEXT("Stroking: the soft light at the eyes (candelas; 0 = none)."));\n'
     ' TAutoConsoleVariable<float> ScPetArm(TEXT("dvor.pet.arm"),.7f,TEXT("Stroking: how much the hand continues the forearm instead of pointing away from the eyes (0..1)."));\n'
     ' TAutoConsoleVariable<int32> ScPetScratch(TEXT("dvor.pet.scratch"),3,TEXT("Stroking: every N-th time the hand stays behind the ear and scratches (0 = never)."));\n'),
    (' const float Phase=Since>0.f?FMath::Frac(Since/Period):0.f;\n'
     ' float Along,Lift;\n'
     ' if(Since<=0.f){Along=0.f;Lift=LiftMax*1.6f*(1.f-ScSm(SceneT/.6f));}            // the hand comes down for the first time\n'
     ' else if(Phase<.07f){Along=0.f;Lift=0.f;}\n'
     ' else if(Phase<.6f){Along=ScSm((Phase-.07f)/.53f);Lift=0.f;}\n'
     ' else{const float Back=(Phase-.6f)/.4f;Along=1.f-ScSm(Back);Lift=LiftMax*FMath::Sin(PI*Back);}\n',
     ' const float Phase=Since>0.f?FMath::Frac(Since/Period):0.f;\n'
     ' const int32 StrokeNo=Since>0.f?FMath::FloorToInt(Since/Period):-1,Every=ScPetScratch.GetValueOnGameThread();\n'
     ' // stage 37d: every third time the hand stays behind the ear and scratches; no two strokes are the same length\n'
     ' const bool bScratch=StrokeNo>=0&&Every>0&&(StrokeNo%Every)==Every-1;\n'
     ' const float Far=StrokeNo>=0?.8f+.2f*FMath::Frac(FMath::Sin(float(StrokeNo)*12.9898f)*43758.5453f):1.f;\n'
     ' float Along,Lift,Flex=0.f;\n'
     ' if(Since<=0.f){Along=0.f;Lift=LiftMax*1.6f*(1.f-ScSm(SceneT/.6f));}            // the hand comes down for the first time\n'
     ' else if(bScratch)\n'
     ' {\n'
     '  if(Phase<.14f){Along=.34f*ScSm(Phase/.14f);Lift=0.f;}\n'
     '  else if(Phase<.8f){const float Beat=(Phase-.14f)*Period*2.f*PI*4.2f;Along=.34f+.03f*FMath::Sin(Beat);Lift=0.f;Flex=.5f+.5f*FMath::Sin(Beat+1.2f);}\n'
     '  else{const float Back=(Phase-.8f)/.2f;Along=.34f*(1.f-ScSm(Back));Lift=LiftMax*.6f*FMath::Sin(PI*Back);}\n'
     '  if(Phase>=.14f&&Phase<.8f)++Scratches;\n'
     ' }\n'
     ' else if(Phase<.07f){Along=0.f;Lift=0.f;}\n'
     ' else if(Phase<.6f){Along=Far*ScSm((Phase-.07f)/.53f);Lift=0.f;}\n'
     ' else{const float Back=(Phase-.6f)/.4f;Along=Far*(1.f-ScSm(Back));Lift=LiftMax*FMath::Sin(PI*Back);}\n'),
    (' // the fingers: away from the hero over the fur, turned a little along the back; never back at him\n'
     ' FVector View=CamRot.GetForwardVector();View=(View-Out*(View|Out)).GetSafeNormal();\n'
     ' FVector Down=(Ahead-Behind);Down=(Down-Out*(Down|Out)).GetSafeNormal();\n'
     ' if((Down|View)<0.)Down=-Down;\n'
     ' const float Tilt=FMath::Clamp(ScPetTilt.GetValueOnGameThread(),0.f,1.f);\n'
     ' FVector Fingers=(View*double(1.f-Tilt)+Down*double(Tilt)).GetSafeNormal();if(Fingers.IsNearlyZero())Fingers=View;\n',
     ' // the fingers (stage 37d): the hand continues the forearm - a straight wrist, and from the side its whole length lies on\n'
     ' // the animal (pointing away from the eyes it was foreshortened into a fist); turned a little along the back\n'
     ' FVector View=CamRot.GetForwardVector();View=(View-Out*(View|Out)).GetSafeNormal();\n'
     ' FVector Arm=On-Shoulder;Arm=(Arm-Out*(Arm|Out)).GetSafeNormal();\n'
     ' const float ArmW=FMath::Clamp(ScPetArm.GetValueOnGameThread(),0.f,1.f);\n'
     ' FVector Base=(Arm*double(ArmW)+View*double(1.f-ArmW)).GetSafeNormal();if(Base.IsNearlyZero())Base=View;\n'
     ' FVector Down=(Ahead-Behind);Down=(Down-Out*(Down|Out)).GetSafeNormal();\n'
     ' if((Down|Base)<0.)Down=-Down;\n'
     ' const float Tilt=FMath::Clamp(ScPetTilt.GetValueOnGameThread(),0.f,1.f);\n'
     ' FVector Fingers=(Base*double(1.f-Tilt)+Down*double(Tilt)).GetSafeNormal();if(Fingers.IsNearlyZero())Fingers=Base;\n'),
    ('  const float Curl=ScPetCurl.GetValueOnGameThread()+(Lift>.5f?.06f:0.f);\n',
     '  // the fingers cup the head, lie flat along the back, work when they scratch\n'
     '  const float Curl=ScPetCurl.GetValueOnGameThread()+(Lift>.5f?.05f:0.f)+(bScratch?0.f:.1f*FMath::Clamp(1.f-Along/.25f,0.f,1.f))+.24f*Flex;\n'),
])
sub('DvorScenes.h', [
    (' float StrokeGap=0.f,StrokeFar=0.f;\n', ' float StrokeGap=0.f,StrokeFar=0.f;\n int32 Scratches=0;\n'),
])
sub('DvorAutoPilot.cpp', [
    ('else if(K==TEXT("s37c_path"))N=Beast&&Beast->HasStrokePath()?1:0;\n', 'else if(K==TEXT("s37c_path"))N=Beast&&Beast->HasStrokePath()?1:0;\n   else if(K==TEXT("s37c_scratches"))N=Sc?Sc->Scratches:-1;else if(K==TEXT("s37c_cig_way"))N=P->Hands?P->Hands->CigWay():-2;\n'),
])
sub('DvorHands.h', [
    ('\tFVector CigTipWorld() const;\n', '\tFVector CigTipWorld() const;\n\t/** Stage 37d, automation: +1 when the model\'s burning end looks away from the mouth end, -1 when it is the wrong way round, 0 without the model. */\n\tfloat CigWay() const;\n'),
])
sub('DvorHands.cpp', [
    ('void UDvorHandsComponent::CigFrame(FVector& Filter, FVector& Axis) const\n',
     'float UDvorHandsComponent::CigWay() const\n'
     '{\n'
     '\tif (!DetailedCig || !DetailedCig->IsVisible()) return 0.f;\n'
     '\tFVector Fl, Ax; CigFrame(Fl, Ax);\n'
     '\t// the model\'s +Z is its burning end; Ax runs from the tip to the mouth end\n'
     '\tconst FVector Up = DetailedCig->GetRelativeTransform().GetRotation().RotateVector(FVector::UpVector);\n'
     '\treturn (Up | Ax) < 0. ? 1.f : -1.f;\n'
     '}\n\n'
     'void UDvorHandsComponent::CigFrame(FVector& Filter, FVector& Axis) const\n'),
])
print('patch 37d done')
