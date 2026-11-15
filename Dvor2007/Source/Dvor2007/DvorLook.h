#pragma once
#include "CoreMinimal.h"

class UWorld;

/**
 * Realism trial (2026-11-16): the light and the air of the yard as a switchable look.
 *   dvor.look 0 - the level as it is built: a clear dark night;
 *   dvor.look 1 - an overcast dusk in fog: the far houses dissolve in a neutral grey haze, the lamps stand in warm cones
 *                 and halos, the sky gives a grey light 1.7 times stronger than the night's, a little more bloom
 *                 and contrast.
 * It is applied at run time to the level's own height fog, sky light, sun, yard lamps and global post-process
 * volume; the built numbers are remembered and put back when the switch goes to 0. No level asset is
 * changed. The numbers of the look are console variables (dvor.look.*), so they can be tuned from a step file without a
 * rebuild. While the eye is in a room (an exposure zone of the level) the fog begins far behind the walls and the
 * picture grade is the level's own: no haze indoors, only in what the windows show.
 *
 * Three things found while tuning, kept here because they are not obvious:
 *  - the sky picture of the level (misty_dawn) is blue, blue 1.7 x green; the sky light's colour of the look cancels it;
 *  - with Lumen the near (volumetric) fog takes the sky light and the bounced light at full strength, the sky light's own
 *    "volumetric scattering intensity" does nothing;
 *  - the fog must stay lighter than the house fronts behind it. A low fog albedo with a strong sky light (tried, to get
 *    the dark asphalt as bright as the wet mud of the author's pictures) fits those pictures in measured numbers and looks
 *    like clear air at full size: a haze darker than what stands behind it hides nothing. Judge whole frames, not tiles.
 */
struct FDvorLook
{
	/** Called by ADvorWorldSetup four times a second. */
	static void Tick(UWorld* World);
	/** Automation: the look applied now (-1 = nothing yet), how many yard lamps it holds, how far "indoors" the eye is (0..1). */
	static int32 Applied;
	static int32 Lamps;
	static float Indoor;
	/** Automation: what the level's fog and sky light are set to at this moment (-1 = not found). */
	static float FogDensityNow();
	static float FogStartNow();
	static float SkyIntensityNow();
};
