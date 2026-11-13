# -*- coding: utf-8 -*-
"""Stage 18 / yard pass 1: untangle the island playground, re-park the cars, delete primitive junk and
things buried inside buildings. Keeps the autopilot route corridor (x 450..950 across the island) free."""
import re
import unreal

LOG.clear()
C = {label(a): a for a in all_actors('L_Courtyard')}


def A(n):
    a = C.get(n)
    if a is None:
        log('MISSING', n)
    return a


def move_group(prefix, x, y, yaw=None):
    """Move an actor and its loose '_partNN' siblings so the main actor's bounds centre lands on (x, y); keep z."""
    main = C.get(prefix)
    if not main:
        log('MISSING group', prefix); return
    members = [main] + [a for n, a in C.items() if n.startswith(prefix + '_part')]
    o, e = bb(main)
    dx, dy = x - o.x, y - o.y
    for m in members:
        l = m.get_actor_location()
        m.set_actor_location(V(l.x + dx, l.y + dy, l.z), False, False)
    log('GROUP %-28s n=%d -> (%d,%d)' % (prefix, len(members), x, y))


def upright(n, x, y, yaw, zb=None):
    a = A(n)
    if not a:
        return
    if zb is None:
        zb = ground_at(x, y, a)
    place(a, x, y, zb, yaw=yaw, pitch=0, roll=0)


W_ = W()


def ground_at(x, y, ignore=None):
    ig = [ignore] if ignore else []
    hit = unreal.SystemLibrary.line_trace_single(W_, V(x, y, 300), V(x, y, -200), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ig, unreal.DrawDebugTrace.NONE, True)
    if hit:
        t = hit.to_tuple()
        z = t[5].z
        return z if z < 40 else 6.0      # landed on some prop: use island lawn height
    return 6.0


# ------------------------------------------------------------ delete junk
dl = []
for n, a in C.items():
    if re.match(r'^Babushka_\d+_\d+_', n):
        dl.append(a)                                 # spheres/cylinders "grannies"
    elif n.startswith('Car_Shop_Brown_'):
        dl.append(a)                                 # car made of cubes by the shop
    elif n.startswith('S16_Hockey_'):
        dl.append(a)                                 # 5x4 m cage built over slide/bars/basket
    elif n in ('S16_VaultFence_0', 'S16_VaultFence_1', 'S16_VaultFence_2', 'S16_PG_Bars', 'S16_Bench_8', 'S16_Bench_9'):
        dl.append(a)                                 # exact duplicates / benches standing on end
    elif re.match(r'^FenceC0_0\d$', n) or n in ('Bush_11', 'S11_TyrePlanter_4', 'S11_TyreSoil_4', 'S11_TyrePlanter_10',
                                                 'S11_TyreSoil_10', 'S11_Vent_C_6', 'Bush_07', 'Bush_08', 'Bush_09', 'Bush_10'):
        dl.append(a)                                 # buried inside Block D / Block B
destroy(dl, 'yard junk')
C = {label(a): a for a in all_actors('L_Courtyard')}

# ------------------------------------------------------------ island playground: two rows, corridor x 450..950 free
LAWN = 6.0
# north row (y ~ -2050)
upright('S16_PG_Swing_0', -1900, -2050, 90, LAWN)
sb2 = A('S16_PG_Sandbox2')
if sb2:      # sandbox + its tyre ring + Buratino move together off the north fence
    o, e = bb(sb2)
    dx, dy = -900 - o.x, -2000 - o.y
    for n, a in C.items():
        if n == 'S16_PG_Sandbox2' or n.startswith('S16_PG_TireBorder_'):
            l = a.get_actor_location(); a.set_actor_location(V(l.x + dx, l.y + dy, l.z), False, False)
    sb2.set_actor_rotation(R(0, 15, 0), False)
    l = sb2.get_actor_location(); sb2.set_actor_location(V(l.x, l.y, LAWN - (bb(sb2)[0].z - bb(sb2)[1].z - l.z) if False else l.z), False, False)
    o, e = bb(sb2); sb2.set_actor_location(V(l.x, l.y, l.z + (LAWN - 2.0 - (o.z - e.z))), False, False)
    log('sandbox2 group moved', round(dx), round(dy))
upright('PG_Sandbox', 100, -2050, 0, LAWN - 2.0)
upright('S16_PG_Carousel', 1500, -2100, 20, LAWN)
upright('S16_PG_Rocket', 2200, -2050, -35, LAWN - 10.0)
pb = A('PG_Basket')
if pb:
    pb.set_actor_rotation(R(0, 180, 0), False)
    place(pb, 2742, -2000, LAWN, yaw=180)
# south row (y ~ -2800)
upright('S16_PG_Teeter', -1900, -2800, 0, LAWN - 4.0)
upright('S16_PG_Slide', -1110, -2800, 0, LAWN)
upright('PG_Teeter', -300, -2800, 0, LAWN)
upright('S16_PG_Swing_1', 200, -2800, 0, LAWN)
upright('S16_PG_Monkey', 1300, -2800, 90, LAWN)
upright('PG_LadderFrame', 1950, -2800, 90, LAWN)
upright('PG_Slide', 2590, -2800, 0, LAWN)
# west end decorations (plywood figures face the playground)
upright('S16_PG_Buratino', -2350, -2450, 0, LAWN)
upright('S16_PG_Turtle', -2350, -2150, 0, LAWN)
# benches: south edge faces north (+Y), north edge faces south (-Y)
for n, x, y, yaw in [('S16_Bench_0', -1900, -3080, 0), ('S16_Bench_1', 1300, -3080, 0), ('S16_Bench_2', 2300, -3080, 0),
                     ('S16_Bench_3', -1900, -1700, 180), ('S16_Bench_4', 100, -1700, 180), ('S16_Bench_5', 1500, -1700, 180),
                     ('S16_Bench_6', 2300, -1700, 180), ('S16_Bench_7', -2400, -2800, -90)]:
    upright(n, x, y, yaw, LAWN)
bi1 = A('BenchSet_Island1')
if bi1:
    l = bi1.get_actor_location(); o, e = bb(bi1)
    bi1.set_actor_location(V(l.x + (-450 - o.x), l.y + (-1700 - o.y), l.z), False, False)
# knockable junk and loose tyres off the equipment
for n, x, y in [('S16_Pallet_1', 2450, -2450), ('S16_Pallet_2', -1300, -2450), ('S16_Branch_1', 2650, -1700),
                ('S16_Cardboard_1', -2200, -3040), ('S16_PG_TireLoose_3', 2600, -2450), ('S16_PG_TireLoose_4', -2050, -2350),
                ('S16_PG_TireLoose_5', 1000, -1800)]:
    a = A(n)
    if a:
        o, e = bb(a); l = a.get_actor_location()
        a.set_actor_location(V(l.x + (x - o.x), l.y + (y - o.y), l.z), False, False)

# ------------------------------------------------------------ parking: parallel row on the island edge, gaps, route gap x 450..950
row_w = ['S16G_Car_izh2715_kabluk', 'S16G_Car_gaz3110_volga', 'S16G_Car_sedan_w124style', 'S16G_Car_gaz24_volga', 'S16G_Car_moskvich2141']
row_e = ['S16G_Car_passat_b3style', 'S16G_Car_vaz2109', 'S16G_Car_zaz968', 'S15_Car_VAZ2104']
YROW = -3335.0


def park_row(names, x0, gap):
    x = x0
    for n in names:
        a = C.get(n)
        if not a:
            log('MISSING car', n); continue
        o, e = bb(a)
        L = 2 * e.x
        move_group(n, x + L / 2.0, YROW)
        x += L + gap
    return x

end_w = park_row(row_w, -2420, 95)
end_e = park_row(row_e, 980, 110)
log('parking west ends at', round(end_w), 'east ends at', round(end_e))
# north road (y -1260): niva, UAZ, the old pack car; the route crosses at x 50..450, keep it free
move_group('S16G_Car_niva2121', 1820, -1255)
move_group('S15_Car_Uaz469', 1250, -1255)
move_group('Car_Parked_02', -1050, -1255)
result = {'log': LOG}
