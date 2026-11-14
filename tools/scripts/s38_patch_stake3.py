# Stage 38, source patch (run once): the stake scene, second look.
#  - the point goes into the skull (a hare's "head_end" bone is the tip of its ears);
#  - the end of the flight follows the head while it moves (the furry sways over its notice);
#  - both hands hold the shaft (the left one used to lie on the butt and read as hovering);
#  - the blow is framed a little higher: the head is in the lower third of the picture.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.cpp', [
    (' // a little under the crown: where the point of the stake goes in\n'
     ' return E->BoneWorld(TEXT("head_end"),78.f)-FVector(0.f,0.f,7.f);\n',
     ' // inside the skull, where the point of the stake goes in: up the head from the joint of the neck, but never as far as\n'
     ' // the end bone (on a hare that is the tip of the ears)\n'
     ' const FVector Base=E->BoneWorld(TEXT("Head"),70.f),Top=E->BoneWorld(TEXT("head_end"),90.f);\n'
     ' const float Len=float(FVector::Dist(Base,Top));\n'
     ' return Base+(Len>1.f?(Top-Base)/Len:FVector::UpVector)*FMath::Clamp(Len-5.f,6.f,19.f);\n'),
    (' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(31.f,6.f,31.f),GripHit(40.f,3.f,4.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-38.f,-4.f,0.f),RotHit(-62.f,0.f,0.f);\n',
     ' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(33.f,6.f,33.f),GripHit(44.f,3.f,10.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-36.f,-4.f,0.f),RotHit(-58.f,0.f,0.f);\n'),
    # two hands on the shaft
    (' else if(LeftOnButt>.01f)\n'
     ' {\n'
     '  const FVector Axis=PivotCam.RotateVector(FVector(1,0,0));            // along the leg toward its point\n'
     '  FVector Fing=FVector(.25f,1.f,.15f);Fing=(Fing-Axis*(Fing|Axis)).GetSafeNormal();\n'
     '  const FVector Butt=GripCam+Axis*LegButt;\n'
     '  const FVector OnButt=Butt-Fing*8.5f-Axis*2.2f;\n'
     '  LH=FMath::Lerp(LH,OnButt,LeftOnButt);\n'
     '  LQ=FQuat::Slerp(LQ,UDvorHandsComponent::StoryQuat(false,Fing,Axis),LeftOnButt);LCurl=FMath::Lerp(LCurl,.42f,LeftOnButt);\n'
     ' }\n',
     ' else if(LeftOnButt>.01f)\n'
     ' {\n'
     '  // both hands on the shaft, the left above the right, wrapped round it from the other side (the same frame turns a\n'
     '  // left palm the other way)\n'
     '  const FVector Axis=PivotCam.RotateVector(FVector(1,0,0));            // along the leg toward its point\n'
     '  const FVector OnShaft=GripCam-Axis*7.6f+HandQ.RotateVector(FVector(-1.f,-2.6f,-1.6f));\n'
     '  LH=FMath::Lerp(LH,OnShaft,LeftOnButt);\n'
     '  LQ=FQuat::Slerp(LQ,HandQ,LeftOnButt);LCurl=FMath::Lerp(LCurl,1.16f,LeftOnButt);\n'
     ' }\n'),
    # the end of the flight follows the head
    ('  FlightSeconds+=Dt;\n'
     '  const float T=FMath::Min(PhaseT,FlyLen),U=T/FlyLen;\n',
     '  FlightSeconds+=Dt;\n'
     '  const float T=FMath::Min(PhaseT,FlyLen),U=T/FlyLen;\n'
     '  // the head sways over the notice: the end of the flight goes with it\n'
     '  ImpactEye=Head-FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion().RotateVector(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));\n'),
])
