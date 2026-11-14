# Stage 38, source patch (run once): the stake scene is wired into the story, the melee kit and the character.
import os, sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
if os.path.exists(SRC + 'DvorStake.h.wip'):
    os.replace(SRC + 'DvorStake.h.wip', SRC + 'DvorStake.h')

sub('DvorMeleeKit.h', [
    (' void TakeAll();\n',
     ' void TakeAll();\n'
     ' /** Stage 38: a weapon is gone for good (the chair leg left in a head). The hand is empty until another is equipped. */\n'
     ' void Lose(EDvorKitWeapon W);\n'),
])
sub('DvorMeleeKit.cpp', [
    ('void UDvorMeleeKit::SetCinematicGrip(const FVector& Location,const FRotator& Rotation)\n',
     'void UDvorMeleeKit::Lose(EDvorKitWeapon W)\n'
     '{\n'
     ' if(W==EDvorKitWeapon::ChairLeg)bHasLeg=false;\n'
     ' if(W==EDvorKitWeapon::Knife)bHasKnife=false;\n'
     ' if(Weapon==W){Weapon=EDvorKitWeapon::None;MoveT=-1.f;MoveId=-1;bCharging=false;Buffered=-1;bPrevTip=false;}\n'
     ' if(LegMesh)LegMesh->SetVisibility(Weapon==EDvorKitWeapon::ChairLeg);\n'
     ' if(KnifeMesh)KnifeMesh->SetVisibility(Weapon==EDvorKitWeapon::Knife);\n'
     ' Shown=Weapon;LastEvent=TEXT("lost");\n'
     '}\n'
     'void UDvorMeleeKit::SetCinematicGrip(const FVector& Location,const FRotator& Rotation)\n'),
])
sub('DvorPrologue.h', [
    ('class UDvorCaptiveRig;\n',
     'class UDvorCaptiveRig;\nclass UDvorStake;\n'),
    (' int32 LinesShown=0,ScriptLines=0;\n',
     ' int32 LinesShown=0,ScriptLines=0;\n'
     ' /** Stage 38 «Осиновый кол»: the scene on the stairs between the cleared flat and the way down (see DvorStake.h). */\n'
     ' UPROPERTY(Transient) TObjectPtr<UDvorStake> Stake;\n'
     ' bool StakeOwns() const;\n'
     ' /** The prompt of the scene for the character (pictures). */\n'
     ' void StakePrompt(int32& Key,int32& Icon,float& Ring) const;\n'),
    (' void CreateSheet();\n',
     ' void CreateSheet();\n'
     ' void TickStakeScene(float Dt);\n'
     ' bool bStakeDone=false;\n'),
])
