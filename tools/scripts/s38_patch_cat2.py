# Stage 38, source patch (run once): the autotest can see where the cat's consent form is and look at a point of the world.
#   expect s38_sheet_cm   - how far the sheet is from the hero's eyes (-1: there is no sheet)
#   expect s38_sheet_off  - the angle between the way the tied man faces and the way to the sheet, degrees
#   op     look_at;;X;Y;Z - turn the look to a point of the world
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorPrologue.h', [
    (' float GetChairYaw() const { return ChairYaw; }\n',
     ' float GetChairYaw() const { return ChairYaw; }\n'
     ' // stage 38 (autotest): where the consent form the cat holds out is\n'
     ' bool SheetPoint(FVector& Out) const { if(!Sheet.IsValid())return false; Out=Sheet->GetActorLocation(); return true; }\n'
     ' float GetChairFacing() const { return ChairFacing; }\n'),
])
sub('DvorAutoPilot.cpp', [
    ('   else if(K==TEXT("s38_pitch"))N=FRotator::NormalizeAxis(P->Camera->GetComponentRotation().Pitch);\n',
     '   else if(K==TEXT("s38_pitch"))N=FRotator::NormalizeAxis(P->Camera->GetComponentRotation().Pitch);\n'
     '   else if(K==TEXT("s38_sheet_cm")||K==TEXT("s38_sheet_off"))\n'
     '   {\n'
     '    FVector At;\n'
     '    if(S&&S->SheetPoint(At))\n'
     '    {\n'
     '     const FVector To=At-P->Camera->GetComponentLocation();\n'
     '     if(K==TEXT("s38_sheet_cm"))N=To.Size();\n'
     '     else N=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(To.GetSafeNormal()|FRotator(0,S->GetChairFacing(),0).Vector()),-1.f,1.f)));\n'
     '    }\n'
     '   }\n'),
    ('\tif (X.Op == TEXT("look")) { PC->SetControlRotation(FRotator(X.B, X.A, 0.f)); NextWp(); return; }\n\tif (X.Op == TEXT("wait_stand"))\n',
     '\tif (X.Op == TEXT("look")) { PC->SetControlRotation(FRotator(X.B, X.A, 0.f)); NextWp(); return; }\n'
     '\t// stage 38: turn the look to a point of the world (A, B, C = X, Y, Z)\n'
     '\tif (X.Op == TEXT("look_at")) { PC->SetControlRotation((FVector(X.A, X.B, X.C) - P->Camera->GetComponentLocation()).Rotation()); NextWp(); return; }\n'
     '\tif (X.Op == TEXT("wait_stand"))\n'),
])
