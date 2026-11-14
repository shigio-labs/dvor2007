# Stage 37b: the HUD of the scenes (black + loading mark of the street door, prompts at the computer and while stroking),
# the automatic sliding doors of the shop, the automation ops. Run once: python s37b_patch_hud_shop.py
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub, SRC

# ---------------------------------------------------------------- HUD
sub('DvorHUD.cpp', [
    ('#include "DvorOpening.h"\n', '#include "DvorOpening.h"\n#include "DvorScenes.h"\n'),
    ("\tif(Peace&&Story->Black>=.999f){\n",
     " // stage 37b: the street door of the stairwell - black with the loading mark, as a change of location\n"
     " const UDvorScenes* Scn=P->Scenes.Get();\n"
     " if(Scn&&Scn->Fade>=.999f)\n"
     " {\n"
     "  DrawRect(FLinearColor::Black,0,0,SW,SH);\n"
     "  if(Scn->bSpinner){const float Turn=FMath::Fmod(GetWorld()->GetRealTimeSeconds()*300.f,360.f);Arc(SW-72.f*U,SH-66.f*U,17.f*U,4.5f*U,Turn,Turn+250.f,FLinearColor(.62f,.62f,.58f,.9f));}\n"
     "  return;\n"
     " }\n"
     "\tif(Peace&&Story->Black>=.999f){\n"),
    (" if(!(Story&&Story->InCaptivity())&&(P->PromptKey>=0||P->PromptIcon>=0))\n"
     "  KeyPrompt(SW*.5f,SH*(Waking?.68f:.61f),56.f*U*(1.f+.03f*FMath::Sin(Tm*4.2f)),P->PromptKey,P->PromptIcon,P->PromptRing,FLinearColor(1.f,.76f,.32f,1.f),1.f);\n",
     " if(Scn&&Scn->Scene==UDvorScenes::Desk)\n"
     " {\n"
     "  // at the computer the screen is the picture: the hints sit in the corners (what the hand does now; how to get up)\n"
     "  if(P->PromptKey>=0)KeyPrompt(SW-118.f*U,SH-84.f*U,50.f*U*(1.f+.03f*FMath::Sin(Tm*4.2f)),P->PromptKey,-1,-1.f,FLinearColor::White,.92f);\n"
     "  if(Scn->CornerKey>=0)KeyPrompt(96.f*U,SH-84.f*U,44.f*U,Scn->CornerKey,Scn->CornerIcon,-1.f,FLinearColor::White,.8f);\n"
     " }\n"
     " else if(Scn&&Scn->Scene==UDvorScenes::Pet)\n"
     " {\n"
     "  if(P->PromptKey>=0)KeyPrompt(SW*.5f,SH*.86f,48.f*U,P->PromptKey,P->PromptIcon,-1.f,FLinearColor::White,.8f);\n"
     " }\n"
     " else if(!(Story&&Story->InCaptivity())&&(P->PromptKey>=0||P->PromptIcon>=0))\n"
     "  KeyPrompt(SW*.5f,SH*(Waking?.68f:.61f),56.f*U*(1.f+.03f*FMath::Sin(Tm*4.2f)),P->PromptKey,P->PromptIcon,P->PromptRing,FLinearColor(1.f,.76f,.32f,1.f),1.f);\n"),
    (" if(Story&&Story->Black>0)DrawRect(FLinearColor(0,0,0,Story->Black),0,0,SW,SH);\n",
     " if(Story&&Story->Black>0)DrawRect(FLinearColor(0,0,0,Story->Black),0,0,SW,SH);\n"
     " if(Scn&&Scn->Fade>0.f)DrawRect(FLinearColor(0,0,0,Scn->Fade),0,0,SW,SH);\n"),
])

# ---------------------------------------------------------------- the shop: automatic sliding doors
sub('DvorShop.h', [
    ("/** Aluminium frame follows the glass leaf and existing door interaction. */\n"
     "UCLASS()\n"
     "class DVOR2007_API ADvorShopDoor : public ADvorDoor\n"
     "{\n"
     " GENERATED_BODY()\n"
     "public:\n"
     " ADvorShopDoor();\n"
     " virtual void OnConstruction(const FTransform& T) override;\n"
     " UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Frame;\n"
     "};",
     "/** Aluminium frame follows the glass leaf.\n"
     " *  Stage 37b: the entrance of the supermarket is a pair of automatic sliding doors. A leaf does not turn on its hinge any\n"
     " *  more - it slides along the wall, away from the middle of the doorway, when somebody stands within reach on either\n"
     " *  side, and closes a moment after they are gone. E does nothing on it (it is not an interaction target). */\n"
     "UCLASS()\n"
     "class DVOR2007_API ADvorShopDoor : public ADvorDoor\n"
     "{\n"
     " GENERATED_BODY()\n"
     "public:\n"
     " ADvorShopDoor();\n"
     " virtual void OnConstruction(const FTransform& T) override;\n"
     " virtual void Tick(float Dt) override;\n"
     " UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Frame;\n"
     " /** How far a leaf travels (cm), how close a visitor must be to the middle of the doorway, how long it waits before closing. */\n"
     " UPROPERTY(EditAnywhere,Category=\"Dvor\") float SlideTravel=150.f;\n"
     " UPROPERTY(EditAnywhere,Category=\"Dvor\") float SenseRadius=260.f;\n"
     " UPROPERTY(EditAnywhere,Category=\"Dvor\") float HoldOpen=1.3f;\n"
     " UPROPERTY(EditAnywhere,Category=\"Dvor\") bool bAutomatic=true;\n"
     " float GetSlide() const { return Slide; }\n"
     " int32 Cycles=0;\n"
     "private:\n"
     " float Slide=0.f,OpenFor=0.f,Speed=0.f;\n"
     " bool bWanted=false,bSounded=false;\n"
     "};"),
])
sub('DvorShop.cpp', [
    ("void ADvorShopDoor::OnConstruction(const FTransform& T)\n",
     "void ADvorShopDoor::Tick(float Dt)\n"
     "{\n"
     " if(!bAutomatic){Super::Tick(Dt);return;}\n"
     " AActor::Tick(Dt);\n"
     " // the sensor over the doorway: anybody near the free end of the leaf (the middle of the pair) on either side\n"
     " const FVector Free=GetActorTransform().TransformPosition(FVector(0.f,LeafSize.Y,0.f));\n"
     " bool Near=false;\n"
     " for(FConstPawnIterator It=GetWorld()->GetPawnIterator();It&&!Near;++It)if(const APawn* Walker=It->Get())\n"
     " {\n"
     "  const FVector At=Walker->GetActorLocation();\n"
     "  Near=!Walker->IsHidden()&&FVector::Dist2D(At,Free)<SenseRadius&&FMath::Abs(float(At.Z-Free.Z))<260.f;\n"
     " }\n"
     " if(Near)OpenFor=HoldOpen;else OpenFor=FMath::Max(0.f,OpenFor-Dt);\n"
     " const bool Want=OpenFor>0.f;\n"
     " if(Want!=bWanted)\n"
     " {\n"
     "  bWanted=Want;if(Want)++Cycles;\n"
     "  if(USoundBase* Motor=LoadObject<USoundBase>(nullptr,Want?TEXT(\"/Game/Dvor2007/Audio/S37/S37_ShopDoorOpen.S37_ShopDoorOpen\"):TEXT(\"/Game/Dvor2007/Audio/S37/S37_ShopDoorClose.S37_ShopDoorClose\")))\n"
     "   UGameplayStatics::PlaySoundAtLocation(this,Motor,Free+FVector(0.f,0.f,200.f),.5f,FMath::FRandRange(.97f,1.03f));\n"
     " }\n"
     " // a motor: it gathers speed, slows before the stop\n"
     " const float Target=Want?SlideTravel:0.f,Left=Target-Slide;\n"
     " const float Top=FMath::Min(210.f,FMath::Abs(Left)*5.f+18.f);\n"
     " Speed=FMath::FInterpTo(Speed,FMath::Sign(Left)*Top,Dt,9.f);\n"
     " if(FMath::Abs(Left)<.3f){Slide=Target;Speed=0.f;}\n"
     " else Slide=FMath::Clamp(Slide+Speed*Dt,0.f,SlideTravel);\n"
     " // towards its own hinge side: the two leaves part in the middle\n"
     " Hinge->SetRelativeLocation(FVector(0.f,-Slide,0.f));\n"
     " bOpen=Slide>SlideTravel*.5f;Current=0.f;\n"
     "}\n"
     "void ADvorShopDoor::OnConstruction(const FTransform& T)\n"),
])
print('hud + shop patched')
