# Stage 38b, source patch (run once): the syringe after the first close frames - lower in the paw (the barrel between the
# toe pads, not above them), 1.4 times bigger (a life-size one is a toothpick in a fursuit paw), and the needle goes to the
# side of the neck that is nearer the doctor.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorPrologue.cpp', [
    (' static TAutoConsoleVariable<float> CvSyrAlong(TEXT("dvor.syringe.along"),21.f,',
     ' static TAutoConsoleVariable<float> CvSyrAlong(TEXT("dvor.syringe.along"),18.f,'),
    (' static TAutoConsoleVariable<float> CvSyrOut(TEXT("dvor.syringe.out"),6.5f,',
     ' static TAutoConsoleVariable<float> CvSyrOut(TEXT("dvor.syringe.out"),7.f,'),
    (' static TAutoConsoleVariable<float> CvSyrStand(',
     ' constexpr float SyrScale=1.4f;      // the syringe is a big one: in a fursuit paw a life-size one is a toothpick\n'
     ' static TAutoConsoleVariable<float> CvSyrStand('),
    ('    RH=FMath::Lerp(RH,Neck+Side*4.f-NeedleLine*(CvSyrAlong.GetValueOnGameThread()+7.f)+Up*CvSyrOut.GetValueOnGameThread(),N);\n',
     '    // (to the side of the neck that is nearer the doctor: the paw does not cross the tied man\'s face)\n'
     '    RH=FMath::Lerp(RH,Neck-Side*5.f-NeedleLine*(CvSyrAlong.GetValueOnGameThread()+8.f*SyrScale-1.f)+Up*CvSyrOut.GetValueOnGameThread(),N);\n'),
    ('    const FVector Tip=At+AxR*8.f;\n',
     '    const FVector Tip=At+AxR*(8.f*SyrScale);\n'),
    (' if(Syringe.IsValid())Syringe->Tags.Add(TEXT("DvorCaptiveSyringe"));\n',
     ' if(Syringe.IsValid()){Syringe->Tags.Add(TEXT("DvorCaptiveSyringe"));Syringe->SetActorScale3D(FVector(SyrScale));}\n'),
])
