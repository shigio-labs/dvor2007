# Stage 38, source patch (run once): DvorPrologue.h - the tied hero (rig, ropes), the rewritten talk of the captors.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorPrologue.h', [
    ('class ADvorEnemy;\n',
     'class ADvorEnemy;\nclass UDvorCaptiveRig;\n'),
    (' bool HideBody() const;\n',
     ' bool HideBody() const;\n'
     ' /** Stage 38: the tied hero sees his own body on the chair - the story places it (not the character\'s body view). */\n'
     ' bool OwnsBody() const;\n'
     ' UPROPERTY(Transient) TObjectPtr<UDvorCaptiveRig> Rig;\n'
     ' /** Stage 38, the talk in captivity: lines said so far in this run of the scene, lines of the whole script, the scene\n'
     '  *  time the doctor started toward the hero with the needle (-1 before that). */\n'
     ' int32 LinesShown=0,ScriptLines=0;\n'
     ' float NeedleAt=-1.f;\n'
     ' bool IsNeedle() const { return NeedleAt>=0.f; }\n'
     ' /** Degrees between the front of the chair and the way to the middle of the captors (0 = the chair faces them). */\n'
     ' float ChairFacingError=0.f;\n'
     ' float GetChairYaw() const { return ChairYaw; }\n'),
    (' FVector ChairSpot=FVector(600,-4700,680);float ChairFacing=-90.f;\n',
     ' FVector ChairSpot=FVector(600,-4700,680);float ChairFacing=-90.f;\n'
     ' // stage 38: the chair stands the way the tied man looks (it used to stand sideways); the doctor acts on his own clock\n'
     ' float ChairYaw=180.f,RaccoonT=0.f,NextLineAt=0.f,InjectAt=0.f,SheetAt=-1.f,TalkW[4]={0.f,0.f,0.f,0.f};\n'
     ' bool bPrep=false,bRockEver=false;\n'
     ' TWeakObjectPtr<AActor> Sheet;\n'
     ' void PlaceChair();\n'
     ' void UpdateRig(float Dt,bool bCamera,float Strain);\n'
     ' void CreateSheet();\n'),
])
