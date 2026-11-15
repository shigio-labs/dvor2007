# Reads auto\s39_survey.json (plain python): rig proportions, clip speeds, the retarget API of this engine build.
import json
import math
import sys

sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(r'D:\dvor2007_work\auto\s39_survey.json', encoding='utf-8'))
what = sys.argv[1] if len(sys.argv) > 1 else 'all'

if what in ('api', 'all'):
    for k, v in d['api'].items():
        print('== %s: %s' % (k, 'MISSING' if v is None else ', '.join(v)))

if what in ('rig', 'all'):
    ref = None
    for sp, s in d['species'].items():
        names = [(b['name'], b['parent']) for b in s['bones']]
        if ref is None:
            ref = names
            print('bones of %s:' % sp)
            for b in s['bones']:
                w = b['world']
                print('   %-14s <- %-12s world %7.1f %7.1f %7.1f   local %7.2f %7.2f %7.2f' % (b['name'], b['parent'], w[0], w[1], w[2], b['local'][0], b['local'][1], b['local'][2]))
        same = names == ref
        W = {b['name']: b['world'] for b in s['bones']}

        def dist(a, b):
            return math.dist(W[a][:3], W[b][:3])
        leg = dist('LeftUpLeg', 'LeftLeg') + dist('LeftLeg', 'LeftFoot')
        arm = dist('LeftArm', 'LeftForeArm') + dist('LeftForeArm', 'LeftHand')
        print('%-16s same_hier=%s hips_z=%6.1f head_z=%6.1f foot_z=%5.1f leg=%5.1f (thigh %4.1f shin %4.1f) arm=%5.1f hipw=%5.1f toe_dir=(%5.1f %5.1f %5.1f) ext=%s compat=%s' % (
            sp, same, W['Hips'][2], W['Head'][2], W['LeftFoot'][2], leg, dist('LeftUpLeg', 'LeftLeg'), dist('LeftLeg', 'LeftFoot'), arm,
            dist('LeftUpLeg', 'RightUpLeg'), W['LeftToeBase'][0] - W['LeftFoot'][0], W['LeftToeBase'][1] - W['LeftFoot'][1], W['LeftToeBase'][2] - W['LeftFoot'][2],
            [round(x) for x in s['bounds_extent']], s['compatible']))
    m = d['manny']
    W = {b['name']: b['world'] for b in m['bones']}
    print('manny: pelvis_z=%.1f head_z=%.1f foot_z=%.1f thigh=%.1f calf=%.1f upperarm=%.1f lowerarm=%.1f hipw=%.1f ball-foot=(%.1f %.1f %.1f)' % (
        W['pelvis'][2], W['head'][2], W['foot_l'][2], math.dist(W['thigh_l'][:3], W['calf_l'][:3]), math.dist(W['calf_l'][:3], W['foot_l'][:3]),
        math.dist(W['upperarm_l'][:3], W['lowerarm_l'][:3]), math.dist(W['lowerarm_l'][:3], W['hand_l'][:3]), math.dist(W['thigh_l'][:3], W['thigh_r'][:3]),
        W['ball_l'][0] - W['foot_l'][0], W['ball_l'][1] - W['foot_l'][1], W['ball_l'][2] - W['foot_l'][2]))
    print('manny other assets:', m.get('other'))


def foot_speed(c, lf, rf, root=None):
    """Natural speed of a loop: the mean horizontal speed of a foot while it is on the ground, relative to the body."""
    S = c['samples']
    n = len(S) - 1
    L = c['length']
    best = []
    for f in (lf, rf):
        z = [s[f][2] for s in S]
        zmin, zmax = min(z), max(z)
        thr = zmin + 0.22 * (zmax - zmin) + 0.5
        v = []
        for i in range(n):
            if z[i] <= thr and z[i + 1] <= thr:
                dx = S[i + 1][f][0] - S[i][f][0]
                dy = S[i + 1][f][1] - S[i][f][1]
                if root:
                    dx -= S[i + 1][root][0] - S[i][root][0]
                    dy -= S[i + 1][root][1] - S[i][root][1]
                v.append((dx / (L / n), dy / (L / n)))
        if v:
            best.append((sum(a for a, b in v) / len(v), sum(b for a, b in v) / len(v), len(v) / n))
    return best


if what in ('manny', 'all'):
    for name, c in sorted(d['manny']['clips'].items()):
        S = c['samples']
        r0, r1 = S[0]['root'], S[-1]['root']
        disp = (r1[0] - r0[0], r1[1] - r0[1])
        sp = math.hypot(*disp) / c['length']
        fs = foot_speed(c, 'foot_l', 'foot_r', 'root')
        fsn = ' '.join('(%6.0f %6.0f | %.2f)' % x for x in fs)
        print('%-62s len %5.2f rm=%d root (%7.1f %7.1f) = %5.0f cm/s  feet %s' % (name.replace('/Game/Characters/Mannequins/Anims/', ''), c['length'], c['root_motion'], disp[0], disp[1], sp, fsn))

if what in ('furry', 'all'):
    for sp, s in d['species'].items():
        for name, c in sorted(s['clips'].items()):
            S = c['samples']
            h0, h1 = S[0]['Hips'], S[-1]['Hips']
            hx = [x['Hips'][0] for x in S]
            hy = [x['Hips'][1] for x in S]
            fs = foot_speed(c, 'LeftFoot', 'RightFoot', None)
            fsn = ' '.join('(%6.0f %6.0f | %.2f)' % x for x in fs)
            print('%-58s len %5.2f rm=%d hips end-start (%6.1f %6.1f) range x %5.1f y %5.1f  feet %s' % (
                name.split('/Furries/')[1], c['length'], c['root_motion'], h1[0] - h0[0], h1[1] - h0[1], max(hx) - min(hx), max(hy) - min(hy), fsn))
