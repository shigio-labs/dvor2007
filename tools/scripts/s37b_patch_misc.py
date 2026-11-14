# Stage 37b: the shop door (pawn search, no handles, not an E target), sounds of a room, automation ops and checks.
# Run once: python s37b_patch_misc.py
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

# ---- the sliding door: find walkers with the actor iterator; an automatic door has no handles
sub('DvorShop.cpp', [
    ('#include "UObject/ConstructorHelpers.h"\n', '#include "UObject/ConstructorHelpers.h"\n#include "EngineUtils.h"\n#include "GameFramework/Pawn.h"\n'),
    (" for(FConstPawnIterator It=GetWorld()->GetPawnIterator();It&&!Near;++It)if(const APawn* Walker=It->Get())\n"
     " {\n",
     " for(TActorIterator<APawn> It(GetWorld());It&&!Near;++It)\n"
     " {\n"
     "  const APawn* Walker=*It;\n"),
    (" Handle->SetVisibility(false);Leaf->SetCanEverAffectNavigation(false);\n",
     " Handle->SetVisibility(false);Leaf->SetCanEverAffectNavigation(false);\n"
     " // stage 37b: a sliding leaf has no pull handles\n"
     " if(bAutomatic)for(int32 I=5;I<Frame.Num();++I)Frame[I]->SetVisibility(false);\n"),
])

# ---- the character: an automatic door is not something E works on
sub('DvorCharacter.cpp', [
    ("\t\tif (Cast<ADvorDoor>(A) || Cast<ADvorSwitch>(A) || Cast<ADvorSeat>(A) || Cast<ADvorDrivableCar>(A) || Cast<ADvorShopItem>(A) || Cast<ADvorShopTill>(A)) Focused = A;\n",
     "\t\tconst ADvorShopDoor* Sliding = Cast<ADvorShopDoor>(A);\n"
     "\t\tif (Sliding && Sliding->bAutomatic) {}   // stage 37b: the shop doors open by themselves\n"
     "\t\telse if (Cast<ADvorDoor>(A) || Cast<ADvorSwitch>(A) || Cast<ADvorSeat>(A) || Cast<ADvorDrivableCar>(A) || Cast<ADvorShopItem>(A) || Cast<ADvorShopTill>(A)) Focused = A;\n"),
])

# ---- yard life: a sound that belongs to a room (the shop): never muffled as "outdoors", not a human sound
sub('DvorYardLife.cpp', [
    (" V.bOutdoor=Window||V.At.Y>YlHouseWallY;\n",
     " // stage 37b: Room=1 - a sound of a room away from the house (fridges and lamps of the shop): it is short-ranged and never\n"
     " // treated as a yard sound heard through a wall\n"
     " const bool Room=YlNum(Point,TEXT(\"Room\"),0.f)>0.f;\n"
     " V.bOutdoor=!Room&&(Window||V.At.Y>YlHouseWallY);\n"),
])

# ---- automation
sub('DvorAutoPilot.cpp', [
    ('#include "DvorOpening.h"\n', '#include "DvorOpening.h"\n#include "DvorScenes.h"\n#include "DvorDesktop.h"\n#include "DvorAnimal.h"\n'),
    ("\tif(X.Op==TEXT(\"s37_reset\")){ADvorHUD::MinSplatCenter=10.f;if(P->MeleeKit)P->MeleeKit->SplatMaxAge=0.f;NextWp();return;}\n",
     "\tif(X.Op==TEXT(\"s37_reset\")){ADvorHUD::MinSplatCenter=10.f;if(P->MeleeKit)P->MeleeKit->SplatMaxAge=0.f;NextWp();return;}\n"
     "\t// stage 37b: the computer - click a named thing on its screen (S), type an answer (A = key presses), press Enter\n"
     "\tif(X.Op==TEXT(\"desk_click\")){ADvorDesktop* Pc=P->Scenes?P->Scenes->DeskActor.Get():nullptr;const bool Done=Pc&&Pc->ClickSpot(X.S);HRecord(Id+TEXT(\"desk_click_\")+X.S,Done,Done?TEXT(\"clicked\"):TEXT(\"no such thing on the screen\"));NextWp();return;}\n"
     "\tif(X.Op==TEXT(\"desk_type\")){ADvorDesktop* Pc=P->Scenes?P->Scenes->DeskActor.Get():nullptr;\n"
     "\t // one key press every 0.07 s until the answer is whole, then Enter\n"
     "\t if(!Pc||StepT>20.f){HRecord(Id+TEXT(\"desk_type\"),false,TEXT(\"no answer was asked for\"));NextWp();return;}\n"
     "\t if(Pc->WantsEnter()){P->DvorTestKey(TEXT(\"Enter\"),true);P->DvorTestKey(TEXT(\"Enter\"),false);HRecord(Id+TEXT(\"desk_type\"),true,FString::Printf(TEXT(\"keys=%d replies=%d\"),Pc->KeysTyped,Pc->Replies+1));NextWp();return;}\n"
     "\t if(Pc->WantsKeys()&&StepT-Num.FindRef(TEXT(\"desk_key_at\"))>.07f){static const TCHAR* const Letters[]={TEXT(\"A\"),TEXT(\"S\"),TEXT(\"D\"),TEXT(\"F\"),TEXT(\"J\"),TEXT(\"K\"),TEXT(\"L\"),TEXT(\"E\")};\n"
     "\t  const FName Letter(Letters[Step%8]);P->DvorTestKey(Letter,true);P->DvorTestKey(Letter,false);++Step;Num.Add(TEXT(\"desk_key_at\"),StepT);}\n"
     "\t return;}\n"
     "\t// stage 37b: wait until no scene holds the hero (C = timeout, s)\n"
     "\tif(X.Op==TEXT(\"wait_scene\")){const bool Free=!P->Scenes||!P->Scenes->Owns();if(Free||StepT>(X.C>0?X.C:15.f)){HRecord(Id+TEXT(\"wait_scene_\")+X.S,Free,FString::Printf(TEXT(\"waited=%.2f\"),StepT));NextWp();}return;}\n"),
    ("\t\telse if(K.StartsWith(TEXT(\"s37_\"))){\n",
     "\t\telse if(K.StartsWith(TEXT(\"s37b_\"))){\n"
     "   // stage 37b: the scenes (street door, computer, stroking), the living animals, the sliding doors of the shop\n"
     "   float N=-1.f;const UDvorScenes* Sc=P->Scenes.Get();ADvorDesktop* Pc=Sc?Sc->DeskActor.Get():nullptr;auto* S=P->Prologue.Get();ADvorYardLife* Yard=S?S->YardLife.Get():nullptr;\n"
     "   ADvorAnimal* Beast=Yard&&!X.X.IsEmpty()?Yard->FindAnimal(X.X):nullptr;\n"
     "   if(K==TEXT(\"s37b_scene\"))N=Sc?Sc->Scene:-1;else if(K==TEXT(\"s37b_transits\"))N=Sc?Sc->Transits:-1;else if(K==TEXT(\"s37b_fade\"))N=Sc?Sc->Fade:-1;\n"
     "   else if(K==TEXT(\"s37b_spinner\"))N=Sc&&Sc->bSpinner?1:0;else if(K==TEXT(\"s37b_transit_move\"))N=Sc?Sc->LastTransitMove:-1;\n"
     "   else if(K==TEXT(\"s37b_desk_ready\"))N=Pc&&Pc->IsReady()?1:0;else if(K==TEXT(\"s37b_desk_sessions\"))N=Sc?Sc->DeskSessions:-1;else if(K==TEXT(\"s37b_desk_used\"))N=Pc&&Pc->IsUsed()?1:0;\n"
     "   else if(K==TEXT(\"s37b_mail_open\"))N=Pc&&Pc->bMailOpen?1:0;else if(K==TEXT(\"s37b_unread\"))N=Pc?Pc->Unread:-1;else if(K==TEXT(\"s37b_satoshi_read\"))N=Pc&&Pc->bSatoshiRead?1:0;\n"
     "   else if(K==TEXT(\"s37b_satoshi_deleted\"))N=Pc&&Pc->bSatoshiDeleted?1:0;else if(K==TEXT(\"s37b_chat_open\"))N=Pc&&Pc->bChatOpen?1:0;else if(K==TEXT(\"s37b_chat_done\"))N=Pc&&Pc->bChatDone?1:0;\n"
     "   else if(K==TEXT(\"s37b_chat_lines\"))N=Pc?Pc->ChatShown:-1;else if(K==TEXT(\"s37b_replies\"))N=Pc?Pc->Replies:-1;else if(K==TEXT(\"s37b_keys\"))N=Pc?Pc->KeysTyped:-1;\n"
     "   else if(K==TEXT(\"s37b_icq\"))N=Pc?Pc->IcqRings:-1;else if(K==TEXT(\"s37b_remarks\"))N=Pc?Pc->Remarks:-1;else if(K==TEXT(\"s37b_draws\"))N=Pc?Pc->Draws:-1;else if(K==TEXT(\"s37b_clicks\"))N=Pc?Pc->Clicks:-1;\n"
     "   else if(K==TEXT(\"s37b_wants_keys\"))N=Pc&&Pc->WantsKeys()?1:0;\n"
     "   else if(K==TEXT(\"s37b_pets\"))N=Yard?Yard->Pets:-1;else if(K==TEXT(\"s37b_pets_done\"))N=Sc?Sc->PetsDone:-1;else if(K==TEXT(\"s37b_pet_seconds\"))N=Sc?Sc->PetSeconds:-1;\n"
     "   else if(K==TEXT(\"s37b_cats\"))N=Yard?Yard->CountCats():-1;else if(K==TEXT(\"s37b_dogs\"))N=Yard?Yard->CountDogs():-1;else if(K==TEXT(\"s37b_cat_walked\"))N=Yard?Yard->CatWalked:-1;\n"
     "   else if(K==TEXT(\"s37b_leg_turn\"))N=Yard?Yard->CatLegTurn:-1;else if(K==TEXT(\"s37b_look\"))N=Yard?Yard->AnimalLook:-1;\n"
     "   else if(K==TEXT(\"s37b_can_pet\"))N=Beast&&Beast->CanPet(P->GetActorLocation(),float(P->GetVelocity().Size2D()))?1:0;else if(K==TEXT(\"s37b_friend\"))N=Beast&&Beast->bFriend?1:0;\n"
     "   else if(K==TEXT(\"s37b_petting\"))N=Beast&&Beast->bPetting?1:0;else if(K==TEXT(\"s37b_mode\"))N=Beast?Beast->Mode:-1;else if(K==TEXT(\"s37b_barks\"))N=Beast?Beast->Barks:-1;\n"
     "   else if(K==TEXT(\"s37b_beast_dist\"))N=Beast?float(FVector::Dist2D(Beast->GetActorLocation(),P->GetActorLocation())):-1;\n"
     "   else if(K==TEXT(\"s37b_step_floor\"))N=P->LastStepFloor;\n"
     "   else if(K==TEXT(\"s37b_shop_door\")){N=0;for(TActorIterator<ADvorShopDoor> It(W);It;++It)N=FMath::Max(N,It->GetSlide());}\n"
     "   else if(K==TEXT(\"s37b_shop_cycles\")){N=0;for(TActorIterator<ADvorShopDoor> It(W);It;++It)N+=It->Cycles;}\n"
     "   else if(K==TEXT(\"s37b_shop_actors\")){N=0;const FName Tag(*X.X);for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(Tag)&&!It->IsHidden())++N;}\n"
     "   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT(\"%s=%.3f expected %.3f..%.3f\"),*K,N,X.A,X.B);\n"
     "  }\n"
     "\t\telse if(K.StartsWith(TEXT(\"s37_\"))){\n"),
    ("   else if(K==TEXT(\"s37_cats\"))N=Yard?Yard->CountVisible(TEXT(\"S37Cat\")):-1;",
     "   else if(K==TEXT(\"s37_cats\"))N=Yard?Yard->CountCats():-1;"),
])
print('misc patched')
