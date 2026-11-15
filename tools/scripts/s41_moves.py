# Stage 41: the hero's first-person swings as the player sees them. Read by s41_fp.py (preview / bake).
# Camera space: x forward, y right, z up, cm. At depth x the frame is 2x wide and 1.125x high.
# A key: (seconds, (x, y, z) of the middle of the fist, (pitch, yaw, roll) of the weapon; its tip is along +X).
#   pitch 90 = tip up, yaw + = tip to the right, yaw -90 = tip to the left.
# Rules these keys follow: a short wind-up that stays in the frame; the weapon crosses the middle of the view side-on
# inside the hit window (the game's own, see kit_old in s41_fp.py); the follow-through stays visible on the far side;
# the way back is an arc below the line of the swing. The first and the last key are the rest pose.
LEG, LEG_R = (38, 19, -19), (70, -8, -14)
KNIFE, KNIFE_R = (33, 16, -17), (24, -32, -78)

# forehand: from over the right shoulder down across to the lower left. The leg stays tilted up while the hand crosses
# the bottom third of the view, so it sweeps the middle like a wiper, is seen side-on at the blow and stays in the frame
# on the far side (the first layout let it sink below the edge there - the frames from the game showed it)
move('LegA', 'leg', [
    (0.00, LEG, LEG_R),
    (0.07, (33, 27, -7), (55, 60, -30)),
    (0.10, (41, 18, -6), (50, 15, -20)),
    (0.13, (46, 4, -9), (40, -35, -10)),
    (0.165, (45, -8, -11), (35, -60, 0)),
    (0.22, (42, -16, -13), (42, -85, 6)),
    (0.34, (37, -2, -20), (50, -40, -12)),
    (0.50, LEG, LEG_R)])

# backhand: from the left side of the body across to the right
move('LegB', 'leg', [
    (0.00, LEG, LEG_R),
    (0.07, (32, -6, -9), (55, -75, 30)),
    (0.10, (40, 0, -7), (50, -30, 22)),
    (0.13, (46, 9, -9), (40, 15, 12)),
    (0.165, (45, 18, -11), (35, 45, 8)),
    (0.22, (42, 25, -12), (42, 72, 2)),
    (0.34, (38, 24, -17), (58, 30, -8)),
    (0.52, LEG, LEG_R)])

# the third of the combo: wound up far to the right, a wide sweep across the whole view
move('LegC', 'leg', [
    (0.00, LEG, LEG_R),
    (0.10, (30, 28, -5), (25, 80, -60)),
    (0.14, (42, 22, -6), (30, 35, -70)),
    (0.175, (49, 5, -7), (35, -12, -80)),
    (0.21, (46, -14, -9), (28, -55, -78)),
    (0.26, (40, -24, -11), (25, -88, -72)),
    (0.42, (35, -6, -22), (40, -50, -40)),
    (0.62, LEG, LEG_R)])

# the heavy blow (R): raised over the head with both hands, down through the middle of the view; it ends pointing at the
# floor ahead, still in the frame
move('LegHeavyQuick', 'leg', [
    (0.00, LEG, LEG_R),
    (0.12, (24, 10, 4), (105, 8, -12)),
    (0.17, (36, 7, 3), (75, 0, -10)),
    (0.205, (46, 5, -3), (45, -3, -8)),
    (0.24, (48, 3, -12), (5, -5, -5)),
    (0.29, (44, 2, -19), (-22, -8, 0)),
    (0.44, (38, 9, -22), (25, -10, -10)),
    (0.68, LEG, LEG_R)])

# the same blow after a held wind-up: starts raised
move('LegHeavy', 'leg', [
    (0.00, (19, 12, 5), (118, 8, -12)),
    (0.05, (36, 7, 3), (75, 0, -10)),
    (0.085, (46, 5, -3), (45, -3, -8)),
    (0.12, (48, 3, -12), (5, -5, -5)),
    (0.17, (44, 2, -19), (-22, -8, 0)),
    (0.32, (38, 9, -22), (25, -10, -10)),
    (0.56, LEG, LEG_R)])

# the knife: a cut from right to left close to the eyes, the blade up and side-on while it crosses the middle
move('KnifeSlash', 'knife', [
    (0.00, KNIFE, KNIFE_R),
    (0.05, (28, 25, -9), (40, 45, -110)),
    (0.085, (36, 12, -8), (48, 0, -100)),
    (0.115, (38, -3, -9), (45, -40, -95)),
    (0.15, (36, -14, -11), (38, -78, -90)),
    (0.22, (33, -10, -17), (30, -62, -85)),
    (0.40, KNIFE, KNIFE_R)])

# the stab: from the hip to the crosshair, the blade seen from the side, not end-on
move('KnifeStab', 'knife', [
    (0.00, KNIFE, KNIFE_R),
    (0.08, (22, 20, -18), (20, -25, -80)),
    (0.13, (44, 13, -14), (30, -38, -78)),
    (0.16, (54, 10, -12), (32, -40, -78)),
    (0.20, (51, 11, -13), (30, -38, -78)),
    (0.30, (36, 15, -16), (26, -34, -78)),
    (0.46, KNIFE, KNIFE_R)])
