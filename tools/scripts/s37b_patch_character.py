# Stage 37b: wire the scenes (street door, computer, stroking), the animals in the focus and the footsteps by floor
# into the character. Run once: python s37b_patch_character.py
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub, SRC

# ---- scenes: the member "Desk" collided with the enum value of the same name
for name in ('DvorScenes.h', 'DvorScenes.cpp'):
    p = SRC + name
    s = open(p, encoding='utf-8').read()
    s = s.replace('TWeakObjectPtr<ADvorDesktop> Desk;', 'TWeakObjectPtr<ADvorDesktop> DeskActor;')
    s = s.replace('Desk.Get()', 'DeskActor.Get()').replace('Desk.IsValid()', 'DeskActor.IsValid()').replace('if(Pc&&Pc->Attach())Desk=Pc;', 'if(Pc&&Pc->Attach())DeskActor=Pc;')
    a = "  FVector To=Mid-Across*Side*double(FMath::Max(Ext.X,Ext.Y)>0.?(Ext.X<Ext.Y?Ext.X:Ext.Y)+Step2:Step2);To.Z=Here.Z;\n"
    if a in s:
        s = s.replace(a, "  FVector To=Mid-Across*Side*(FMath::Min(Ext.X,Ext.Y)+double(Step2));To.Z=Here.Z;\n")
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('scenes fixed')

# ---- story: a joy noted from outside (the computer, the animals)
NOTE = (" /** Stage 37b: a small joy found by one of the scenes (the computer, a cat, the dog). */\n"
        " void NoteJoy(const FString& Kind){if(!JoysSeen.Contains(Kind)){JoysSeen.Add(Kind);++JoysFound;}}\n")
_h = open(SRC + 'DvorPrologue.h', 'rb').read().decode('utf-8').replace('\r\n', '\n')
if _h.count(NOTE) > 1:      # an earlier, interrupted run added it more than once
    sub('DvorPrologue.h', [(NOTE * _h.count(NOTE), NOTE)])
elif _h.count(NOTE) == 0:
    sub('DvorPrologue.h', [(" int32 JoysFound=0,HiddenResidents=0,VisibleResidents=0;\n", " int32 JoysFound=0,HiddenResidents=0,VisibleResidents=0;\n" + NOTE)])

# ---- character header
sub('DvorCharacter.h', [
    ("class UDvorScreenFilter;\nclass UDvorOpening;\n", "class UDvorScreenFilter;\nclass UDvorOpening;\nclass UDvorScenes;\n"),
    (" /** The opening hands the standing hero back: control rotation = the last view of the sequence. */\n",
     " /** Stage 37b: short scenes that take the hero over - the street door as a way to another place, the computer,\n"
     "  *  stroking a cat or the dog (see DvorScenes.h). */\n"
     " UPROPERTY(VisibleAnywhere,Category=\"Dvor\") TObjectPtr<UDvorScenes> Scenes;\n"
     " /** The opening hands the standing hero back: control rotation = the last view of the sequence. */\n"),
    ("\tfriend class UDvorOpening;\n", "\tfriend class UDvorOpening;\n\tfriend class UDvorScenes;\n"),
    (" int32 StepsTaken=0,WindedCount=0;\n",
     " int32 StepsTaken=0,WindedCount=0;\n"
     " /** Stage 37b: the floor of the last step: 0 flat, 1 stairwell, 2 yard, 3 shop (the footstep recordings differ). */\n"
     " int32 LastStepFloor=-1;\n"),
])

# ---- character source
sub('DvorCharacter.cpp', [
    ('#include "DvorOpening.h"\n', '#include "DvorOpening.h"\n#include "DvorScenes.h"\n#include "DvorAnimal.h"\n'),
    (" Opening=CreateDefaultSubobject<UDvorOpening>(TEXT(\"Opening\"));\n",
     " Opening=CreateDefaultSubobject<UDvorOpening>(TEXT(\"Opening\"));\n Scenes=CreateDefaultSubobject<UDvorScenes>(TEXT(\"Scenes\"));\n"),
    # input guards
    ("void ADvorCharacter::Move(const FInputActionValue& V)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n",
     "void ADvorCharacter::Move(const FInputActionValue& V)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n"
     " if(Scenes&&Scenes->Owns())return;   // stage 37b: a scene holds the hero\n"),
    ("void ADvorCharacter::Look(const FInputActionValue& V)\n{\n if(Prologue&&Prologue->LookLocked())return;\n\tconst FVector2D In = V.Get<FVector2D>();\n",
     "void ADvorCharacter::Look(const FInputActionValue& V)\n{\n if(Prologue&&Prologue->LookLocked())return;\n\tconst FVector2D In = V.Get<FVector2D>();\n"
     " // stage 37b: at the computer and while stroking the mouse is read by the scene (as a turn of the control rotation)\n"
     " if(Scenes&&Scenes->Owns()){if(Scenes->ReadsLook()){AddControllerYawInput(In.X);AddControllerPitchInput(In.Y);}return;}\n"),
    ("void ADvorCharacter::JumpPressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n",
     "void ADvorCharacter::JumpPressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n if(Scenes&&Scenes->Owns())return;\n"),
    ("void ADvorCharacter::SmokePressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n",
     "void ADvorCharacter::SmokePressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n if(Scenes&&Scenes->Owns())return;\n"),
    ("void ADvorCharacter::BeerPressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n",
     "void ADvorCharacter::BeerPressed(const FInputActionValue&)\n{\n if(Prologue&&Prologue->MoveLocked())return;\n if(Scenes&&Scenes->Owns())return;\n"),
    (" if(MeleeKit&&(MeleeKit->IsArmed()||MeleeKit->IsFinishing()))return;\n StartKick();",
     " if(MeleeKit&&(MeleeKit->IsArmed()||MeleeKit->IsFinishing()))return;\n if(Scenes&&Scenes->Owns())return;\n StartKick();"),
    # E
    (" if(Opening&&Opening->Owns())return;   // stage 37: the awakening reads E itself (holds)\n",
     " if(Opening&&Opening->Owns())return;   // stage 37: the awakening reads E itself (holds)\n"
     " if(Scenes&&Scenes->Owns()){Scenes->OnInteract();return;}   // stage 37b: E inside a scene (get up from the computer)\n"),
    ("\tUpdateFocus(); // Validate the current view again on the input frame.\n",
     "\tUpdateFocus(); // Validate the current view again on the input frame.\n"
     " // Stage 37b: the street door (a way to another place), the computer, a cat or the dog\n"
     " if(Scenes&&Focused&&Scenes->TryBegin(Focused)){LastInteract=Scenes->LastResult;return;}\n"),
    # focus: animals
    ("\t\telse if (A && Prologue && Prologue->JoyIcon(A) >= 0) Focused = A;   // stage 37: small joys\n",
     "\t\telse if (ADvorAnimal* Beast = Cast<ADvorAnimal>(A)) { if (Beast->CanPet(GetActorLocation(), float(GetVelocity().Size2D()))) Focused = A; }   // stage 37b: lets itself be stroked\n"
     "\t\telse if (A && Prologue && Prologue->JoyIcon(A) >= 0) Focused = A;   // stage 37: small joys\n"),
    # prompt
    ("\telse if(Focused&&Prologue&&Prologue->JoyIcon(Focused)>=0){Prompt=TEXT(\"E\");Pic=Prologue->JoyIcon(Focused);}\n",
     "\telse if(Cast<ADvorAnimal>(Focused)){Prompt=TEXT(\"E\");Pic=DvorHud::Hand;}\n"
     "\telse if(Focused&&Prologue&&Prologue->JoyIcon(Focused)>=0){Prompt=TEXT(\"E\");Pic=Prologue->JoyIcon(Focused);}\n"),
    # the scene owns the frame
    ("\tif (bLying)\n\t{\n\t\tif (Controller)\n\t\t{\n\t\t\t// look while lying = control rotation relative to its value when we woke up, clamped\n",
     "\tif (Scenes)\n\t{\n"
     "\t\t// Stage 37b: a scene (the street door, the computer, stroking) owns the camera, the prompt and the keys\n"
     "\t\tScenes->TickAlways(DeltaSeconds);\n"
     "\t\tif (Scenes->Owns())\n\t\t{\n"
     "\t\t\tScenes->TickScene(DeltaSeconds);\n"
     "\t\t\tFocused = nullptr;\n"
     "\t\t\tPromptKey = Scenes->PromptKey; PromptIcon = Scenes->PromptIcon;\n"
     "\t\t\tPrompt = PromptKey >= 0 ? FString(TEXT(\"E\")) : FString();\n"
     "\t\t\treturn;\n\t\t}\n\t}\n"
     "\tif (bLying)\n\t{\n\t\tif (Controller)\n\t\t{\n\t\t\t// look while lying = control rotation relative to its value when we woke up, clamped\n"),
    # the body is not drawn while the view is away from the capsule
    ("  GetMesh()->SetVisibility(OpeningBody||(Active&&!(Prologue&&Prologue->HideBody())));\n",
     "  GetMesh()->SetVisibility(OpeningBody||(Active&&!(Prologue&&Prologue->HideBody())&&!(Scenes&&Scenes->HideBody())));\n"),
    # steps: four floors, five takes each
    (" // Stage 37: footsteps - four takes for floors (flat, stairwell, shop) and four for the yard\n"
     " for(const TCHAR* Kind:{TEXT(\"In\"),TEXT(\"Out\")})for(int32 I=1;I<=4;++I)StepSounds.Add(DvorAudio::Load(FString::Printf(TEXT(\"S37_Step%s%d\"),Kind,I)));\n",
     " // Stage 37b: footsteps cut from real recordings - five takes for each floor: the flat (linoleum), the stairwell\n"
     " // (concrete, with its echo), the yard (asphalt), the shop (tile)\n"
     " for(const TCHAR* Kind:{TEXT(\"In\"),TEXT(\"Stair\"),TEXT(\"Out\"),TEXT(\"Shop\")})for(int32 I=1;I<=5;++I)StepSounds.Add(DvorAudio::Load(FString::Printf(TEXT(\"S37_Step%s%d\"),Kind,I)));\n"),
    ("    const bool Indoor=Feet.Y<-4498.f||(Shopping&&Shopping->bInside);\n"
     "    if(StepSounds.Num()==8)if(USoundBase* StepSound=StepSounds[(Indoor?0:4)+FMath::RandRange(0,3)])\n"
     "     UGameplayStatics::PlaySoundAtLocation(this,StepSound,Feet,(Calm?.34f:.3f)*(StepSpeed>290.f?1.3f:1.f),FMath::FRandRange(.94f,1.06f));\n",
     "    // which floor: the shop is tile; inside the house the flat is its own level (linoleum), the rest is the concrete stairwell\n"
     "    int32 Floor=2;\n"
     "    if(Shopping&&Shopping->bInside)Floor=3;\n"
     "    else if(Feet.Y<-4498.f)\n"
     "    {\n"
     "     Floor=1;\n"
     "     FHitResult Under;FCollisionQueryParams StepQuery(SCENE_QUERY_STAT(DvorStep),false,this);\n"
     "     if(GetWorld()->LineTraceSingleByChannel(Under,Feet+FVector(0.f,0.f,30.f),Feet-FVector(0.f,0.f,60.f),ECC_Visibility,StepQuery))\n"
     "      if(const AActor* Ground=Under.GetActor())if(const ULevel* GroundLevel=Ground->GetLevel())if(GroundLevel->GetOutermost()->GetName().Contains(TEXT(\"L_Flat\")))Floor=0;\n"
     "    }\n"
     "    LastStepFloor=Floor;\n"
     "    if(StepSounds.Num()==20)if(USoundBase* StepSound=StepSounds[Floor*5+FMath::RandRange(0,4)])\n"
     "    {\n"
     "     static const float FloorGain[4]={.55f,.6f,.42f,.5f};\n"
     "     UGameplayStatics::PlaySoundAtLocation(this,StepSound,Feet,FloorGain[Floor]*(Calm?1.f:.9f)*(StepSpeed>290.f?1.25f:1.f),FMath::FRandRange(.95f,1.05f));\n"
     "    }\n"),
])
print('character patched')
