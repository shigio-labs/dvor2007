#pragma once
#include "CoreMinimal.h"

/**
 * Stage 37c: the name of the game as the player sees it. "Dvor2007" is only the working name of the project (the
 * module, the folders, the assets): the game is not tied to a year any more. The author has not settled on a title
 * yet - this is his own working suggestion, and the one place to change it.
 */
namespace DvorTitle
{
 inline const TCHAR* Game() { return TEXT("FURRY OUTBREAK"); }
 inline const TCHAR* GameSoft() { return TEXT("Furry Outbreak"); }
}
