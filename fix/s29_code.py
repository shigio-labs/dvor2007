from pathlib import Path
root=Path('E:/dvor2007/Dvor2007/Source/Dvor2007')
def edit(file,old,new):
 p=root/file;s=p.read_text(encoding='utf-8-sig');assert old in s,(file,old[:100]);p.write_text(s.replace(old,new),encoding='utf-8')
for f in ['DvorPrologue.h','DvorPrologue.cpp']:
 p=root/f;s=p.read_text();import re
 s=re.sub(r'\bCast\b(?!\s*<)', 'EncounterActors',s);p.write_text(s,encoding='utf-8')
edit('DvorCharacter.h','class UDvorShoppingComponent;','class UDvorShoppingComponent;\nclass UDvorPrologue;')
edit('DvorCharacter.h','TObjectPtr<UDvorShoppingComponent> Shopping;','TObjectPtr<UDvorShoppingComponent> Shopping;\n UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorPrologue> Prologue;')
edit('DvorCharacter.cpp','#include "DvorShop.h"','#include "DvorShop.h"\n#include "DvorPrologue.h"')
edit('DvorCharacter.cpp','Shopping=CreateDefaultSubobject<UDvorShoppingComponent>(TEXT("Shopping"));','Shopping=CreateDefaultSubobject<UDvorShoppingComponent>(TEXT("Shopping"));\n Prologue=CreateDefaultSubobject<UDvorPrologue>(TEXT("Prologue"));')
for sig in ['Move(const FInputActionValue& V)','Look(const FInputActionValue& V)','JumpPressed(const FInputActionValue&)','SmokePressed(const FInputActionValue&)','BeerPressed(const FInputActionValue&)','DvorInteract()']:
 edit('DvorCharacter.cpp','void ADvorCharacter::'+sig+'\n{','void ADvorCharacter::'+sig+'\n{\n if(Prologue&&Prologue->InputLocked())return;')
edit('DvorCharacter.cpp','Super::Tick(DeltaSeconds);','Super::Tick(DeltaSeconds);\n if(Prologue&&Prologue->InputLocked()){Prompt.Empty();Hint.Empty();return;}')
edit('DvorCharacter.cpp','D->Toggle(); LastInteract','D->Toggle(); if(Prologue)Prologue->OnDoor(D,D->IsOpen()); LastInteract')
edit('DvorCharacter.cpp','Hint = TEXT("Утро. Пора вставать.");','Hint = (Prologue&&Prologue->Enabled)?TEXT(""):TEXT("Пора вставать.");')
edit('DvorCharacter.cpp','HintTime = 6.f;','HintTime = (Prologue&&Prologue->Enabled)?0.f:6.f;')
for sig in ['BeginStrike(int32 Kind)','TickCombat(float Dt)','FireWeapon()']:
 edit('DvorCharacter.cpp','void ADvorCharacter::'+sig+'\n{','void ADvorCharacter::'+sig+'\n{\n if(Prologue&&Prologue->Peaceful())return;')
edit('DvorCharacter.cpp','if(!IsLying()&&!IsInCar()&&PickupWeapon())','if(!(Prologue&&Prologue->Peaceful())&&!IsLying()&&!IsInCar()&&PickupWeapon())')
edit('DvorShop.cpp','#include "DvorShop.h"','#include "DvorShop.h"\n#include "DvorPrologue.h"')
edit('DvorShop.cpp','P->ShowHint(Receipts==1?', 'if(P->Prologue&&P->Prologue->Enabled)P->Prologue->OnPurchase();else P->ShowHint(Receipts==1?')
edit('DvorShop.cpp','if(bInside&&!WasInside)++Visits;','if(bInside&&!WasInside){++Visits;if(P->Prologue)P->Prologue->OnShopEntry();}')
edit('DvorShop.cpp','P->ShowHint(GreetedVisit<=1?', 'if(P->Prologue&&P->Prologue->Enabled)P->Prologue->OnSashaGreeting();else P->ShowHint(GreetedVisit<=1?')
edit('DvorShop.cpp','if(S->Basket.IsEmpty()){','if(S->Basket.IsEmpty()){\n  if(P->Prologue&&P->Prologue->Enabled){P->Prologue->OnSashaGreeting();if(P->Prologue->bAppointment&&!P->Prologue->HasDialogue())P->Prologue->Say(TEXT("Саша"),TEXT("Увидимся вечером. И пакет не забудь."),4.f);return TEXT("shop_empty");}')
edit('DvorShop.cpp','FVector(58,-30,132)','FVector(95,-30,132)')
edit('DvorShop.cpp','FVector Item(-17,35,93);','FVector Item(-17,48,93);')
edit('DvorShop.cpp','Item=FVector(24,35,93);','Item=FVector(24,48,93);')
edit('DvorAutoPilot.cpp','#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "DvorPrologue.h"')
# Add explicit story checks to the existing black-box automation result stream.
p=root/'DvorAutoPilot.cpp';s=p.read_text();start=s.index('if (X.Op == TEXT("expect"))');print(s[start:start+700]);p.write_text(s,encoding='utf-8')
