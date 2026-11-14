# Stage 38, source patch (run once): a report camera that stands at a point of the world and looks at another point.
#   worldcam;EV;X;Y;Z;TX TY TZ [FOV]   (EV = exposure bias, optional; back to the hero's eyes with view_player)
# Needed for the lashings on the shins: from the hero's own eyes his knees hide them.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorAutoPilot.cpp', [
    (' if(X.Op==TEXT("handcam")){\n',
     ' if(X.Op==TEXT("worldcam")){\n'
     '  // stage 38 (report frames): a camera at a point of the world looking at another point. S = exposure bias (EV, optional),\n'
     '  // A, B, C = where it stands, X = "TX TY TZ [FOV]" = what it looks at\n'
     '  TArray<FString> T;X.X.ParseIntoArrayWS(T);\n'
     '  const FVector Pos(X.A,X.B,X.C);\n'
     '  const FVector At=T.Num()>2?FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2])):P->GetActorLocation();\n'
     '  auto* A=W->SpawnActor<ACameraActor>(Pos,(At-Pos).Rotation());\n'
     '  A->GetCameraComponent()->SetFieldOfView(T.Num()>3?FCString::Atof(*T[3]):60.f);A->GetCameraComponent()->bConstrainAspectRatio=false;\n'
     '  if(!X.S.IsEmpty()){auto& PS=A->GetCameraComponent()->PostProcessSettings;PS.bOverride_AutoExposureBias=true;PS.AutoExposureBias=FCString::Atof(*X.S);A->GetCameraComponent()->PostProcessBlendWeight=1.f;}\n'
     '  PC->SetViewTarget(A);NextWp();return;\n'
     ' }\n'
     ' if(X.Op==TEXT("handcam")){\n'),
])
