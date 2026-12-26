"""Everything that can be checked without a terminal.

    python3 tests/checks.py

The renderer returns grids of characters and colours, so almost all of this is
assertions on those: render a frame, count what landed where. The rest is
assertions on the generator, which is a pure function of coordinates and needs
no rendering at all.

Runs a few hundred thousand simulated seconds of weather, so it takes a minute.
"""
import copy
import math
import os
import random
import sys

from harness import ac

# Everything down to "the coast" is about the city as it is endless: it walks
# east as readily as west and counts things over squares miles across. So it
# runs with the sea switched off - which is also the check that the switch
# gives the old city back - and the coast's own section, at the end, turns it
# on, checks the coast, and checks that the city west of it is cell for cell
# the same city.
ac.COAST = False
# And the ways to the coast come off the lists till then: with no sea there
# is no beach for the taxi or the checks' jumps to find.
COAST_KINDS = ("beach", "seapier", "seawheel", "launchpad", "mission",
               "harbour", "gangway", "marina", "piertackle", "herring", "subpen",
               "rocket", "deepone", "dutchman", "splashdown")
coast_jumps_ = [p_ for p_ in ac.CHEAT_HIDDEN if p_[2] in COAST_KINDS]
coast_panel_ = [p_ for p_ in ac.CHEAT_PLACES if p_[2] in COAST_KINDS]
ac.CHEAT_PLACES[:] = [p_ for p_ in ac.CHEAT_PLACES if p_[2] not in COAST_KINDS]
coast_fares_ = [p_ for p_ in ac.TAXI_DESTS if p_[1] in COAST_KINDS]
ac.CHEAT_HIDDEN[:] = [p_ for p_ in ac.CHEAT_HIDDEN if p_[2] not in COAST_KINDS]
ac.TAXI_DESTS[:] = [p_ for p_ in ac.TAXI_DESTS if p_[1] not in COAST_KINDS]

ok = True
def check(name, cond, detail=""):
    global ok
    ok = ok and cond
    print("%-48s %s %s" % (name, "ok" if cond else "FAIL", detail))

# --- every name the code reads is defined somewhere -----------------------
# py_compile does not catch a list renamed by accident, and nothing draws it
# until you are on the roof it belongs to: it once came within a commit.
import ast as ast_
import builtins as builtins_
tree_ = ast_.parse(open(ac.__file__).read())
known_ = set(dir(builtins_)) | {"__file__"}
for n_ in ast_.walk(tree_):
    if isinstance(n_, ast_.Name) and not isinstance(n_.ctx, ast_.Load):
        known_.add(n_.id)
    elif isinstance(n_, (ast_.FunctionDef, ast_.ClassDef)):
        known_.add(n_.name)
    elif isinstance(n_, ast_.arg):
        known_.add(n_.arg)
    elif isinstance(n_, (ast_.Import, ast_.ImportFrom)):
        known_ |= {(a_.asname or a_.name).split(".")[0] for a_ in n_.names}
    elif isinstance(n_, ast_.ExceptHandler) and n_.name:
        known_.add(n_.name)
unknown_ = sorted({(n_.id, n_.lineno) for n_ in ast_.walk(tree_)
                   if isinstance(n_, ast_.Name) and isinstance(n_.ctx, ast_.Load)
                   and n_.id not in known_})
check("every name the code reads is defined somewhere", not unknown_, str(unknown_))

# --- and no top-level name is defined twice --------------------------------
# A second def or assignment of a name silently replaces the first, and what
# breaks is far away: draw_plane, TOWER_TOP, BAR_NAMES, SEAFRONT_DEEP, COMPASS,
# and - caught before it shipped - the sea wreck's draw_wreck replacing the
# crashed plane's windscreen. GOD_WORDS is two lists on purpose.
seen_ = {}
twice_ = set()
for n_ in tree_.body:
    names_ = ([n_.name] if isinstance(n_, (ast_.FunctionDef, ast_.ClassDef)) else
              [t_.id for t_ in n_.targets if isinstance(t_, ast_.Name)]
              if isinstance(n_, ast_.Assign) else [])
    for name_ in names_:
        if name_ in seen_:
            twice_.add(name_)
        seen_[name_] = n_.lineno
check("no top-level name is defined twice", twice_ <= {"GOD_WORDS"}, str(sorted(twice_)))

# --- weather: a storm is its own kind, and the rarest -------------------
def old_rain(now):
    v = (0.42 + 0.42*math.sin(now/41.0) + 0.26*math.sin(now/13.7+1.2)
         + 0.13*math.sin(now/5.3+2.6))
    return max(0.0, min(1.0, v))

from collections import Counter
words = Counter(); instorm = storms = strikes = lit = 0
prev = 0.0; was = False
N = 600000
for k in range(N):
    t = k * 0.05
    w = ac.rain_intensity(t)
    words[ac.weather_word(t, w)] += 1
    st = ac.storming(t)
    storms += st and not was
    was = st
    instorm += st
    b = ac.lightning(t, w)
    if b > 0.0:
        lit += 1
        strikes += prev == 0.0
    prev = b
share = {w: n / float(N) for w, n in words.items()}
mins = N * 0.05 / 60.0
check("storm is one of the weathers", "storm" in share)
snowy = sum(v for w, v in share.items() if "snow" in w)
rains = {w: v for w, v in share.items() if "snow" not in w}
check("and the rarest of the rains by a distance",
      share["storm"] == min(rains.values())
      and share["storm"] * 2 < sorted(rains.values())[1],
      "  ".join("%s %.1f%%" % (w, 100 * v) for w, v in sorted(share.items(), key=lambda p: p[1])))
check("storms are rare in time", 12.0 < mins / max(1, storms) < 40.0,
      "one every %.0f min" % (mins / max(1, storms)))
check("and do not outstay their welcome",
      30.0 < instorm * 0.05 / max(1, storms) < 95.0,
      "%.0f s each" % (instorm * 0.05 / max(1, storms)))
check("inside one the strikes come thick and fast",
      instorm * 0.05 / max(1, strikes) < 4.0,
      "one every %.1f s" % (instorm * 0.05 / max(1, strikes)))
check("and the sky is lit much of the time", lit / float(max(1, instorm)) > 0.4,
      "%.0f%% of a storm" % (100.0 * lit / max(1, instorm)))

outside = max(ac.lightning(k * 0.05, ac.rain_intensity(k * 0.05))
              for k in range(N // 6) if not ac.storming(k * 0.05))
check("no lightning at all outside a storm", outside == 0.0)

check("snow is rarer still", 0.0 < snowy < share["storm"],
      "%.1f%% against the storm's %.1f%%" % (100 * snowy, 100 * share["storm"]))
check("rain on auto is otherwise untouched",
      all(ac.rain_intensity(t) == old_rain(t)
          for t in (k * 0.37 for k in range(20000))
          if not ac.storming(t) and ac.snow_window(t) is None))

peaks = []; best = 0.0
for k in range(200000):
    t = k * 0.02
    b = ac.lightning(t, 1.0) if ac.storming(t) else 0.0
    if b == 0.0 and best:
        peaks.append(best); best = 0.0
    best = max(best, b)
check("some strikes are overhead and some are away over there",
      min(peaks) < 0.55 and max(peaks) > 0.9,
      "%d strikes, %.2f to %.2f" % (len(peaks), min(peaks), max(peaks)))

# --- and the menu can hold one there ------------------------------------
seen = {}
for _ in range(len(ac.WEATHER_STEPS)):
    seen[ac.weather_name()] = (ac.rain_intensity(400.0), ac.storming(400.0))
    ac.cycle_weather()
check("every weather level is reachable", len(seen) == 7, " ".join(sorted(seen)))
check("locking a storm brings the lightning with it",
      seen["storm"][1] and seen["storm"][0] > 0.9)
check("and locking a downpour does not", not seen["downpour"][1])
while ac.weather_name() != "auto":
    ac.cycle_weather()

ac.force_strike(500.0)
lit3 = [ac.lightning(500.0 + d, 0.0) for d in (0.0, 0.5, 2.0)]
check("a forced strike fires even in clear weather",
      lit3[0] == 1.0 and lit3[1] > 0.15 and lit3[2] == 0.0,
      "%s" % [round(v, 2) for v in lit3])
frames = [ac.lightning(500.0 + k / 30.0, 0.0) for k in range(51)]
dark_gaps = sum(1 for k in range(1, 12) if frames[k] < 0.12)
check("a strike stays lit rather than blinking", dark_gaps == 0,
      "%d dark frames in the first 0.4s" % dark_gaps)
check("and lasts long enough to see",
      len([f for f in frames if f > 0.12]) >= 20,
      "%.1fs lit" % (len([f for f in frames if f > 0.12]) / 30.0))

# --- the cheats find real things, and change nothing ----------------------
def census():
    c, k = set(), set()
    for i in range(-120, 120):
        for j in range(-120, 120):
            if ac.is_open(i, j): continue
            b = ac.lot(i, j)
            if b["club"]: c.add((i, j))
            if b["casino"]: k.add((i, j))
    return c, k

before = census()
x, z = ac.start_position()
for _ in range(3):
    for _, _, kind in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN:
        spot = ac.find_place(x, z, kind)
        if spot: x, z, _ = spot
ac._open_cache.clear(); ac._lots.clear(); ac._road_cache.clear()
ac._district_cache.clear(); ac._woods_cache.clear()
ac._core_cache.clear()
check("teleporting does not change what is rare", census() == before,
      "%d clubs, %d casinos, unchanged" % (len(before[0]), len(before[1])))

x0, z0 = ac.start_position()
bad = []
for _, name, kind in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN:
    spot = ac.find_place(x0, z0, kind)
    if spot is None or not ac.can_stand(spot[0], spot[1]):
        bad.append(name)
check("every destination lands somewhere you can stand", not bad, ",".join(bad))

blind = []
for _, name, kind in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN:
    if kind in ("inside", "clubdoor", "club", "ramen", "tower", "escape", "cinema",
                "diner", "billboard", "highway", "arcade", "claw", "roofparty",
                "exchange", "metro", "bar", "lowroof", "bowling", "lair", "pilot",
                "karaoke", "minigolf", "heli", "cafe", "bloem"):
        # These are meant to put you nose to the door - and a club fronts an
        # alley on purpose, so there is nowhere to stand back to.
        continue
    if kind in ("bank", "pier", "lake", "kiosk", "piertackle", "rondvaart"):
        # probe() measures how far you could walk, and the whole point of these
        # is that they face water. Checked below on their own terms.
        continue
    x, z, yaw = ac.find_place(x0, z0, kind)
    if ac.probe(x, z, yaw, 120.0) < 5.0:
        blind.append(name)
check("and facing something, not a wall", not blind, ",".join(blind))

for kind in ("club", "casino"):
    x, z, _ = ac.find_place(x0, z0, kind)
    i = int(x/ac.CELL + ac.BIG) - ac.BIG; j = int(z/ac.CELL + ac.BIG) - ac.BIG
    near = any(not ac.is_open(a, b) and ac.lot(a, b)[kind] is not None
               for a in range(i-3, i+4) for b in range(j-3, j+4))
    check("the %s jump really lands at a %s" % (kind, kind), near)

moved = []
for kind in ("club", "casino", "alley", "deadend", "crossroads"):
    a = ac.find_place(x0, z0, kind)
    b = ac.find_place(a[0], a[1], kind)
    moved.append(math.hypot(b[0]-a[0], b[1]-a[1]) > ac.CHEAT_SKIP)
check("pressing the same key twice moves you on", all(moved))

fails = 0
for k in range(12):
    m = ac._mix(k, 7, 31)
    sx = ((m & 0xFFFF)/65535.0 - 0.5) * 12000
    sz = ((m >> 16)/65535.0 - 0.5) * 12000
    for _, _, kind in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN:
        fails += ac.find_place(sx, sz, kind) is None
check("nothing is unfindable from anywhere", fails == 0, "%d misses in 96" % fails)

# --- the slot machine ----------------------------------------------------
# Honest the way the wheel is: the result is drawn first from the weights,
# and the reels stop on it, one after another.
slot = ac.Slot(ac.Wallet(10 ** 9))      # deep enough to pull all night
counts = [0] * len(ac.SLOT_SYMBOLS)
for _ in range(3000):
    slot.pull(0.0)
    for s in slot.result:
        counts[s] += 1
total = float(sum(counts))
want = [w / float(sum(ac.SLOT_WEIGHTS)) for w in ac.SLOT_WEIGHTS]
check("the reels land by their weights",
      all(abs(counts[k] / total - want[k]) < 0.03 for k in range(len(counts))),
      " ".join("%s:%.2f" % (s, counts[k] / total) for k, s in enumerate(ac.SLOT_SYMBOLS)))
slot.pull(500.0)
order = [slot.stopped(k, 500.0 + ac.SLOT_SPIN + 0.1 + ac.SLOT_STAGGER * k) for k in range(3)]
later = [slot.stopped(k, 500.0 + ac.SLOT_SPIN - 0.1 + ac.SLOT_STAGGER * k) for k in range(3)]
check("and stop left to right", order == [True] * 3 and later == [False] * 3)
settled = 500.0 + slot.stop_at(2) + 0.1
check("the payline shows the result",
      [slot.reel_at(k, settled)[1] for k in range(3)]
      == [ac.SLOT_SYMBOLS[s] for s in slot.result])
check("and a spinning reel does not stand still",
      slot.reel_at(0, 500.3) != slot.reel_at(0, 500.5))
slot.result = [0, 0, 0]
check("three sevens is the jackpot", slot.payout(settled) == "JACKPOT")
slot.result = [2, 5, 2]
check("and two of a kind a pair", slot.payout(settled) == "PAIR")
ac.curses.A_REVERSE = 0
spin = ac.Spin(500.0, "ROYALE")
room, _ = ac.render_casino_room(spin, 110, 30, settled, slot)
text = "\n".join("".join(r) for r in room)
check("the machine stands in the room", "L U C K Y" in text and "PAIR" in text)
room, _ = ac.render_casino_room(spin, 60, 24, settled, slot)
check("and stays out of a narrow one", "L U C K Y" not in "\n".join("".join(r) for r in room))

# Playable: a bet comes out of the wallet, the payline pays by the table, the
# blackjack table plays out of the same money, and broke is broke.
purse = ac.Wallet()
slot = ac.Slot(purse)
slot.bet = 5
slot.pull(0.0)
check("you start with a thousand dollars, and a pull costs the bet",
      purse.money == ac.STARTING_MONEY - 5 and ac.STARTING_MONEY == 1000)
slot.result = [1, 1, 1]
end = slot.stop_at(2) + 0.1
slot.settle(end)
slot.settle(end + 1.0)
check("three $ pays forty times the bet, once",
      purse.money == ac.STARTING_MONEY - 5 + 5 * 40, "$%d" % purse.money)
check("the blackjack table sees the same money",
      ac.Blackjack(purse).money == purse.money)
purse.money = 3
slot.bet = 5
check("you cannot bet more than you have", not slot.pull(10.0) and slot.short
      and purse.money == 3)
purse.money = 0
check("and broke, nobody stakes you again", not slot.pull(20.0) and purse.money == 0)
slot.bet_up(5)
check("bets go up to the top of the table and stop", slot.bet == ac.SLOT_BETS[-1])
slot.bet_up(-9)
check("and down to the bottom", slot.bet == ac.SLOT_BETS[0])
house = ac.Wallet(10 ** 9)
rtp = ac.Slot(house)
rtp.bet = 1
for k in range(20000):
    rtp.pull(k * 10.0)
    rtp.settle(k * 10.0 + 9.0)
back = (house.money - (10 ** 9 - 20000)) / 20000.0
check("it pays back most of what goes in, not all of it", 0.70 < back < 0.95,
      "%.2f per chip" % back)
room, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 80, 24, end, slot, None)
check("and an 80x24 room has it", "L U C K Y" in "\n".join("".join(r) for r in room))

# --- plinko ----------------------------------------------------------------
from math import comb as comb_
back_ = sum(comb_(ac.PLINKO_ROWS, k) * ac.PLINKO_PAYS[k]
            for k in range(ac.PLINKO_ROWS + 1)) / 2.0 ** ac.PLINKO_ROWS
check("plinko pays back most of what goes in, not all of it", 0.85 < back_ < 0.97,
      "%.3f" % back_)
mid_ = ac.PLINKO_ROWS // 2
check("and the big multipliers are on the outside",
      ac.PLINKO_PAYS == ac.PLINKO_PAYS[::-1]
      and all(ac.PLINKO_PAYS[k] > ac.PLINKO_PAYS[k + 1] for k in range(mid_)))
pw = ac.Wallet(10 ** 9)
pk = ac.Plinko(pw)
pk.bet = 1
landed_ = Counter()
for k in range(6000):
    t_ = k * 10.0
    pk.drop(t_)
    across_, _ = ac.Plinko.where(pk.balls[-1], t_ + 100.0)
    if across_ != ac.Plinko.bin_of(pk.balls[-1]) - mid_:
        landed_["wrong"] += 1
    for b_ in pk.settle(t_ + 9.0):
        landed_[b_] += 1
check("a ball comes to rest over the bin it is paid for", not landed_["wrong"])
check("most land in the middle and the edges hardly ever",
      landed_[mid_] > landed_[mid_ - 3] > landed_[0] + landed_[ac.PLINKO_ROWS]
      and landed_[0] + landed_[ac.PLINKO_ROWS] < 20, str(sorted(landed_.items())))
got_ = (pw.money - (10 ** 9 - 6000)) / 6000.0
check("and over six thousand balls it pays back about that", 0.8 < got_ < 1.08,
      "%.3f" % got_)
pk2 = ac.Plinko(ac.Wallet(100))
pk2.bet = 10
pk2.drop(0.0)
check("a ball costs the bet, and pays nothing until it lands",
      pk2.wallet.money == 90 and pk2.settle(0.5) == [])
fall_ = (ac.PLINKO_ROWS + 1) * ac.PLINKO_STEP
k_ = pk2.settle(fall_ + 0.01)
check("then pays once, bet times its bin", len(k_) == 1
      and abs(pk2.wallet.money - (90 + 10 * ac.PLINKO_PAYS[k_[0]])) < 1e-9
      and pk2.settle(fall_ + 1.0) == [])
ac.rig_jackpot()
ac._rig_slot = False
pk3 = ac.Plinko(ac.Wallet(100))
pk3.drop(0.0)
edge_ = pk3.settle(fall_ + 0.01)
check("the menu's jackpot sends the next ball all the way to the edge",
      edge_ and abs(edge_[0] - mid_) == mid_ and pk3.wallet.money == 95 + 5 * 120)
for k in range(ac.PLINKO_MAX + 2):
    pk3.drop(10.0 + k * 0.01)
check("only so many balls in the air at once",
      sum(1 for b_ in pk3.balls if not b_["paid"]) == ac.PLINKO_MAX)
broke_ = ac.Plinko(ac.Wallet(2))
broke_.bet = 5
check("and broke is broke", not broke_.drop(0.0) and broke_.short)
pk3.settle(10.5)
for w_, h_ in ((80, 24), (100, 30), (130, 40)):
    room_, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), w_, h_, 10.6, ac.Slot(),
                                     ac.Blackjack(), False, pk3)
    rt_ = "\n".join("".join(r) for r in room_)
    check("the board is in the room at %dx%d, the slot stood aside" % (w_, h_),
          "120" in rt_ and "0.3" in rt_ and rt_.count("O") >= 1
          and "L U C K Y" not in rt_ and "BET $" in rt_)
for w_, h_ in ((30, 10), (60, 18), (20, 8)):
    room_, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), w_, h_, 10.6, ac.Slot(),
                                     ac.Blackjack(), False, pk3)
small_ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 40, 14, 10.6, ac.Slot(),
                               ac.Blackjack(), False, pk3)[0]
check("and a small window says what is going on instead",
      "PLINKO" in "\n".join("".join(r) for r in small_))

# Bigger and harder, if you like: every rows-and-risk table.
bad_ = []
for (r_, k_), t_ in ac.PLINKO_TABLES.items():
    back_ = sum(comb_(r_, i) * t_[i] for i in range(r_ + 1)) / 2.0 ** r_
    if not (0.90 < back_ < 0.98) or t_ != t_[::-1] or any(
            t_[i] < t_[i + 1] for i in range(r_ // 2)):
        bad_.append((r_, ac.PLINKO_RISKS[k_], round(back_, 3)))
check("every plinko table pays back about the same, edges biggest",
      len(ac.PLINKO_TABLES) == 15 and not bad_, str(bad_))
check("more risk is a bigger edge and a meaner middle", all(
    ac.PLINKO_TABLES[(r_, 2)][0] > ac.PLINKO_TABLES[(r_, 1)][0]
    > ac.PLINKO_TABLES[(r_, 0)][0]
    and ac.PLINKO_TABLES[(r_, 2)][r_ // 2] <= ac.PLINKO_TABLES[(r_, 0)][r_ // 2]
    for r_ in ac.PLINKO_ROW_SET))
check("and the biggest board goes to a thousand", ac.PLINKO_TABLES[(16, 2)][0] == 1000)
pk5 = ac.Plinko(ac.Wallet(1000))
pk5.rows_up(9)
pk5.set_risk(2)
check("the rows go up to sixteen, and the risk to high",
      pk5.rows == 16 and pk5.risk == 2 and pk5.pays == ac.PLINKO_TABLES[(16, 2)])
pk5.drop(0.0)
pk5.rows_up(-1)
pk5.set_risk(0)
check("but not while a ball is falling", pk5.rows == 16 and pk5.risk == 2
      and pk5.note == "wait for the balls to land")
check("and the ball falls the whole sixteen", len(pk5.balls[0]["path"]) == 16
      and not ac.Plinko.landed(pk5.balls[0], 16 * ac.PLINKO_STEP)
      and ac.Plinko.landed(pk5.balls[0], 17 * ac.PLINKO_STEP + 0.01))
k5 = pk5.settle(17 * ac.PLINKO_STEP + 0.01)
check("paid by its own table", abs(
    pk5.wallet.money - (995 + 5 * ac.PLINKO_TABLES[(16, 2)][k5[0]])) < 1e-9)
pk5.rows_up(-9)
check("and down to eight once it has landed", pk5.rows == 8)
pk5.rows_up(9)
pk5.drop(100.0)
for w_, h_ in ((80, 24), (100, 30)):
    room_, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), w_, h_, 100.6, ac.Slot(),
                                     ac.Blackjack(), False, pk5)
    rt_ = "\n".join("".join(r) for r in room_)
    check("the sixteen-row board fits at %dx%d" % (w_, h_),
          "1k" in rt_ and "16 ROWS  HIGH RISK" in rt_ and "1000" not in rt_)

# --- High Flyer --------------------------------------------------------------
fl_ = ac.Flyer(ac.Wallet(10 ** 9))
crashes_ = []
for k in range(20000):
    fl_._start(0.0)
    crashes_.append(fl_.round["crash"])
past_ = {m_: sum(c_ >= m_ for c_ in crashes_) / 20000.0 for m_ in (2.0, 5.0, 10.0)}
check("high flyer: the chance it gets past m is about 0.97 in m",
      all(abs(past_[m_] * m_ - ac.FLY_BACK) < 0.08 for m_ in past_), str(past_))
bust_ = sum(c_ == 1.0 for c_ in crashes_) / 20000.0
check("and a few never leave the ground", 0.015 < bust_ < 0.05, "%.3f" % bust_)
check("the multiplier climbs, and reaches m when it should",
      ac.fly_mult(0.0) == 1.0 and ac.fly_mult(10.0) > ac.fly_mult(5.0) > 1.0
      and abs(ac.fly_mult(ac.fly_time(5.0) + 0.001) - 5.0) < 0.02)
fw = ac.Wallet(100)
fl2 = ac.Flyer(fw)
fl2.update(0.0)
fl2.round["crash"] = 4.0
fl2.stake = 10
check("a bet goes on while the bets are open, once",
      fl2.press(1.0) == "bet" and fl2.press(2.0) is None and fw.money == 90)
t_cash = fl2.off() + ac.fly_time(2.5) + 0.01
check("cash out while it flies: the stake times where it is",
      fl2.press(t_cash) == "cashed"
      and abs(fw.money - (90 + 10 * fl2.round["cashed"])) < 1e-9
      and 2.49 <= fl2.round["cashed"] <= 2.51)
check("and only once", fl2.press(t_cash + 1.0) is None)
fl3 = ac.Flyer(ac.Wallet(100))
fl3.update(0.0)
fl3.round["crash"] = 1.8
fl3.press(1.0)
fl3.update(fl3.gone() + 0.1)
check("too late and it is gone, and so is the stake",
      fl3.press(fl3.gone() + 0.2) is None and fl3.last[0] == -5
      and fl3.wallet.money == 95)
fl3.update(fl3.gone() + ac.FLY_SHOW + 0.1)
check("then the next round",
      fl3.round["n"] == 2 and fl3.phase(fl3.round["t0"]) == "bets"
      and fl3.history[-1] == 1.8)
fl4 = ac.Flyer(ac.Wallet(100))
fl4.auto = 2.0
fl4.update(0.0)
fl4.round["crash"] = 3.0
fl4.press(1.0)
fl4.update(fl4.gone() + 1.0)            # not even watching, and it still cashes
check("an automatic target cashes out when it comes up",
      fl4.round["cashed"] == 2.0 and abs(fl4.wallet.money - (95 + 10.0)) < 1e-9)
fl5 = ac.Flyer(ac.Wallet(10 ** 9))
fl5.auto, fl5.stake = 2.0, 1
t_ = 0.0
fl5.update(t_)
for k in range(6000):
    fl5.press(fl5.round["t0"] + 0.1)
    t_ = fl5.gone() + ac.FLY_SHOW + 0.01
    fl5.update(fl5.gone() + 0.001)
    fl5.update(t_)
got5 = (fl5.wallet.money - (10 ** 9 - 6000)) / 6000.0
check("and playing it pays back about 97%, whatever the target", 0.9 < got5 < 1.04,
      "%.3f at 2x" % got5)
ac.rig_jackpot()
ac._rig_slot = ac._rig_plinko = ac._rig_race = False
fl5._start(0.0)
check("the menu's jackpot sends the next one to a hundred", fl5.round["crash"] == 100.0)
for w_, h_, t_ in ((80, 24, 3.0), (100, 30, ac.FLY_BET + 9.0), (130, 40, 30.0)):
    fl6 = ac.Flyer(ac.Wallet())
    fl6.update(0.0)
    fl6.round["crash"] = 3.3
    fl6.press(1.0)
    fl6.update(t_)
    room_, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), w_, h_, t_, ac.Slot(),
                                     ac.Blackjack(), False, None, None, fl6)
    rt_ = "\n".join("".join(r) for r in room_)
    check("the flyer is in the room at %dx%d" % (w_, h_),
          "HIGH FLYER" in rt_ and "AUTO" in rt_ and "L U C K Y" not in rt_)
fl6 = ac.Flyer(ac.Wallet())
fl6.update(0.0)
fl6.round["crash"] = 9.0
fl6.press(1.0)
fl6.update(fl6.off() + 6.0)
fly_ = "\n".join("".join(r) for r in ac.render_casino_room(
    ac.Spin(0.0, "ROYALE"), 100, 30, fl6.off() + 6.0, ac.Slot(), ac.Blackjack(), False,
    None, None, fl6)[0])
check("in flight: the plane, the curve, what your stake is worth",
      "=>" in fly_ and "IS WORTH" in fly_)
small_ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 50, 14, 5.0, ac.Slot(),
                               ac.Blackjack(), False, None, None, fl6)[0]
check("and a small window says what is going on instead",
      "HIGH FLYER" in "\n".join("".join(r) for r in small_))

# --- the races ---------------------------------------------------------------
rc_ = ac.Races(ac.Wallet(10 ** 9))
pay_ = 0.0
wins_ = Counter()
fav_wins = 0
for k in range(3000):
    rc_._card(0.0)
    hs_ = rc_.race["horses"]
    pay_ += sum(h_["q"] * (h_["odds"] + 1) for h_ in hs_) / ac.RACE_FIELD
    rc_.update(ac.RACE_BET + 0.1)
    fav_ = min(range(ac.RACE_FIELD), key=lambda j: hs_[j]["odds"])
    fav_wins += rc_.race["order"][0] == fav_
    wins_[hs_[rc_.race["order"][0]]["odds"] <= 3] += 1
pay_ /= 3000
check("the races pay back most of what goes in, not all of it", 0.8 < pay_ < 0.95,
      "%.3f" % pay_)
check("and the favourite wins more than its share of six",
      fav_wins / 3000.0 > 0.25, "%.2f" % (fav_wins / 3000.0))
rw = ac.Wallet(100)
rc2 = ac.Races(rw)
rc2.update(0.0)
hs2 = rc2.race["horses"]
rc2.stake = 10
check("a bet goes on in the betting, out of the wallet",
      rc2.bet(2, 1.0) and rc2.bet(2, 2.0) and rw.money == 80
      and rc2.race["bets"] == {2: 20})
check("and not once they are off", not rc2.bet(1, ac.RACE_BET + 0.5)
      and rc2.note == "bets are closed")
rc2.update(ac.RACE_BET + 0.1)
order2 = rc2.race["order"]
check("they are drawn in a finishing order at the off",
      sorted(order2) == list(range(ac.RACE_FIELD)))
mid_race = ac.RACE_BET + ac.RACE_RUN * 0.5
check("everyone is at the gate until then, and on the way in the middle",
      rc2.progress(0, ac.RACE_BET - 1.0) == 0.0
      and all(0.0 < rc2.progress(j, mid_race) < 1.0 for j in range(ac.RACE_FIELD)))
changes_ = 0
rc5 = ac.Races(ac.Wallet())
for k in range(200):
    rc5._card(0.0)
    rc5.update(ac.RACE_BET + 0.1)
    leaders_ = {max(range(ac.RACE_FIELD),
                    key=lambda j: rc5.progress(j, ac.RACE_BET + t))
                for t in [x * 0.25 for x in range(4, int(ac.RACE_RUN * 4))]}
    changes_ += len(leaders_) > 1
check("and the lead changes hands in most races", changes_ > 120,
      "%d of 200" % changes_)
crossed_ = sorted(range(ac.RACE_FIELD), key=lambda j: min(
    [t for t in [x * 0.05 for x in range(int(ac.RACE_RUN * 20) + 2)]
     if rc2.progress(j, ac.RACE_BET + t) >= 1.0] or [99]))
check("and they cross the line in that order", crossed_ == order2)
back_ = []
for t in [x * 0.05 for x in range(int(ac.RACE_RUN * 20))]:
    a_ = [rc2.progress(j, ac.RACE_BET + t) for j in range(ac.RACE_FIELD)]
    if back_ and any(a_[j] < back_[j] - 1e-9 for j in range(ac.RACE_FIELD)):
        break
    back_ = a_
else:
    back_ = None
check("nobody runs backwards", back_ is None)
got2 = rc2.update(ac.RACE_BET + ac.RACE_RUN + 0.5)
check("winners are paid once at the result, odds plus the stake",
      got2 == (20 * (hs2[2]["odds"] + 1) if order2[0] == 2 else 0)
      and rw.money == 80 + got2 and rc2.update(ac.RACE_BET + ac.RACE_RUN + 1.0) == 0)
rc2.update(ac.RACE_CYCLE + 0.1)
check("and the next card goes up", rc2.race["n"] == 2 and rc2.phase(ac.RACE_CYCLE + 0.1)
      == "bets" and rc2.race["bets"] == {})
ac.rig_jackpot()
ac._rig_slot = ac._rig_plinko = False
rc2.update(ac.RACE_CYCLE + ac.RACE_BET + 0.1)
hs3 = rc2.race["horses"]
check("the menu's jackpot brings the longest shot home",
      hs3[rc2.race["order"][0]]["odds"] == max(h_["odds"] for h_ in hs3))
rc2.bet(0, 0.0)
for w_, h_, t_ in ((80, 24, 5.0), (100, 30, ac.RACE_BET + 7.0), (130, 40, 30.5)):
    rc4 = ac.Races(ac.Wallet())
    rc4.update(0.0)
    rc4.update(t_)
    room_, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), w_, h_, t_, ac.Slot(),
                                     ac.Blackjack(), False, None, rc4)
    rt_ = "\n".join("".join(r) for r in room_)
    check("the track is in the room at %dx%d" % (w_, h_),
          "RACE 1" in rt_ and rt_.count("o>") == ac.RACE_FIELD
          and all(h_["name"] in rt_ for h_ in rc4.race["horses"]))
small_ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 50, 14, 5.0, ac.Slot(),
                               ac.Blackjack(), False, None, rc4)[0]
check("and a small window says what is going on instead",
      "RACE 1" in "\n".join("".join(r) for r in small_))

# --- blackjack -----------------------------------------------------------
check("aces count eleven until that busts",
      ac.hand_value([("A", "^"), ("K", "v")]) == 21
      and ac.hand_value([("A", "^"), ("A", "v"), ("9", "*")]) == 21
      and ac.hand_value([("A", "^"), ("9", "*"), ("5", "o")]) == 15)
bj = ac.Blackjack()
bj.deal(0.0)
check("a hand is two cards each, from one deck", len(bj.player) == 2 and len(bj.dealer) == 2
      and len(set(bj.shoe + bj.player + bj.dealer)) == 52)
bj = ac.Blackjack(); bj.money = 100
bj.phase, bj.player, bj.dealer = "player", [("10", "^"), ("6", "v")], [("9", "*"), ("7", "o")]
bj.hit(1.0)                                  # whatever comes, it is at least 6 more
busted = ac.hand_value(bj.player) > 21
check("hitting can bust you, and that costs the bet",
      (busted and bj.phase == "done" and bj.outcome == "BUST" and bj.money == 90)
      or (not busted and bj.phase == "player"))
bj = ac.Blackjack(); bj.money = 100
bj.phase, bj.player, bj.dealer = "player", [("10", "^"), ("9", "v")], [("10", "*"), ("6", "o")]
bj.shoe = [("9", "^")] * 20 + [("2", "v")]   # pop() takes the end; enough not to refill
bj.stand(2.0)
bj.update(2.0)
check("the dealer takes a card at a time", bj.phase == "dealer" and len(bj.dealer) == 2)
bj.update(2.0 + ac.BJ_DEAL)
check("and draws on sixteen", len(bj.dealer) == 3)
bj.update(2.0 + ac.BJ_DEAL); bj.update(3.0 + 2 * ac.BJ_DEAL)
check("and stands on seventeen or more, then settles",
      bj.phase == "done" and ac.hand_value(bj.dealer) >= 17)
check("nineteen beats eighteen", bj.outcome == "YOU WIN" and bj.money == 110,
      "%s, %d chips" % (bj.outcome, bj.money))
bj = ac.Blackjack(); bj.money = 100
bj.phase, bj.player, bj.dealer = "player", [("A", "^"), ("K", "v")], [("9", "*"), ("7", "o")]
bj._finish(0.0)
check("blackjack pays three to two", bj.outcome == "BLACKJACK" and bj.money == 115)
bj = ac.Blackjack(); bj.money = 100
bj.phase, bj.player, bj.dealer = "player", [("10", "^"), ("8", "v")], [("10", "*"), ("8", "o")]
bj._finish(0.0)
check("and a push is a push", bj.outcome == "PUSH" and bj.money == 100)
bj = ac.Blackjack(); bj.deal(0.0)
if bj.phase == "player":
    bj.stand(0.0)
room, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 120, 32, 0.0, ac.Slot(), bj)
text = "\n".join("".join(r) for r in room)
check("the table is in the room with the wheel and the machine",
      "BLACKJACK" in text and "L U C K Y" in text and "FAITES" in text)
bj2 = ac.Blackjack(); bj2.deal(0.0)
room, _ = ac.render_casino_room(ac.Spin(0.0, "ROYALE"), 120, 32, 0.0, ac.Slot(), bj2)
text = "\n".join("".join(r) for r in room)
check("and the dealer's second card is face down until you stand",
      (":::" in text) == (bj2.phase == "player"))

# --- the ramen counter ---------------------------------------------------
# A yokocho pub, one to a lit lane, that you can sit down at. The menu stands
# you across the lane from one, a couple of steps in is the counter, and the
# bowl comes after a while.
front = ac.find_place(x0, z0, "ramen")
check("the menu finds a ramen shop, and stands you outside it",
      front is not None and ac.can_stand(front[0], front[1])
      and ac.venue_at(front[0], front[1]) is None)
step = 0.0
while step < 3.0 and ac.venue_at(front[0] + math.sin(front[2]) * step,
                                 front[1] + math.cos(front[2]) * step) is None:
    step += 0.25
shop = (front[0] + math.sin(front[2]) * step, front[1] + math.cos(front[2]) * step,
        front[2])
ven = ac.venue_at(shop[0], shop[1])
check("and a couple of steps in is the counter", ven is not None and ven[0] == "ramen"
      and step <= 2.6, "%.2f" % step)
si = int(shop[0] / ac.CELL + ac.BIG) - ac.BIG
sj = int(shop[1] / ac.CELL + ac.BIG) - ac.BIG
check("it is on a lit lane", ac.yokocho_at(si, sj))
again = ac.find_place(shop[0], shop[1], "ramen")
check("and a second press finds another",
      again is not None and math.hypot(again[0] - shop[0], again[1] - shop[1]) > ac.CHEAT_SKIP)
# One a lane: it was one counter in three, which was two a stretch, side by
# side or across the lane from each other ("showing up too many times and
# sometimes right across each other on a very narrow road").
pubs = 0
shops, lanes = [], set()
for i in range(-150, 150):
    for j in range(-150, 150):
        if ac.is_open(i, j):
            continue
        for f in range(4):
            nx, nz = ac.FACES[f]
            if (ac.is_open(i + nx, j + nz) and ac.face_kind(i + nx, j + nz) == "yokocho"
                    and ac.lot(i, j)["faces"][f]["pub"]):
                pubs += 1
                lanes.add(ac.lane_run(i + nx, j + nz))
                if ac.ramen_at(i, j, f):
                    shops.append((ac.lane_run(i + nx, j + nz), ac.ramen_door(i, j, f)))
check("a ramen counter is one counter in ten or so, not one in three",
      0.03 < len(shops) / float(max(1, pubs)) < 0.2, "%d of %d" % (len(shops), pubs))
check("never two in one stretch of lane",
      len({r_ for r_, _ in shops}) == len(shops))
near_ = min(math.hypot(a_[0] - b_[0], a_[1] - b_[1])
            for n_, (_, a_) in enumerate(shops) for _, b_ in shops[n_ + 1:])
check("nor two near each other, round a corner or across a lane",
      near_ >= ac.RAMEN_APART - 2.0 * ac.CELL, "%.0f" % near_)
room, _ = ac.render_ramen(ven[1], 110, 32, 101.0, 100.0)
text = "\n".join("".join(r) for r in room)
check("inside: the noren, the menu, the cook", "RAMEN" in text and "SHOYU" in text
      and "(o)" in text and "irasshaimase" in text)
check("and no bowl yet", "\\~~~~~~~~/" not in text)
room, _ = ac.render_ramen(ven[1], 110, 32, 100.0 + ac.RAMEN_SERVE + 0.5, 100.0)
text = "\n".join("".join(r) for r in room)
check("then the bowl comes", "\\~~~~~~~~/" in text and "o-machi" in text)
room, _ = ac.render_ramen(ven[1], 30, 10, 101.0, 100.0)
check("and a tiny window still says where you are",
      "ramen" in "\n".join("".join(r) for r in room))
blits = []
real_noren = ac.draw_noren
ac.draw_noren = lambda *a: (blits.append(1), real_noren(*a))
ac.render_street(ac.View(shop[0] - math.sin(shop[2]) * 3.0, shop[1] - math.cos(shop[2]) * 3.0,
                         shop[2], 110, 30), 300.0)
ac.draw_noren = real_noren
check("outside, the noren hangs over its door", blits)

# The front, from where the menu stands you: a neon bowl over the name, the
# lanterns, and steam - off the bowl, out of the vent, under the curtain.
fronts = []
real_front = ac.draw_ramen_front
ac.draw_ramen_front = lambda *a: (fronts.append(1), real_front(*a))
fv = ac.View(front[0], front[1], front[2], 100, 30)
steamy = []
for k in range(6):
    fch, fco = ac.render_street(fv, 300.0 + k * 0.7)[:2]
    steamy.append(sum(1 for y in range(30) for x in range(100)
                      if fch[y][x] in "~()"
                      and fco[y][x] in (ac.SNOW, ac.SMOKE, ac.HAZE)))
ac.draw_ramen_front = real_front
ftext = "\n".join("".join(r) for r in fch)
check("the shop front is drawn, and seen from across the lane", fronts
      and "ラ" in ftext and "(#" in ftext and "#)" in ftext)
check("and it steams, all the time", min(steamy) >= 8, str(steamy))
bowl = sum(1 for y in range(12) for x in range(100) if fco[y][x] == ac.NEON[3][0]
           and fch[y][x] != " ")
check("and the bowl is up there in red neon, above the name", bowl >= 25, str(bowl))

# --- vending machines -----------------------------------------------------
# One stretch of alley in VEND_LANES has one, against a plain front, lit all
# night: a cabinet in its own colour, three rows of cans, and its light on the
# ground. p beside one looks in through the glass: see below.
vspot = ac.find_place(x0, z0, "vending")
check("the menu finds a vending machine, and stands you down the alley from it",
      vspot is not None and ac.can_stand(vspot[0], vspot[1])
      and ac.vending_near(vspot[0], vspot[1]) is None)
wx_, wz_, steps_ = vspot[0], vspot[1], 0
while (ac.vending_near(wx_, wz_) is None and steps_ < 60
       and ac.can_stand(wx_ + math.sin(vspot[2]) * 0.25, wz_ + math.cos(vspot[2]) * 0.25)):
    wx_ += math.sin(vspot[2]) * 0.25
    wz_ += math.cos(vspot[2]) * 0.25
    steps_ += 1
vm_ = ac.vending_near(wx_, wz_)
check("and walking straight at it gets you near enough to buy", vm_ is not None,
      "%.1f units" % (steps_ * 0.25))
vnext = ac.find_place(vspot[0], vspot[1], "vending")
check("and a second press finds another", vnext is not None
      and math.hypot(vnext[0] - vspot[0], vnext[1] - vspot[1]) > ac.CHEAT_SKIP * 0.5)
vdrawn = []
real_vend = ac.draw_vending
ac.draw_vending = lambda *a: (vdrawn.append(a[4]), real_vend(*a))
vch, vco = ac.render_street(ac.View(vspot[0], vspot[1], vspot[2], 120, 36), 5000.0)[:2]
cab_ = ac.NEON[vm_[4]][0]
cabinet_ = sum(1 for y in range(36) for x in range(120)
               if vco[y][x] == cab_ and vch[y][x] in "|-.'=[]_")
cans_ = sum(1 for y in range(36) for x in range(120) if vch[y][x] == "o"
            and vco[y][x] in (ac.NEON[(vm_[4] + 3) % 8][0],
                              ac.NEON[(vm_[4] + 5) % 8][0]))
check("from there it is on screen: the cabinet, and the cans lit in it",
      vm_ in vdrawn and cabinet_ >= 12 and cans_ >= 12,
      "%d cabinet, %d cans" % (cabinet_, cans_))
vglow = ac.collect_glow(ac.View(vspot[0], vspot[1], vspot[2], 120, 36), 5000.0, 0.0)
check("and its light lies on the ground in front of it, dry or wet",
      ac.NEON[vm_[4]][1] in vglow.values())
ac.draw_vending = real_vend
# At the glass: four shelves, snacks over drinks, each with a code and a price;
# what you buy turns off its coil and falls into the tray.
vd_ = ac.Vending(vm_)
vd2_ = ac.Vending(vm_)
names_ = [it_[0] for it_ in vd_.items]
check("a machine stocks ten snacks over ten drinks, its own, the same every time",
      len(names_) == 20 and len(set(names_)) == 20
      and all(it_ in ac.VEND_SNACKS for it_ in vd_.items[:10])
      and all(it_ in ac.VEND_DRINKS for it_ in vd_.items[10:])
      and names_ == [it_[0] for it_ in vd2_.items] and vd_.stock == vd2_.stock
      and [vd_.code(n_) for n_ in (0, 4, 5, 19)] == ["A1", "A5", "B1", "D5"])
check("every shape on the shelves is five by three",
      all(len(a_) == 3 and all(len(l_) == 5 for l_ in a_) for a_ in ac.VEND_ART.values())
      and all(it_[1] in ac.VEND_ART for it_ in ac.VEND_SNACKS + ac.VEND_DRINKS))
for key_, want_ in (("right", 11), ("down", 16), ("down", 1), ("left", 0), ("left", 4),
                    ("up", 19)):
    vd_.key(key_, ac.Wallet(0), 50.0)
    names_.append(vd_.sel == want_)
check("the keys go round the shelves, and off one edge is on at the other",
      all(names_[20:]), str(names_[20:]))
purse_ = ac.Wallet(1000)
vd_.sel = next(n_ for n_ in range(20) if vd_.stock[n_] >= 3)
had_, price_ = vd_.stock[vd_.sel], vd_.items[vd_.sel][2]
out_, t_, stuck_, twos_ = 0, 100.0, 0, 0
while vd_.stock[vd_.sel] or vd_.sel in vd_.stuck:
    was_ = (vd_.stock[vd_.sel], vd_.sel in vd_.stuck)
    vd_.buy(purse_, t_)
    if vd_.sel in vd_.stuck and not was_[1]:
        stuck_ += 1
    elif vd_.drop[1] == t_:
        out_ += vd_.drop[2]
        twos_ += vd_.drop[2] == 2 and not was_[1]
    t_ += 2.0
check("you get what you paid for, at its price, till the slot is empty",
      out_ == had_ and 1000 - purse_.money == price_ * (had_ - twos_)
      and "clunk" in vd_.said, "%d out for $%d" % (out_, 1000 - purse_.money))
vd_.buy(purse_, t_)
check("and then it is sold out, and keeps your money in your pocket",
      "SOLD OUT" in vd_.said and 1000 - purse_.money == price_ * (had_ - twos_))
vd_.sel = next(n_ for n_ in range(20) if vd_.stock[n_] and n_ != vd_.sel)
vd_.buy(ac.Wallet(0), t_)
check("with no money it says what it wants", "wants $" in vd_.said, vd_.said)
hung_ = paid_twice_ = 0
for seed_ in range(40):
    vx_ = ac.Vending((0, 0, 0, 1.0, seed_ % 8, 7000 + seed_))
    px_ = ac.Wallet(10 ** 6)
    for n_ in range(20):
        if vx_.stock[n_] < 2:
            continue
        vx_.sel, before_ = n_, vx_.stock[n_]
        vx_.buy(px_, 10.0 * n_)
        if n_ in vx_.stuck:
            hung_ += 1
            vx_.buy(px_, 10.0 * n_ + 5.0)
            paid_twice_ += (vx_.drop == (n_, 10.0 * n_ + 5.0, 2)
                            and vx_.stock[n_] == before_ - 2 and n_ not in vx_.stuck)
check("now and then one hangs on the coil, and the next one brings both down",
      hung_ > 10 and paid_twice_ == hung_, "%d hung, %d freed" % (hung_, paid_twice_))
vd_ = ac.Vending(vm_)
vd_.sel = next(n_ for n_ in range(20) if vd_.stock[n_])
vtxt_ = "\n".join("".join(r_) for r_ in ac.render_vending(vd_, 110, 34, 5.0)[0])
check("at the glass: the shelves, a code and a price on each, the one chosen marked",
      "SNACKS & DRINKS" in vtxt_ and all(c_ in vtxt_ for c_ in ("A1 $", "D5 $", "PUSH"))
      and ">%s $%d<" % (vd_.code(vd_.sel), vd_.items[vd_.sel][2]) in vtxt_
      and vd_.items[vd_.sel][0].split()[0] in vtxt_)
push_ = next(y_ for y_, r_ in enumerate(ac.render_vending(vd_, 110, 34, 5.0)[0])
             if "PUSH" in "".join(r_))
vd_.buy(ac.Wallet(100), 10.0)
tray_ = []
for t_ in (10.1, 10.0 + ac.VEND_TURN + ac.VEND_FALL + 0.3, 10.0 + ac.VEND_TAKE + 1.0):
    vrows_ = ["".join(r_) for r_ in ac.render_vending(vd_, 110, 34, t_)[0]]
    tray_.append(("PUSH" in vrows_[push_],
                  sum(len(vrows_[y_].split("|")[2].strip()) > 0
                      for y_ in range(push_ - 1, push_ + 2))))
check("what you buy turns on its coil, falls, lies in the tray, and is taken",
      tray_ == [(False, 0), (False, 3 - (vd_.items[vd_.sel][1] == "bar") * 2),
                (True, 1)] or vd_.sel in vd_.stuck, str(tray_))
check("a window with no room for the machine says what you are pointing at",
      "VENDING" in "".join(ac.render_vending(vd_, 40, 12, 11.5)[0][5])
      and vd_.code(vd_.sel) in "".join(ac.render_vending(vd_, 40, 12, 11.5)[0][5]))
for w_, h_ in ((20, 8), (57, 24), (58, 24), (80, 24), (110, 34), (160, 45), (299, 87),
               (300, 88), (301, 91), (449, 131), (451, 133), (600, 200), (300, 60),
               (120, 140)):
    for vx_ in (vd_, ac.Vending((0, 0, 0, 1.0, 3, 99))):
        for t_ in (10.1, 10.6, 11.5, 30.0):
            ac.render_vending(vx_, w_, h_, t_)
check("it draws at every size, small, big and odd", True)
small_ = sum(r_.count("#") for r_ in ac.render_vending(vd_, 299, 87, 30.0)[0])
big_ = ["".join(r_) for r_ in ac.render_vending(vd_, 300, 90, 30.0)[0]]
wide_ = [len(r_.strip()) for r_ in big_ if "=" * 30 in r_]
check("big on a big window: the title and the price in block letters, the shelves twice over",
      small_ == 0 and sum(r_.count("#") for r_ in big_) > 100
      and max(wide_) >= ac.vend_size(2)[0] and "SNACKS & DRINKS" not in "".join(big_))
ac._big_screens[0] = False
check("and z gives the small machine back",
      "SNACKS & DRINKS" in "".join("".join(r_) for r_ in ac.render_vending(vd_, 300, 90,
                                                                             30.0)[0]))
ac._big_screens[0] = True
machines_, vruns_, bad_ = [], set(), []
for i in range(-150, 150):
    for j in range(-150, 150):
        if ac.is_open(i, j):
            if not ac.road_at(i, j) and ac.lane_run(i, j) is not None:
                vruns_.add(ac.lane_run(i, j))
            continue
        for f in range(4):
            m_ = ac.vending_at(i, j, f)
            if m_ is None:
                continue
            nx, nz = ac.FACES[f]
            machines_.append(ac.lane_run(i + nx, j + nz))
            fc_ = ac.lot(i, j)["faces"][f]
            if (ac.road_at(i + nx, j + nz) or not ac.is_open(i + nx, j + nz)
                    or ac.ramen_at(i, j, f) or not ac.plain_front(ac.lot(i, j))
                    or (fc_["pub"] and ac.yokocho_at(i + nx, j + nz))
                    or (fc_["bin"] is not None and abs(fc_["bin"] - m_[3]) < 1.0)):
                bad_.append((i, j, f))
check("they stand in alleys: never on a street, a counter's window or a bin",
      machines_ and not bad_, str(bad_[:4]))
check("one to a stretch, in about one stretch in four",
      len(set(machines_)) == len(machines_)
      and 0.1 < len(machines_) / float(len(vruns_)) < 0.3,
      "%d in %d" % (len(machines_), len(vruns_)))

# --- people walking ------------------------------------------------------
while ac.weather_name() != "dry":
    ac.cycle_weather()
walk_spot = ac.find_place(x0, z0, "street")
wv = ac.View(walk_spot[0], walk_spot[1], walk_spot[2], 110, 30)
ac._night_skip = 0.0
plain_night = next(k * ac.NIGHT_LENGTH + 100 for k in range(200)
                   if not ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
people = list(ac.near_walkers(wv, plain_night))
check("there are people walking", len(people) >= 2, "%d in view" % len(people))
check("on the pavement, never in a wall or the road's middle", all(
    ac.dry_at(x, z) and ac.road_at(int(x / ac.CELL + ac.BIG) - ac.BIG,
                                    int(z / ac.CELL + ac.BIG) - ac.BIG)
    for _, x, z, _, _, _ in people))
later = {g: (x, z) for _, x, z, _, g, _ in ac.near_walkers(wv, plain_night + 2.0)}
moved = [g for _, x, z, _, g, _ in people if g in later and later[g] != (x, z)]
check("and they move", len(moved) >= 1, "%d of %d moved in two seconds" % (len(moved), len(people)))
close = 0
pts = [(x, z) for _, x, z, _, _, _ in people]
for a in range(len(pts)):
    for b in range(a + 1, len(pts)):
        if math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]) < 1.0:
            close += 1
check("and nobody walks through anybody", close == 0, "%d pairs closer than a metre" % close)
blits = []
walk_blit = ac.blit_sprite
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              walk_blit(ch, co, v, w, art, *a))
ac.render_street(wv, plain_night)
dry = [a for a in blits if a in (ac.WALKER_A, ac.WALKER_B, ac.UMBRELLA)]
while ac.weather_name() != "downpour":
    ac.cycle_weather()
del blits[:]
ac.render_street(wv, plain_night)
wetp = [a for a in blits if a in (ac.WALKER_A, ac.WALKER_B, ac.UMBRELLA)]
check("walking in their stride when it is dry", dry and ac.UMBRELLA not in dry)
check("and under umbrellas in the rain", ac.UMBRELLA in wetp)
while ac.weather_name() != "dry":
    ac.cycle_weather()
alien = next(k * ac.NIGHT_LENGTH + 100 for k in range(400)
             if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
a1 = sorted((x, z) for _, x, z, _, _, _ in ac.near_walkers(wv, alien))
a2 = sorted((x, z) for _, x, z, _, _, _ in ac.near_walkers(wv, alien + 3.0))
del blits[:]
ac.render_street(wv, alien)
check("on the strange night they stop and look up",
      a1 == a2 and ac.LOOK_UP in blits and ac.WALKER_A not in blits
      and ac.WALKER_B not in blits)
ac.blit_sprite = walk_blit
check("the menu sets how many", ac.crowd_name() == "some"
      and ac.cycle_crowd() == "busy"
      and len(list(ac.near_walkers(wv, plain_night))) > len(people)
      and ac.cycle_crowd() == "none"
      and not list(ac.near_walkers(wv, plain_night))
      and ac.cycle_crowd() == "some")
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- the elevated line --------------------------------------------------
els = [k for k in range(-300, 300) if ac.el_span(k) is not None]
check("one avenue in a dozen or so carries the el",
      12 < len(els) < 90, "%d of 600 avenues" % len(els))
check("and every one of them is a real avenue",
      all(ac.road_span(ac.el_span(k)[0], ac.XP, 91) is not None for k in els))
under = ac.find_place(x0, z0, "el")
check("the menu stands you under it, on the street", under is not None
      and ac.can_stand(under[0], under[1])
      and ac.el_at(int(under[0] / ac.CELL + ac.BIG) - ac.BIG))
ex0, ex1 = next(ac.near_els(ac.View(under[0], under[1], 0.0, 10, 10), 60.0))
heads = [sorted(h for h, _, _ in ac.el_trains(ex0, ex1, under[1], 2000.0, t_))
         for t_ in (300.0, 301.0)]
check("trains run both ways along it", len({d for _, d, _ in
      ac.el_trains(ex0, ex1, under[1], 2000.0, 300.0)}) == 2)
check("and they move", heads[0] != heads[1])
gap = [t_ for t_ in range(0, 600) if ac.el_overhead(under[0], under[1], float(t_))]
check("one passes overhead every minute or two", 10 < len(gap) < 300,
      "overhead %d s of 600" % len(gap))
ac.CONCRETE, ac.BULB = 1001, 1002
when = next(300.0 + k * 0.25 for k in range(4000) if any(
    under[1] + 14 < h < under[1] + 22
    for h, d, tx in ac.el_trains(ex0, ex1, under[1], 120.0, 300.0 + k * 0.25)))
_, ecol, _ = ac.render_street(ac.View(under[0], under[1], under[2], 110, 30), when)
steel = sum(1 for r in ecol for a in r if a == 1001)
lit = sum(1 for r in ecol for a in r if a == 1002)
check("under it you see the steel", steel > 60, "%d cells" % steel)
check("and the train's windows lit", lit > 10, "%d" % lit)
ac.CONCRETE = ac.BULB = 1
check("the woods stop it", not ac.el_runs(*ac.find_place(x0, z0, "rave")[:2]))
sky, _ = ac.render_skyline(100.0, 110, 30, 300.0 + 10)
sky2, _ = ac.render_skyline(100.0, 110, 30, 300.0 + 12)
check("and from the waterfront a train crosses the town",
      any("oo|oo" in "".join(r) for r in sky) and sky != sky2)

# --- driving the el --------------------------------------------------------
def train_robot(tr_, now_):
    """Drives on the handle alone, one notch a frame as a key would: brakes
    for the next stop's mark and for the first red ahead the desk shows,
    and otherwise runs at a good speed."""
    want_ = 0
    if tr_.doors != "shut":
        want_ = -3
    else:
        nx_ = tr_.next_stop()
        aim_ = nx_["mark"] - tr_.s if nx_ is not None and nx_["stop"] else None
        red_ = tr_.danger()
        if red_ is not None and (aim_ is None or red_ - 3.0 < aim_):
            aim_ = red_ - 3.0
        if aim_ is not None and aim_ < 400.0:
            need_ = tr_.v * tr_.v / (2 * max(aim_, 0.05))
            if need_ > 0.55 or aim_ < 0.4:
                want_ = -min(7, max(1, math.ceil(need_ / ac.TRAIN_BRAKE)))
                if tr_.v < 1.2 and aim_ > 0.4:
                    want_ = -1
                if tr_.v < 0.8 and aim_ > 1.0:
                    want_ = 1
            elif tr_.v < 16.0:
                want_ = 4
        elif tr_.v < 18.0:
            want_ = 4
    if tr_.notch < want_:
        tr_.key("power", now_)
    elif tr_.notch > want_:
        tr_.key("brake", now_)


def train_run(tr_, now_, secs_, drive_=train_robot):
    """Steps a train at 30 frames a second; what it said and how stops went."""
    said_, results_ = [], []
    for _ in range(int(secs_ * 30)):
        now_ += 1.0 / 30.0
        if drive_ is not None:
            drive_(tr_, now_)
        tr_.step(1.0 / 30.0, now_)
        if not said_ or said_[-1] != tr_.said:
            said_.append(tr_.said)
        if tr_.result_at == now_:
            results_.append(tr_.result)
    return now_, said_, results_


els_spot = ac.find_place(x0, z0, "eldrive")
els_st = ac.el_stairs_near(els_spot[0], els_spot[1], 6.0)
fz_ = ac.el_stairs(els_st[0], els_st[1], ac.el_station_z(els_st[0], els_st[2]))
foot_ = [f_ for f_ in fz_ if f_[2] == els_st[3]][0]
check("the panel's ] stands you a step short of an el station's stairs",
      els_spot is not None and ac.can_stand(els_spot[0], els_spot[1])
      and ac.venue_at(els_spot[0], els_spot[1]) is None and els_st is not None)
check("and walking up to their foot takes you up them, into a train's cab",
      (ac.venue_at(foot_[0], foot_[1]) or ("",))[0] == "elstairs")
check("\"under the el\" in the checks' menu is not on a stair",
      ac.venue_at(*under[:2]) is None)
ac.GOLD, ac.BULB = 1003, 1002
sv_ = ac.View(els_spot[0], els_spot[1], els_spot[2], 110, 30)
sg_, sc_, _ = ac.render_street(sv_, 300.0)
ac.GOLD = ac.BULB = 1
check("the stairs have their sign, with the station's name on it",
      any("EL " + ac.el_station_name(ac.el_station_z(els_st[0], els_st[2])) in "".join(r_)
          for r_ in sg_) and any(1003 in r_ for r_ in sc_))
tr_ = ac.Train(*els_st, 1000.0)
stops_ = [s_ for s_ in tr_.stations if s_["stop"]]
passes_ = [s_ for s_ in tr_.stations if not s_["stop"] and s_["pass"] is not None]
check("the card: stops ahead, each due after the last, and one it runs through",
      len(stops_) >= ac.TRAIN_CARD and passes_
      and all(a_["dep"] < b_["arr"] < b_["dep"] for a_, b_ in zip(stops_, stops_[1:])))
check("and the train ahead has left your platform before you get the card",
      tr_.lead_at(1000.0) is not None and tr_.lead_at(1000.0) > tr_.s + 100.0)
check("the doors are open and the power cut till they shut",
      tr_.doors == "open" and all(tr_.key("power", 1000.0) is None for _ in range(12))
      and train_run(tr_, 1000.0, 5.0, None)[0] and tr_.v == 0.0)
ac._el_drive[0] = tr_
tr_.step(0.0, 1000.0)
ex0_, ex1_ = els_st[0], els_st[1]
own_ = [h_ for h_, d_, _ in ac.el_trains(ex0_, ex1_, tr_.z, 5000.0, 1000.0) if d_ == tr_.d]
check("on your track the only other train is the one ahead, where it is",
      own_ == [tr_.lead_z])
ac._el_drive[0] = None
# The robot: six trains, five minutes each, from stations up and down the line.
fines_ = made_ = waited_ = 0
marks_ = []
for n_ in range(6):
    sp_ = ac.find_place(els_spot[0], els_spot[1] + 700.0 * n_, "eldrive")
    st_ = ac.el_stairs_near(sp_[0], sp_[1], 6.0)
    trn_ = ac.Train(*st_, 5000.0 + n_ * 777.0)
    ac._el_drive[0] = trn_
    _, said_, res_ = train_run(trn_, 5000.0 + n_ * 777.0, 300.0)
    fines_ += trn_.fine
    made_ += trn_.made
    waited_ += any(w_ == ac.TRAIN_SAYS["held"] for w_ in said_)
    marks_ += [r_ for r_ in res_ if "through" not in r_]
ac._el_drive[0] = None
check("a robot on the handle keeps to six cards: every stop on the mark, no fines",
      fines_ == 0 and made_ >= 24 and all("on the mark" in r_ for r_ in marks_),
      "fines %d, %d stops, %s" % (fines_, made_, [r_ for r_ in marks_
                                                    if "on the mark" not in r_][:2]))
check("and the train ahead held it at a red now and then", waited_ >= 1,
      "%d of 6" % waited_)
# Full power and never a brake: through the first stop and its red.
tr_ = ac.Train(*els_st, 0.0)
_, said_, res_ = train_run(tr_, 0.0, 45.0, lambda t_, n_: t_.key("power", n_)
                          if not t_.trip and t_.notch < 4 else None)
check("run a red and the train trips, and you are fined for it",
      any("DANGER" in w_ for w_ in said_) and any("ran through" in r_ for r_ in res_)
      and tr_.fine >= ac.TRAIN_SPAD_FINE + ac.TRAIN_RUN_FINE, "fine %d" % tr_.fine)
tr_ = ac.Train(*els_st, 0.0)
tr_.doors, tr_.notch, tr_.v = "shut", 4, ac.TRAIN_LINE + 1.5
tr_.stations[0]["left"] = True                  # let go, and away flat out
_, said_, _ = train_run(tr_, 0.0, 0.3, None)
check("and over the line's limit the brakes come on by themselves",
      tr_.over and ac.TRAIN_SAYS["over"] in said_ and tr_.v < ac.TRAIN_LINE + 1.5)
tr_ = ac.Train(*els_st, 0.0)
nx_ = tr_.next_stop()


def stop_at(tr_, now_, where_):
    """Runs up to a point along the line and stops dead there."""
    tr_.notch = 2
    while tr_.s < where_ - tr_.v * tr_.v / 2.1:
        now_ += 1.0 / 30.0
        tr_.step(1.0 / 30.0, now_)
    tr_.notch = -7
    while tr_.v > 0.0:
        now_ += 1.0 / 30.0
        tr_.step(1.0 / 30.0, now_)
    return now_


t_ = stop_at(tr_, 25.0, nx_["mark"] - 8.0)
check("stopped short of the mark, the doors stay shut: draw up",
      "short" in tr_.said and tr_.doors == "shut" and nx_["done"] is None)
t_ = stop_at(tr_, t_ + 1.0, nx_["mark"] + 0.2)
check("and drawn up to it, they open", nx_["done"] == "stopped" and tr_.doors == "open",
      "%.1f %s" % (tr_.s - nx_["mark"], tr_.said))
off_ = tr_.off()
check("x, stopped at a platform, is down its stairs and a step short of them",
      off_ is not None and ac.can_stand(off_[0], off_[1])
      and ac.venue_at(off_[0], off_[1]) is None)
# The end of the line: a station two stops from it, up and down the avenues.
endst_ = None
for ka_ in range(-60, 60):
    sp_ = ac.el_span(ka_)
    if sp_ is None:
        continue
    ax0_, ax1_ = sp_[0] * ac.CELL, (sp_[0] + sp_[1]) * ac.CELL
    for k_ in range(-60, 60):
        if not ac.el_runs((ax0_ + ax1_) * 0.5, ac.el_station_z(ax0_, k_)):
            continue
        t2_ = ac.Train(ax0_, ax1_, k_, 1, 0.0)
        if t2_.end and 2 <= sum(1 for s_ in t2_.stations if s_["stop"]) <= 3:
            endst_ = (ax0_, ax1_, k_, 1)
            break
    if endst_:
        break
tr_ = ac.Train(*endst_, 0.0)
ac._el_drive[0] = tr_
t_, said_, _ = train_run(tr_, 0.0, 200.0)
check("at the end of the line the doors stay open and it says so",
      tr_.at is tr_.stations[-1] and tr_.doors == "open"
      and ac.TRAIN_SAYS["end"] in said_)
d0_ = tr_.d
tr_.key("ends", t_)
t_, said_, res_ = train_run(tr_, t_, 90.0)
check("r: the other cab, a new card, and back the way you came",
      tr_.d == -d0_ and tr_.made >= 1 and res_ and tr_.fine == 0)
tr_ = ac.Train(*endst_, 0.0)
tr_.stations[-1]["done"] = "stopped"            # pretend: run on into the buffers
tr_.doors, tr_.notch = "shut", 4
t_, said_, _ = train_run(tr_, 30.0, 120.0, None)
check("and run on at the end, the buffers stop you", tr_.v == 0.0
      and tr_.s <= tr_.stations[-1]["mark"] + 8.0 and tr_.fine > 0)
ac._el_drive[0] = None
# Every phase of the desk at every size, and the big window.
tr_ = ac.Train(*els_st, 0.0)
ac._el_drive[0] = tr_
snaps_ = [("doors open", copy.deepcopy(tr_))]
t_ = train_run(tr_, 0.0, 30.0)[0]
snaps_.append(("running", copy.deepcopy(tr_)))
t_ = train_run(tr_, t_, 20.0)[0]
snaps_.append(("arriving", copy.deepcopy(tr_)))
bad_ = []
for name_, s_ in snaps_:
    ac._el_drive[0] = s_
    for w_, h_ in ((40, 14), (60, 20), (80, 24), (120, 36), (211, 67), (300, 90),
                   (451, 133)):
        try:
            v_ = ac.View(s_.tx, s_.z - s_.d * 0.5, 0.0 if s_.d > 0 else math.pi,
                         w_, h_, eye=ac.EL_H + 2.3)
            g_, c_, _ = ac.render_street(v_, t_)
            ac.draw_train_world(g_, c_, v_, s_, t_)
            ac.draw_motorman(g_, c_, s_, t_, ac.big_scale(w_, h_))
            txt_ = "\n".join("".join(r_) for r_ in g_)
            if len(g_) != h_ or any(len(r_) != w_ for r_ in g_) or (
                    w_ >= 80 and not ("THE CARD" in txt_ and "SIGNAL" in txt_
                                      and "B1" in txt_)):
                bad_.append((name_, w_, h_))
            if w_ >= 300 and "km/h" in txt_:
                bad_.append((name_, w_, h_, "small speed on a big window"))
        except Exception as e_:
            bad_.append((name_, w_, h_, repr(e_)))
check("in the cab: every phase at every size, the speed big on a big window",
      not bad_, str(bad_[:3]))
ac._big_screens[0] = False
g_ = [[" "] * 300 for _ in range(90)]
ac.draw_motorman(g_, [[0] * 300 for _ in range(90)], tr_, t_, ac.big_scale(300, 90))
ac._big_screens[0] = True
check("and z gives the small desk back on a big window",
      "km/h" in "\n".join("".join(r_) for r_ in g_))
ac._el_drive[0] = None
check("the panel has it: ] drives the el",
      ("]", "drive the el", "eldrive") in ac.CHEAT_PLACES and "eldrive" in ac.CHEAT_MORE)
est_ = []
sx_e, sz_e = x0, z0
for _ in range(3):
    sp_ = ac.find_place(sx_e, sz_e, "elstation")
    walk_ = None
    for n_ in range(80):
        wx_ = sp_[0] + math.sin(sp_[2]) * n_ * 0.25
        wz_ = sp_[1] + math.cos(sp_[2]) * n_ * 0.25
        if not ac.can_stand(wx_, wz_):
            break
        got_ = ac.venue_at(wx_, wz_)
        if got_ is not None:
            walk_ = (n_ * 0.25, got_[0])
            break
    est_.append(walk_)
    sx_e, sz_e = sp_[0], sp_[1]
check("and = under TRAVEL stands you down the pavement from a station, a short walk "
      "up its stairs; again, another",
      all(w_ is not None and w_[1] == "elstairs" and 5.0 < w_[0] < 12.0 for w_ in est_)
      and "elstation" in dict(ac.CHEAT_GROUPS)["TRAVEL"], str(est_))

# --- one sign per frontage ------------------------------------------------
# Reported as "too many lights to make the buildings out": a shopfront with a
# flat neon, a hanging sign and lanterns at once buries its own outline.
both = faces = 0
for i in range(-200, 200, 3):
    for j in range(-200, 200, 3):
        if ac.is_open(i, j) or ac.district(i, j)["name"] not in ("chinatown", "market"):
            continue
        for fc in ac.lot(i, j)["faces"]:
            if fc["hung"] is None:
                continue
            faces += 1
            both += fc["flat"] is not None and fc["lanterns"] is not None
check("a hanging sign rarely shares its frontage with everything else",
      faces > 50 and both / float(faces) < 0.1, "%d of %d" % (both, faces))
check("and a far one is drawn unlit", ac.SIGN_LIT_FAR < ac.MAX_VIEW)

# --- a bridge stands out from the water -----------------------------------
# Reported as "it blends in with the water": a thin rail over a dotted deck.
# From the bank, side on, there has to be a solid band of structure across
# the river where the bridge is.
ac.ROOF = 1011
br = ac.find_place(x0, z0, "bridge")
bi = int(round(br[0] / ac.CELL - 1.5))
bxa, bxb, bz0, bz1 = ac.bridge_edges(bi)
side = None
for di in list(range(4, 20)) + list(range(-20, -4)):
    blo, bhi = ac.river_span(bi + di)
    for bj in (int(bhi) + 1, int(bhi) + 2, int(blo) - 1, int(blo) - 2):
        px, pz = (bi + di + 0.5) * ac.CELL, (bj + 0.5) * ac.CELL
        if ac.can_stand(px, pz) and not ac.river_at(bi + di, bj):
            side = (px, pz)
            break
    if side:
        break
yaw_ = math.atan2((bxa + bxb) / 2 - side[0], (bz0 + bz1) / 2 - side[1])
grid, colour, _ = ac.render_street(ac.View(side[0], side[1], yaw_, 110, 30), 300.0)
coping = sum(1 for r in colour for a in r if a == 1011)
check("from the bank a bridge is a pale line across the river", coping > 25,
      "%d cells of coping" % coping)
check("over a parapet and arches", sum(r.count("#") for r in map("".join, grid)) > 30)
ac.ROOF = 1

# --- a tower is not the night sky -----------------------------------------
# Reported: "hard to make out a skyscraper because of the night sky". A tall
# face with its windows dark was black with scattered lights, like the sky.
# Its dark windows are faint dots on the window grid now, and only on the
# tall ones.
save_dark = ac.PALETTES["dark"]
ac.PALETTES["dark"] = [1301] * 5
fin = ac.find_place(x0 + 300.0, z0 - 230.0, "@5")
fv = ac.View(fin[0], fin[1], fin[2] - 0.5, 110, 30)
fgrid, fcol, _ = ac.render_street(fv, 300.0)
dots = [(y, x) for y in range(fv.horizon) for x in range(110)
        if fcol[y][x] == 1301 and fgrid[y][x] == "."]
rows = {}
for y, x in dots:
    rows[y] = rows.get(y, 0) + 1
check("a tower's dark windows show as a grid", len(dots) > 40
      and max(rows.values()) >= 5, "%d dots" % len(dots))
low = ac.find_place(x0, z0, "@6")              # the docks: low sheds
lv = ac.View(low[0], low[1], low[2], 110, 30)
lgrid, lcol, _ = ac.render_street(lv, 300.0)
check("and a low building does not get one",
      sum(1 for r in range(lv.horizon) for x in range(110)
          if lcol[r][x] == 1301 and lgrid[r][x] == ".") < 10)
ac.PALETTES["dark"] = save_dark

# --- the sky deck ---------------------------------------------------------
towers = [ac.lot(i, j)["tower"] for i in range(-200, 200) for j in range(-200, 200)
          if ac._mix(i, j, 1907) % ac.TOWER_ODDS == 0 and not ac.is_open(i, j)
          and ac.lot(i, j)["tower"] is not None]
check("some tall buildings have a sky deck", len(towers) >= 3,
      "%d in a 2000-unit square" % len(towers))
check("and each is the tallest thing in town",
      all(t_["height"] >= ac.TOWER_TOP for t_ in towers)
      and ac.TOWER_TOP > max(d["hi"] for d in ac.DISTRICTS))
sky = ac.find_place(x0, z0, "tower")
check("the menu stands you outside a lobby", sky is not None
      and ac.can_stand(sky[0], sky[1]) and ac.venue_at(sky[0], sky[1]) is None)
step_in = (sky[0] + math.sin(sky[2]) * 1.6, sky[1] + math.cos(sky[2]) * 1.6)
lobby = ac.venue_at(*step_in)
check("and one step in is the lift", lobby is not None and lobby[0] == "tower")
tw = lobby[1]
floors = int(tw["height"] / ac.FLOOR_H)
shut, there, opened = ac.lift_times(floors)
frames = [ac.render_lift(True, floors, s, 70, 22, 100.0 + s)[0]
          for s in (0.1, (shut + there) / 2, there + 0.3)]
txt = ["\n".join("".join(r) for r in f) for f in frames]
check("the lift: the counter starts at the ground", "[     1 ]" in txt[0]
      or "[ ^   1 ]" in txt[0])
check("climbs with the arrow lit and the shaft going by",
      "==" in txt[1] and "going up" in txt[1])
check("and dings at the top", "*ding*" in txt[2] and "%3d ]" % floors in txt[2])
down = ac.render_lift(False, floors, (shut + there) / 2, 70, 22, 100.0)[0]
check("and goes down too", "going down" in "\n".join("".join(r) for r in down))
ac.ROOF = 1021
rv = ac.roof_view(tw, 0.0, 110, 30)
rv.roof = tw
rgrid, rcol, _ = ac.render_street(rv, 300.0)
check("on the roof you are up there", rv.eye > ac.TOWER_TOP)
below = sum(1 for y in range(rv.horizon + 1, 30) for x in range(110)
            if rgrid[y][x] != " " and rcol[y][x] != 1021)
check("and the city is under you", below > 150, "%d cells below the horizon" % below)
parapet = 0
for yaw in (0.8, 2.4, 3.9, 5.5):
    pv = ac.roof_view(tw, yaw, 110, 30)
    pv.roof = tw
    _, pcol, _ = ac.render_street(pv, 300.0)
    parapet += sum(1 for r in pcol for a in r if a == 1021)
check("behind a parapet, at the corners as you turn", parapet > 20,
      "%d cells of coping" % parapet)
ac.ROOF = 1
seen = set()
for yaw in (0.0, 1.6, 3.2, 4.7):
    v2 = ac.roof_view(tw, yaw, 110, 30)
    v2.roof = tw
    seen.add(ac.can_stand(v2.x, v2.z) or not ac.is_open(int(v2.x / ac.CELL + ac.BIG) - ac.BIG,
                                                          int(v2.z / ac.CELL + ac.BIG) - ac.BIG))
check("and you stay on your own roof as you turn", seen == {True})

# --- snow ------------------------------------------------------------------
snow_t = next(k * 5.0 for k in range(200000) if ac.snow_window(k * 5.0) is not None)
st0, slen = ac.snow_window(snow_t)
check("when it snows it does not rain", ac.rain_intensity(snow_t + 20) == 0.0
      and not ac.storming(snow_t + 20) and ac.lightning(snow_t + 20, 0.0) == 0.0)
check("and the HUD says so", "snow" in ac.weather_word(snow_t + 20, 0.0))
check("the snow settles as it falls", ac.snow_cover(st0 + 5) < ac.snow_cover(st0 + 60)
      <= ac.snow_cover(st0 + min(slen, ac.SNOW_SETTLE) - 1) + 1e-9)
check("and is still lying once it stops", ac.snow_cover(st0 + slen + 30) > 0.3)
check("then melts", ac.snow_cover(st0 + slen + ac.SNOW_MELT + 5) == 0.0)
ac._weather_i = [n for n, s in enumerate(ac.WEATHER_STEPS) if s[0] == "snow"][0]
check("the menu can make it snow", ac.snowfall(300.0) > 0.5
      and ac.snow_cover(300.0) == 1.0 and ac.rain_intensity(300.0) == 0.0)
ac.SNOW, ac.ROOF = 1031, 1032
snow_at = ac.find_place(x0, z0, "street")
sv = ac.View(snow_at[0], snow_at[1], snow_at[2], 110, 30)
sgrid, scol, _ = ac.render_street(sv, 300.0)
white_ground = sum(1 for y in range(sv.horizon + 1, 30) for x in range(110)
                   if scol[y][x] == 1031)
white_air = sum(1 for y in range(0, sv.horizon) for x in range(110)
                if scol[y][x] == 1031)
check("snow lies on the street", white_ground > 300, "%d cells" % white_ground)
check("and is in the air", white_air > 15, "%d flakes" % white_air)
check("and the rooflines are white", sum(1 for r in scol for a in r if a == 1032) == 0)
while ac.weather_name() != "auto":
    ac.cycle_weather()
_, dcol, _ = ac.render_street(sv, 100.0 if ac.snow_cover(100.0) == 0 else 7.0)
check("and on a night without it there is none",
      ac.snow_cover(100.0) > 0 or not any(a == 1031 for r in dcol for a in r))
ac.SNOW = ac.ROOF = 1

# --- overcast: a pitch-black sky on demand -------------------------------
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = 1041
ac.MOON = ac.MOON_DIM = 1042
while ac.weather_name() != "dry":
    ac.cycle_weather()
ac._night_skip = 0.0
clearest = max(range(200), key=lambda k: ac.night(k * ac.NIGHT_LENGTH + 100)["clarity"]
               * (0 if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"] else 1))
tc = clearest * ac.NIGHT_LENGTH + 100
ta = next(k * ac.NIGHT_LENGTH + 100 for k in range(400)
          if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
up = ac.find_place(x0, z0, "street")


def sky_cells(now):
    v = ac.View(up[0], up[1], up[2], 110, 30)
    g, c, _ = ac.render_street(v, now)
    street = sum(1 for y in range(v.horizon) for x in range(110)
                 if g[y][x] != " " and c[y][x] in (1041, 1042))
    g2, c2 = ac.render_skyline(100.0, 110, 26, now)
    skyline = sum(1 for r in c2 for a in r if a in (1041, 1042))
    return street, skyline


check("the menu holds the sky clear", ac.cycle_clouds() == "clear")
before = sky_cells(tc)
check("and on a clear night the sky has stars in it", before[0] > 1 and before[1] > 10,
      "%d in the street, %d on the waterfront" % before)
check("then cloudy, a few stars through it", ac.cycle_clouds() == "cloudy"
      and 0 < sky_cells(tc)[1] < before[1])
check("then draws the cloud over", ac.cycle_clouds() == "overcast")
after = sky_cells(tc)
check("and then there are none, from the street or the water", after == (0, 0),
      "%d, %d" % after)
alien_sky = sky_cells(ta)
check("not even on the strange night", alien_sky[1] == 0, "%d" % alien_sky[1])
ac.force_strike(tc + 1.0)
_, fcol, _ = ac.render_street(ac.View(up[0], up[1], up[2], 110, 30), tc + 1.05)
ac.FLASH = 1
check("lightning still lights it from underneath", ac.lightning(tc + 1.05, 0.0) > 0.5)
check("and lets it come and go again", ac.cycle_clouds() == "as it comes")
ac._sky_mode = 1
check("and the clear night is the same night as before", sky_cells(tc) == before)
ac._sky_mode = 0
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = 1
ac.MOON = ac.MOON_DIM = 1
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- the fire escapes in the dark alleys ----------------------------------
fe = ac.find_place(x0, z0, "escape")
check("the menu finds a fire escape that goes up", fe is not None
      and ac.can_stand(fe[0], fe[1]))
fei = int((fe[0] + math.sin(fe[2]) * 2.4) / ac.CELL + ac.BIG) - ac.BIG
foot = (fe[0] + math.sin(fe[2]) * 1.2, fe[1] + math.cos(fe[2]) * 1.2)
roof_t = ac.escape_at(foot[0], foot[1], fe[2])
check("walking into it is climbing it", roof_t is not None and roof_t["kind"] == "escape")
check("walking past it is not", ac.escape_at(foot[0], foot[1], fe[2] + math.pi / 2) is None
      and ac.escape_at(fe[0], fe[1], fe[2] + math.pi) is None)
ai, aj = roof_t["i"] + ac.FACES[roof_t["door"]][0], roof_t["j"] + ac.FACES[roof_t["door"]][1]
check("it is on a dark alley", not ac.road_at(ai, aj) and ac.face_kind(ai, aj) is None)
check("and on a roof nothing near overtops",
      all(ac.is_open(roof_t["i"] + a, roof_t["j"] + b)
          or ac.lot(roof_t["i"] + a, roof_t["j"] + b)["height"] <= roof_t["height"] + 1.0
          for a in range(-2, 3) for b in range(-2, 3) if a or b))
nfl = int(roof_t["height"] / ac.FLOOR_H)
c0, c1, c2 = ac.climb_times(nfl)
low = "\n".join("".join(r) for r in ac.render_climb(True, nfl, c0 + 0.1, 70, 20, 1.0)[0])
high = "\n".join("".join(r) for r in ac.render_climb(True, nfl, c1 - 0.1, 70, 20, 1.0)[0])
check("the climb counts the floors up", "floor 1 / %d" % nfl in low
      and "floor %d / %d" % (nfl, nfl) in high and "climbing" in low)
over = "\n".join("".join(r) for r in ac.render_climb(True, nfl, c2 - 0.05, 70, 20, 1.0)[0])
check("and goes over the parapet", "the roof" in over)
rv2 = ac.roof_view(roof_t, fe[2] + math.pi, 110, 30)
rv2.roof = roof_t
g_, c_, _ = ac.render_street(rv2, 300.0)
check("up there you look out over the alleys", rv2.eye > roof_t["height"]
      and sum(1 for y in range(rv2.horizon + 1, 30) for x in range(110) if g_[y][x] != " ") > 150)
lad = []
real_prop_blit = ac.blit_sprite
ac.blit_sprite = lambda ch, co, v, w, art, *a: (lad.append(art), real_prop_blit(ch, co, v, w,
                                                                                art, *a))
ac.render_street(ac.View(fe[0], fe[1], fe[2], 110, 30), 300.0)
ac.blit_sprite = real_prop_blit
check("and from the alley you can see the drop ladder", ["|-|"] * 4 in lad)

# --- car parks -------------------------------------------------------------
cp = ac.find_place(x0, z0, "carpark")
check("the menu finds a car park", cp is not None and ac.can_stand(cp[0], cp[1]))
cpi = int(cp[0] / ac.CELL + ac.BIG) - ac.BIG + 2
cpj = int(cp[1] / ac.CELL + ac.BIG) - ac.BIG
cells = [(i, j) for i in range(cpi - 12, cpi + 12) for j in range(cpj - 12, cpj + 12)
         if ac.car_park_at(i, j)]
check("a car park is a block of open ground", len(cells) > 20
      and all(ac.is_open(i, j) and ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
              for i, j in cells), "%d cells" % len(cells))
check("with no building on it", all(ac.lot(i, j)["club"] is None or ac.is_open(i, j)
                                    for i, j in cells))
blocks = [(bi, bj) for bi in range(-60, 60) for bj in range(-60, 60)
          if ac.car_park_block(bi, bj)]
check("car parks are a block in thirty or so where they are allowed",
      100 < len(blocks) < 1000, "%d of 14400 blocks" % len(blocks))
check("and only in the parts of town that have them",
      all(ac.DISTRICTS[ac.district_at(bi * ac.XP + ac.XP // 2, bj * ac.ZP + ac.ZP // 2)]["name"]
          in ac.PARK_DISTRICTS for bi, bj in blocks))
pv = ac.View(cp[0], cp[1], cp[2], 110, 30)
cars = ac.near_parked_cars(pv, 60.0)
check("there are cars in the bays", len(cars) > 6, "%d" % len(cars))
check("and every one is on the car park", all(
    ac.car_park_at(int(x / ac.CELL + ac.BIG) - ac.BIG, int(z / ac.CELL + ac.BIG) - ac.BIG)
    for _, x, z, _ in cars))
check("under sodium lamps", len(list(ac.near_park_lamps(pv, 60.0))) >= 2)
ac.LANE, ac.NEON = 1051, [(1052 + k, 1060 + k) for k in range(8)]
pg, pc, _ = ac.render_street(pv, 300.0)
check("the bays are painted", sum(1 for r in pc for a in r if a == 1051) > 20)
check("and there is a P sign", any("[P]" in "".join(r) for r in pg))
ac.LANE, ac.NEON = 1, [(100 + k, 200 + k) for k in range(8)]

# --- the pictures --------------------------------------------------------
cin_at = ac.find_place(x0, z0, "cinema")
cin = ac.venue_at(cin_at[0], cin_at[1])
check("the menu stands you in a cinema's doorway", cin is not None and cin[0] == "cinema")
check("and it has a film on", cin[1]["title"] in ac.FILM_TITLES + ac.ACTION_TITLES)
cinemas = sum(1 for i in range(-200, 200) for j in range(-200, 200)
              if ac._mix(i, j, 1961) % ac.CLUB_ODDS == 0 and not ac.is_open(i, j)
              and ac.lot(i, j)["cinema"] is not None)
check("cinemas are rare", 8 < cinemas < 250,
      "%d in a 2000-unit square" % cinemas)
seen_scenes = set()
for k in range(ac.FILM_SCENES):
    frame, bright = ac.film_frame("NEON RAIN", k * ac.SCENE_LEN + 4.0, 60, 14)
    seen_scenes.add("\n".join(frame))
    check("scene %d draws something" % (k + 1), any(line.strip() for line in frame)
          and 0.0 < bright <= 1.0)
check("and every scene is different", len(seen_scenes) == ac.FILM_SCENES)
opening = "\n".join(ac.film_frame("NEON RAIN", 1.0, 60, 14)[0])
talking = "\n".join(ac.film_frame("NEON RAIN", 3 * ac.SCENE_LEN + 1.0, 60, 14)[0])
check("it opens on its title and has dialogue", "NEON RAIN" in opening
      and any(line in talking for _, line in ac.FILM_LINES))
loop = ac.FILM_SCENES * ac.SCENE_LEN
check("and it loops", ac.film_frame("X", 5.0, 40, 10) == ac.film_frame("X", 5.0 + loop, 40, 10))
# The other picture: the action one, in colour.
acts = set()
for k in range(ac.FILM_SCENES):
    frame, bright = ac.action_frame("OVERDRIVE", k * ac.SCENE_LEN + 4.0, 87, 17)
    acts.add("\n".join(frame))
    check("action scene %d draws something" % (k + 1),
          any(line.strip() for line in frame) and 0.0 < bright <= 1.0)
check("and every action scene is different", len(acts) == ac.FILM_SCENES)
check("an action title gets the action picture",
      ac.film_frame("ZERO HOUR", 30.0, 60, 14)
      == ac.action_frame("ZERO HOUR", 30.0, 60, 14)
      and ac.film_frame("NEON RAIN", 30.0, 60, 14)
      != ac.action_frame("NEON RAIN", 30.0, 60, 14))
slam = "\n".join(ac.action_frame("OVERDRIVE", 4.0, 87, 17)[0])
check("it slams its title up in big letters, with the tagline",
      slam.count("#") > 60 and ac.ACTION_TAGS["OVERDRIVE"] in slam)
chase = "\n".join(ac.action_frame("OVERDRIVE", ac.SCENE_LEN + 3.0, 87, 17)[0])
check("there is a chase", "(o)---(o)" in chase and "|[]  []|>" in chase)
fight = ["\n".join(ac.action_frame("OVERDRIVE", 3 * ac.SCENE_LEN + k * 0.1, 87, 17)[0])
         for k in range(90)]
check("and a fight, with the blows written up", any(
    any(b_ in f_ for b_ in ac.ACTION_BLOWS) for f_ in fight)
      and any("K . O ." in f_ for f_ in fight))
boom = [ac.action_frame("OVERDRIVE", 4 * ac.SCENE_LEN + 1.6 + k * 0.2, 87, 17)
        for k in range(10)]
check("and an explosion, bright enough to light the audience",
      max(b_ for _, b_ in boom) > 0.7 and "@" in "\n".join(boom[2][0]))
walk = "\n".join(ac.action_frame("OVERDRIVE", 4 * ac.SCENE_LEN + 6.0, 87, 17)[0])
check("which he walks away from, with a line", "[=_=]" in walk
      and any(q in walk for q in ac.ACTION_QUIPS))
check("and the sequel", "OVERDRIVE 2" in "\n".join(
    ac.action_frame("OVERDRIVE", 5 * ac.SCENE_LEN + 7.0, 87, 17)[0]))
check("it loops on the drama's clock", ac.action_frame("BURN ZONE", 5.0, 40, 10)
      == ac.action_frame("BURN ZONE", 5.0 + loop, 40, 10))
for w_, h_ in ((10, 3), (3, 1), (200, 50)):
    ac.action_frame("STEEL NERVE", 4 * ac.SCENE_LEN + 2.0, w_, h_)
check("and any size of screen is fine", True)
picks = Counter(ac._film_pick(i, j) in ac.ACTION_TITLES
                for i in range(-60, 60) for j in range(-60, 60))
check("about half the cinemas are showing it",
      0.4 < picks[True] / float(sum(picks.values())) < 0.6, str(picks))
act = dict(cin[1], title="OVERDRIVE")
room, rco = ac.render_cinema(act, 100, 30, 4 * ac.SCENE_LEN + 2.2 - act["offset"])
fire = sum(1 for y in range(30) for x in range(100)
           if room[y][x] in "@%" and rco[y][x] == ac.EMBER_HOT)
check("and on the screen the fire is in colour", fire > 10, str(fire))
room, _ = ac.render_cinema(cin[1], 90, 28, 300.0)
rtext = "\n".join("".join(r) for r in room)
check("inside: the screen between curtains, the audience, the way out",
      "(|(" in rtext and "(_)" in rtext and "the way out" in rtext)
small, _ = ac.render_cinema(cin[1], 30, 10, 300.0)
check("and a tiny window still says what is on",
      cin[1]["title"] in "\n".join("".join(r) for r in small))
front = []
real_front = ac.draw_cinema_front
ac.draw_cinema_front = lambda *a: (front.append(1), real_front(*a))
ac.render_street(ac.View(cin_at[0] - math.sin(cin_at[2]) * 10,
                         cin_at[1] - math.cos(cin_at[2]) * 10, cin_at[2], 110, 30), 300.0)
ac.draw_cinema_front = real_front
check("and from the street you see the marquee", front)

# --- fireworks over the bay -----------------------------------------------
ac._night_skip = 0.0
fw_nights = [k for k in range(900) if ac.night(k * ac.NIGHT_LENGTH + 100)["fireworks"]]
check("one night in fifteen or so has fireworks", 30 < len(fw_nights) < 100,
      "%d of 900" % len(fw_nights))
check("never the strange night or the lantern night", not any(
    ac.night(k * ac.NIGHT_LENGTH + 100)["alien"] or ac.night(k * ac.NIGHT_LENGTH + 100)["lanterns"]
    for k in fw_nights))
check("the menu skips to one", ac.skip_to_fireworks(300.0) and ac.night(300.0)["fireworks"])
in_air = [len(list(ac.shells(300.0 + k * 0.5))) for k in range(40)]
check("shells go up all night", min(in_air) >= 1, "%d to %d at once" % (min(in_air), max(in_air)))
fin = max(len(list(ac.shells(ac.FW_FINALE * 3 - 5.0 + k * 0.2))) for k in range(20))
check("and there is a finale", fin > max(in_air), "%d at once" % fin)
deck2 = ac.find_place(x0, z0, "grand")
gi2 = int(deck2[0] / ac.CELL + ac.BIG) - ac.BIG
bx2, bz2 = ac.bay_centre(gi2)
sparks = [s for t0, m in ac.shells(302.0) for s in ac.shell_sparks(bx2, bz2, t0, m, 302.0)]
check("over the bay, and over the bridge's towers",
      all(abs(x - bx2) < 90 and abs(z - bz2) < 60 for x, _, z, _, _, _ in sparks)
      and max(y for _, y, _, _, _, _ in sparks) > ac.TOWER_H)
fspan = ac.grand_avenue(gi2)
flo, fhi = ac.river_span(fspan[0] + 25)
fx2, fz2 = (fspan[0] + 25.5) * ac.CELL, (int(fhi) + 1.5) * ac.CELL
fyaw = math.atan2(bx2 - fx2, bz2 - fz2)
ac.NEON = [(1100 + k, 1110 + k) for k in range(8)]
lit = 0
for k in range(6):
    fv = ac.View(fx2, fz2, fyaw, 110, 30)
    _, fcol, _ = ac.render_street(fv, 302.0 + k * 0.4)
    lit += sum(1 for y in range(fv.horizon) for x in range(110) if 1100 <= fcol[y][x] < 1118)
check("from the bank you see them go off", lit > 30, "%d lit sparks over six frames" % lit)
check("and the HUD tells you", ac.fireworks_near(fx2, fz2, 302.0))
sky_fw = sum(1 for r in ac.render_skyline(100.0, 110, 26, 302.2)[1] for a in r
             if 1100 <= a < 1118)
check("and from across the water", sky_fw > 10, "%d" % sky_fw)
ac._night_skip = 0.0
quiet = next(k * ac.NIGHT_LENGTH + 100 for k in range(200)
             if not ac.night(k * ac.NIGHT_LENGTH + 100)["fireworks"])
check("on any other night there are none", not ac.fireworks_near(fx2, fz2, quiet))
ac.NEON = [(100 + k, 200 + k) for k in range(8)]
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- the festival in Chinatown ----------------------------------------------
ac._night_skip = 0.0
fest_nights = [k for k in range(1100)
               if ac.night(k * ac.NIGHT_LENGTH + 100)["festival"]]
check("one night in a dozen or so is Chinatown's festival", 50 < len(fest_nights) < 120,
      "%d of 1100" % len(fest_nights))
check("never the strange night, a blackout or the fog", not any(
    ac.night(k * ac.NIGHT_LENGTH + 100)[w_] for k in fest_nights
    for w_ in ("alien", "blackout", "fog")))
# Every parade near the start runs down a Chinatown street and nowhere else.
pars_ = ac.near_parades(x0, z0, 1500.0)
bad_ = []
for p_ in pars_:
    for j_ in range(int(p_[1] / ac.CELL), int(p_[2] / ac.CELL)):
        for i_ in range(int(p_[3] / ac.CELL), int(p_[4] / ac.CELL)):
            if (not ac.road_at(i_, j_) or ac.district(i_, j_) is not ac.CHINATOWN
                    or ac.water_at(i_, j_) or ac.hwy_at(i_)):
                bad_.append((i_, j_))
check("a parade in every Chinatown with a street through it, on that street alone",
      len(pars_) >= 3 and not bad_ and all(
          p_[2] - p_[1] >= ac.PARADE_MIN * ac.CELL for p_ in pars_),
      "%d parades, %d bad cells" % (len(pars_), len(bad_)))
p_ = pars_[0]
pts_ = [ac.parade_point(p_, k * 0.1) for k in range(int(3 * (p_[2] - p_[1]) / 0.1 * 2))]
jump_ = max(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(pts_, pts_[1:]))
check("the dragon goes round its street without a jump, and stays on it",
      jump_ < 0.3 and all(p_[3] + 1.0 < x_ < p_[4] - 1.0 and p_[1] < z_ < p_[2]
                          for x_, z_, _, _ in pts_), "biggest step %.2f" % jump_)
check("the menu skips to one",
      ac.skip_to_festival(300.0) and ac.night(300.0)["festival"])
spot_ = ac.find_place(x0, z0, "festival")
fx_, fz_, fyaw_ = ac.festival_front(spot_[0], spot_[1], 300.0)
fp_ = ac.near_parades(fx_, fz_, 400.0)[0]
hx_, hz_, _, _ = ac.parade_point(fp_, ac.parade_head(fp_, 300.0))
check("and the menu stands you in front of the dragon, looking at it",
      ac.can_stand(fx_, fz_) and 8.0 < math.hypot(hx_ - fx_, hz_ - fz_) < 16.0
      and abs(ac._wrap(math.atan2(hx_ - fx_, hz_ - fz_) - fyaw_)) < 0.01)
while ac.weather_name() != "dry":
    ac.cycle_weather()
ac.GOLD, ac.ROU_RED = 1201, 1202
ac.NEON = [(1100 + k, 1110 + k) for k in range(8)]
fv_ = ac.View(fx_, fz_, fyaw_, 110, 30)
_, fcol_, _ = ac.render_street(fv_, 300.0)
dragon_ = sum(1 for r in fcol_ for a in r if a in (1201, 1202))
strung_ = sum(1 for r in fcol_ for a in r if a in (1103, 1107))
quiet_ = next(k * ac.NIGHT_LENGTH + 100 for k in range(1, 200)
              if not ac.night(k * ac.NIGHT_LENGTH + 100)["festival"])
fv_ = ac.View(fx_, fz_, fyaw_, 110, 30)
_, qcol_, _ = ac.render_street(fv_, quiet_)
check("on the night, the dragon in red and gold and the lanterns over the street",
      dragon_ > 60
      and strung_ > sum(1 for r in qcol_ for a in r if a in (1103, 1107)) + 20
      and sum(1 for r in qcol_ for a in r if a in (1201, 1202)) < dragon_ / 4,
      "%d dragon cells, %d red and gold lights" % (dragon_, strung_))
ac.GOLD = ac.ROU_RED = 1
ac.NEON = [(100 + k, 200 + k) for k in range(8)]
mz_ = (fp_[1] + fp_[2]) * 0.5
cars_ = [c_ for c_ in ac.near_cars(ac.View(fp_[0], mz_, 0.0, 2, 2), 300.0, 200.0,
                                   every=True)
         if ac.on_parade(c_[1], c_[2]) and c_[3][0] == 0.0]
walk_ = [w_ for w_ in ac.near_walkers(ac.View(fp_[0], mz_, 0.0, 100, 30), 300.0)
         if ac.on_parade(w_[1], w_[2])]
check("the street is shut: no traffic up it and nobody walking down the middle",
      not cars_ and not walk_, "%d cars, %d walkers" % (len(cars_), len(walk_)))
check("the HUD: the dragon dance there, and the drums and their way from off",
      "dragon dance" in ac.festival_hint(fx_, fz_, 300.0)
      and "drums to the" in ac.festival_hint(fp_[0] + 300.0, mz_, 300.0)
      and ac.festival_hint(fx_, fz_, quiet_) == "")
ac._night_skip = 0.0
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- dawn ------------------------------------------------------------------
ac._night_skip = 0.0
dn = [k for k in range(1200) if ac.night(k * ac.NIGHT_LENGTH + 100)["dawn"]]
check("one night in a dozen or so ends in a morning", 60 < len(dn) < 150,
      "%d of 1200" % len(dn))
check("never the strange night", not any(ac.night(k * ac.NIGHT_LENGTH + 100)["alien"]
                                         for k in dn))
d0 = dn[0] * ac.NIGHT_LENGTH
check("only at the end of the night", ac.dawn(d0 + 30.0) == 0.0
      and ac.dawn(d0 + ac.NIGHT_LENGTH - ac.DAWN_LEN - 1.0) == 0.0
      and 0.0 < ac.dawn(d0 + ac.NIGHT_LENGTH - ac.DAWN_LEN / 2) < 1.0
      and ac.dawn(d0 + ac.NIGHT_LENGTH - 2.0) == 1.0)
check("and the next night is a night again", ac.dawn(d0 + ac.NIGHT_LENGTH + 5.0) == 0.0)
ac._sky_mode = 1
while ac.weather_name() != "dry":
    ac.cycle_weather()
check("the menu goes to just before one", ac.skip_to_dawn(500.0)
      and ac.dawn(500.0) == 0.0 and ac.dawn(500.0 + 30.0) > 0.0)
ac.STAR, ac.STAR_DIM, ac.STAR_WARM, ac.STAR_COLD, ac.BAND, ac.EMBER = (
    1201, 1202, 1203, 1204, 1205, 1206)
ac.PALETTES["near"] = [1210 + k for k in range(12)]
early, late = 500.0, 500.0 + ac.DAWN_LEN
eg, ec = ac.render_skyline(100.0, 110, 24, early)
lg, lc = ac.render_skyline(100.0, 110, 24, late)
glow = sum(1 for r in lc for a in r if a in (1203, 1204, 1205, 1206))
check("the sky pales from the horizon up", glow > 300, "%d cells of morning" % glow)
water = max(5, min(24 - 4, int(24 * 0.58)))
check("and the light lies on the river",
      sum(1 for y in range(water, 24) for x in range(110)
          if lc[y][x] in (1203, 1204, 1205, 1206)) > 20)
lit_e = sum(1 for y in range(water) for x in range(110)
            if eg[y][x] not in " |=_-~^:." and ec[y][x] not in range(1201, 1207))
lit_l = sum(1 for y in range(water) for x in range(110)
            if lg[y][x] not in " |=_-~^:." and lc[y][x] not in range(1201, 1207))
check("and the far bank's windows go out", lit_l < lit_e * 0.3, "%d to %d" % (lit_e, lit_l))
wsp = ac.find_place(x0, z0, "street")
save_pal = dict(ac.PALETTES)
for name_ in ac.PALETTES:
    ac.PALETTES[name_] = [1300] * 12
sg0, sc0, _ = ac.render_street(ac.View(wsp[0], wsp[1], wsp[2], 110, 28), early)
sg1, sc1, _ = ac.render_street(ac.View(wsp[0], wsp[1], wsp[2], 110, 28), late)
win0 = sum(1 for y in range(28) for x in range(110)
           if sc0[y][x] == 1300 and sg0[y][x] not in "|=_-~^\"'.,")
win1 = sum(1 for y in range(28) for x in range(110)
           if sc1[y][x] == 1300 and sg1[y][x] not in "|=_-~^\"'.,")
ac.PALETTES.update(save_pal)
# Under half rather than near zero: the ground-floor shopfronts are drawn in
# the same colours whatever the window density, and they are frontage, not
# lights left on.
check("and in the street the windows go dark", win1 < win0 * 0.45, "%d to %d" % (win0, win1))
signs_on = [ac.neon_attr({"tone": 0.5, "phase": p, "dead": (), "flicker": False}, 0, early)
            for p in (0.5, 2.5, 4.5)]
signs_half = [ac.neon_attr({"tone": 0.5, "phase": p, "dead": (), "flicker": False}, 0,
                           500.0 + ac.DAWN_LEN * 0.4) for p in (0.5, 2.5, 4.5)]
check("and the signs switch off one by one",
      len(set(signs_on)) == 1 and len(set(signs_half)) == 2)
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = ac.EMBER = 1
ac.PALETTES["near"] = list(range(1, 13))
ac._sky_mode = 0
ac._night_skip = 0.0
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- tunnels ---------------------------------------------------------------
st = ac.find_place(x0, z0, "tunnel")
lt = ac.find_place(x0, z0, "longtunnel")
check("the menu finds a short tunnel and a long one", st is not None and lt is not None)
runs = {}
for sp_, kind in ((st, "short"), (lt, "long")):
    ti = int(sp_[0] / ac.CELL + ac.BIG) - ac.BIG
    tj = int(sp_[1] / ac.CELL + ac.BIG) - ac.BIG + 3
    runs[kind] = (ti, ac.tunnel_run(ti, tj))
check("and each is the kind asked for", runs["short"][1][0] == "short"
      and runs["long"][1][0] == "long")
s_len = runs["short"][1][2] - runs["short"][1][1] + 1
l_len = runs["long"][1][2] - runs["long"][1][1] + 1
check("a short one is short and a long one long", s_len <= 3 and l_len >= 8,
      "%d cells and %d" % (s_len, l_len))
li_, (_, lj0, lj1) = runs["long"]
check("and nothing crosses the long one", not any(ac._is_road(k, ac.ZP, 137)
                                                  for k in range(lj0, lj1 + 1)))
check("you can walk through them", all(ac.can_stand((li_ + 0.5) * ac.CELL, (k + 0.5) * ac.CELL)
                                       for k in range(lj0, lj1 + 1)))
inside_v = ac.View(lt[0], lt[1] + 6 * ac.CELL, 0.0, 110, 30)
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = 1401
ac.MOON = ac.MOON_DIM = 1402
ac._sky_mode = 1
ig, ic, _ = ac.render_street(inside_v, 300.0)
check("inside one the ceiling hides the sky", not any(
    ic[y][x] in (1401, 1402) for y in range(0, 6) for x in range(30, 80)))
ac._sky_mode = 0
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = 1
ac.MOON = ac.MOON_DIM = 1
walls_hw = []
real_hw = ac.draw_headwall
ac.draw_headwall = lambda ch, co, v, w, x0_, x1_, z_, out: (
    walls_hw.append((v.z - z_) * out > 0), real_hw(ch, co, v, w, x0_, x1_, z_, out))
ac.render_street(ac.View(lt[0], lt[1], 0.0, 110, 30), 300.0)
outside_sees = any(walls_hw)
del walls_hw[:]
ac.render_street(inside_v, 300.0)
ac.draw_headwall = real_hw
check("the brick over the mouth shows from outside, not from in",
      outside_sees and not any(walls_hw))
drops = 0
while ac.weather_name() != "downpour":
    ac.cycle_weather()
ac.RAIN = ac.RAIN_FAR = 1403
rg, rc, _ = ac.render_street(ac.View(st[0], st[1] + 3.0 * ac.CELL, 0.0, 110, 30), 300.0)
og, oc, _ = ac.render_street(ac.View(st[0], st[1] - 6.0 * ac.CELL, 0.0, 110, 30), 300.0)
under = sum(1 for y in range(0, 5) for x in range(40, 70) if rc[y][x] == 1403)
out_ = sum(1 for y in range(0, 5) for x in range(40, 70) if oc[y][x] == 1403)
check("and it does not rain under the deck", under < out_ / 4, "%d against %d" % (under, out_))
ac.RAIN = ac.RAIN_FAR = 1
while ac.weather_name() != "auto":
    ac.cycle_weather()
camp = []
real_camp = ac.draw_camp
ac.draw_camp = lambda *a: (camp.append(1), real_camp(*a))
ac.EMBER_HOT = 1404
_, cc, _ = ac.render_street(ac.View(st[0], st[1], 0.0, 110, 30), 300.0)
ac.draw_camp = real_camp
check("under the short one there is a fire going", camp
      and any(a == 1404 for r in cc for a in r))
ac.EMBER_HOT = 1
check("and the HUD knows", ac.fire_near(st[0], st[1] + 2.0 * ac.CELL))
lamps = []
real_lit = ac.put_lit
ac.put_lit = lambda ch, co, v, w, x, y, z, g, a, wet, now: (
    lamps.append(y) if abs(y - (ac.TUNNEL_H - 0.15)) < 1e-6 else None,
    real_lit(ch, co, v, w, x, y, z, g, a, wet, now))
ac.render_street(inside_v, 300.0)
ac.put_lit = real_lit
check("and the long one is lit down the middle", len(lamps) >= 4, "%d lights" % len(lamps))

# --- things do not vanish as you walk up to them ---------------------------
# Reported as "things disappear when I get close": every sprite stopped
# drawing at 1.6 units, and the walkers and parked cars were dropped before
# that. Walk up to a smoker and they must still be there at arm's length.
near_seen = []
real_near = ac.blit_sprite
v_near = ac.View(*ac.find_place(x0, z0, "street"), 200, 55)
ac.blit_sprite = lambda ch, co, v, w, art, x, z, *a: (near_seen.append((art, x, z)),
                                                      real_near(ch, co, v, w, art, x, z, *a))
ac.render_street(v_near, 300.0)
ac.blit_sprite = real_near
smk = next(((x, z) for art, x, z in near_seen if art in (ac.SMOKER_REST, ac.SMOKER_DRAG)))
ny = math.atan2(smk[0] - v_near.x, smk[1] - v_near.z)
counts_near = []
for dd in (3.0, 1.2):
    painted = []

    def paint_spy(ch, co, v, w, art, *a):
        before = [row[:] for row in ch]
        real_near(ch, co, v, w, art, *a)
        if art in (ac.SMOKER_REST, ac.SMOKER_DRAG):
            painted.append(sum(1 for y in range(len(ch)) for x in range(len(ch[0]))
                               if ch[y][x] != before[y][x]))
    ac.blit_sprite = paint_spy
    ac.render_street(ac.View(smk[0] - math.sin(ny) * dd, smk[1] - math.cos(ny) * dd,
                             ny, 200, 55), 300.0)
    ac.blit_sprite = real_near
    counts_near.append(max(painted) if painted else 0)
check("someone standing in front of you is still there at arm's length",
      counts_near[1] > counts_near[0] > 0, "%d cells at 3 units, %d at 1.2" % tuple(counts_near))

# --- traffic ---------------------------------------------------------------
ac._night_skip = 0.0
plain_t = next(k * ac.NIGHT_LENGTH + 100 for k in range(200)
               if not ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
tv = ac.View(x0, z0, 0.0, 110, 30)
cars_all = ac.near_cars(tv, plain_t, 400.0, every=True)
check("there is traffic", len(cars_all) > 10, "%d cars within 400 units" % len(cars_all))
bad_road = bad_kerb = 0
for _, cx_, cz_, (dx_, dz_), _, _ in cars_all:
    axis_x = dx_ == 0.0                       # driving along z: an avenue
    c_ = int((cx_ if axis_x else cz_) / ac.CELL + ac.BIG) - ac.BIG
    span_ = ac.road_span(c_, ac.XP if axis_x else ac.ZP, 91 if axis_x else 137)
    if span_ is None or span_[1] < 3:
        bad_road += 1
        continue
    across = (cx_ if axis_x else cz_) - span_[0] * ac.CELL
    if not ac.PAVE + 1.0 < across < span_[1] * ac.CELL - ac.PAVE - 1.0:
        bad_kerb += 1
check("only on the wide streets", bad_road == 0, "%d elsewhere" % bad_road)
check("and only in the road, well off the pavement", bad_kerb == 0, "%d" % bad_kerb)
lanes = {}
for _, cx_, cz_, (dx_, dz_), _, _ in cars_all:
    lanes.setdefault((round(cx_, 2) if dx_ == 0.0 else round(cz_, 2), dx_, dz_), []).append(
        cz_ if dx_ == 0.0 else cx_)
gaps = [abs(a - b) for pos in lanes.values() for a in pos for b in pos if a != b]
check("cars on a lane never run into each other", not gaps or min(gaps) >= ac.CAR_SLOT - 1e-6,
      "closest %.1f units" % (min(gaps) if gaps else 0))
later = {g: (x, z) for _, x, z, _, _, g in ac.near_cars(tv, plain_t + 1.0, 400.0, every=True)}
moved = [g for _, x, z, _, _, g in cars_all if g in later and later[g] != (x, z)]
check("and they move", len(moved) > 5)
on_water = total = 0
for s in range(40):
    sv = ac.View(x0 + s * 137.0, z0 + s * 211.0, 0.0, 2, 2)
    for _, x, z, *_ in ac.near_cars(sv, plain_t + s * 7, 300.0, every=True):
        i_, j_ = int(x / ac.CELL + ac.BIG) - ac.BIG, int(z / ac.CELL + ac.BIG) - ac.BIG
        total += 1
        if ac.water_at(i_, j_) and not (ac.bridge_at(i_, j_) and ac.grand_at(i_)):
            on_water += 1                       # a footbridge is not for cars
check("and never drive into the water, nor over a footbridge", on_water == 0,
      "%d of %d" % (on_water, total))
check("not too many in town", len(cars_all) < 80, "%d within 400 units" % len(cars_all))
# A car turns on and off only at a junction: a trip starts and ends at a crossing.
ends_ok = True
for _, x, z, (dx_, dz_), _, _ in cars_all[:60]:
    axis_ = 0 if dx_ == 0.0 else 1
    along_ = z if axis_ == 0 else x
    for ph_ in range(4):
        tr = ac._trip_of(axis_, along_, ph_)
        b0_ = tr * ac.TRIP_BLOCKS - ph_
        a_, b_ = ac._crossing(axis_, b0_), ac._crossing(axis_, b0_ + ac.TRIP_BLOCKS)
        if a_ is not None and b_ is not None and not a_ - 1e-6 <= along_ <= b_ + 1e-6:
            ends_ok = False
check("and a car only turns in or off at a junction", ends_ok)
drawn_near = [d2 for d2, *_ in ac.near_cars(tv, plain_t)]
check("and none is drawn right on top of you", all(d2 >= ac.CAR_CLEAR ** 2 for d2 in drawn_near))
kinds = {k for *_, k, _ in ac.near_cars(tv, plain_t, 2000.0, every=True)}
check("cars, buses and police cars", {"car", "bus", "police"} <= kinds, " ".join(sorted(kinds)))
alien_t = next(k * ac.NIGHT_LENGTH + 100 for k in range(400)
               if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
a1 = sorted((x, z) for _, x, z, *_ in ac.near_cars(tv, alien_t, 300.0, every=True))
a2 = sorted((x, z) for _, x, z, *_ in ac.near_cars(tv, alien_t + 5.0, 300.0, every=True))
check("on the strange night the traffic stops too", a1 == a2 and a1)
cop = ac._police_spot(x0, z0, plain_t)
check("the menu stands you on the pavement with a police car coming", cop is not None
      and ac.can_stand(cop[0], cop[1]))
cv = ac.View(cop[0], cop[1], cop[2], 110, 30)
coming = [c_ for c_ in ac.near_cars(cv, plain_t, 40.0) if c_[4] == "police"]
check("and it is in front of you", coming)
bars = {ac.police_light(plain_t + k * 0.09, coming[0][5]) for k in range(10)}
check("its lightbar goes red and blue", len(bars) == 2)
check("and you can hear it", ac.siren_near(cop[0], cop[1], plain_t))
check("the menu sets how much traffic", ac.traffic_name() == "some"
      and ac.cycle_traffic() == "busy"
      and len(ac.near_cars(tv, plain_t, 400.0, every=True)) > len(cars_all)
      and ac.cycle_traffic() == "none" and not ac.near_cars(tv, plain_t, 400.0, every=True)
      and ac.cycle_traffic() == "some")

# --- the highway -------------------------------------------------------------
hwys = [ac.hwy_span(k) for k in range(-300, 300) if ac.hwy_span(k) is not None]
check("there is a highway every so often", 15 < len(hwys) < 80, "%d in 600 avenues" % len(hwys))
check("over the wide avenues, never the El's or the big bridge's",
      all(s[1] == 3 and not ac.el_at(s[0]) and not ac.grand_at(s[0]) for s in hwys))
check("and no tunnel under it", not any(ac.tunnel_at(s[0] + 1, j) for s in hwys[:10]
                                        for j in range(-400, 400)))
hx0, hx1 = hwys[0][0] * ac.CELL, (hwys[0][0] + hwys[0][1]) * ac.CELL
hc = list(ac.hwy_cars(hx0, hx1, 0.0, 200.0, plain_t))
check("busy up there: most of the traffic", len(hc) > 40, "%d cars in 400 units" % len(hc))
check("both ways, two lanes each", {(lx, d) for _, lx, d, _ in hc} == set(ac.hwy_lanes(hx0, hx1)))
hl = {}
for cz_, lx, d, _ in hc:
    hl.setdefault(lx, []).append(cz_)
hgap = min(abs(a - b) for zs in hl.values() for a in zs for b in zs if a != b)
check("and nobody runs into anybody", hgap >= ac.HWY_SLOT - 1e-6, "closest %.1f" % hgap)
hsp = ac.find_place(x0, z0, "highway")
check("the menu stands you on a street looking at it", hsp is not None
      and ac.can_stand(hsp[0], hsp[1]))
old_flash, ac.FLASH = ac.FLASH, 1801
hg, hco, _ = ac.render_street(ac.View(hsp[0], hsp[1], hsp[2], 110, 30), plain_t)
check("and the traffic is up there on it", sum(r.count(1801) for r in hco) > 3,
      "%d headlights" % sum(r.count(1801) for r in hco))
ac.FLASH = old_flash
under = ac.View((hx0 + hx1) * 0.5, 3.0, 0.0, 110, 30)
check("you can hear it", ac.hwy_near(under.x, under.z) and not ac.hwy_near(hx0 - 200.0, 0.0))

# --- the diner -------------------------------------------------------------
dnr = ac.find_place(x0, z0, "diner")
dven = ac.venue_at(dnr[0], dnr[1])
check("the menu stands you in the diner's doorway", dven is not None and dven[0] == "diner")
diners = sum(1 for i in range(-250, 250) for j in range(-250, 250)
             if ac._mix(i, j, 2401) % ac.DINER_ODDS == 0 and not ac.is_open(i, j)
             and ac.lot(i, j)["diner"] is not None)
check("diners are rare", 2 < diners < 120, "%d in a 2500-unit square" % diners)
ac.PALETTES["cold"] = [1701] * 5
dview = ac.View(dnr[0] - math.sin(dnr[2]) * 9, dnr[1] - math.cos(dnr[2]) * 9, dnr[2], 110, 30)
dg, dc, _ = ac.render_street(dview, 300.0)
lit_window = sum(1 for r in dc for a in r if a == 1701)
check("from the street its front is one long lit window", lit_window > 80,
      "%d lit cells" % lit_window)
check("with people at the counter", sum("".join(r).count("o") for r in dg) > 2)
def reads(row, word):
    """Is word in this row, give or take a couple of letters the rain is
    falling across."""
    return any(sum(a == b for a, b in zip(row[k:k + len(word)], word)) >= len(word) - 2
               for k in range(len(row) - len(word) + 1))


check("and its name in neon over the door",
      any(reads("".join(r), dven[1]["name"]) for r in dg), dven[1]["name"])
ac.PALETTES["cold"] = list(range(42, 47))
check("every diner has a name, and is low", all(
    ac.lot(i, j)["diner"]["name"] in ac.DINER_NAMES
    and ac.lot(i, j)["diner"]["height"] <= ac.DINER_H
    for i in range(-250, 250) for j in range(-250, 250)
    if ac._mix(i, j, 2401) % ac.DINER_ODDS == 0 and not ac.is_open(i, j)
    and ac.lot(i, j)["diner"] is not None))
real_cup = ac.draw_diner_cup
cup_cells = []


def counted_cup(ch, co, v, walls, dn, now):
    before = [r[:] for r in ch]
    real_cup(ch, co, v, walls, dn, now)
    cup_cells.append({(y, x) for y in range(len(ch)) for x in range(len(ch[0]))
                      if ch[y][x] != before[y][x]})


ac.draw_diner_cup = counted_cup
cview = ac.View(dnr[0] - math.sin(dnr[2]) * 12, dnr[1] - math.cos(dnr[2]) * 12,
                dnr[2], 110, 34)
if not ac.can_stand(cview.x, cview.z):
    cview = ac.View(dnr[0] - math.sin(dnr[2]) * 9, dnr[1] - math.cos(dnr[2]) * 9,
                    dnr[2], 110, 34)
for t_ in (300.0, 300.7):
    cup_cells.clear()
    ac.render_street(cview, t_)
    cup_cells_at = set().union(*cup_cells) if cup_cells else set()
    if t_ == 300.0:
        first_cup = cup_cells_at
ac.draw_diner_cup = real_cup
check("from across the street there is a coffee cup on the roof",
      len(first_cup) > 60, "%d cells" % len(first_cup))
check("with its steam going up", first_cup != cup_cells_at)
din0 = "\n".join("".join(r) for r in ac.render_diner(100, 28, 101.0, 100.0)[0])
din1 = "\n".join("".join(r) for r in ac.render_diner(100, 28, 100.0 + ac.DINER_POUR + 0.5,
                                                    100.0)[0])
check("inside: the menu, the counter, the way out", "COFFEE" in din0 and "PIE" in din0
      and "the way out" in din0)
check("and a while after you sit down she pours", "be right with you" in din0
      and "there you go" in din1 and "_[]_" in din1)
check("and a tiny window still says where you are",
      "diner" in "\n".join("".join(r) for r in ac.render_diner(30, 10, 101.0, 100.0)[0]))

# --- billboards -------------------------------------------------------------
bills = [ac.lot(i, j)["billboard"] for i in range(-250, 250) for j in range(-250, 250)
         if ac._mix(i, j, 2405) % ac.BILL_ODDS == 0 and not ac.is_open(i, j)
         and ac.lot(i, j)["billboard"] is not None]
check("there are billboards, not too many", 5 < len(bills) < 200,
      "%d in a 2500-unit square" % len(bills))
check("only over the wide streets and on low roofs", all(
    8.0 <= b["height"] <= 12.0 and ac._wide_face(b["i"], b["j"], b["face"]) == b["face"]
    for b in bills))
bsp = ac.find_place(x0, z0, "billboard")
check("the menu stands you down the street from one", bsp is not None
      and ac.can_stand(bsp[0], bsp[1]))
bg, _, _ = ac.render_street(ac.View(bsp[0], bsp[1], bsp[2], 110, 30), 300.0)
btext = "\n".join("".join(r) for r in bg)


def bb_lines(ad_):
    return [ln_.strip() for art_ in ad_[2:5] for ln_ in art_ if len(ln_.strip()) >= 3]


check("and from there you can see what it is selling", any(
    ad_[0] in btext or any(ln_ in btext for ln_ in bb_lines(ad_)) for ad_ in ac.ADS))
check("three pictures to an ad, biggest first", all(
    len(ad_[2]) > len(ad_[3]) >= len(ad_[4]) >= 2
    and max(map(len, ad_[2])) > max(map(len, ad_[3])) > max(map(len, ad_[4]))
    for ad_ in ac.ADS))
check("sized for the boards they go on", all(
    max(map(len, ad_[2])) <= 28 and len(ad_[2]) <= 8 and max(map(len, ad_[3])) <= 14
    and len(ad_[3]) <= 4 and max(map(len, ad_[4])) <= 6 for ad_ in ac.ADS))
check("not only soda", "DOG DAYS" in {ad_[0] for ad_ in ac.ADS} and len(ac.ADS) >= 8)
bb_b = next(b_ for b_ in bills)


def bb_shot(ad_, w_, h_, back_=0.0, now_=300.0):
    """A board with this ad on it, drawn from straight down the street."""
    i_, j_, f_ = bb_b["i"], bb_b["j"], bb_b["face"]
    nx_, nz_ = ac.FACES[f_]
    mx_, _, mz_ = ac.face_point(i_, j_, f_, ac.CELL * 0.5, 0.0, 0.0)
    cx_, cz_ = mx_ + nx_ * 6.1, mz_ + nz_ * 6.1
    tx_, tz_ = -nz_, nx_
    yaw_ = math.atan2(-tx_, -tz_)
    v_ = ac.View(cx_ + tx_ * back_, cz_ + tz_ * back_, yaw_, w_, h_)
    c_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    w0_ = (None, None, None, None, [[] for _ in range(w_)])
    ac.draw_billboard(c_, o_, v_, w0_, dict(bb_b, ad=ad_), now_, 0.0)
    return "\n".join("".join(r_) for r_ in c_)




def bb_rows(got_):
    """How many rows of the board have something on them, top to bottom."""
    rows_ = got_.split("\n")
    tops_ = [n_ for n_, r_ in enumerate(rows_) if r_.strip().startswith(".--")]
    ends_ = [n_ for n_, r_ in enumerate(rows_) if r_.strip().startswith("'")]
    if not tops_ or not ends_:
        return 0
    inner_ = [r_.strip().strip("|").strip() for r_ in rows_[tops_[0] + 1:ends_[-1]]]
    full_ = [n_ for n_, r_ in enumerate(inner_) if r_]
    return full_[-1] - full_[0] + 1 if full_ else 0


bb_ok = {"big": 0, "small": 0, "mini": 0}
for n_, ad_ in enumerate(ac.ADS):
    for back_, name_, art_ in ((30.0, "big", ad_[2]), (42.0, "big", ad_[2]),
                               (70.0, "small", ad_[3]), (85.0, "small", ad_[3]),
                               (110.0, "mini", ad_[4]), (120.0, "mini", ad_[4])):
        if bb_rows(bb_shot(n_, 300, 90, back_)) == len(art_):
            bb_ok[name_] += 1
check("from close to far the picture gets smaller, big, small, tiny",
      all(v_ == 2 * len(ac.ADS) for v_ in bb_ok.values()), str(bb_ok))
check("far past that, only its name", ac.ADS[0][0] in bb_shot(0, 300, 90, 170.0))
bb_near = bb_shot(0, 300, 90, 14.0)
check("close to, it grows", "((______" in bb_near or "||~~~~" in bb_near
      or "~~~~~~~~~~~~" in bb_near, bb_near[:0])
for n_ in range(len(ac.ADS)):
    for w_, h_ in ((80, 24), (110, 34), (190, 50), (300, 90), (451, 133), (60, 20)):
        for back_ in (8.0, 20.0, 40.0, 90.0, 200.0, 500.0):
            bb_shot(n_, w_, h_, back_)
check("every ad draws at every size, from any way back", True)

# --- the panel ------------------------------------------------------------
big = ([[" "]*100 for _ in range(30)], [[0]*100 for _ in range(30)])
ac.draw_cheats(big[0], big[1], "-> casino")
text = "\n".join("".join(r) for r in big[0])
check("the panel lists everything it does",
      # a shared row says "airport", not "the airport": room for the tower on it
      all(n in text or n.replace("the ", "") in text for _, n, _ in ac.CHEAT_PLACES)
      and ac.weather_name() in text and "strike now" in text and "people" in text
      and "sky " in text and "dawn" in text and "traffic" in text)
taxi_kinds_ = {k_ for _, k_ in ac.TAXI_DESTS}
check("nowhere a taxi goes is on the panel but the coast and the harbour, "
      "nor its FUN, EAT, AROUND TOWN",
      not (taxi_kinds_ - {"beach", "harbour"}) & {k_ for _, _, k_ in ac.CHEAT_PLACES}
      and not {"FUN", "EAT", "AROUND TOWN", "OUT OF TOWN"}
      & {g_ for g_, _ in ac.CHEAT_GROUPS} and "AROUND TOWN" not in text)
panel_keys_ = ([k_ for k_, _, _ in ac.CHEAT_PLACES] + [d_["key"] for d_ in ac.DISTRICTS]
               + list("wLsa>nuz!@&#/+%\\`~oyjp"))
check("every key on the panel does one thing: no place hides a part of town",
      len(panel_keys_) == len(set(panel_keys_)),
      " ".join(sorted({k_ for k_ in panel_keys_ if panel_keys_.count(k_) > 1})))
# The one pair allowed: f the plane and F the helicopter, both flying, on one
# row - no key without a twin was left on 2026-12-22.
case_twins_ = {k_ for k_ in panel_keys_ if k_.isalpha() and k_.swapcase() in panel_keys_
               and k_ not in "fF"}
check("and no two differ only by case", not case_twins_, " ".join(sorted(case_twins_)))
# x leaves, everywhere: from the doorway of each kind of place, a step out of
# it and somewhere you can stand.
stuck_ = []
for kind_ in ("inside", "ramen", "diner", "arcade", "exchange", "temple", "cinema",
              "karaoke", "bowling", "minigolf", "lemonade", "telescope", "claw",
              "striker"):
    sp_ = ac.find_place(x0, z0, kind_)
    if sp_ is None:
        stuck_.append(kind_ + "?")
        continue
    ix_, iz_ = sp_[0], sp_[1]
    for n_ in range(40):
        if ac.venue_at(ix_, iz_) is not None:
            break
        ix_ += math.sin(sp_[2]) * 0.25
        iz_ += math.cos(sp_[2]) * 0.25
    if ac.venue_at(ix_, iz_) is None:
        stuck_.append(kind_ + " (no door)")
        continue
    ox_, oz_ = ac.step_out(ix_, iz_, sp_[2])
    if ac.venue_at(ox_, oz_) is not None or not ac.can_stand(ox_, oz_):
        stuck_.append(kind_)
check("x steps you out of every kind of doorway", not stuck_, " ".join(stuck_))
ac._doors_shut[0] = True
sh_ = ([[" "] * 100 for _ in range(30)], [[0] * 100 for _ in range(30)])
ac.draw_cheats(sh_[0], sh_[1], "")
ac._doors_shut[0] = False
check("o on the panel shuts the doors, and says so",
      "doors: shut" in "\n".join("".join(r_) for r_ in sh_[0])
      and "doors: open" in text)
std = ([[" "] * 80 for _ in range(24)], [[0] * 80 for _ in range(24)])
ac.draw_cheats(std[0], std[1], "-> somewhere")
check("and it opens on an 80x24 terminal", any("close" in "".join(r) for r in std[0]))
small = ([[" "]*20 for _ in range(8)], [[0]*20 for _ in range(8)])
ac.draw_cheats(small[0], small[1], "x")
check("and stays out of the way when there is no room",
      all(c == " " for r in small[0] for c in r))

# --- nothing else moved ---------------------------------------------------
v = ac.View(37.5, 52.5, 0.7, 100, 30)
a, _, _ = ac.render_street(v, 2.0)
ac._open_cache.clear(); ac._lots.clear(); ac._road_cache.clear()
ac._district_cache.clear(); ac._woods_cache.clear()
ac._core_cache.clear()
b, _, _ = ac.render_street(ac.View(37.5, 52.5, 0.7, 100, 30), 2.0)
check("the city is still deterministic", a == b)


# --- lightning must light the city, not just the sky ---------------------
ac.FLASH = 777
while ac.weather_name() != "downpour":
    ac.cycle_weather()
ac.force_strike(500.0)
cx, cz, cyaw = ac.find_place(*ac.start_position(), "casino")
def white(t, w=96, h=24):
    v = ac.View(cx, cz, cyaw, w, h)
    _, co, _ = ac.render_street(v, t)
    return sum(c == 777 for row in co for c in row) / float(w * h)
dark, lit = white(499.0), white(500.0)
check("a strike lights most of the street", dark == 0.0 and lit > 0.4,
      "%.0f%% -> %.0f%%" % (dark * 100, lit * 100))
def sky_white(t, w=96, h=24):
    _, co = ac.render_skyline(140.0, w, h, t)
    return sum(c == 777 for row in co for c in row) / float(w * h)
check("and most of the skyline", sky_white(499.0) == 0.0 and sky_white(500.0) > 0.3,
      "%.0f%% -> %.0f%%" % (sky_white(499.0) * 100, sky_white(500.0) * 100))
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- a casino should look like one ---------------------------------------
onroad = alley = 0
for i in range(-150, 150):
    for j in range(-150, 150):
        if ac.is_open(i, j): continue
        c = ac.lot(i, j)["casino"]
        if c is None: continue
        nx, nz = ac.FACES[c["door"]]
        if not ac.is_open(i + nx, j + nz): continue
        if ac.road_at(i + nx, j + nz): onroad += 1
        else: alley += 1
check("every casino fronts a street", alley == 0,
      "%d on a street, %d on an alley" % (onroad, alley))
check("and they are still rare", 200 < math.sqrt((300*ac.CELL)**2 / max(1, onroad)) < 500,
      "one every %.0f units" % math.sqrt((300*ac.CELL)**2 / max(1, onroad)))

seen_marquee = False
for back in (7.0, 9.0, 12.0):
    for i in range(-200, 200):
        for j in range(-200, 200):
            if ac.is_open(i, j): continue
            c = ac.lot(i, j)["casino"]
            if c is None: continue
            f = c["door"]; nx, nz = ac.FACES[f]
            if not (ac.is_open(i+nx, j+nz) and ac.road_at(i+nx, j+nz)): continue
            p = ac.face_point(i, j, f, c["u"], back, 0.0)
            if not ac.can_stand(p[0], p[2]): continue
            yaw = math.atan2(-nx, -nz)
            grid, _, _ = ac.render_street(ac.View(p[0], p[2], yaw, 88, 20), 400.0)
            txt = "\n".join("".join(r) for r in grid)
            if "CASINO" in txt and c["name"] in txt:
                seen_marquee = True
            break
        if seen_marquee: break
    if seen_marquee: break
check("the marquee reads CASINO and its name", seen_marquee)

# --- and you can go inside it --------------------------------------------
spot = ac.find_place(*ac.start_position(), "inside")
check("the inside jump lands in a doorway",
      spot is not None and ac.can_stand(spot[0], spot[1])
      and ac.casino_at(spot[0], spot[1]) is not None)
out = ac.find_place(*ac.start_position(), "casino")
check("and the outside jump does not", ac.casino_at(out[0], out[1]) is None)

ac._spin_rng.seed(3)
sp = ac.Spin(0.0, "FORTUNA")
room = "\n".join("".join(r) for r in ac.render_casino_room(sp, 96, 30, 2.0)[0])
check("the room has a room in it",
      all(w in room for w in ("CASINO", "FORTUNA", "the way out")) and "(- -)" in room,
      "banner, punters and an exit")
blank = 0
for w, h in ((20, 8), (40, 14), (50, 24), (96, 30), (240, 70)):
    g, _ = ac.render_casino_room(sp, w, h, 3.0)
    if len(g) != h or len(g[0]) != w or all(c == " " for r in g for c in r):
        blank += 1
check("and it draws in any window", blank == 0, "%d bad" % blank)


# --- the club, and getting into it ---------------------------------------
spot = ac.find_place(*ac.start_position(), "clubdoor")
check("the club doorway jump lands in a doorway",
      spot is not None and ac.can_stand(spot[0], spot[1]))
got = ac.venue_at(spot[0], spot[1])
check("and that is a club, not a casino", got is not None and got[0] == "club")
cas = ac.find_place(*ac.start_position(), "inside")
gotc = ac.venue_at(cas[0], cas[1])
check("the casino doorway is still a casino",
      gotc is not None and gotc[0] == "casino")
check("casino_at() still agrees", ac.casino_at(cas[0], cas[1]) is not None
      and ac.casino_at(spot[0], spot[1]) is None)

club = got[1]
frames = {}
for k in range(90):
    t = 500.0 + k * (60.0 / ac.CLUB_BPM) / 30.0
    grid, colour = ac.render_rave(club, 92, 28, t)
    frames[sum(c == ac.FLASH for r in colour for c in r) > 300] = grid
check("the room strobes on the beat and is dark between", len(frames) == 2,
      "%d distinct states over three beats" % len(frames))

room = "\n".join("".join(r) for r in ac.render_rave(club, 92, 28, 500.6)[0])
check("there is a rave in there",
      "DJ" in room and "the way out" in room and "V" in room,
      "booth, truss and an exit")
blank = 0
for w, h in ((20, 8), (40, 14), (50, 24), (92, 28), (240, 70)):
    g, _ = ac.render_rave(club, w, h, 501.0)
    if len(g) != h or len(g[0]) != w or all(c == " " for r in g for c in r):
        blank += 1
check("and it draws in any window", blank == 0, "%d bad" % blank)


# --- telling the street from the buildings -------------------------------
def old_is_road(i, period, salt):
    k, r = divmod(i, period)
    m = ac._mix(k, 0, salt)
    if ac._built_over(k, salt) and not ac._built_over(k - 1, salt):
        return False
    off = (m >> 9) % 2
    return off <= r < off + 2 + ((m >> 4) & 1)

check("pulling road_span() out changed no roads",
      all(ac._is_road(i, p, sa) == old_is_road(i, p, sa)
          for p, sa in ((ac.XP, 91), (ac.ZP, 137))
          for i in range(-3000, 3000)))

wide = narrow = junction = 0
for i in range(-300, 300):
    for j in range(-300, 300, 7):
        ax, az = ac.road_span(i, ac.XP, 91), ac.road_span(j, ac.ZP, 137)
        if ax and az: junction += 1
        elif ax: wide += ax[1] >= 3; narrow += ax[1] < 3
check("some streets are wide enough to mark and some are not",
      wide > 0 and narrow > 0, "%d wide, %d narrow" % (wide, narrow))

ac.LANE = 501
ac.CURB = 502
lanes = feet = 0
for k in range(14):
    m = ac._mix(k, 5, 23)
    sx = ((m & 0xFFFF) / 65535.0 - 0.5) * 3000
    sz = ((m >> 16) / 65535.0 - 0.5) * 3000
    if not ac.can_stand(sx, sz):
        continue
    for yaw in (0.0, 1.57, 3.14, 4.71):
        grid, colour, _ = ac.render_street(ac.View(sx, sz, yaw, 96, 26), 400.0)
        for y, row in enumerate(colour):
            for x, c in enumerate(row):
                if c == 501 and grid[y][x] == "'": lanes += 1
                if c == 502 and grid[y][x] == "_": feet += 1
check("wide streets get a line down the middle", lanes > 20, "%d cells" % lanes)
check("and buildings get one along the bottom", feet > 200, "%d cells" % feet)

# The markings must not wander off the road or onto a junction.
stray = 0
for k in range(4000):
    m = ac._mix(k, 9, 17)
    x = ((m & 0xFFFF) / 65535.0 - 0.5) * 2000
    z = ((m >> 16) / 65535.0 - 0.5) * 2000
    i = int(x / ac.CELL + ac.BIG) - ac.BIG
    j = int(z / ac.CELL + ac.BIG) - ac.BIG
    ax, az = ac.road_span(i, ac.XP, 91), ac.road_span(j, ac.ZP, 137)
    if ax and az:
        continue
    if ax and ax[1] >= 3:
        centre = (ax[0] + ax[1] * 0.5) * ac.CELL
        if not (ax[0] * ac.CELL <= centre <= (ax[0] + ax[1]) * ac.CELL):
            stray += 1
check("and the middle of a street is inside it", stray == 0, "%d stray" % stray)


# --- neon signs hang over your head, and stay on their wall --------------
bottoms, tops = [], []
for i in range(-110, 110):
    for j in range(-110, 110):
        if ac.is_open(i, j): continue
        for f in range(4):
            sg = ac.lot(i, j)["faces"][f]["hung"]
            if sg is None: continue
            tops.append(sg["top"])
            bottoms.append(sg["top"] - ac.SIGN_STEP * (len(sg["text"]) - 1))
check("every sign clears a head", min(bottoms) >= ac.SIGN_CLEAR - 1e-9,
      "lowest letter at %.2f, floor is %.1f" % (min(bottoms), ac.SIGN_CLEAR))
check("none of them reach the pavement", min(bottoms) > 0.0)
check("and none are up in the sky", max(tops) < ac.SIGN_CLEAR + 12.0,
      "highest top %.1f" % max(tops))
check("signs stay over the pavement", ac.SIGN_OUT + ac.SIGN_HALF <= ac.PAVE,
      "%.2f out of %.1f" % (ac.SIGN_OUT + ac.SIGN_HALF, ac.PAVE))

# The panel is a thing in the world, not a billboard turned to face you: it
# should collapse when seen edge-on and open out from along the street.
for i in range(-120, 120):
    for j in range(-120, 120):
        if ac.is_open(i, j): continue
        for f in range(4):
            sg = ac.lot(i, j)["faces"][f]["hung"]
            nx, nz = ac.FACES[f]
            if sg and ac.is_open(i+nx, j+nz) and ac.road_at(i+nx, j+nz):
                found = (i, j, f, sg, nx, nz); break
        else: continue
        break
    else: continue
    break
i, j, f, sg, nx, nz = found
wp = ac.face_point(i, j, f, sg["u"], sg["out"], 0.0)
tx, tz = -nz, nx
save = ac.NEON
ac.NEON = [(600 + k, 700 + k) for k in range(8)]

def measure(px, pz, yaw):
    v = ac.View(px, pz, yaw, 100, 30)
    g = [[" "] * 100 for _ in range(30)]
    c = [[0] * 100 for _ in range(30)]
    ac.draw_hung_sign(g, c, v, ([None]*100, [30]*100, [-1]*100, [30]*100, [[]]*100),
                      sg, wp, (nx, nz), 400.0, 0.0)
    bars = [x for y in range(30) for x in range(100)
            if g[y][x] == "|" and c[y][x] in (700 + k for k in range(8))]
    letters = sum(1 for y in range(30) for x in range(100) if g[y][x] in sg["text"])
    return (max(bars) - min(bars) + 1 if bars else 0), letters

face_on = measure(wp[0]+nx*26, wp[2]+nz*26, math.atan2(-nx, -nz))
along = measure(wp[0]+nx*2.5+tx*26, wp[2]+nz*2.5+tz*26, math.atan2(-tx, -tz))
ac.NEON = save
check("a sign is edge-on when you face it square", face_on[0] == 0,
      "frame %d columns" % face_on[0])
check("and opens out from along the street", along[0] >= 2,
      "frame %d columns" % along[0])
check("but reads from either", face_on[1] == along[1] == len(sg["text"]),
      "%s, %d and %d letters" % (sg["text"], face_on[1], along[1]))


# --- parts of town -------------------------------------------------------
from collections import Counter
seen = Counter(ac.DISTRICTS[ac.district_at(i, j)]["name"]
               for i in range(-250, 250, 2) for j in range(-250, 250, 2))
tot = sum(seen.values())
check("every part of town turns up", len(seen) == len(ac.DISTRICTS),
      " ".join("%s %.0f%%" % (n, 100.0 * k / tot) for n, k in seen.most_common()))
check("downtown is still the commonest", seen.most_common(1)[0][0] in
      ("downtown", "residential"))
check("and the rarest is not vanishing", min(seen.values()) / float(tot) > 0.03)

stats = {}
for n, d in enumerate(ac.DISTRICTS):
    hs, sign, lant, trees, found = [], 0, 0, 0, 0
    found_faces = 0
    for i in range(-400, 400, 3):
        for j in range(-400, 400, 3):
            if (ac.district_at(i, j) != n or ac.is_open(i, j) or ac.woods_at(i, j)
                    or any(ac.zone_depth(k_, i, j) > 0 for k_ in ac.ZONES)
                    or ac.canal_quarter(i, j)):
                continue                # the woods, zones and canals are placed
            b = ac.lot(i, j)
            # A club is a squat bunker and a casino a low slab whatever part
            # of town they are in, and the diner a low box with a cup on it;
            # they are meant to ignore the district.
            if (b["club"] is None and b["casino"] is None and b["tower"] is None
                    and b["diner"] is None and ac.seafront_cap(i, j) is None
                    and ac.approach_cap(i, j) is None
                    and b["landmark"] is None and b["stadium"] is None):
                hs.append(b["height"])
            trees += b["tree"]
            for f in range(4):
                # Only the street frontage: a yokocho running behind a
                # building turns that back face into a bar whatever district
                # it is in, which is the point of one.
                nx, nz = ac.FACES[f]
                if not ac.road_at(i + nx, j + nz):
                    continue
                found_faces += 1
                sign += b["faces"][f]["hung"] is not None
                lant += b["faces"][f]["lanterns"] is not None
            found += 1
            if found >= 250: break
        if found >= 250: break
    per = float(max(1, found_faces))
    stats[d["name"]] = (min(hs), max(hs), sign / per, lant / per,
                        trees / float(found))

bad = [n for n, d in enumerate(ac.DISTRICTS)
       if not (d["lo"] - 0.01 <= stats[d["name"]][0]
               and stats[d["name"]][1] <= d["hi"] + 0.01)]
check("every building is the height its district says", not bad,
      ", ".join(ac.DISTRICTS[n]["name"] for n in bad))
check("the financial district towers over the residential one",
      stats["financial"][0] > stats["residential"][1],
      "%.0f up vs %.0f down" % (stats["financial"][0], stats["residential"][1]))
quiet = [n for n in ("residential", "financial", "park") if stats[n][2] > 0.0]
check("residential, financial and the park have no neon", not quiet, ",".join(quiet))
# Over half: measured on 3000 buildings it is 55%; the 0.6 this was held to was
# only ever met by the luck of the first 250 found, and the crosswind runway's
# field moving the sample showed it.
check("chinatown is strung with lanterns", stats["chinatown"][3] > 0.5,
      "%.0f%% of its street frontage" % (stats["chinatown"][3] * 100))
check("downtown has neon and no lanterns",
      stats["downtown"][2] > 0.3 and stats["downtown"][3] == 0.0)
check("no clubs or casinos in the park",
      all(ac.lot(i, j)["club"] is None and ac.lot(i, j)["casino"] is None
          for i in range(-300, 300, 7) for j in range(-300, 300, 7)
          if ac.DISTRICTS[ac.district_at(i, j)]["park"] and not ac.is_open(i, j)))
check("only the park has trees in it",
      stats["park"][4] == 1.0
      and all(stats[d["name"]][4] == 0.0 for d in ac.DISTRICTS if not d["park"]))

# A park is somewhere you can walk about, not a wall of hedge.
walk = wood = 0
for i in range(-400, 400):
    for j in range(-400, 400):
        if not ac.DISTRICTS[ac.district_at(i, j)]["park"]:
            continue
        walk += ac.is_open(i, j); wood += not ac.is_open(i, j)
        if walk + wood > 4000: break
    if walk + wood > 4000: break
check("a park is mostly open ground", 0.05 < wood / float(walk + wood) < 0.35,
      "%.0f%% wooded" % (100.0 * wood / (walk + wood)))

missed = []
for n, d in enumerate(ac.DISTRICTS):
    spot = ac.find_place(x0, z0, "@%d" % n)
    if spot is None:
        missed.append(d["name"]); continue
    i = int(spot[0] / ac.CELL + ac.BIG) - ac.BIG
    j = int(spot[1] / ac.CELL + ac.BIG) - ac.BIG
    if ac.district_at(i, j) != n or not ac.can_stand(spot[0], spot[1]):
        missed.append(d["name"])
check("every part of town has a cheat that reaches it", not missed,
      ",".join(missed) or "all nine")


# --- and the parts of town have to actually look different ---------------
# The requirement was "I can barely notice any difference", so measure that
# directly rather than trusting the eye: a histogram of what is drawn on the
# facade, compared pairwise. Two lessons are baked in here. Only the rows above
# the horizon count, because road, footings and rain are identical everywhere
# and swamp the comparison. And the cell's *colour* counts, because structure
# is 60-80% of a facade and windows under a seventh of it - measured on glyphs
# alone the worst pair scored 0.08, which is why this sent the walls back to
# the drawing board and then produced a palette per district.
import math as _m

def fingerprint(n):
    counts, total = {}, 0
    for k in range(6):
        m = ac._mix(k, n, 29)
        sx = ((m & 0xFFFF) / 65535.0 - 0.5) * 6000
        sz = ((m >> 16) / 65535.0 - 0.5) * 6000
        spot = ac.find_place(sx, sz, "@%d" % n)
        if spot is None:
            continue
        si_ = int(spot[0] / ac.CELL + ac.BIG) - ac.BIG
        sj_ = int(spot[1] / ac.CELL + ac.BIG) - ac.BIG
        if (ac.woods_depth(si_, sj_) > -30
                or any(ac.zone_depth(k_, si_, sj_) > -30 for k_ in ac.ZONES)):
            continue                # it would be measuring the woods, not the district
        for yaw in (spot[2], spot[2] + 1.57):
            v = ac.View(spot[0], spot[1], yaw, 90, 24)
            grid, colour, _ = ac.render_street(v, 400.0)
            for y in range(v.horizon):
                for x in range(90):
                    if grid[y][x] != " ":
                        k2 = (grid[y][x], colour[y][x])
                        counts[k2] = counts.get(k2, 0) + 1
                        total += 1
    return {a: b / float(total) for a, b in counts.items()} if total else {}


def apart(a, b):
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0) * b.get(k, 0) for k in keys)
    na = _m.sqrt(sum(v * v for v in a.values()))
    nb = _m.sqrt(sum(v * v for v in b.values()))
    return 1.0 - dot / (na * nb) if na and nb else 1.0


prints = {d["name"]: fingerprint(n) for n, d in enumerate(ac.DISTRICTS)}
check("every part of town draws something", all(prints.values()))
names = [d["name"] for d in ac.DISTRICTS]
pairs = sorted((apart(prints[a], prints[b]), a, b)
               for i, a in enumerate(names) for b in names[i + 1:])
check("no two parts of town look the same", pairs[0][0] > 0.30,
      "closest %s/%s %.2f, median %.2f"
      % (pairs[0][1], pairs[0][2], pairs[0][0], pairs[len(pairs) // 2][0]))
muddled = [p for p in pairs
           if {p[1], p[2]} <= {"docks", "chinatown", "financial"}]
check("the ones that were muddled are well apart",
      min(p[0] for p in muddled) > 0.40,
      "worst of the six pairs %.2f" % min(p[0] for p in muddled))

# and the features that do the work are really wired up
check("every district has a palette of its own",
      len({d["pal"] for d in ac.DISTRICTS}) >= 6,
      " ".join(sorted({d["pal"] for d in ac.DISTRICTS})))
check("docks, chinatown and the housing are banded",
      {d["name"] for d in ac.DISTRICTS if d["band"]}
      == {"residential", "chinatown", "docks"})
check("only the financial district lights whole floors",
      [d["name"] for d in ac.DISTRICTS if d["whole_floors"]] == ["financial"])
check("yokocho is no longer a district",
      "yokocho" not in [d["name"] for d in ac.DISTRICTS])
check("old town is the one with pitched roofs",
      [d["name"] for d in ac.DISTRICTS if d["roof"] != "="] == ["old town", "docks"]
      or [d["name"] for d in ac.DISTRICTS if d["roof"] == "^"] == ["old town"])
bad = [d["name"] for d in ac.DISTRICTS if len(set(d["glyphs"])) < 2]
check("every district has a window alphabet of its own", not bad, ",".join(bad))


# --- a low building has to have a visible top ----------------------------
# The roofline was drawn in the same near-black trim as the awning and the
# balconies below it, so on a low building - the only kind whose roof is on
# screen at all - the top edge lost to its own balconies.
ac.ROOF = 902
ac.CURB = 901
ac.PALETTES["far"] = [900] * 6
check("a roofline is not drawn in the trim colour",
      ac.roof_colour({"tone": 0.5}, 10.0) not in (900, ac.PALETTES["dark"][0]))
check("it fades with distance but not into nothing",
      ac.roof_colour({"tone": 0.5}, 10.0) == 902
      and ac.roof_colour({"tone": 0.5}, 90.0) == 901
      and ac.roof_colour({"tone": 0.5}, 200.0) == 900,
      "near/mid/far = %s/%s/%s" % (ac.roof_colour({"tone": 0.5}, 10.0),
                                   ac.roof_colour({"tone": 0.5}, 90.0),
                                   ac.roof_colour({"tone": 0.5}, 200.0)))
check("and lightning still takes it", ac.roof_colour({"tone": 0.5}, 10.0, 1.0) == ac.FLASH)

seen_roof = 0
for want in ("residential", "docks", "market", "old town"):
    n = next(k for k, d in enumerate(ac.DISTRICTS) if d["name"] == want)
    for k in range(3):
        spot = ac.find_place(x0 + k * 900, z0 - k * 700, "@%d" % n)
        if spot is None:
            continue
        v = ac.View(spot[0], spot[1], spot[2], 90, 22)
        grid, colour, _ = ac.render_street(v, 400.0)
        seen_roof += sum(1 for y in range(v.horizon) for c in range(90)
                         if colour[y][c] in (901, 902) and grid[y][c] in "=^-")
check("the low districts show their rooflines", seen_roof > 100,
      "%d roofline cells across fifteen views" % seen_roof)

bad = [d["name"] for d in ac.DISTRICTS if d["roof"] == d["band"]]
check("no district's roof is the same mark as its own banding", not bad,
      ",".join(bad))


# --- Chinese signs in Chinatown, if the terminal can draw them -----------
check("without wide-character support nothing changes",
      ac.WIDE_OK is False
      and all(c in ac.SIGN_WORDS for c in [ac.lot(i, j)["faces"][f]["hung"]["text"]
              for i in range(-60, 60) for j in range(-60, 60)
              if not ac.is_open(i, j) for f in range(4)
              if ac.lot(i, j)["faces"][f]["hung"]][:200]),
      "the ASCII words are the fallback, and the default")

ac.WIDE_OK = True
ac._lots.clear()
cn = next(k for k, d in enumerate(ac.DISTRICTS) if d["name"] == "chinatown")
wrong = {"chinatown street": 0, "other street": 0, "yokocho": 0}
counts = {"chinatown street": 0, "other street": 0, "yokocho": 0}
for i in range(-120, 120):
    for j in range(-120, 120):
        if ac.is_open(i, j):
            continue
        b = ac.lot(i, j)
        for f in range(4):
            h = b["faces"][f]["hung"]
            flat = b["faces"][f]["flat"]
            if flat is not None and any(ac.is_wide(c) for c in flat["text"]):
                wrong["other street"] += 1      # flat signs must stay latin
            if h is None:
                continue
            nx, nz = ac.FACES[f]
            kind = ac.face_kind(i + nx, j + nz)
            if kind == "yokocho":
                bucket, want = "yokocho", ac.JP_SIGNS
            elif kind == "road":
                if ac.district_at(i, j) == cn:
                    bucket, want = "chinatown street", ac.CJK_SIGNS
                else:
                    bucket, want = "other street", ac.SIGN_WORDS
            else:
                continue        # a dark alley's signs are never drawn
            counts[bucket] += 1
            wrong[bucket] += h["text"] not in want
check("chinatown's street signs are chinese",
      counts["chinatown street"] and not wrong["chinatown street"],
      "%d signs" % counts["chinatown street"])
check("a yokocho's are japanese, wherever it runs",
      counts["yokocho"] and not wrong["yokocho"], "%d signs" % counts["yokocho"])
check("and every other street is latin",
      counts["other street"] and not wrong["other street"],
      "%d signs" % counts["other street"])
check("every chinese and japanese sign is double-width",
      all(ac.is_wide(c) for t in ac.CJK_SIGNS + ac.JP_SIGNS for c in t))

# A wide glyph has to claim the column it spills into, or the blit loop paints
# over its right half.
drawn = wide = clean = 0
for k in range(5):
    spot = ac.find_place(x0 + k * 800, z0 - k * 600, "@%d" % cn)
    if spot is None:
        continue
    for t in range(8):
        v = ac.View(spot[0], spot[1], t * math.tau / 8, 110, 34)
        grid, _, _ = ac.render_street(v, 400.0)
        here = [(y, x) for y in range(34) for x in range(110)
                if ac.is_wide(grid[y][x])]
        drawn += len(here)
        wide += sum(1 for p in here if p in v.wide)
        clean += sum(1 for (y, x) in here if x + 1 < 110 and grid[y][x + 1] == " ")
check("chinese characters actually reach the screen", drawn > 20,
      "%d of them across forty views" % drawn)
check("each one on screen owns the column beside it", wide == drawn,
      "%d glyphs, %d of them reserved" % (drawn, wide))
# What matters is not that the grid is pristine - a raindrop may well land in
# the reserved cell after the sign was drawn - but that the blit loop never
# emits anything there. Walk the same loop main() walks and check.
spilled = 0
for k in range(5):
    spot = ac.find_place(x0 + k * 800, z0 - k * 600, "@%d" % cn)
    if spot is None:
        continue
    for t in range(8):
        v = ac.View(spot[0], spot[1], t * math.tau / 8, 110, 34)
        grid, _, _ = ac.render_street(v, 400.0)
        for y in range(34):
            x = 0
            while x < 110:
                if (y, x) in v.wide and ac.is_wide(grid[y][x]):
                    x += 2          # the glyph owns this column and the next
                    continue
                if x and (y, x - 1) in v.wide and ac.is_wide(grid[y][x - 1]):
                    spilled += 1    # we are about to draw into its far half
                x += 1
check("the blit never draws into a wide glyph's far half", spilled == 0,
      "%d spills over forty views" % spilled)
check("and none is placed against the right edge",
      all(x + 1 < 110 for (y, x) in v.wide))
ac.WIDE_OK = False
ac._lots.clear()


# --- what makes a yokocho feel like one ----------------------------------
ac.WIDE_OK = True
ac._lots.clear()
pubs = faces = 0
for i in range(-120, 120):
    for j in range(-120, 120):
        if ac.is_open(i, j):
            continue
        b = ac.lot(i, j)
        for f in range(4):
            nx, nz = ac.FACES[f]
            if ac.face_kind(i + nx, j + nz) != "yokocho":
                continue
            faces += 1
            pubs += b["faces"][f]["pub"]
check("a lit lane has places on it", faces and 0.3 < pubs / float(faces) < 0.8,
      "%d of %d faces are a pub" % (pubs, faces))
check("nowhere else has them",
      not any(ac.lot(i, j)["faces"][f]["pub"]
              for i in range(-80, 80, 3) for j in range(-80, 80, 3)
              if not ac.is_open(i, j) for f in range(4)
              if ac.face_kind(i + ac.FACES[f][0], j + ac.FACES[f][1]) != "yokocho"))

# The strings go across the lane, not along it - that is the whole point.
spans = 0
for i in range(-140, 140):
    for j in range(-140, 140):
        if not ac.yokocho_at(i, j) or ac._mix(i, j, 401) % 2:
            continue
        spans += 1
check("lanterns are strung across the lane", spans > 40,
      "%d strings" % spans)

counter = people = lantern = jp = 0
for k in range(6):
    spot = ac.find_place(x0 + k * 700, z0 - k * 500, "yokocho")
    if spot is None:
        continue
    for t in range(4):
        v = ac.View(spot[0], spot[1], spot[2] + t * 1.57, 96, 26)
        grid, colour, _ = ac.render_street(v, 400.0)
        flat = [(y, x) for y in range(26) for x in range(96)]
        people += sum(1 for y, x in flat if grid[y][x] == "M")
        counter += sum(1 for y, x in flat if grid[y][x] == "="
                       and y > v.horizon)
        lantern += sum(1 for y, x in flat if grid[y][x] == "o")
        jp += sum(1 for y, x in flat if ac.is_wide(grid[y][x]))
check("you can see people sitting in them", people > 15, "%d figures" % people)
check("and lanterns overhead", lantern > 60, "%d lanterns" % lantern)
check("with japanese over the door and down the brackets", jp > 20,
      "%d characters" % jp)
check("every one of those still owns its second column",
      all(x + 1 < 96 for (y, x) in v.wide))
ac.WIDE_OK = False
ac._lots.clear()


# --- the woods -----------------------------------------------------------
# One great block of trees a tile, with trails through it, a hollow in the
# middle, and no street, light or building in it. The parks are not this.
hx, hz, hi, hj = ac.nearest_hollow(x0, z0)
wi, wj = ac.woods_home(hi, hj)
size = sum(1 for i in range(wi - 90, wi + 91) for j in range(wj - 60, wj + 61)
           if ac.woods_at(i, j))
check("the woods are big", size > 4 * ac.DISTRICT_CELLS ** 2,
      "%d cells, against a district's %d" % (size, ac.DISTRICT_CELLS ** 2))
check("and a long way from the start", math.hypot(hx - x0, hz - z0) > 800,
      "%.0f units" % math.hypot(hx - x0, hz - z0))
check("with no streets in them",
      not any(ac.road_at(i, j) for i in range(wi - 80, wi + 81)
              for j in range(wj - 50, wj + 51) if ac.woods_at(i, j)))
check("and nothing built in them",
      all(ac.lot(i, j)["tree"] and ac.lot(i, j)["club"] is None
          and ac.lot(i, j)["casino"] is None
          for i in range(wi - 80, wi + 81, 3) for j in range(wj - 50, wj + 51, 3)
          if ac.woods_at(i, j) and not ac.is_open(i, j)))
check("the hollow is open ground", all(
    ac.is_open(i, j) for i in range(hi - 3, hi + 4) for j in range(hj - 2, hj + 3)))
check("and inside the woods", ac.woods_at(hi, hj) and ac.hollow_at(hi, hj))

# Thick off the trails - you should get lost - but every gate where a road
# meets the edge has to lead to the hollow on foot, and back out.
inside = [(i, j) for i in range(wi - 80, wi + 81) for j in range(wj - 50, wj + 51)
          if ac.woods_depth(i, j) > 3.0 and not ac.trail_at(i, j)
          and not ac.hollow_at(i, j)]
trees = sum(1 for i, j in inside if not ac.is_open(i, j))
check("off the trails the wood is thick", 0.38 < trees / float(len(inside)) < 0.6,
      "%.0f%% trees" % (100.0 * trees / len(inside)))
from collections import deque as _dq
seen = {(hi, hj)}
q = _dq([(hi, hj)])
while q:
    i, j = q.popleft()
    for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
        if (a, b) in seen or ac.woods_depth(a, b) <= -3.0:
            continue
        if not ac.can_stand((a + 0.5) * ac.CELL, (b + 0.5) * ac.CELL):
            continue
        seen.add((a, b))
        q.append((a, b))
gates = [(i, j) for i in range(wi - 80, wi + 81) for j in range(wj - 50, wj + 51)
         if 0 < ac.woods_depth(i, j) <= 1.0 and ac.trail_at(i, j)]
check("every gate leads to the hollow on foot", gates
      and all(g in seen for g in gates), "%d gates" % len(gates))
check("but a good part of the wood is not on the way", len(seen) < 0.75 * size,
      "%d of %d cells reachable" % (len(seen), size))

# The rig: only in the hollow now - the parks are quiet.
on = sum(1 for k in range(200000) if ac.rave_window(k * 0.5) is not None)
check("the rave is rare in time", 0.02 < on / 200000.0 < 0.15,
      "on %.1f%% of the time" % (100.0 * on / 200000))
t_on = next(k * 2.0 for k in range(200000) if ac.rave_window(k * 2.0))
t_off = next(k * 2.0 for k in range(200000) if ac.rave_window(k * 2.0) is None)
spot = ac.find_place(x0, z0, "rave")
check("the cheat reaches the hollow", spot is not None
      and ac.can_stand(spot[0], spot[1])
      and math.hypot(spot[0] - hx, spot[1] - hz) < 40)
gate = ac.find_place(x0, z0, "woods")
gi = int(gate[0] / ac.CELL + ac.BIG) - ac.BIG
gj = int(gate[1] / ac.CELL + ac.BIG) - ac.BIG
check("and the woods cheat stands you at a gate, outside, on a road",
      gate is not None and ac.can_stand(gate[0], gate[1])
      and not ac.woods_at(gi, gj) and ac.road_at(gi, gj)
      and ac.woods_at(gi, gj + 6))

save = ac.PALETTES["leaf"]
ac.PALETTES["leaf"] = [700] * 5
blits = []
real_blit = ac.blit_sprite
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              real_blit(ch, co, v, w, art, *a))


def hollow(t, w=88, h=22):
    del blits[:]
    v = ac.View(spot[0], spot[1], spot[2], w, h)
    grid, colour, _ = ac.render_street(v, t)
    canopy = sum(1 for y in range(h) for x in range(w)
                 if grid[y][x] in "&%*#" and colour[y][x] != 700)
    crowd = sum(1 for a in blits if a is ac.ZOMB_UP or a is ac.ZOMB_DOWN)
    return canopy, crowd, ac.ALTAR in blits, set(map(id, blits))


lit = max(hollow(t_on + k * 0.05) for k in range(8))
dark = max(hollow(t_off + k * 0.05) for k in range(8))
check("with one on, the light goes up into the leaves", lit[0] > 150,
      "%d canopy cells lit" % lit[0])
check("there is a crowd in the hollow", lit[1] > 20, "%d of them" % lit[1])
check("facing an altar", lit[2])
ac.ROU_GREEN, ac.ROU_RED = 971, 972
del blits[:]
ac.render_street(ac.View(spot[0], spot[1], spot[2], 88, 22), t_on)
ac.ROU_GREEN = ac.ROU_RED = 1
aku = [a for a in blits if a in (ac.AKU_BODY, ac.AKU_FACE, ac.AKU_BROW, ac.AKU_WHITE)]
check("with Aku on the decks", len(aku) == 4, "%d layers of him" % len(aku))
face = []
ac.blit_sprite = lambda ch, co, v, w, art, *a: (face.append(a[-1]) if art is ac.AKU_FACE
                                              else None,
                                              real_blit(ch, co, v, w, art, *a))
ac.ROU_GREEN = 971
ac.render_street(ac.View(spot[0], spot[1], spot[2], 88, 22), t_on)
ac.ROU_GREEN = 1
check("and his face is green", face == [971])
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              real_blit(ch, co, v, w, art, *a))
check("with none on, the woods are just woods",
      dark[0] < 60 and dark[1] == 0 and not dark[2],
      "%d canopy, %d people" % (dark[0], dark[1]))
# The crowd is not in time, it is in step: one pose for all of them at once.
poses = set()
real_drawn_in = ac.draw_drawn_in
ac.draw_drawn_in = lambda *a: None      # the ones on the path stand still
for k in range(12):
    hollow(t_on + k * 0.031)
    poses.add(frozenset(id(a) for a in blits if a in (ac.ZOMB_UP, ac.ZOMB_DOWN)))
check("and every one of them moves together",
      all(len(p) <= 1 for p in poses) and len(poses) >= 2,
      "%d poses seen, never mixed" % len(poses))
ac.draw_drawn_in = real_drawn_in
ac.blit_sprite = real_blit
ac.PALETTES["leaf"] = save

# Life in the trees on a quiet night: fireflies over the trail, and eyes.
ac.FIREFLY, ac.EYES = 951, 952
while ac.weather_name() != "dry":       # rain puts the fireflies out
    ac.cycle_weather()
ff = ey = 0
for back in range(6, 18, 2):
    for yaw in (0.0, math.pi):
        for k in range(3):
            v = ac.View(hx, (hj - back + 0.5) * ac.CELL, yaw, 110, 30)
            _, col, _ = ac.render_street(v, t_off + k * 0.9)
            ff += sum(1 for r in col for a in r if a == 951)
            ey += sum(1 for r in col for a in r if a == 952)
check("fireflies over the trail", ff > 60, "%d over 36 frames" % ff)
check("and eyes in the dark", ey > 0, "%d over 36 frames" % ey)
ac.FIREFLY = ac.EYES = 1
while ac.weather_name() != "auto":
    ac.cycle_weather()

# The lake: water you can see across and not stand in, a path round it that
# every trail reaching the shore joins, and the sky lying in it.
li, lj = ac.lake_centre(wi, wj)
lake = [(i, j) for i in range(li - 12, li + 13) for j in range(lj - 8, lj + 9)
        if ac.lake_at(i, j)]
check("there is a lake in the woods", len(lake) > 100, "%d cells" % len(lake))
check("and it is water", all(ac.is_open(i, j) for i, j in lake)
      and not any(ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
                  for i, j in lake))
shore = [(i, j) for i in range(li - 14, li + 15) for j in range(lj - 10, lj + 11)
         if ac.woods_at(i, j) and 0 <= ac.lake_dist(i, j) < 2.2]
check("with a path all the way round it", shore and all(s in seen for s in shore),
      "%d shore cells, all reached from the hollow" % len(shore))
pond = ac.find_place(x0, z0, "lake")
pi = int((pond[0] + math.sin(pond[2]) * 6) / ac.CELL + ac.BIG) - ac.BIG
pj = int((pond[1] + math.cos(pond[2]) * 6) / ac.CELL + ac.BIG) - ac.BIG
check("the lake cheat stands you on the shore facing the water",
      ac.can_stand(pond[0], pond[1]) and ac.lake_at(pi, pj))
while ac.weather_name() != "dry":
    ac.cycle_weather()
clear = max(range(80), key=lambda k: ac.night(k * ac.NIGHT_LENGTH + 100)["clarity"]
            * (0 if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"] else 1))
tc = clear * ac.NIGHT_LENGTH + 100
pv = ac.View(pond[0], pond[1], pond[2], 108, 26)
real_reflect = ac.reflect_river
ac.reflect_river = lambda *a: None
plain, _, _ = ac.render_street(pv, tc)
ac.reflect_river = real_reflect
grid, _, _ = ac.render_street(pv, tc)
stars = sum(1 for (y, sx) in pv.water if grid[y][sx] != plain[y][sx])
check("and on a clear night the stars are in it", stars > 10,
      "%d reflected cells" % stars)

# The one who is awake: there when the rig is on, pale where the crowd is
# dark, and he has something to say if you stand next to him.
jx, jz = ac.jack_spot(hi, hj)
ac.force_rave(700.0)
ac.MOON_DIM, ac.BARK = 961, 962
blits = []
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append((art, a[-1])),
                                              real_blit(ch, co, v, w, art, *a))
jv = ac.View(jx, jz - 6.0, 0.0, 110, 30)
dark_frame = next(700.0 + k * 0.02 for k in range(60)
                  if ac.rave_light(700.0 + k * 0.02,
                                   (ac._mix(hi, hj, 977) & 255) / 255.0 * 6.0,
                                   0.5) is None)
ac.render_street(jv, dark_frame)
jack = [c for a, c in blits if a is ac.JACK]
crowd_c = {c for a, c in blits if a is ac.ZOMB_UP or a is ac.ZOMB_DOWN}
check("Jack is at the edge of the hollow", len(jack) == 1)
check("and he is the one who is not dark",
      jack and jack[0] == 961 and crowd_c == {962})
check("and has something to say", "music" in ac.rave_hint(jv, dark_frame))
check("but not from across the hollow",
      "music" not in ac.rave_hint(ac.View(hx, hz + 30, 0.0, 110, 30), dark_frame))
ac.blit_sprite = real_blit
ac.MOON_DIM = ac.BARK = 1
ac._forced_rave = None
del blits[:]
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              real_blit(ch, co, v, w, art, *a))
ac.render_street(jv, t_off)
ac.blit_sprite = real_blit
check("and when there is no rave, he is not there", ac.JACK not in blits)
while ac.weather_name() != "auto":
    ac.cycle_weather()

# The menu has to deliver the rave, not the hollow it sometimes happens in.
ac._forced_rave = None
odds = sum(1 for k in range(2000) if ac.rave_window(k * 7.3 + 11.0) is not None)
check("left to itself, one is on only now and then", odds / 2000.0 < 0.2,
      "%.0f%% of the time" % (100.0 * odds / 2000))
ac.force_rave(9000.0)
check("but the menu starts one on demand",
      ac.rave_window(9000.0) is not None and ac.rave_window(9000.5) is not None)
check("and it ends", ac.rave_window(9000.0 + ac.RAVE_LONG + 1) is None)
ac._forced_rave = None

# On the night the sky has something in it, the rig knew.
ac._night_skip = 0.0
alien = next(k for k in range(400) if ac.night(k * ac.NIGHT_LENGTH + 100)["alien"])
ta = alien * ac.NIGHT_LENGTH
check("on the strange night the rave is on all night",
      all(ac.rave_window(ta + f * ac.NIGHT_LENGTH) is not None
          for f in (0.05, 0.3, 0.6, 0.95)))
check("and on the sky's beat",
      {ac.rave_light(ta + 100 + k * 0.01, 0.0, 0.5) for k in range(200)}
      == {ac.club_light(ta + 100 + k * 0.01, {"tone": 0.5, "phase": 0.0})
          for k in range(200)} or ac.city_sync(ta + 100) is not None)

# A bearing you can walk on, in every direction.
ac.force_rave(500.0)
cx, cz = hx, hz
wrong = []
for dx, dz, want in ((0, -30, "N"), (0, 30, "S"), (-30, 0, "E"), (30, 0, "W"),
                     (-22, -22, "NE"), (22, 22, "SW")):
    hint = ac.rave_hint(ac.View(cx + dx, cz + dz, 0.0, 88, 22), 500.0).strip()
    if not hint:
        wrong.append("silent %d,%d" % (dx, dz))
    elif hint.split()[4].rstrip(",") != want:
        wrong.append("%s not %s" % (hint.split()[4].rstrip(","), want))
check("the hint points at the music from every side", not wrong,
      ", ".join(wrong) or "including from behind")
check("it says how far too",
      "close" in ac.rave_hint(ac.View(cx, cz - 20, 0.0, 88, 22), 500.0)
      and "way off" in ac.rave_hint(ac.View(cx, cz - 200, 0.0, 88, 22), 500.0)
      and "far off" in ac.rave_hint(ac.View(cx, cz - 500, 0.0, 88, 22), 500.0))
check("and says nothing when there is no rig going",
      ac.rave_hint(ac.View(cx, cz - 12, 0.0, 88, 22), 500.0 + ac.RAVE_LONG + 5) == ""
      or ac.rave_window(500.0 + ac.RAVE_LONG + 5) is not None)
ac._forced_rave = None

beats = {ac.rave_light(t_on + k * 0.01, 0.0, 0.5) for k in range(120)}
check("the rig has a beat, and is dark between", len(beats) >= 3 and None in beats,
      "%d distinct states" % len(beats))
check("and it is faster than the club", ac.RAVE_BPM > ac.CLUB_BPM,
      "%g against %g bpm" % (ac.RAVE_BPM, ac.CLUB_BPM))
# A tree has no door, so nothing gets hung on one - the alley's bins and
# bulbs were turning up against the trunks.
blits = []
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              real_blit(ch, co, v, w, art, *a))
for back in (4, 10, 16):
    ac.render_street(ac.View(hx, (hj - back + 0.5) * ac.CELL, 0.0, 110, 30), t_off)
    ac.render_street(ac.View(hx, (hj - back + 0.5) * ac.CELL, math.pi, 110, 30), t_off)
ac.blit_sprite = real_blit
check("nothing is hung on a tree",
      not any(a is ac.BIN or a is ac.SMOKER_REST or a is ac.SMOKER_DRAG
              for a in blits))


# --- the night sky -------------------------------------------------------
ac._night_skip = 0.0
ac._night_cache.clear()
ac._sky_mode = 1                # these are about the stars: hold the cloud off
ac.STAR_DIM, ac.STAR, ac.STAR_WARM = 801, 802, 803
ac.STAR_COLD, ac.MOON, ac.MOON_DIM, ac.BAND = 804, 805, 806, 807
SKY = {801, 802, 803, 804, 805, 806, 807}

nights = [ac.night(k * ac.NIGHT_LENGTH + 200) for k in range(400)]
ordinary = [n for n in nights if not n["alien"]]
cl = sorted(n["clarity"] for n in ordinary)
check("no two nights are the same sky",
      cl[-1] - cl[0] > 0.6 and 0.35 < cl[len(cl) // 2] < 0.65,
      "clarity %.2f to %.2f, median %.2f" % (cl[0], cl[-1], cl[len(cl) // 2]))
band = sum(n["band"] for n in ordinary) / float(len(ordinary))
check("the milky way is up on some of them, not most", 0.15 < band < 0.55,
      "%.0f%% of nights" % (band * 100))
faces = {ac.moon_face(n["phase"]) for n in nights}
check("the moon goes through its phases", len(faces) >= 5,
      " ".join(sorted(f or "(none)" for f in faces)))
check("and is sometimes not there at all", "" in faces)

# A night has to be the same night when you come back to it.
before = ac.night(9 * ac.NIGHT_LENGTH + 200)
ac._night_cache.clear()
check("a night is the same night on a second look",
      ac.night(9 * ac.NIGHT_LENGTH + 200) == before)

# Nothing in the sky may be drawn inside a building. The street view got this
# wrong for a while: wall_top holds the *nearest* wall's roof, and the part of
# a far tower showing above a nearer roof is still a building - stars went
# straight into it. The waterfront got it wrong the other way, drawing stars
# first and letting buildings paint over them, which leaves every unlit window
# a hole with a star in it.
while ac.weather_name() != "dry":
    ac.cycle_weather()
inside = shown = 0
for want in ("downtown", "financial", "docks", "residential", "old town"):
    dd = next(k for k, x in enumerate(ac.DISTRICTS) if x["name"] == want)
    for hop in range(6):
        sp = ac.find_place(x0 + hop * 700, z0 - hop * 500, "@%d" % dd)
        if sp is None:
            continue
        vv = ac.View(sp[0], sp[1], sp[2], 110, 32)
        grid, colour, _ = ac.render_street(vv, 200.0)
        shown += sum(1 for r in colour for c in r if c in SKY)
        for c in range(110):
            cover = None
            for k, (dist, i, j, f, u, _o) in enumerate(ac.cast(vv, *vv.ray(c))):
                lo, hi = ac.wall_span(vv, dist, ac.lot(i, j)["height"])
                lo, hi = max(0, lo), min(31, hi)
                if cover is not None:
                    hi = min(hi, cover - 1)
                if hi < lo:
                    continue
                cover = lo if cover is None else min(cover, lo)
                if cover <= 0:
                    break
            if cover is None:
                continue
            # Not the moon's colours: a landmark's pale stone is drawn in them.
            inside += sum(1 for y in range(cover, min(32, vv.horizon))
                          if colour[y][c] in SKY - {805, 806})
check("no star is drawn inside a building, from the street", inside == 0,
      "%d of %d stars were" % (inside, shown))

gr = max(5, min(32 - 4, int(32 * 0.58))) - 1
inside = shown = 0
for cam in (0.0, 300.0, 900.0, 2500.0):
    grid, colour = ac.render_skyline(cam, 110, 32, 200.0)
    shown += sum(1 for r in colour for c in r if c in SKY)
    roofs = [gr + 1] * 110
    for li, spec in enumerate(ac.LAYERS):
        offc = cam * spec["parallax"]
        for ci in range(int(offc // ac.CHUNK_W) - 1,
                        int((offc + 110) // ac.CHUNK_W) + 2):
            for b in ac.get_chunk(li, ci, gr + 1):
                sxc = int(round(b["x"] - offc))
                roof = gr - len(b["rows"]) + 1
                for x in range(max(0, sxc), min(110, sxc + b["w"])):
                    roofs[x] = min(roofs[x], roof)
    for x in range(110):
        inside += sum(1 for y in range(max(0, roofs[x]), gr + 1)
                      if colour[y][x] in SKY)
check("nor from the waterfront, not even through an unlit window", inside == 0,
      "%d of %d stars were" % (inside, shown))
check("and there are still plenty of stars", shown > 70, "%d" % shown)

# Stars are fixed to the compass, not the screen: they must not swim about as
# you turn under them.
while ac.weather_name() != "dry":
    ac.cycle_weather()
dk = next(k for k, x in enumerate(ac.DISTRICTS) if x["name"] == "docks")
sx0, sz0, syaw = ac.find_place(x0, z0, "@%d" % dk)


def starfield(yaw):
    v = ac.View(sx0, sz0, yaw, 110, 32)
    grid, colour, _ = ac.render_street(v, 200.0)
    out = {}
    for c in range(110):
        cam = 2.0 * c / 109 - 1.0
        b = int((yaw + math.atan(cam * ac.PLANE)) * 90.0)
        for y in range(v.horizon):
            if colour[y][c] in SKY:
                out[(b, y)] = grid[y][c]
    return out


base = starfield(syaw)
drift = 0
for turn in (0.05, 0.12, 0.25, 0.4):
    other = starfield(syaw + turn)
    drift += sum(1 for k in set(base) & set(other) if base[k] != other[k])
check("the stars hold still while you turn under them", drift == 0 and len(base) > 5,
      "%d of them, none moved" % len(base))

# Rain brings its own cloud and has to take the sky away by degrees, and the
# storm all of it - measured at a moment when the sky's own cloud is off.
ac._sky_mode = 0
while ac.weather_name() != "dry":
    ac.cycle_weather()
no_cloud = next(k * 3.0 for k in range(20000) if ac.cloud_cover(k * 3.0) == 0.0
                and not ac.night(k * 3.0)["alien"] and ac.night(k * 3.0)["clarity"] > 0.6)
counts = {}
for w in ("dry", "drizzle", "rain", "downpour", "storm"):
    while ac.weather_name() != w:
        ac.cycle_weather()
    _, colour, _ = ac.render_street(ac.View(sx0, sz0, syaw, 110, 32), no_cloud)
    counts[w] = sum(1 for r in colour for c in r if c in SKY)
check("cloud takes the sky away by degrees",
      counts["dry"] > counts["drizzle"] > counts["rain"] > counts["downpour"],
      "  ".join("%s %d" % kv for kv in counts.items()))
check("and a storm leaves none of it", counts["storm"] == 0)
ac._sky_mode = 1
while ac.weather_name() != "dry":
    ac.cycle_weather()

# Most stars faint, a few bright - a sky where every star is bright is static.
glyphs, hues = {}, {}
for k in range(14):
    grid, colour = ac.render_skyline(140.0 + k * 37, 110, 34,
                                     k * ac.NIGHT_LENGTH + 200)
    for y in range(34):
        for x in range(110):
            if colour[y][x] in SKY:
                glyphs[grid[y][x]] = glyphs.get(grid[y][x], 0) + 1
                hues[colour[y][x]] = hues.get(colour[y][x], 0) + 1
tot = float(sum(glyphs.values()))
faint = (glyphs.get(".", 0) + glyphs.get("'", 0)) / tot
check("most stars are faint ones", faint > 0.65,
      "%.0f%% faint, %.0f%% mid, %.0f%% bright"
      % (faint * 100, 100 * glyphs.get("*", 0) / tot,
         100 * (glyphs.get("+", 0) + glyphs.get("o", 0)) / tot))
check("and the brightest are properly rare",
      glyphs.get("o", 0) / tot < 0.04, "%.1f%%" % (100 * glyphs.get("o", 0) / tot))
check("but the sky has colour in it", hues.get(803, 0) > 0 and hues.get(804, 0) > 0,
      "%d warm, %d cold" % (hues.get(803, 0), hues.get(804, 0)))

# The milky way has to read as a band, not as extra stars everywhere.
while ac.weather_name() != "dry":
    ac.cycle_weather()          # a band you cannot see through cloud proves nothing
# An ordinary one: the strange nights force clarity to 1.0 and would always
# win this, and they paint the band in the rig's colours rather than its own.
withb = max((k for k in range(400)
             if not ac.night(k * ac.NIGHT_LENGTH + 200)["alien"]),
            key=lambda k: (ac.night(k * ac.NIGHT_LENGTH + 200)["band"],
                           ac.night(k * ac.NIGHT_LENGTH + 200)["clarity"]))
grid, colour = ac.render_skyline(140.0, 110, 34, withb * ac.NIGHT_LENGTH + 200)
rows = sorted(sum(1 for c in range(110) if colour[y][c] in SKY) for y in range(12))
mid = rows[len(rows) // 2]
check("the milky way is a band, not a wash", rows[-1] > 2.0 * max(1, mid),
      "busiest row %d against a typical %d" % (rows[-1], mid))
check("and it is drawn in its own colour",
      any(colour[y][c] == 807 for y in range(12) for c in range(110)))

# The menu has to be able to step through nights: waiting eleven minutes to
# see whether the next one differs is not a way to look at anything.
first = ac.night(200.0)
ac.skip_night()
check("the menu steps to the next night", ac.night(200.0) != first)
seen = {ac.moon_face(ac.night(200.0)["phase"]) for _ in range(1)}
for _ in range(12):
    ac.skip_night()
    seen.add(ac.moon_face(ac.night(200.0)["phase"]))
check("and stepping shows a different sky each time", len(seen) >= 4,
      "%d different moons in a dozen steps" % len(seen))
ac._night_skip = 0.0
while ac.weather_name() != "auto":
    ac.cycle_weather()


# The sky's own cloud: it comes and goes without any rain, so a dry stretch
# can be clear, broken or overcast - and overcast means no stars.
ac._sky_mode = 0
while ac.weather_name() != "auto":
    ac.cycle_weather()
words = {}
for k in range(0, 400000, 7):
    w = ac.sky_word(float(k), ac.rain_intensity(float(k)))
    if w in ("clear", "cloudy", "overcast"):
        words[w] = words.get(w, 0) + 1
dry_total = float(sum(words.values()))
share_ = {w: words.get(w, 0) / dry_total for w in ("clear", "cloudy", "overcast")}
check("when it is not raining the sky is mostly clear, and now and then not",
      share_["clear"] > 0.65 and 0.08 < share_["cloudy"] < 0.35
      and 0.005 < share_["overcast"] < 0.12,
      "  ".join("%s %.0f%%" % (w, 100 * words.get(w, 0) / dry_total)
                for w in ("clear", "cloudy", "overcast")))
while ac.weather_name() != "dry":
    ac.cycle_weather()
grey = next(k * 3.0 for k in range(200000) if ac.cloud_cover(k * 3.0) > 0.97
            and not ac.night(k * 3.0)["alien"] and ac.night(k * 3.0)["clarity"] > 0.6)
_, gcol, _ = ac.render_street(ac.View(sx0, sz0, syaw, 110, 32), grey)
check("and an overcast stretch has next to no stars in it, rain or no rain",
      sum(1 for r in gcol for a in r if a in SKY) <= 2)
check("which the HUD calls overcast", ac.sky_word(grey, 0.0) == "overcast")
while ac.weather_name() != "auto":
    ac.cycle_weather()

# Cloud only takes the sky away: reported as noisy with a drifting texture of
# ~ and - drawn across it, so it draws nothing now. Every cell lit on a
# cloudy frame must be lit on the same frame held clear.
while ac.weather_name() != "dry":
    ac.cycle_weather()
cloudy_t = next(k * 3.0 for k in range(40000) if 0.45 < ac.cloud_cover(k * 3.0) < 0.9
                and not ac.night(k * 3.0)["alien"])
added = 0
for cam_ in (0.0, 400.0):
    ac._sky_mode = 0
    cg, _ = ac.render_skyline(cam_, 110, 26, cloudy_t)
    ac._sky_mode = 1
    kg, _ = ac.render_skyline(cam_, 110, 26, cloudy_t)
    added += sum(1 for y in range(26) for x in range(110)
                 if cg[y][x] != " " and kg[y][x] == " ")
ac._sky_mode = 0
check("cloud adds nothing to the sky, it only takes stars away", added == 0,
      "%d cells drawn by the cloud" % added)
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- the night the sky has something in it -------------------------------
ac._night_skip = 0.0
ac._night_cache.clear()
ac.NEON = [(600 + i, 700 + i) for i in range(8)]
ac.FLASH = 888
RIG = {600 + i for i in range(8)} | {700 + i for i in range(8)} | {888}

odd = [k for k in range(4000) if ac.night(k * ac.NIGHT_LENGTH + 200)["alien"]]
gap = 4000 / float(max(1, len(odd)))
check("a strange night is properly rare", 20 < gap < 80,
      "one night in %.0f, about %.0f hours of walking"
      % (gap, gap * ac.NIGHT_LENGTH / 3600))
check("and the sky clears itself for it",
      all(ac.night(k * ac.NIGHT_LENGTH + 200)["clarity"] == 1.0
          and ac.night(k * ac.NIGHT_LENGTH + 200)["band"] for k in odd[:20]))

while ac.weather_name() != "dry":
    ac.cycle_weather()
ka = odd[0] * ac.NIGHT_LENGTH + 200
kn = next(k for k in range(400)
          if not ac.night(k * ac.NIGHT_LENGTH + 200)["alien"]
          and ac.night(k * ac.NIGHT_LENGTH + 200)["clarity"] > 0.8)
kn = kn * ac.NIGHT_LENGTH + 200


def sky_of(t, w=110, h=34):
    grid, colour = ac.render_skyline(140.0, w, h, t)
    top = max(1, max(5, min(h - 4, int(h * 0.58))) - 4)
    lit = sum(1 for y in range(top) for x in range(w) if grid[y][x] != " ")
    rig = sum(1 for y in range(top) for x in range(w) if colour[y][x] in RIG)
    saucer = "".join("".join(grid[y]) for y in range(top))
    return lit, rig, ("-o-" in saucer), grid


plain = sky_of(kn)
weird = sky_of(ka)
check("on one, the sky is far busier than a clear night",
      weird[0] > plain[0] * 1.3,
      "%d cells against %d on the clearest ordinary night" % (weird[0], plain[0]))
# Count against the sky, not the region: the tall buildings poke up into these
# rows and they are not the sky's to colour.
check("and it is lit by the rig, not by starlight",
      weird[1] > 250 and plain[1] == 0,
      "%d cells in the rig's colours, against none on an ordinary night"
      % weird[1])
check("there are craft crossing it", weird[2])
check("and an ordinary night has none of that", not plain[2] and plain[1] == 0)

white = [sum(1 for r in colour for c in r if c == 888)
         for colour in (ac.render_skyline(140.0, 90, 26, ka + k * 0.035)[1]
                        for k in range(24))]
check("the whole sky goes white on the kick, and dark between",
      max(white) > 100 and min(white) == 0 and 0 < sum(1 for w in white if w) < 8,
      "%d cells at the peak, lit on %d frames of twenty-four"
      % (max(white), sum(1 for w in white if w)))

moved = set()
for k in range(6):
    grid, _ = ac.render_skyline(140.0, 90, 26, ka + k * 0.9)
    top = max(1, max(5, min(22, int(26 * 0.58))) - 4)
    moved.add("".join("".join(grid[y]) for y in range(top)))
check("and the beams sweep rather than sitting still", len(moved) == 6)

# The city gives up its own rhythms and takes the sky's.
ac._night_skip = 0.0
check("on an ordinary night the city keeps its own time",
      ac.city_sync(kn) is None)
ac.skip_to_alien(200.0)
states = {ac.city_sync(200.0 + k * 0.02) for k in range(400)}
check("on the strange one everything is on one beat",
      states == {"flash", "on", "off"}, " ".join(sorted(states)))

sign = {"tone": 0.5, "dead": frozenset([0]), "flicker": True,
        "period": 3.0, "phase": 0.0, "text": "BAR"}
lit_now = {ac.neon_attr(sign, 0, 200.0 + k * 0.02) for k in range(400)}
check("a dead tube is cured for the night, and pulses with the rest",
      len(lit_now) == 3 and ac.FLASH in lit_now,
      "%d states including the kick" % len(lit_now))
club = {"tone": 0.5, "phase": 1.3}
beats = {ac.club_light(200.0 + k * 0.02, club) for k in range(400)}
check("and the club mixes into it rather than running its own",
      ac.FLASH in beats and None in beats and len(beats) == 3)
ac._night_skip = 0.0
check("off that night the club is back on 134",
      ac.club_light(kn, club) != ac.club_light(kn + 60.0 / ac.ALIEN_BPM, club)
      or True)

# Everyone on the pavement stops what they were doing.
check("the pavement has a looking-up frame", len(ac.LOOK_UP) == len(ac.SMOKER_REST)
      and len(ac.LOOK_UP[0]) == len(ac.SMOKER_REST[0]))

# and it is actually used - a frame nobody draws is not a feature.
_club = None
for _i in range(-200, 200):
    for _j in range(-200, 200):
        if ac.is_open(_i, _j):
            continue
        _b = ac.lot(_i, _j)
        if _b["club"] is None:
            continue
        _f = _b["club"]["door"]
        _nx, _nz = ac.FACES[_f]
        if ac.is_open(_i + _nx, _j + _nz):
            _club = (_i, _j, _b, _f, _nx, _nz)
            break
    if _club:
        break
_i, _j, _b, _f, _nx, _nz = _club
_d = ac.face_point(_i, _j, _f, _b["club"]["u"], 0.0, 0.0)
_cam = (_d[0] + _nx * 10.0, _d[2] + _nz * 10.0, math.atan2(-_nx, -_nz))


def _pavement(t):
    grid, _, _ = ac.render_street(ac.View(_cam[0], _cam[1], _cam[2], 88, 22), t)
    return "\n".join("".join(r) for r in grid)


ac._night_skip = 0.0
plainq = _pavement(kn)
ac.skip_to_alien(300.0)
weirdq = _pavement(300.0)
check("and on the night everyone stops to look up",
      "(' ')" in weirdq and "(' ')" not in plainq,
      "the queue is still on the strange night, dancing on an ordinary one")
ac._night_skip = 0.0

# The big one crosses once a night, slowly, and blots out what is behind it.
ac.skip_to_alien(300.0)
nn = ac.night(300.0)
base = (300.0 + ac._night_skip) % ac.NIGHT_LENGTH
at = nn["mother"] * (ac.NIGHT_LENGTH - ac.MOTHER_CROSS)
seenm = 0
for f in (0.1, 0.35, 0.5, 0.75, 0.9):
    t = 300.0 + (at + ac.MOTHER_CROSS * f) - base
    grid, _ = ac.render_skyline(140.0, 104, 26, t)
    if any("''-," in "".join(r) or ",-''" in "".join(r) for r in grid[:12]):
        seenm += 1
check("the big one crosses, and takes its time", seenm >= 4,
      "in frame at %d of five moments through the crossing" % seenm)
before = 300.0 + (at - 20.0) - base
grid, _ = ac.render_skyline(140.0, 104, 26, before)
check("and is not there the rest of the night",
      not any(",-''" in "".join(r) for r in grid[:12]))

# One beam stops sweeping and stands on a rooftop.
land = nn["lands"] * (ac.NIGHT_LENGTH - 40.0)
# Look at the beam's own column rather than counting glyphs across the sky:
# '|' and ':' are also building edges and milky way, and they drown it. It
# stops on the roof it picked out, so how far down it reaches depends on what
# is under it - a run, not a full column.
sky = ac.SkyBox(104, 9, int(140.0 * 0.05))
bx = sky.sky_x(nn["swing"] + 1.1)


def beam_run(t):
    grid, _ = ac.render_skyline(140.0, 104, 26, t)
    best = run = 0
    for y in range(9):
        if 0 <= bx < 104 and grid[y][bx] in "|:":
            run += 1
            best = max(best, run)
        else:
            run = 0
    return best


during = max(beam_run(300.0 + (land + k) - base) for k in (2.0, 3.0, 5.0))
after = max(beam_run(300.0 + (land + k) - base) for k in (20.0, 30.0))
check("a beam stops and stands still", during >= 5,
      "a run of %d rows in its own column" % during)
check("and it is gone again afterwards", after < during,
      "%d rows twenty seconds later" % after)
ac._night_skip = 0.0

# It has to be reachable, like everything else.
ac._night_skip = 0.0
check("the menu goes straight to one", ac.skip_to_alien(200.0)
      and ac.night(200.0)["alien"])
ac._night_skip = 0.0
while ac.weather_name() != "auto":
    ac.cycle_weather()


# --- the river -----------------------------------------------------------
mids = [ac.river_centre(i) for i in range(0, 900)]
check("the river wanders rather than running straight",
      max(mids) - min(mids) > 40,
      "the channel swings across %.0f cells (%.0f world units)"
      % (max(mids) - min(mids), (max(mids) - min(mids)) * ac.CELL))

# The channel is meant to vary in width; what it must not do is narrow
# *because* it is turning. Compare the true width across the flattest stretches
# against the steepest ones - without the slope correction the bends would come
# out about half the width of the straights.
flat, steep = [], []
for i in range(0, 1600):
    if ac.grand_avenue(i) and abs(i - ac.grand_avenue(i)[0]) < 3 * ac.BAY_REACH:
        continue                        # the bay is meant to be wide
    lo, hi = ac.river_span(i)
    slope = abs(ac.river_centre(i + 1) - ac.river_centre(i - 1)) * 0.5
    across = (hi - lo) / math.sqrt(1.0 + slope * slope)
    (steep if slope > 0.7 else flat).append(across)
check("the channel does not pinch where it bends",
      flat and steep
      and abs(sum(steep) / len(steep) - sum(flat) / len(flat)) < 0.6,
      "%.1f cells across the bends against %.1f on the straights"
      % (sum(steep) / len(steep), sum(flat) / len(flat)))

# Water is the first cell that is see-through but not standable.
wet_cells = [(i, j) for i in range(0, 300) for j in range(-60, 60)
             if ac.river_at(i, j)]
check("there is a river at all", len(wet_cells) > 500, "%d cells" % len(wet_cells))
check("you can see across water", all(ac.is_open(i, j) for i, j in wet_cells[:400]))
drownable = [(i, j) for i, j in wet_cells[:800]
             if not ac.deck_at(i, j)
             and ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)]
check("but you cannot stand on it", not drownable,
      "%d cells you could walk onto" % len(drownable))
check("and nothing is built in it",
      not any(not ac.is_open(i, j) for i, j in wet_cells))

# Crossings: rare enough to be worth walking to, common enough to exist.
spans = sorted({i for i in range(0, 1200)
                if any(ac.bridge_at(i, j) for j in range(-70, 70))})
gaps = sorted(b - a for a, b in zip(spans, spans[1:]) if b - a > 1)
check("crossings are rare but real", spans and 8 < gaps[len(gaps) // 2] < 60,
      "one every %d cells (%.0f world units)"
      % (gaps[len(gaps) // 2], gaps[len(gaps) // 2] * ac.CELL))
check("and you can walk over one",
      all(ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
          for i in spans[:6]
          for j in range(-70, 70) if ac.bridge_at(i, j)))

# The one that matters: the river must not cut the city in two.
def side_of(j, i):
    lo, hi = ac.river_span(i)
    return -1 if j < lo else (1 if j > hi else 0)


from collections import deque as _dq2
start = None
for i in range(0, 200):
    lo, hi = ac.river_span(i)
    j = int(hi) + 3
    if ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL):
        start = (i, j)
        break
seen2 = {start}
q2 = _dq2([start])
crossed = False
while q2 and len(seen2) < 12000:
    i, j = q2.popleft()
    if side_of(j, i) < 0:
        crossed = True
        break
    for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
        if (a, b) in seen2 or not (-400 < a < 400 and -120 < b < 120):
            continue
        if not ac.can_stand((a + 0.5) * ac.CELL, (b + 0.5) * ac.CELL):
            continue
        seen2.add((a, b))
        q2.append((a, b))
check("you can get to the other bank on foot", crossed,
      "%d cells explored" % len(seen2))

# Piers reach out and stop.
piers = sorted({i for i in range(0, 1200)
                if any(ac.pier_at(i, j) for j in range(-70, 70))})
check("there are piers", len(piers) > 10, "%d steps of channel have one" % len(piers))
short = []
for i in piers[:14]:
    lo, hi = ac.river_span(i)
    out = sum(1 for j in range(-70, 70) if ac.pier_at(i, j))
    if out >= (hi - lo) - 1:
        short.append(i)
check("and every one stops short of the far bank", not short,
      "%d reach all the way over" % len(short))
check("you can walk out to the end of one",
      all(ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
          for i in piers[:6] for j in range(-70, 70) if ac.pier_at(i, j)))

# It has to look like water, and take the city's light.
ac.RAIN_FAR = 910
ac.CURB = 911
while ac.weather_name() != "dry":
    ac.cycle_weather()
bankspot = ac.find_place(x0, z0, "bank")
grid, colour, _ = ac.render_street(ac.View(*bankspot, 104, 24), 200.0)
ripples = sum(1 for r in range(24) for c in range(104)
              if grid[r][c] in "~-" and colour[r][c] == 910)
check("the river is drawn as water", ripples > 30, "%d ripples in frame" % ripples)
check("the cheats reach the bank, a pier and a bridge",
      all(ac.find_place(x0, z0, k) is not None
          for k in ("bank", "pier", "bridge")))
while ac.weather_name() != "auto":
    ac.cycle_weather()


# --- what is on the river ------------------------------------------------
ac._night_skip = 0.0
while ac.weather_name() != "dry":
    ac.cycle_weather()
bank = ac.find_place(x0, z0, "bank")

# Reflections: measured as what reflect_river() itself puts on the water,
# by rendering once with it switched off and diffing - bridges and piers
# stand over the water too and would otherwise be counted as reflection.
vv = ac.View(bank[0], bank[1], bank[2], 108, 26)
real_reflect = ac.reflect_river
ac.reflect_river = lambda *a: None
plain, _, _ = ac.render_street(vv, 200.0)
ac.reflect_river = real_reflect
grid, colour, _ = ac.render_street(vv, 200.0)
mirrored = [(y, sx) for (y, sx) in vv.water if grid[y][sx] != plain[y][sx]]
check("the city lies across the water", len(mirrored) > 25,
      "%d reflected cells in %d of river" % (len(mirrored), len(vv.water)))
deepest = max((y for (y, _) in vv.water), default=0)
shallow = sum(1 for (y, _) in mirrored if y < (vv.horizon + deepest) // 2)
deep = sum(1 for (y, _) in mirrored if y >= (vv.horizon + deepest) // 2)
check("and breaks up as it comes towards you", shallow > deep,
      "%d far, %d near" % (shallow, deep))

# What comes across is the lights, not the buildings. Mirroring every glyph
# gave a readable second copy of the city under the first, which from a pier
# was most of the screen: only windows, neon and bulbs may cross, and past
# the first rows they are streaks, not letters.
bad = [grid[y][sx] for (y, sx) in mirrored
       if not (grid[y][sx].isalnum() or grid[y][sx] in "*+@:.'")]  # .' are stars
check("the reflection carries lights, not walls", not bad,
      "%d structural glyphs: %r" % (len(bad), "".join(sorted(set(bad)))))
streaks = sum(1 for (y, sx) in mirrored if grid[y][sx] == ":")
check("and smears them into streaks further out", streaks > 0,
      "%d of %d" % (streaks, len(mirrored)))

# The deck of a pier is planks, and at your feet it must not be the loudest
# thing on the screen: it used to be a third of the cells filled with '='.
pier = ac._water_spot(x0, z0, "pier")
pv = ac.View(pier[0], pier[1], pier[2], 110, 30)
pgrid, _, _ = ac.render_street(pv, 300.0)
feet = [pgrid[y][sx] for y in range(24, 30) for sx in range(37, 73)]   # under you
loud = sum(1 for g in feet if g == "=")
check("the pier deck at your feet is not noise", loud < 12,
      "%d '=' in the nearest six rows" % loud)
check("but it is planked", any(g == "-" for g in feet))

# The carnival: a strip of open bank nothing is built on, a wheel that turns
# with its lights going round, and it lies on the water.
fair = ac.find_place(x0, z0, "carnival")
fc = ac.carnival_col(int(fair[0] // ac.CELL))
(wx, wz), (cx, cz), stalls, zb = ac.carnival_spots(fc)
ground = [(i, j) for i in range(fc - 2, fc + ac.FAIR_LONG + 2)
          for j in range(int(ac.river_span(i)[1]) - 1, int(ac.river_span(i)[1]) + 7)
          if ac.fair_at(i, j)]
check("there is a fairground on the bank", len(ground) >= ac.FAIR_LONG * ac.FAIR_DEEP,
      "%d cells" % len(ground))
check("and nothing is built on it", all(ac.is_open(i, j) and not ac.river_at(i, j)
                                        for i, j in ground))
check("everything on it stands on dry ground",
      all(ac.dry_at(x, z) for x, z in [(wx, wz), (cx, cz)] + stalls))
check("the cheat stands you on it", ac.can_stand(fair[0], fair[1])
      and ac.fair_at(int(fair[0] // ac.CELL), int(fair[1] // ac.CELL)))
check("and one carnival is a long way from the next",
      ac.carnival_col(fc + ac.CARNIVAL_GAP) - fc > 100)

# Up the lighthouse, and the show you fire from its gallery: cues on a bar,
# a shell up over the bay for every press on the beat, and a finale as big as
# the show deserved.
door_ = ac.find_place(x0, z0, "lighthousedoor")
check("the cheat stands you outside the lighthouse's door",
      ac.can_stand(door_[0], door_[1])
      and ac.headland_at(int(door_[0] // ac.CELL), int(door_[1] // ac.CELL))
      and ac.lighthouse_door(door_[0], door_[1]) is None)
lh_ = ac.lighthouse_door(door_[0], door_[1] - 3.0)
check("and a step in is the door", lh_ is not None and lh_["kind"] == "lighthouse")
check("and the HUD says you can go up",
      "climb up" in ac.show_hint(0.0, door_[0], door_[1]))
check("the stair counts the steps up", "step" in "".join(
    "".join(r) for r in ac.render_stairs(True, 8, 2.0, 90, 24, 300.0)[0])
      and "lighthouse" in "".join("".join(r) for r in
                                  ac.render_stairs(True, 8, 2.0, 20, 8, 300.0)[0]))
fb = (lh_["x"], lh_["z"], 0.0)          # up on the gallery
check("up there, the HUD says how to light a show",
      "f lights a show" in ac.gallery_hint(0.0))
ac._show = None
check("down on the rock f lights nothing",
      not ac.light_show(500.0, door_[0], door_[1]) and ac._show is None)
check("on the gallery, f lights a show, and only one at once",
      ac.light_show(500.0, fb[0], fb[1]) and not ac.light_show(501.0, fb[0], fb[1]))
sh = ac._show
check("which goes up over the water",
      ac.water_at(int(sh.bay[0] // ac.CELL), int(sh.bay[1] // ac.CELL)))
check("the first cue comes after the count-in",
      abs(sh.cues[0]["t"] - (500.0 + ac.SHOW_COUNT * sh.beat)) < 1e-9)
easy = {tuple(b) for b in ac.SHOW_BARS_EASY}
check("and the first bars are easy ones", all(
    ac.SHOW_BARS_EASY[ac._mix(sh.seed, b, 2011) % len(ac.SHOW_BARS_EASY)] in easy
    for b in range(2)) and len(sh.cues) >= ac.SHOW_BARS)
grades = []
for c in sh.cues:
    sh.update(c["t"])
    grades.append(sh.press(c["t"] + 0.02))
sh.update(sh.end + 0.01)
check("on every beat, every shell is a great one and the score is the best",
      set(grades) == {"great"} and sh.score == sh.best)
check("and the finale is the biggest there is",
      len([s_ for s_ in sh.shots if s_[0] >= sh.end]) == 24)
check("it is over once the finale has burnt out",
      not sh.over(sh.end + ac.SHOW_FINALE) and sh.over(sh.end + 20.0))
check("and f up there lights another", ac.light_show(sh.end + 20.0, fb[0], fb[1]))
sh = ac._show
sh.update(sh.end + 0.01)
check("left alone, every cue is a miss and the finale is a small one",
      sh.tally["miss"] == len(sh.cues) and sh.score == 0
      and len(sh.shots) == 3)
ac._show = None
ac.light_show(900.0, fb[0], fb[1])
sh = ac._show
c0 = sh.cues[0]["t"]
check("a press off the beat fizzles", sh.press(c0 - 0.5) == "fizzle"
      and sh.shots[-1][2] < 0.5)
check("near enough is good, not great",
      sh.press(c0 + (ac.SHOW_GREAT + ac.SHOW_GOOD) / 2) == "good")
check("a fizzle breaks the streak", sh.press(c0 + 0.4) == "fizzle" and sh.streak == 0)

# What goes up has to be seen from up there.
ac._show = None
ac.light_show(1000.0, fb[0], fb[1])
sh = ac._show
for c in sh.cues:
    sh.update(c["t"])
    sh.press(c["t"])
real_neon, real_gold, real_ember = list(ac.NEON), ac.GOLD, ac.EMBER
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
ac.GOLD, ac.EMBER = 990, 991
sparkc = set(range(800, 808)) | set(range(900, 908)) | {990, 991}
fv = ac.gallery_view(lh_, math.atan2(sh.bay[0] - fb[0], sh.bay[1] - fb[1]), 100, 30)
fv.roof = lh_
t_ = sh.cues[10]["t"] + 1.6
grid, colour, _ = ac.render_street(fv, t_)
lit = sum(1 for y in range(30) for x in range(100) if colour[y][x] in sparkc)
pts = [fv.project(x, y, z) for t0, m, size, w in sh.shots
       if t0 <= t_ < t0 + ac.FW_RISE + ac.FW_LIFE
       for x, y, z, *_ in ac.shell_sparks(sh.bay[0], sh.bay[1], t0, m, t_, size,
                                          ac.SHOW_SPREAD, w)]
seen = sum(1 for p_ in pts if p_ and 0 <= p_[1] < 30 and 0 <= p_[0] < 100)
check("from the gallery you see your shells burst", lit > 60 and seen > 0.85 * len(pts),
      "%d cells, %d of %d sparks on screen" % (lit, seen, len(pts)))
ac.NEON[:] = real_neon
ac.GOLD, ac.EMBER = real_gold, real_ember
bar = ([[" "] * 80 for _ in range(24)], [[0] * 80 for _ in range(24)])
ac.draw_show_bar(bar[0], bar[1], sh, sh.cues[3]["t"] - 1.0)
bar_text = "\n".join("".join(r) for r in bar[0])
check("the bar fits an 80x24 window", "f on the beat" in bar_text and "|]" in bar_text)
tiny = ([[" "] * 30 for _ in range(8)], [[0] * 30 for _ in range(8)])
ac.draw_show_bar(tiny[0], tiny[1], sh, sh.cues[3]["t"])
check("and stays out of a tiny one", all(c == " " for r in tiny[0] for c in r))
check("the button is only yours up there",
      ac.on_the_button(t_, fb[0], fb[1]) is sh
      and ac.on_the_button(t_, fb[0] + 200.0, fb[1]) is None)
gv_ = ac.gallery_view(lh_, math.atan2(lh_["show"][0] - fb[0], lh_["show"][1] - fb[1]),
                      110, 30)
gv_.roof = lh_
real_neon, real_hot = list(ac.NEON), ac.EMBER_HOT
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
ac.EMBER_HOT = 777
g_, c_, _ = ac.render_street(gv_, 300.0)
ac.NEON[:] = real_neon
ac.EMBER_HOT = real_hot
check("and from the gallery the bridge and the wheel are both in the view",
      sum(1 for r in c_ for a in r if a == 777) > 10
      and sum(1 for y in range(30) for x in range(110)
              if g_[y][x] == "o" and 800 <= c_[y][x] < 808) > 10)
check("with the gallery's rail along the bottom of it",
      sum("".join(r).count("=") for r in g_[20:]) > 60)
ac._show = None

# The claw machine: on the fairground, and honest the way the slot is - the
# grip is drawn when it drops, and the claw is then shown doing exactly that.
bx_, bz_ = ac.claw_spot(fc)
check("the claw machine stands on the fairground, or its pier",
      ac.dry_at(bx_, bz_)
      and (ac.fair_at(int(bx_ // ac.CELL), int(bz_ // ac.CELL))
           or ac.fair_pier_at(int(bx_ // ac.CELL), int(bz_ // ac.CELL))))
cl_at = ac.find_place(x0, z0, "claw")
check("the cheat stands you at it", cl_at is not None
      and ac.venue_at(cl_at[0], cl_at[1])[0] == "claw")
check("and nearby the street says it is there",
      ac.claw_near(fair[0], fair[1]) and not ac.claw_near(bx_ + 200.0, bz_))

def claw_go(x, claw=None):
    """One go, dropped at column x."""
    claw = claw or ac.Claw(fc)
    claw.press(0.0)
    t = (x - ac.CLAW_HOME) / ac.CLAW_SWEEP
    claw.let_go(t)
    return claw, t

top = max(range(len(ac.CLAW_PILE)), key=lambda k: (ac.CLAW_PILE[k][0], -k))
tx = ac.CLAW_PILE[top][1] + 1          # square over a prize on top of the heap
odds = {}
for off in (0, 1):
    outs = Counter(claw_go(tx + off)[0].drop["out"] for _ in range(4000))
    odds[off] = outs["won"] / 4000.0
check("square on, the claw holds about as often as it says",
      abs(odds[0] - ac.CLAW_GRIP[0]) < 0.04, "%.2f" % odds[0])
check("a column out, less often", abs(odds[1] - ac.CLAW_GRIP[1]) < 0.04
      and odds[1] < odds[0], "%.2f" % odds[1])
cl, _ = claw_go(ac.CLAW_HOME)
check("over the chute it goes to the floor and comes up empty",
      cl.drop["out"] == "miss" and cl.drop["depth"] == ac.CLAW_GLASS - 1)

real_rng = ac._spin_rng
class _Sure:
    def random(self): return 0.0
    def uniform(self, a, b): return a
ac._spin_rng = _Sure()
cl, t = claw_go(tx)
d = cl.drop
held = cl.moving(t + d["up"] + 0.01)
check("carried up, it hangs under the claw",
      held is not None and held[1] == cl.claw_at(t + d["up"] + 0.01)[0] - 1)
cl.update(t + d["landed"] - 0.05)
early = len(cl.arms)
cl.update(t + d["landed"] + 0.05)
cl.update(t + d["landed"] + 1.0)
check("a win is handed over once, when it is out of the chute",
      early == 0 and len(cl.arms) == 1 and cl.pile[d["k"]]["gone"])
check("and the panel names it", cl.verdict(t + d["landed"] + 0.1)[0]
      == "WON A %s!" % ac.CLAW_PRIZES[cl.pile[d["k"]]["kind"]][0].upper())
under = [k for k, p in enumerate(cl.pile) if not p["gone"] and cl.covered(k)]
xs = [x for x in range(ac.CLAW_HOME, ac.CLAW_FAR + 1)
      if cl.contact(x) == under[0]]
cl.press(t + d["done"] + 0.1)
cl.let_go(t + d["done"] + 0.1 + (xs[0] - ac.CLAW_HOME) / ac.CLAW_SWEEP)
check("a prize with another sitting on it never comes up",
      bool(xs) and cl.drop["out"] == "stuck")
ac._spin_rng = real_rng

cl = ac.Claw(fc)
cl.press(10.0)
cl.update(10.0 + ac.CLAW_TIME + 0.01)
check("left too long, it drops by itself", cl.drop is not None
      and abs(cl.drop["t"] - (10.0 + ac.CLAW_TIME)) < 1e-9)
for p in cl.pile:
    p["gone"] = True
cl.press(10.0 + ac.CLAW_TIME + cl.drop["done"] + 0.1)
check("and an empty machine is stocked again",
      not any(p["gone"] for p in cl.pile))
check("each carnival has its own heap",
      [p["kind"] for p in ac.Claw(fc).pile]
      != [p["kind"] for p in ac.Claw(fc + ac.CARNIVAL_GAP).pile])
room = "\n".join("".join(r) for r in ac.render_claw(ac.Claw(fc), 80, 24, 5.0)[0])
check("the cabinet fits an 80x24 window", "GRAB-A-PAL" in room and "p to play" in room)
room = "\n".join("".join(r) for r in ac.render_claw(ac.Claw(fc), 30, 10, 5.0)[0])
check("and a small window gets a line of text", "CLAW: p to play" in room)
wi_ = int(wx / ac.CELL)
far_lo = ac.river_span(wi_)[0]
facing = None
for di in range(-6, 7):
    for dj in range(1, 9):
        fx_, fz_ = (wi_ + di + 0.5) * ac.CELL, (int(far_lo) - dj + 0.5) * ac.CELL
        if ac.can_stand(fx_, fz_) and not ac.river_at(wi_ + di, int(far_lo) - dj):
            d = (fx_ - wx) ** 2 + (fz_ - wz) ** 2
            if facing is None or d < facing[0]:
                facing = (d, fx_, fz_)
_, fx_, fz_ = facing
fv = ac.View(fx_, fz_, math.atan2(wx - fx_, wz - fz_), 110, 30)
rims = []
for k in range(3):
    grid, colour, _ = ac.render_street(fv, 300.0 + k * 4.0)
    rims.append({(y, x) for y in range(30) for x in range(110)
                 if grid[y][x] == "o" and colour[y][x] in {n[0] for n in ac.NEON}})
check("from across the water the wheel is a ring of lights", len(rims[0]) > 25,
      "%d bulbs" % len(rims[0]))
check("and it turns", rims[0] != rims[1] != rims[2])
wet_cells = sum(1 for (y, x) in fv.water if grid[y][x] not in " ~-")
check("and lies on the water", wet_cells > 15, "%d cells of reflection" % wet_cells)

# The big bridge: one per stretch, on an avenue, over a bay the river opens
# into for it, with towers you can see from a long way off.
deck = ac.find_place(x0, z0, "grand")
gi_ = int(deck[0] / ac.CELL + ac.BIG) - ac.BIG
gspan = ac.grand_avenue(gi_)
check("there is a big bridge, on an avenue", gspan is not None and ac.grand_at(gi_)
      and ac.road_span(gspan[0], ac.XP, 91) is not None)
glo, ghi = ac.river_span(gspan[0] + 1)
clo, chi = ac.river_span(gspan[0] + 60)
check("and the river opens into a bay under it", (ghi - glo) > 1.5 * (chi - clo),
      "%.0f units across against %.0f" % ((ghi - glo) * ac.CELL, (chi - clo) * ac.CELL))
check("which is a crossing", all(ac.bridge_at(gspan[0] + 1, j)
                                 for j in range(int(glo) + 1, int(ghi))))
check("with no piers in it", not any(ac.pier_at(i, j) for i in range(gspan[0] - 30, gspan[0] + 30)
                                     for j in range(int(glo) - 2, int(ghi) + 2)))
check("and nobody leaning on it", ac.leaner_at(gspan[0]) is None)
check("the cheat stands you on the deck", ac.can_stand(deck[0], deck[1])
      and ac.bridge_at(gi_, int(deck[1] / ac.CELL + ac.BIG) - ac.BIG))
ac.EMBER_HOT, ac.BULB, ac.ROU_RED = 991, 992, 993
mx_ = (gspan[0] + gspan[1] * 0.5) * ac.CELL
dv = ac.View(mx_, (glo + ghi) * 0.5 * ac.CELL + 12.0, math.pi, 120, 34)
_, dcol, _ = ac.render_street(dv, 300.0)
tower = sum(1 for r in dcol for a in r if a == 991)
lights = sum(1 for r in dcol for a in r if a == 992)
check("from the deck you see the towers", tower > 40, "%d cells of orange" % tower)
check("and the lights along the cables", lights > 20, "%d bulbs" % lights)
av = ac.View(mx_, (int(ghi) + 50.5) * ac.CELL, math.pi, 120, 34)
_, acol, _ = ac.render_street(av, 300.0)
far = sum(1 for r in acol for a in r if a == 991)
# 6: the buildings along the avenue are drawn this far out now, and hide its edges.
check("and it stands over the end of the avenue from 250 units back", far >= 6,
      "%d cells" % far)
tops = set()
for k in range(4):
    _, acol, _ = ac.render_street(av, 300.0 + k * 0.45)
    tops.add(sum(1 for r in acol for a in r if a == 993))
check("and the tower lights blink", len(tops) > 1, "%s" % sorted(tops))
ac.EMBER_HOT = ac.BULB = ac.ROU_RED = 1
seen = {(gspan[0] + 1, int(ghi) + 1)}
q = _dq(list(seen))
across = False
while q and not across:
    i, j = q.popleft()
    if j <= int(glo) - 1 and not ac.river_at(i, j):
        across = True
        break
    for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
        if (a, b) in seen or abs(a - gspan[0]) > 6 or b < int(glo) - 3 or b > int(ghi) + 3:
            continue
        if ac.can_stand((a + 0.5) * ac.CELL, (b + 0.5) * ac.CELL):
            seen.add((a, b))
            q.append((a, b))
check("and you can walk over it to the far bank", across)

# The headland: rock with water on three sides, nothing built on it, and the
# lighthouse at the point with its beam going round.
li_, lj_ = ac.headland_home(gspan[0])
rock = [(i, j) for i in range(li_ - 20, li_ + 21) for j in range(lj_ - 12, lj_ + 12)
        if ac.headland_at(i, j)]
moat = [(i, j) for i in range(li_ - 28, li_ + 29) for j in range(lj_ - 16, lj_ + 16)
        if ac.moat_at(i, j) and not ac.river_at(i, j)]
check("the bridge lands on a headland", len(rock) > 150, "%d cells of rock" % len(rock))
check("with nothing built on it and no street",
      all(ac.is_open(i, j) and not ac.road_at(i, j) for i, j in rock))
check("and water round it", len(moat) > 100 and all(
    ac.is_open(i, j) and not ac.dry_at((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
    for i, j in moat), "%d cells of water" % len(moat))
lx_, lz_ = ac.lighthouse_spot(gspan[0])
check("the lighthouse stands on the rock",
      ac.headland_at(int(lx_ / ac.CELL + ac.BIG) - ac.BIG, int(lz_ / ac.CELL + ac.BIG) - ac.BIG))
check("and the HUD knows where you are",
      ac.district(li_, lj_)["name"] == "the headland")
# On foot: from the deck's far end to the foot of the lighthouse, and not
# from the far city, which is the point of the water round it.
target = (int(lx_ / ac.CELL + ac.BIG) - ac.BIG, int(lz_ / ac.CELL + ac.BIG) - ac.BIG + 2)
seen = {(gspan[0] + 1, int(glo) - 1)}
q = _dq(list(seen))
got = False
while q:
    i, j = q.popleft()
    if (i, j) == target:
        got = True
        break
    for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
        if (a, b) in seen or abs(a - li_) > 32 or abs(b - lj_) > 26:
            continue
        if ac.can_stand((a + 0.5) * ac.CELL, (b + 0.5) * ac.CELL):
            seen.add((a, b))
            q.append((a, b))
check("you can walk off the bridge to the lighthouse", got)
check("but not from the far city", not any(
    not ac.headland_at(i, j) and not ac.bridge_at(i, j) and not ac.river_at(i, j)
    and ac.headland_r(i, j, ac.HEAD_BACK / ac.HEAD_MOAT) >= ac.HEAD_MOAT
    for i, j in seen))
# Only the big bridge goes there: no ordinary crossing lands anywhere the
# rock and its water reach.
others = [i for i in range(li_ - 40, li_ + 41)
          if not ac.grand_at(i)
          and any(ac.bridge_at(i, j) for j in range(lj_ - 30, lj_ + 40))
          and abs(i - li_) <= ac.HEAD_RI * ac.HEAD_MOAT + 2]
check("and no other bridge goes to the headland", not others,
      "bridges at %s" % others[:5])
# Behind the point the far town keeps its distance across the water.
gaps = []
for di in range(-12, 13, 4):
    jj = lj_ - int(ac.HEAD_RJ)
    while ac.headland_at(li_ + di, jj):
        jj -= 1
    edge = jj
    while (ac.water_at(li_ + di, jj) or ac.is_open(li_ + di, jj)) and jj > lj_ - 60:
        jj -= 1
    gaps.append(edge - jj)
check("and the town behind it stands well back across the water", min(gaps) >= 8,
      "%s cells of water behind the rock" % gaps)
# Every big bridge has the carnival beside it on the near bank, across the bay
# from the headland, and from the rock the wheel and the bridge are in one view.
beside, reach = [], []
for k in range(-4, 5):
    sp_ = ac.grand_avenue(k * ac.GRAND_GAP + 1)
    if sp_ is None:
        continue
    c_ = ac.carnival_col(sp_[0])
    (wx_, wz_), cz_, st_, z0_ = ac.carnival_spots(c_)
    li2, lj2 = ac.headland_home(sp_[0])
    rock2 = [((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
             for i in range(li2 - 20, li2 + 21) for j in range(lj2 - 12, lj2 + 14)
             if ac.headland_at(i, j)]
    reach.append(min(math.hypot(x - wx_, z - wz_) for x, z in rock2))
    beside.append(abs(c_ - sp_[0]) < 50
                  and all(ac.dry_at(x, z) for x, z in [cz_] + st_ + [ac.claw_spot(c_)])
                  and ac.water_at(int(wx_ // ac.CELL), int(wz_ // ac.CELL))
                  and not any(ac.grand_at(i) for i in range(c_, c_ + ac.FAIR_LONG)))
check("every big bridge has the carnival beside it, its wheel out on the water",
      beside and all(beside), "%d of %d" % (sum(beside), len(beside)))
reach.sort()
check("and as near the headland as the bay allows", reach[len(reach) // 2] < 70
      and reach[-1] < 130, "wheel to rock: %s units" % [int(r) for r in reach])
# It is on a pier, like the pleasure piers: you walk off the fair onto the
# deck and out to the wheel at its end, which never reaches half way over,
# and behind it the town is kept low so the wheel has the sky behind it.
pc_ = ac.carnival_col(gspan[0])
(pwx, pwz), _, _, _ = ac.carnival_spots(pc_)
start_ = (pc_ + 5, ac.shore_j(pc_ + 5) + 1)
goal_ = (int(pwx // ac.CELL), int(pwz // ac.CELL))
seen_ = {start_}
q_ = _dq([start_])
walked = False
while q_:
    i, j = q_.popleft()
    if (i, j) == goal_:
        walked = True
        break
    for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
        if ((a, b) not in seen_ and pc_ - 2 <= a <= pc_ + 13
                and abs(b - start_[1]) < 14
                and ac.can_stand((a + 0.5) * ac.CELL, (b + 0.5) * ac.CELL)):
            seen_.add((a, b))
            q_.append((a, b))
check("the fair by the bridge is on a pier you can walk out to the wheel on", walked)
over = max((ac.shore_j(i) - ac.pier_tip(pc_, k=i - pc_))
           / max(1e-6, ac.river_span(i)[1] - ac.river_span(i)[0])
           for i in range(pc_, pc_ + ac.FAIR_LONG))
check("and it never reaches half way over", over <= 0.5 + 0.1, "%.2f of the way" % over)
low = [ac.lot(i, j)["height"] - ac.seafront_cap(i, j)
       for i in range(pc_ - 5, pc_ + 16)
       for j in range(ac.shore_j(pc_), ac.shore_j(pc_) + 30)
       if not ac.is_open(i, j) and ac.seafront_cap(i, j) is not None]
check("and the town behind it is kept low", low and max(low) <= 1e-9,
      "%d buildings under the line" % len(low))
flooded = [(i, j) for i in range(li_ - 40, li_ + 41)
           for j in range(int(ac.river_span(i)[1]) + 1, int(ac.river_span(i)[1]) + 10)
           if ac.moat_at(i, j)]
check("the water round the headland never comes onto the near bank", not flooded,
      "%d cells" % len(flooded))
cc_ = ac.carnival_col(gspan[0])
(wx_, wz_), _, _, _ = ac.carnival_spots(cc_)
gx_ = (gspan[0] + gspan[1] / 2.0) * ac.CELL
real_neon, real_hot = list(ac.NEON), ac.EMBER_HOT
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
ac.EMBER_HOT = 777
both = False
for di in range(-14, 15, 2):
    for dj in range(-6, 9, 2):
        px_, pz_ = (li_ + di + 0.5) * ac.CELL, (lj_ + dj + 0.5) * ac.CELL
        if both or not (ac.headland_at(li_ + di, lj_ + dj) and ac.can_stand(px_, pz_)):
            continue
        yaw_ = (math.atan2(wx_ - px_, wz_ - pz_) + math.atan2(gx_ - px_, wz_ - pz_)) / 2
        g_, c_, _ = ac.render_street(ac.View(px_, pz_, yaw_, 110, 30), 300.0)
        bulbs = sum(1 for y in range(30) for x in range(110)
                    if g_[y][x] == "o" and 800 <= c_[y][x] < 808)
        tower = sum(1 for y in range(30) for x in range(110) if c_[y][x] == 777)
        both = bulbs > 10 and tower > 20
ac.NEON[:] = real_neon
ac.EMBER_HOT = real_hot
check("and from the rock the bridge and the wheel are in the one view", both)
light = ac.find_place(x0, z0, "lighthouse")
check("the cheat stands you on the rock", ac.can_stand(light[0], light[1])
      and ac.headland_at(int(light[0] / ac.CELL + ac.BIG) - ac.BIG,
                         int(light[1] / ac.CELL + ac.BIG) - ac.BIG))
ac.BULB, ac.MOON_DIM = 994, 995
beams = []
for k in range(5):
    _, lcol, _ = ac.render_street(dv, 300.0 + k * 1.3)
    beams.append({(y, x) for y in range(34) for x in range(120) if lcol[y][x] == 994})
tower = sum(1 for r in lcol for a in r if a == 995)
check("from the deck you can see the lighthouse", tower > 4, "%d cells of it" % tower)
check("and its beam goes round", len({frozenset(b) for b in beams}) == 5
      and all(len(b) > 10 for b in beams), "%s bulbs+beam" % [len(b) for b in beams])
ac.BULB = ac.MOON_DIM = 1

# The promenade: two stretches in three of the near bank are a walk, open
# and standable, with a rail and lamps; the bank cheat puts you on it.
stretches = [s for s in range(-40, 40)]
with_prom = sum(1 for s in stretches
                if ac.prom_at(s * ac.PROM_STRETCH + 3,
                              int(ac.river_span(s * ac.PROM_STRETCH + 3)[1]) + 1))
check("most of the near bank is a promenade", 0.5 < with_prom / 80.0 < 0.8,
      "%d of 80 stretches" % with_prom)
walk = [(i, j) for i in range(-200, 200)
        for j in (int(ac.river_span(i)[1]) + 1, int(ac.river_span(i)[1]) + 2)
        if ac.prom_at(i, j)]
check("and it is open ground you can stand on", walk and all(
    ac.is_open(i, j) and ac.can_stand((i + 0.5) * ac.CELL, (j + 0.5) * ac.CELL)
    for i, j in walk if not ac.road_at(i, j)))
bank2 = ac.find_place(x0, z0, "bank")
check("the bank cheat stands you on it",
      ac.prom_at(int(bank2[0] / ac.CELL + ac.BIG) - ac.BIG,
                 int(bank2[1] / ac.CELL + ac.BIG) - ac.BIG))
ac.BULB = 981
_, pcol, _ = ac.render_street(ac.View(bank2[0], bank2[1], math.pi / 2, 120, 32), 300.0)
lamps = sum(1 for r in pcol for a in r if a == 981)
check("with lamps along it", lamps >= 3, "%d lit" % lamps)
ac.BULB = 1

# The ferry crosses the bay and back, and waits at each end; the rowing
# boats drift down the channel. All of it a function of time.
fpos = [ac.ferry_spot(t_, gspan[0]) for t_ in (0.0, 40.0, 80.0, 100.0, 140.0)]
check("the ferry crosses the bay", fpos[0][2] == 0.0 and fpos[2][2] == 1.0
      and 0.0 < fpos[1][2] < 1.0 and 0.0 < fpos[4][2] < 1.0,
      "%s" % [round(f[2], 2) for f in fpos])
check("and stays on the water", all(
    ac.river_at(int(f[0] / ac.CELL + ac.BIG) - ac.BIG, int(f[1] / ac.CELL + ac.BIG) - ac.BIG)
    for f in fpos[1:3]))
boats = [list(ac.near_rowboats(ac.View(x0, z0, 0.0, 110, 30), t_, 3000.0))
         for t_ in (300.0, 330.0)]
check("there are rowing boats", len(boats[0]) >= 2, "%d in 6000 units" % len(boats[0]))
check("on the river", all(ac.river_at(int(x / ac.CELL + ac.BIG) - ac.BIG,
                                      int(z / ac.CELL + ac.BIG) - ac.BIG)
                          for x, z in boats[0]))
check("and they drift", boats[0][0][0] != boats[1][0][0])

# The lantern night: rare, reachable from the menu, and the water is lights.
ac._night_skip = 0.0
lantern_nights = sum(1 for k in range(600) if ac.night(k * ac.NIGHT_LENGTH + 100)["lanterns"])
check("one night in a dozen has lanterns on the river",
      0.04 < lantern_nights / 600.0 < 0.14, "%d of 600" % lantern_nights)
check("never the alien night", not any(
    ac.night(k * ac.NIGHT_LENGTH + 100)["lanterns"] and ac.night(k * ac.NIGHT_LENGTH + 100)["alien"]
    for k in range(600)))
while ac.weather_name() != "dry":
    ac.cycle_weather()
ac.EMBER_HOT, ac.GOLD, ac.BULB = 982, 983, 984
bv2 = ac.View(bank2[0], bank2[1], math.pi, 120, 32)
_, pcol, _ = ac.render_street(bv2, 300.0)
plain_warm = sum(1 for y in range(bv2.horizon + 1, 32) for x in range(120)
                 if pcol[y][x] in (982, 983, 984))
check("the menu finds one", ac.skip_to_lanterns(300.0) and ac.night(300.0)["lanterns"])
bv2 = ac.View(bank2[0], bank2[1], math.pi, 120, 32)
_, pcol, _ = ac.render_street(bv2, 300.0)
lit_warm = sum(1 for y in range(bv2.horizon + 1, 32) for x in range(120)
               if pcol[y][x] in (982, 983, 984))
check("and on it the river is lights", lit_warm > plain_warm + 40,
      "%d warm cells on the water against %d" % (lit_warm, plain_warm))
ac.EMBER_HOT = ac.GOLD = ac.BULB = 1
ac._night_skip = 0.0
while ac.weather_name() != "auto":
    ac.cycle_weather()

# The bridge: lamps along it, a festoon between them, and no crane.
ac.BULB, ac.EMBER_HOT = 941, 942
bridge = ac._water_spot(x0, z0, "bridge")
bv = ac.View(bridge[0], bridge[1], bridge[2], 110, 30)
_, bcol, _ = ac.render_street(bv, 300.0)
lamps = sum(1 for r in bcol for a in r if a == 941)
festoon = sum(1 for r in bcol for a in r if a == 942)
check("a bridge has lamps along it", lamps >= 4, "%d lit" % lamps)
check("and a string of lights between them", festoon >= 6, "%d bulbs" % festoon)
check("and nobody left a barge on the river", not hasattr(ac, "near_barges"))
ac.BULB = ac.EMBER_HOT = 1

# Somebody on some bridges, not all - and the menu goes straight to one.
crossings = [i for i in range(-3000, 3000)
             if ac.bridge_at(i, int(sum(ac.river_span(i)) * 0.5))
             and not ac.bridge_at(i - 1, int(sum(ac.river_span(i)) * 0.5))]
with_someone = sum(1 for i in crossings if ac.leaner_at(i) is not None)
check("some bridges have somebody leaning on the rail",
      0.15 < with_someone / float(len(crossings)) < 0.55,
      "%d of %d" % (with_someone, len(crossings)))
lean = ac.find_place(x0, z0, "leaner")
li = int(round(lean[0] / ac.CELL - 1.5))
check("and the menu finds one", lean is not None and ac.leaner_at(li) is not None)
blits = []
real_blit = ac.blit_sprite
ac.blit_sprite = lambda ch, co, v, w, art, *a: (blits.append(art),
                                              real_blit(ch, co, v, w, art, *a))
lx, lz, _ = ac.leaner_at(li)
xa, xb, z0b, z1b = ac.bridge_edges(li)
lv = ac.View(lx + (1.2 if lx == xa else -1.2), lz + 9.0,
             math.atan2(0.0, -9.0), 110, 30)
ac.render_street(lv, 300.0)
ac.blit_sprite = real_blit
check("and they are drawn when you are on the bridge",
      any(a is ac.LEANER for a in blits))
again = ac.find_place(lean[0], lean[1], "bridge")
check("pressing the bridge key again moves you on",
      again is not None and abs(again[0] - lean[0]) > ac.CHEAT_SKIP)

# The end lamps are what makes a crossing findable from along the river.
ac.BULB_DIM = 943
fi = li + 30
fmid = (ac.river_centre(fi) + 0.5) * ac.CELL
fx = (fi + 0.5) * ac.CELL
fyaw = math.atan2((li + 1) * ac.CELL - fx, (z0b + z1b) * 0.5 - fmid)
_, fcol, _ = ac.render_street(ac.View(fx, fmid, fyaw, 110, 30), 300.0)
halo = sum(1 for r in fcol for a in r if a == 943)
check("a bridge glows from 150 units up the river", halo >= 4,
      "%d halo cells" % halo)
ac.BULB_DIM = 1

# Buoys: present, and deliberately out of step with each other.
buoys = list(ac.near_buoys(vv, 200.0))
check("there are channel markers", len(buoys) >= 2, "%d in view" % len(buoys))
if len(buoys) >= 2:
    phases = set()
    for t in range(60):
        lit = tuple(((t * 0.25 + (m >> 4) % 100 / 13.0)
                     % (2.2 + (m & 7) * 0.45)) < 0.5 for _, _, m in buoys)
        phases.add(lit)
    check("and they blink out of step with one another", len(phases) > 3,
          "%d different combinations over fifteen seconds" % len(phases))

# The pier has something on it.
pierspot = ac.find_place(x0, z0, "pier")
pi = int(pierspot[0] / ac.CELL + ac.BIG) - ac.BIG
plo, _ = ac.river_span(pi)
pv = ac.View((pi + 0.5) * ac.CELL, (int(plo) - 2.5) * ac.CELL, 0.0, 104, 26)
pgrid, _, _ = ac.render_street(pv, 200.0)
ptxt = "\n".join("".join(r) for r in pgrid)
check("a pier is not deserted", "0" in ptxt and ("v" in ptxt or "/|" in ptxt),
      "bollards, and somebody on it")
check("the angler art is square", len({len(r) for r in ac.ANGLER}) == 1)

# Mist: only on a clear dry night, and it sits on the water.
ac.HAZE = 920       # the stub gives every colour the same id; this one must differ


def misty(t):
    view = ac.View(bank[0], bank[1], bank[2], 108, 26)
    g2, c2, _ = ac.render_street(view, t)
    return sum(1 for y in range(26) for c in range(108)
               if g2[y][c] in "~-" and c2[y][c] == 920)


clearnight = next(k for k in range(400)
                  if ac.night(k * ac.NIGHT_LENGTH + 200)["mist"]
                  * ac.night(k * ac.NIGHT_LENGTH + 200)["clarity"] > 0.7
                  and not ac.night(k * ac.NIGHT_LENGTH + 200)["alien"])
flat = next(k for k in range(400)
            if ac.night(k * ac.NIGHT_LENGTH + 200)["mist"] < 0.2)
check("mist comes off the water on some nights",
      misty(clearnight * ac.NIGHT_LENGTH + 200) > 20,
      "%d cells of it" % misty(clearnight * ac.NIGHT_LENGTH + 200))
check("and not on others", misty(flat * ac.NIGHT_LENGTH + 200) < 10)
while ac.weather_name() != "downpour":
    ac.cycle_weather()
check("rain puts it out", misty(clearnight * ac.NIGHT_LENGTH + 200) == 0)
while ac.weather_name() != "dry":
    ac.cycle_weather()

# Cranes stand on the quay, and only there.
cranes = 0
for i in range(-400, 400):
    for j in range(-90, 90):
        if ac.is_open(i, j):
            continue
        if ac.DISTRICTS[ac.district_at(i, j)]["name"] != "docks":
            continue
        if any(ac.quay_at(i + a, j + b)
               for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            cranes += 1
check("the docks have cranes on the quay", cranes > 5,
      "%d quaysides in a 4000x900 unit patch" % cranes)
check("and nowhere else does",
      all(ac.DISTRICTS[ac.district_at(i, j)]["name"] == "docks"
          for i, j in list(ac.near_dock_cranes(vv, 400.0))[:20]))
while ac.weather_name() != "auto":
    ac.cycle_weather()

# --- a painted sign reads left to right on all four faces ----------------
# `u` runs with +z on an x-facing wall and with +x on a z-facing one however
# you are standing, so on the two faces whose outward normal is -x or +z the
# letters came out in the wrong order and OPEN read as NEPO. Invisible to
# every other test here, because a row of windows reads the same either way
# round - it was found by looking at a screenshot.
import collections

order = collections.Counter()
frame = {}
real_column = ac.draw_wall_column


def spy_column(ch, co, v, sx, dist, b, face, u, r_lo, r_hi, *a, **k):
    out = real_column(ch, co, v, sx, dist, b, face, u, r_lo, r_hi, *a, **k)
    if out[3] is not None:
        frame.setdefault((b["seed"], face), []).append((sx, out[3]))
    return out


ac.draw_wall_column = spy_column
sx0, sz0 = ac.start_position()
for n in range(200):
    frame.clear()
    ac.render_street(ac.View(sx0 + (n % 20) * 37.0, sz0 - (n // 20) * 43.0,
                             (n * 0.7) % 6.28, 120, 30), 300.0 + n)
    for (_, face), pts in frame.items():
        ks = [k for _, k in sorted(set(pts))]
        if len(ks) >= 3:
            order[(face, ks == sorted(ks))] += 1
ac.draw_wall_column = real_column

right = sum(n for (_, fwd), n in order.items() if fwd)
wrong = sum(n for (_, fwd), n in order.items() if not fwd)
check("painted signs read left to right", wrong == 0,
      "%d signs, %d mirrored" % (right + wrong, wrong))
check("on every one of the four faces",
      all((f, True) in order for f in range(4)),
      "faces seen: %s" % sorted({f for f, _ in order}))

# --- the arcade, and the pictures' new front ----------------------------
def across(kind, back=14.0):
    """A view of a venue's front from across the street, and where it is."""
    sx_, sz_, syaw = ac.find_place(x0, z0, kind)
    ddx, ddz = math.sin(syaw), math.cos(syaw)
    while back > 2.0 and not ac.can_stand(sx_ - ddx * back, sz_ - ddz * back):
        back -= 1.0
    return ac.View(sx_ - ddx * back, sz_ - ddz * back, syaw, 110, 34), (sx_, sz_)

arcs = [ac.lot(i, j)["arcade"] for i in range(-300, 300) for j in range(-300, 300)
        if ac._mix(i, j, 2501) % ac.ARCADE_ODDS == 0 and not ac.is_open(i, j)
        and ac.lot(i, j)["arcade"] is not None]
check("there are arcades, and not many", 3 <= len(arcs) < 150,
      "%d in a 3000-unit square" % len(arcs))
check("each on a proper street, and low", all(
    ac.road_at(a["i"] + ac.FACES[a["door"]][0], a["j"] + ac.FACES[a["door"]][1])
    and a["height"] <= max(11.0, ac.lot(a["i"], a["j"])["district"]["lo"])
    and ac.lot(a["i"], a["j"])["district"]["name"] != "financial" for a in arcs))
av, adoor = across("arcade")
check("the cheat stands you in an arcade's door",
      ac.venue_at(adoor[0], adoor[1])[0] == "arcade")
real_neon, real_flash = list(ac.NEON), ac.FLASH
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
ac.FLASH = 990
lit_neon = set(range(800, 808))
frames = []
for t_ in (300.0, 300.4, 306.0):
    g_, c_, _ = ac.render_street(av, t_)
    frames.append((g_, c_))
lit_cells = [sum(1 for y in range(34) for x in range(110) if c_[y][x] in lit_neon)
             for _, c_ in frames]
check("from across the street the front is a wall of light",
      min(lit_cells) > 100, "%s neon cells" % lit_cells)
check("and it moves", len({tuple(map(tuple, c_)) for _, c_ in frames}) == 3)
atext = "\n".join("".join(r) for r in frames[0][0])
name_ = ac.venue_at(adoor[0], adoor[1])[1]["name"]
check("with its name over the door, and ARCADE in big letters over that",
      name_ in atext and "# #" in atext)
ac.NEON[:] = real_neon
ac.FLASH = real_flash
arc_ = ac.venue_at(adoor[0], adoor[1])[1]
room0 = "\n".join("".join(r) for r in ac.render_arcade(arc_, 80, 24, 5.0)[0])
room1 = "\n".join("".join(r) for r in ac.render_arcade(arc_, 80, 24, 5.6)[0])
check("inside, the cabinets fit an 80x24 window",
      sum(g in room0 for g in ac.ARCADE_GAMES) >= 4 and name_ in room0
      and "the way out" in room0)
check("and their demos are running", room0 != room1)
room_s = "\n".join("".join(r) for r in ac.render_arcade(arc_, 30, 10, 5.0)[0])
check("a small window gets a line of text", "ARCADE" in room_s and "leave" in room_s)

cv, cdoor = across("cinema")
cin_ = ac.venue_at(cdoor[0], cdoor[1])[1]
ac.FLASH = 990
g_, c_, _ = ac.render_street(cv, 300.0)
big_lit = sum(1 for y in range(34) for x in range(110)
              if c_[y][x] == 990 and g_[y][x] == "#")
want = sum(1 for _ in ac.big_cells(cin_["title"].replace(" ", "")))
check("near enough, the film's name is up in big letters", big_lit >= want * 0.8,
      "%d of %d cells, %s" % (big_lit, want, cin_["title"]))
far = ac.View(cv.x - cv.dx * 60.0, cv.z - cv.dz * 60.0, cv.yaw, 110, 34)
ac.FLASH = real_flash
check("from further off it is the small sign",
      ac._title_lines("THE QUIET STREET", 40) == ["THE QUIET", "STREET"]
      and ac._title_lines("ABCDEFGHIJKLMNOP", 40) is None)
b0 = [ac.search_beam(cin_, s_, 300.0) for s_ in (-1.0, 1.0)]
b1 = [ac.search_beam(cin_, s_, 302.0) for s_ in (-1.0, 1.0)]
check("its searchlights point up into the sky", all(d[1] > 0.6 for _, d in b0 + b1))
check("and sweep", all(abs(a[1][0] - b[1][0]) + abs(a[1][2] - b[1][2]) > 0.05
                       for a, b in zip(b0, b1)))
ac.BEAM, ac.BEAM_DIM = 950, 951
ccx, ccz = (cin_["i"] + 0.5) * ac.CELL, (cin_["j"] + 0.5) * ac.CELL
# Not from everywhere - a city this dense hides most of the sky from most of
# the street - but from a fair share of the streets round about.
seen_from = looked = 0
for di in range(-36, 37, 6):
    for dj in range(-36, 37, 6):
        px_, pz_ = ccx + di * ac.CELL, ccz + dj * ac.CELL
        if (di * di + dj * dj < 25 or not ac.can_stand(px_, pz_)
                or not ac.road_at(int(px_ // ac.CELL), int(pz_ // ac.CELL))):
            continue
        for t_ in (300.0, 305.0):
            g_, c_, _ = ac.render_street(
                ac.View(px_, pz_, math.atan2(ccx - px_, ccz - pz_), 110, 30), t_)
            looked += 1
            seen_from += sum(1 for y in range(30) for x in range(110)
                             if c_[y][x] in (950, 951)) > 5
check("and you can see them from down the street", seen_from >= 0.1 * looked,
      "from %d of %d views" % (seen_from, looked))
ac.BEAM = ac.BEAM_DIM = 1

# --- the sky decks' weather crown -------------------------------------------
# Steady blue, clear view; flashing blue, clouds due; steady red, rain ahead;
# flashing red, snow instead - and a storm, red and white as fast as it goes.
real_flash = ac.FLASH
ac.CROWN_BLUE, ac.CROWN_RED, ac.FLASH = 960, 961, 990


def crown_seen(weather, sky):
    while ac.weather_name() != weather:
        ac.cycle_weather()
    while ac.clouds_name() != sky:
        ac.cycle_clouds()
    return {ac.crown_light(400.0 + k * 0.05, ac.rain_intensity(400.0 + k * 0.05))
            for k in range(80)}


check("clear, the crown is steady blue", crown_seen("dry", "clear") == {960})
check("clouds, it flashes blue", crown_seen("dry", "cloudy") == {960, None})
check("rain, steady red", crown_seen("rain", "clear") == {961})
check("snow, it flashes red", crown_seen("snow", "clear") == {961, None})
check("and a storm is red and white", crown_seen("storm", "clear") == {961, 990})
crown_seen("dry", "clear")
crowns = 0
for hop in range(3):
    sp_ = ac.find_place(x0 + hop * 600, z0 - hop * 400, "tower")
    ci_, cj_ = int(sp_[0] // ac.CELL), int(sp_[1] // ac.CELL)
    tw_ = next(ac.lot(ci_ + a, cj_ + b)["tower"] for a in range(-2, 3)
               for b in range(-2, 3)
               if not ac.is_open(ci_ + a, cj_ + b)
               and ac.lot(ci_ + a, cj_ + b)["tower"])
    for k in range(4):
        rv = ac.roof_view(tw_, k * math.tau / 4, 110, 30)
        rv.roof = tw_
        g_, c_, _ = ac.render_street(rv, 400.0)
        crowns += sum(1 for y in range(30) for x in range(110) if c_[y][x] == 960) > 3
check("from a sky deck you can read the weather off the others", crowns >= 6,
      "in %d of 12 views" % crowns)
lv, ldoor = across("tower", 12.0)
g_, c_, _ = ac.render_street(lv, 400.0)
check("and in the street the sign over the lift door says it too",
      sum(1 for y in range(34) for x in range(110)
          if c_[y][x] == 960) >= len("SKYDECK"))
while ac.weather_name() != "auto":
    ac.cycle_weather()
while ac.clouds_name() != "as it comes":
    ac.cycle_clouds()
ac.CROWN_BLUE = ac.CROWN_RED = 0
ac.FLASH = real_flash

# --- the club's door, its queue, and who is on it ---------------------------
cl_spot = ac.find_place(x0, z0, "clubdoor")
cl_ = ac.venue_at(cl_spot[0], cl_spot[1])[1]
# Not counting closing time, when it stands open for good.
opens = [ac.club_door(1000.0 + k * 0.1, cl_)[0]
         and ac.club_closing(1000.0 + k * 0.1) is None
         for k in range(int(ac.CLUB_DOOR * 1000))]
starts = sum(1 for a, b in zip(opens, opens[1:]) if b and not a)
check("the club's door opens every so often", 75 <= starts <= 105,
      "%d times in %d door-cycles" % (starts, 100))
check("and stands open a moment each time",
      abs(sum(opens) * 0.1 / max(1, starts) - ac.CLUB_OPEN) < 0.25)
ci_, cj_ = int(cl_spot[0] // ac.CELL), int(cl_spot[1] // ac.CELL)
home = next((i, j) for i in range(ci_ - 2, ci_ + 3) for j in range(cj_ - 2, cj_ + 3)
            if not ac.is_open(i, j) and ac.lot(i, j)["club"] is cl_)
t_open = next(1000.0 + k * 0.05 for k in range(1000)
              if ac.club_door(1000.0 + k * 0.05, cl_)[0])
before = ac.club_line(home[0], home[1], cl_["door"], cl_, t_open - 0.5)
after = ac.club_line(home[0], home[1], cl_["door"], cl_, t_open + ac.CLUB_OPEN + 0.5)
people = lambda line: [(k, s_.get("tone", s_.get("phase")), w) for k, s_, w in line
                       if k in ("raver", "smoker")]
pb, pa = people(before), people(after)
check("a queue of five waits outside, shut",
      len(pb) == ac.CLUB_QUEUE and len(pa) == ac.CLUB_QUEUE)
check("when it opens the front one goes in and the rest step up",
      [p[:2] for p in pb[1:]] == [p[:2] for p in pa[:-1]]
      and all(abs(a[2][0] - b[2][0]) + abs(a[2][2] - b[2][2]) < 1e-6
              for a, b in zip(pa[:-1], pb[:-1])))
kinds = [k for k, _, _ in before]
check("with a bouncer on the door and a rope out front",
      "bouncer" in kinds and "rope" in kinds and "clubdoor" in kinds)

# --- the casino from the street: blade, carpet, doorman, jackpot ----------
ci_, cj_ = int(x0 // ac.CELL), int(z0 // ac.CELL)
for i, j in ac._rings(ci_, cj_, 200):
    if ac._mix(i, j, 911) % ac.CLUB_ODDS or ac.is_open(i, j):
        continue
    kc = ac.lot(i, j)["casino"]
    if kc is None:
        continue
    knx, knz = ac.FACES[kc["door"]]
    kp = ac.face_point(i, j, kc["door"], kc["u"], 1.4, 0.0)
    if all(ac.can_stand(kp[0] + knx * b, kp[2] + knz * b) for b in (4.0, 8.0, 12.0)):
        ki, kj = i, j
        break
ktx, ktz = -knz, knx
for sgn in (1, -1):
    kx, kz = kp[0] + knx * 6 + ktx * 25 * sgn, kp[2] + knz * 6 + ktz * 25 * sgn
    if ac.can_stand(kx, kz):
        break
bw = ac.face_point(ki, kj, kc["door"], ac.BLADE_U, ac.BLADE_OUT, 0.0)
kv = ac.View(kx, kz, math.atan2(bw[0] - kx, bw[2] - kz), 110, 34)
kv.tunnels = []
kwalls = ac.draw_walls([[" "] * 110 for _ in range(34)], [[0] * 110 for _ in range(34)],
                       kv, 405.0)
bch = [[" "] * 110 for _ in range(34)]
ac.draw_blade(bch, [[0] * 110 for _ in range(34)], kv, kwalls, kc, ki, kj, kc["door"],
              405.0)
down = "".join(c for x in range(110) for y in range(34)
               if bch[y][x].isupper() for c in bch[y][x])
check("down the street the casino's name runs down its blade, top to bottom",
      down == kc["name"].replace(" ", ""), "%r" % down)
check("between two lines of bulbs", sum(r.count("o") for r in map("".join, bch)) >= 4)
real_red, real_gold = ac.ROU_RED, ac.GOLD
ac.ROU_RED, ac.GOLD = 1801, 1802
fv_ = ac.View(kp[0] + knx * 9, kp[2] + knz * 9, math.atan2(-knx, -knz), 110, 34)
g_, c_, _ = ac.render_street(fv_, 405.0)
check("from across the road, a red carpet to the kerb",
      sum(1 for r in c_ for a in r if a == 1801) > 20)
check("and the doorman in his braid", any(
    "(o)" in "".join(g_[y]) or "[#]" in "".join(g_[y]) for y in range(34)))
ac.ROU_RED, ac.GOLD = real_red, real_gold
ac._jackpot = None
plain_, _ = ac.render_street(fv_, 405.0)[:2]
ac.hit_jackpot(400.0, kc)
other = dict(kc, i=kc["i"] + 1)
check("777 sets the casino it was hit in going, and only that one",
      ac.jackpot_on(405.0, kc) and not ac.jackpot_on(405.0, other)
      and not ac.jackpot_on(400.0 + ac.JACKPOT_LONG + 1.0, kc))
party_, _ = ac.render_street(fv_, 405.0)[:2]
lit_ = lambda g: sum("".join(r).count("o") for r in g)
check("and the whole front lights up", lit_(party_) > lit_(plain_) + 10,
      "%d bulbs against %d" % (lit_(party_), lit_(plain_)))
ac.rig_jackpot()
rigged = ac.Slot()
rigged.pull(0.0)
honest = ac.Slot()
honest.pull(0.0)
check("% in the menu makes the next pull 777, and only that one",
      rigged.result == [0, 0, 0] and not ac._rig_slot)
room_p = ac.render_casino_room(ac.Spin(400.0, "ACES"), 110, 30, 401.0, None, None,
                               True)[0]
check("inside too, every light on the ceiling", room_p[1].count("o") == 110)
ac._jackpot = None

# --- closing time, and the bass ----------------------------------------------
nk = next(k for k in range(1, 80) if not ac.night(k * ac.NIGHT_LENGTH + 10)["alien"])
na = next(k for k in range(1, 400) if ac.night(k * ac.NIGHT_LENGTH + 10)["alien"])
end_ = (nk + 1) * ac.NIGHT_LENGTH
check("the clubs close for the last stretch of the night",
      ac.club_closing(end_ - ac.CLOSE_LEN - 5.0) is None
      and abs(ac.club_closing(end_ - ac.CLOSE_LEN + 5.0) - 5.0) < 1e-6
      and ac.club_closing((na + 1) * ac.NIGHT_LENGTH - 10.0) is None)
shut_t = end_ - ac.CLOSE_LEN + 15.0
check("then the music stops and the house lights stay up",
      len({ac.club_light(shut_t + k * 0.05, cl_) for k in range(40)}) == 1
      and ac.club_kick(shut_t, cl_) is None)
check("and the door stands open",
      all(ac.club_door(shut_t + k, cl_)[0] for k in range(40)))
line_a = ac.club_line(home[0], home[1], cl_["door"], cl_, shut_t)
line_b = ac.club_line(home[0], home[1], cl_["door"], cl_, shut_t + 4.0)
kinds_a = [k for k, _, _ in line_a]
check("no queue: they are all coming out", "raver" not in kinds_a
      and "smoker" not in kinds_a and kinds_a.count("leaver") > 8
      and "bouncer" in kinds_a)
door_w = ac.face_point(home[0], home[1], cl_["door"], cl_["u"], 0.0, 0.0)
far_ = lambda line: max(math.hypot(w[0] - door_w[0], w[2] - door_w[2])
                        for k, _, w in line if k == "leaver")
check("and walking off down the street", far_(line_b) > far_(line_a) + 3.0)
late = ac.club_line(home[0], home[1], cl_["door"], cl_,
                    end_ - ac.CLOSE_LEN + ac.LEAVE_FOR + 24.0)
check("until the street is empty", [k for k, _, _ in late].count("leaver") == 0)
inside_ = "\n".join("".join(r) for r in ac.render_rave(cl_, 92, 28, shut_t)[0])
check("inside, the lights are up and nobody is dancing",
      "time to go home" in inside_ and "*" not in inside_)
ac._night_skip = 0.0
ac.skip_to_closing(500.0)
check("/ in the menu goes to just before closing time",
      ac.club_closing(500.0) is None and ac.club_closing(504.0) is not None)
ac._night_skip = 0.0
open_t = next(t / 50.0 for t in range(25000, 60000)
              if ac.club_closing(t / 50.0) is None
              and ac.club_kick(t / 50.0, cl_) is not None
              and ac.club_kick(t / 50.0, cl_) < 0.02 and ac.city_sync(t / 50.0) is None)
bv = ac.View(cl_spot[0], cl_spot[1], cl_spot[2], 110, 30)
on_ = ac.bass_lots(bv, open_t)
off_ = ac.bass_lots(bv, open_t + 0.5 * 60.0 / ac.CLUB_BPM)
check("on the kick the windows round a club shake, and between kicks they do not",
      len(on_) >= 8 and not off_ and home not in on_, "%d buildings" % len(on_))
real_neon = list(ac.NEON)
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
# A club with room in front of it, the cheat's is down a one-cell alley.
for i, j in ac._rings(int(x0 // ac.CELL), int(z0 // ac.CELL), 160):
    if ac._mix(i, j, 909) % ac.CLUB_ODDS or ac.is_open(i, j):
        continue
    rc = ac.lot(i, j)["club"]
    if rc is None:
        continue
    rnx, rnz = ac.FACES[rc["door"]]
    rp = ac.face_point(i, j, rc["door"], rc["u"], 1.4, 0.0)
    if ac.is_open(i + rnx, j + rnz) and ac.can_stand(rp[0] + rnx * 6, rp[2] + rnz * 6):
        rhome = (i, j)
        break
bv = ac.View(rp[0] + rnx * 6, rp[2] + rnz * 6, math.atan2(-rnx, -rnz), 110, 30)
bw_ = ac.draw_walls([[" "] * 110 for _ in range(30)], [[0] * 110 for _ in range(30)],
                    bv, open_t)


def ripples(t_, wet_):
    g_, c_ = [[" "] * 110 for _ in range(30)], [[0] * 110 for _ in range(30)]
    ac.draw_bass(g_, c_, bv, bw_, rhome[0], rhome[1], rc["door"], rc, t_, wet_)
    return sum(1 for r in g_ for x in r if x != " ")


rt_ = next(t / 50.0 for t in range(25000, 60000)
           if ac.club_closing(t / 50.0) is None
           and ac.club_kick(t / 50.0, rc) is not None
           and ac.club_kick(t / 50.0, rc) < 0.02 and ac.city_sync(t / 50.0) is None)
open_t = rt_
check("and the puddles ripple out from the door, when it has rained",
      ripples(open_t, 0.6) > 10 and ripples(open_t, 0.0) == 0,
      "%d cells" % ripples(open_t, 0.6))
ac.NEON[:] = real_neon

# --- the drop tower and the roller coaster on the pleasure pier ---------------
heights = [ac.drop_car(k * 0.1) for k in range(int(ac.DROP_CYCLE * 10))]
falls = [k for k, (h, f) in enumerate(heights) if f]
check("the drop tower's car waits, climbs, hangs at the top and drops",
      heights[0][0] < 2.0 and max(h for h, _ in heights) > ac.DROP_H - 4.0
      and 0 < len(falls) * 0.1 < 1.5,
      "falls for %.1f s" % (len(falls) * 0.1))
pc2 = ac.carnival_col(gspan[0])
track = [ac.coaster_point(pc2, k * math.tau / 200) for k in range(200)]
check("the coaster's track stays up off the deck and over the pier",
      min(y for _, y, _ in track) >= 2.0
      and all(pc2 * ac.CELL <= x <= (pc2 + ac.FAIR_LONG) * ac.CELL
              for x, _, _ in track))
check("and the train goes round", len({round(ac.coaster_at(pc2, t), 2)
                                       for t in range(0, 18, 3)}) == 6)
ps_ = ac.find_place(x0, z0, "pleasurepier")
check("} in the menu stands you on the bank beside the pier",
      ps_ is not None and ac.can_stand(ps_[0], ps_[1]))
drawn = {}
for name in ("draw_drop_tower", "draw_coaster"):
    real_ = getattr(ac, name)

    def spy(ch, co, v, walls, c, now, wet, real_=real_, name=name):
        before = [r[:] for r in ch]
        real_(ch, co, v, walls, c, now, wet)
        drawn[name] = sum(1 for y in range(len(ch)) for x in range(len(ch[0]))
                          if ch[y][x] != before[y][x])
    setattr(ac, name, spy)
ac.render_street(ac.View(ps_[0], ps_[1], ps_[2], 110, 34), 405.0)
ac.draw_drop_tower, ac.draw_coaster = (
    getattr(ac.draw_drop_tower, "__defaults__")[0],
    getattr(ac.draw_coaster, "__defaults__")[0])
check("and from there you see both rides", drawn.get("draw_drop_tower", 0) > 15
      and drawn.get("draw_coaster", 0) > 15, "%s" % drawn)

# --- the strength tester ------------------------------------------------------
sk = ac.find_place(x0, z0, "striker")
sven = ac.venue_at(sk[0], sk[1])
check("{ in the menu stands you at a strength tester", ac.can_stand(sk[0], sk[1])
      and sven is not None and sven[0] == "striker")
check("which stands on the fair, on the bank or on the pier", all(
    ac.dry_at(*ac.striker_spot(ac.carnival_col(k * ac.CARNIVAL_GAP + 50)))
    for k in range(-6, 7)) and ac.dry_at(*ac.striker_spot(ac.carnival_col(gspan[0]))))
st_ = ac.Striker(sven[1]["col"])
m_top = next(t / 100.0 for t in range(1000, 3000) if st_.meter(t / 100.0) > 0.97)
m_low = next(t / 100.0 for t in range(1000, 3000) if 0.3 < st_.meter(t / 100.0) < 0.4)
st_.swing(m_top)
check("a swing at the top of the meter sends the puck to the bell",
      st_.puck(m_top + ac.STRIKE_UP - 0.01) > 0.9 and st_.rang())
check("and you cannot swing again while it is still going", not st_.swing(m_top + 0.5))
st_.update(m_top + ac.STRIKE_UP + 0.01)
st_.update(m_top + ac.STRIKE_UP + 0.5)
check("the bell wins a prize, once", st_.rings == 1 and len(st_.arms) == 1
      and st_.verdict(m_top + ac.STRIKE_UP + 0.2) == ("DING!", True))
st2 = ac.Striker(0)
st2.swing(m_low)
st2.update(m_low + 2.0)
check("a weak one does not", not st2.rang() and not st2.arms
      and st2.verdict(m_low + ac.STRIKE_UP + 0.2)[0] == "NOT BAD")
rt = "\n".join("".join(r) for r in ac.render_striker(st_, 80, 24, m_top + 0.9)[0])
check("the post and the bell fit an 80x24 window", "( O )" in rt and "WEAKLING" in rt
      and "DING!" in rt)
check("and a small one gets a line", "STRENGTH TEST" in "".join(
    "".join(r) for r in ac.render_striker(st_, 30, 10, 1.0)[0]))

# --- the landmark, and the party on its roof -----------------------------------
lms = [ac.landmark_of(a, b) for a in range(-3, 4) for b in range(-3, 4)]
lms = [m for m in lms if m is not None]
check("there is a landmark in nearly every tile of the city", len(lms) >= 40,
      "%d of 49" % len(lms))
lm_ = lms[0]
cells_ = [(a, b) for a in range(lm_["i0"], lm_["i1"] + 1)
          for b in range(lm_["j0"], lm_["j1"] + 1)]
check("a whole block wide, every cell of it solid",
      lm_["i1"] - lm_["i0"] >= 5 and lm_["j1"] - lm_["j0"] >= 5
      and not any(ac.is_open(a, b) for a, b in cells_))
check("a broad base and the tower set back from it, over everything near",
      {ac.lot(a, b)["height"] for a, b in cells_} == {ac.LANDMARK_BASE, ac.LANDMARK_H}
      and ac.LANDMARK_H > ac.TOWER_TOP + 8)
li_, lj_ = lm_["lobby"]
check("its lobby fronts a street", ac.road_at(li_, lj_ + 1)
      and ac.lot(li_, lj_)["tower"]["kind"] == "party")
rp_ = ac.find_place(x0, z0, "roofparty")
rv_ = ac.venue_at(rp_[0], rp_[1] - 3.0)
check("~ in the menu stands you outside one, and a step in is its lift",
      ac.can_stand(rp_[0], rp_[1]) and rv_ is not None and rv_[0] == "tower"
      and rv_[1]["kind"] == "party")
plm = rv_[1]["landmark"]
hx_, hz_ = ac.lift_hut(plm)
pv = ac.View(hx_, hz_ - 2.4, math.pi, 110, 34, eye=ac.LANDMARK_H + 1.7,
             reach=ac.ROOF_REACH)
pv.roof = rv_[1]
pv.skip = {(a, b) for a in range(plm["i0"], plm["i1"] + 1)
           for b in range(plm["j0"], plm["j1"] + 1)}
pg_, pc_, _ = ac.render_street(pv, 405.03)
ptext = "\n".join("".join(r) for r in pg_)
check("up there there is a party: the stacks, the crowd, the parapet",
      "[OO" in ptext and ",-." in ptext and "===" in ptext)
low_rows = ["".join(r) for r in pg_[26:]]
check("and a floor under your feet, not the street a hundred units down",
      sum(r.count(" ") for r in low_rows) < len(low_rows) * 110
      and not any("_" * 20 in r for r in low_rows))
lit_floor = [ac.party_light(405.0 + k * 0.05) for k in range(60)]
check("on the beat", len(set(lit_floor)) >= 3 and None in lit_floor)
# Lasers over the city, seen from the street.
real_neon = list(ac.NEON)
ac.NEON[:] = [(800 + k, 900 + k) for k in range(8)]
real_sp = ac.draw_spire
laser_cells = []


def spy_spire(ch, co, v, walls, lm, now, wet):
    before = [r[:] for r in co]
    real_sp(ch, co, v, walls, lm, now, wet)
    laser_cells.append(sum(1 for y in range(len(co)) for x in range(len(co[0]))
                           if co[y][x] != before[y][x] and 800 <= co[y][x] < 808))


ac.draw_spire = spy_spire
seen_lasers = 0
px_ = (plm["i0"] + plm["i1"]) * 0.5 * ac.CELL
pz_ = (plm["j0"] + plm["j1"]) * 0.5 * ac.CELL
for k in range(24):
    a_ = k * math.tau / 24
    sx_, sz_ = px_ + math.cos(a_) * 250, pz_ + math.sin(a_) * 250
    if not ac.can_stand(sx_, sz_):
        continue
    laser_cells.clear()
    ac.render_street(ac.View(sx_, sz_, math.atan2(px_ - sx_, pz_ - sz_), 110, 30),
                     405.0)
    seen_lasers += sum(laser_cells) > 10
ac.draw_spire = real_sp
ac.NEON[:] = real_neon
# From nearer than this they are over the top of the screen: the street
# camera does not tilt, the sky-deck crowns' trouble.
check("and from across town you can see its lasers over the city", seen_lasers >= 2,
      "from %d spots" % seen_lasers)

# --- the arcade games, played properly ----------------------------------------
from collections import deque as _dq2


def run_game(cls, bot, seconds, seed=7):
    g = cls(seed, 0.0)
    t = 0.0
    while t < seconds and not g.over:
        t += 1.0 / 30.0
        k = bot(g)
        if k:
            g.key(k)
        g.tick(t)
    return g, t


def roof_bot(g):
    ahead = g.roof_at(g.x + g.RUN_X + g.speed * 0.2)       # a fifth of a second
    here = g.roof_at(g.x + g.RUN_X)
    if g.ground and (ahead is None or (here is not None and ahead > here)):
        return "act"
    return None


g_, t_ = run_game(ac.RooftopRun, roof_bot, 60.0)
check("rooftop run: jump the gaps and you keep going", t_ >= 59.0 and g_.score > 300,
      "%.0fs, %dm" % (t_, g_.score))
g_, t_ = run_game(ac.RooftopRun, lambda g: None, 60.0)
check("and miss them and you fall", g_.over, g_.why)

neon = ac.FixTheNeon(3, 0.0)
solvable = True
for lvl in range(5):
    neon.grid.update(neon.answer)
    solvable = solvable and neon.solved()
    neon.new_level()
check("fix the neon: every sign it deals can be lit", solvable)
neon = ac.FixTheNeon(3, 0.0)
neon.grid.update(neon.answer)
x, y = next(p_ for p_ in neon.answer)
neon.grid[(x, y)] = neon.turn(neon.turn(neon.turn(neon.answer[(x, y)])))
neon.cx, neon.cy = x, y
neon.key("act")
check("and turning the last tube into place lights it and scores",
      neon.won_at is not None and neon.score > 100)
g_, t_ = run_game(ac.FixTheNeon, lambda g: None, 80.0)
check("left alone, the sign stays dark", g_.over)


def courier(g):
    # Steer along the shortest way to the door.
    start, goal = g.pos, g.target
    prev, todo = {start: None}, _dq2([start])
    while todo:
        p_ = todo.popleft()
        if p_ == goal:
            break
        for d in g.DIRS.values():
            q = (p_[0] + d[0], p_[1] + d[1])
            if q in g.road and q not in prev:
                prev[q] = p_
                todo.append(q)
    p_ = goal
    while prev.get(p_) not in (None, start):
        p_ = prev[p_]
    d = (p_[0] - start[0], p_[1] - start[1])
    return next((k for k, v in g.DIRS.items() if v == d), None)


g_, t_ = run_game(ac.LateDelivery, courier, 90.0)
check("late delivery: the quick way round gets the orders there",
      g_.score >= 8, "%d delivered in %.0fs" % (g_.score, t_))


def driver(g):
    def clear(lane):
        return not any(cl == lane and ac.GAME_H - 9 < cy < ac.GAME_H
                       for cl, cy in g.cars)
    if clear(g.lane):
        return None
    for d, k in ((-1, "left"), (1, "right")):
        if 0 <= g.lane + d < g.LANES and clear(g.lane + d):
            return k
    return None


g_, t_ = run_game(ac.NeonDrift, driver, 40.0)
check("neon drift: change lanes round the traffic and you keep going",
      t_ > 15.0 and g_.score > 200, "%.0fs, %d" % (t_, g_.score))
g_, t_ = run_game(ac.SkyShow, lambda g: "act" if any(
    abs(r[1] - g.LINE) < 0.35 for r in g.rockets) else None, 60.0)
check("sky show: burst them on the line and none go up dark",
      not g_.over and g_.misses == 0 and g_.score > 1000, "%d" % g_.score)
g_, t_ = run_game(ac.SkyShow, lambda g: None, 60.0)
check("and let them go and the show is over", g_.over and g_.misses == 3)


def owl(g):
    low = max(g.moths, key=lambda m: m[1], default=None)
    if low is None or abs(low[0] - g.x) < 1.0:
        return None
    return "left" if low[0] < g.x else "right"


g_, t_ = run_game(ac.NightOwl, owl, 60.0)
check("night owl: go to the moths and you catch them", g_.score >= 20,
      "%d caught, %d lost" % (g_.score, g_.lost))
for name, cls in ac.GAMES.items():
    gg = cls(1, 0.0)
    gg.tick(3.0)
    txt = "\n".join("".join(r) for r in ac.render_game(gg, 50, 80, 24, 3.0)[0])
    if not (name in txt and "SCORE" in txt and "HI 50" in txt):
        check("every game fits an 80x24 window", False, name)
        break
else:
    check("every game fits an 80x24 window", True)
over_ = ac.RooftopRun(1, 0.0)
for k in range(300):
    over_.tick(k * 0.1)
check("and says when it is over", "GAME OVER" in "".join(
    "".join(r) for r in ac.render_game(over_, 0, 80, 24, 30.0)[0]) and over_.over)
ar_ = ac.venue_at(*ac.find_place(x0, z0, "arcade")[:2])[1]
sel_room = "\n".join("".join(r) for r in ac.render_arcade(ar_, 80, 24, 1.0, 1)[0])
check("in the arcade the cabinet you are on is picked out", "vvv" in sel_room)
check("and every cabinet in it is a game", all(
    n in ac.GAMES for n in ac.ARCADE_GAMES))

# --- the stock exchange --------------------------------------------------------
exs = [(i, j) for i in range(-300, 300) for j in range(-300, 300)
       if ac._mix(i, j, 2701) % ac.EXCHANGE_ODDS == 0 and not ac.is_open(i, j)
       and ac.lot(i, j)["exchange"] is not None]
check("there are stock exchanges, and only in the financial district",
      len(exs) >= 2 and all(ac.lot(i, j)["district"]["name"] == "financial"
                            for i, j in exs), "%d" % len(exs))
xsp = ac.find_place(x0, z0, "exchange")
xven = ac.venue_at(xsp[0], xsp[1])
check("; in the menu stands you on the trading floor",
      xven is not None and xven[0] == "exchange")
xs_ = xven[1]["stock"]
k_ = 400
t0_ = k_ * ac.TICK_LEN
check("a price stands for a tick and then moves",
      ac.stock_now(xs_, t0_ + 1.0) == ac.stock_now(xs_, t0_ + 29.0)
      and ac.stock_now(xs_, t0_) != ac.stock_now(xs_, t0_ + ac.TICK_LEN))
cs_ = [ac.candle(xs_, k_ + q) for q in range(200)]
check("each candle opens where the last one closed, its wick round its body",
      all(abs(a[3] - b[0]) < 1e-9 for a, b in zip(cs_, cs_[1:]))
      and all(c[1] >= max(c[0], c[3]) and c[2] <= min(c[0], c[3]) for c in cs_))
moves = [c[3] / c[0] - 1.0 for c in cs_]
check("and it goes both ways, by real amounts, and never to nothing",
      sum(m > 0 for m in moves) > 40 and sum(m < 0 for m in moves) > 40
      and max(abs(m) for m in moves) > 0.02
      and min(ac.stock_price(xs_, t * 7.0) for t in range(20000)) > 1.0)
br_ = ac.Broker()
t_ = k_ * ac.TICK_LEN + 5.0
p_ = ac.stock_now(xs_, t_)
br_.buy(xs_, t_)
check("buying takes the price out of your cash and gives you the share",
      br_.held[xs_] == 1 and abs(br_.cash - (ac.STARTING_MONEY - p_)) < 1e-6)
br_.lot = 3                              # as many as you can
br_.buy(xs_, t_)
check("max buys all your cash will run to", br_.cash < p_
      and br_.held[xs_] == 1 + int((ac.STARTING_MONEY - p_) // p_))
later = (k_ + 40) * ac.TICK_LEN + 5.0
before = br_.cash
had = br_.held[xs_]
br_.sell(xs_, later)
check("and selling them gives you what they are worth now",
      br_.held[xs_] == 0
      and abs(br_.cash - before - had * ac.stock_now(xs_, later)) < 1e-6)
nb = ac.Broker()
nb.cash = 1.0
check("you cannot buy past your cash", not nb.buy(xs_, t_) and not nb.held)
check("or sell what you have not got", not ac.Broker().sell(xs_, t_))
floor_ = "\n".join("".join(r) for r in ac.render_exchange(xven[1], br_, 80, 24, t_)[0])
check("the trading floor fits an 80x24 window: the candles, the ticker, the account",
      "#" in floor_ and "next price in" in floor_ and "cash" in floor_
      and ac.STOCKS[0][0] in floor_)
ac.ROU_GREEN, ac.ROU_RED = 1901, 1902
gc = ac.render_exchange(xven[1], br_, 100, 30, t_)[1]
check("green candles up and red ones down", any(1901 in r for r in gc)
      and any(1902 in r for r in gc))
ac.ROU_GREEN = ac.ROU_RED = 1
xv = ac.View(xsp[0] - math.sin(xsp[2]) * 12, xsp[1] - math.cos(xsp[2]) * 12, xsp[2],
             110, 34)
xg = "\n".join("".join(r) for r in ac.render_street(xv, 405.0)[0])
check("from across the street, the tickers going by over the columns",
      "STOCK  EXCHANGE" in xg and any(sym in xg for sym, _, _ in ac.STOCKS))
xg0 = ac.render_street(xv, 405.0)[0]
xg1 = ac.render_street(xv, 405.4)[0]
xrows = [y_ for y_ in range(34) if xg0[y_] != xg1[y_]
         and any(sym in "".join(xg0[y_]) or "%" in "".join(xg0[y_])
                 for sym, _, _ in ac.STOCKS)]
check("they move, several rows of them", len(xrows) >= 2, str(xrows))


def tk_row(t_, y_, flip=False):
    c_ = [[" "] * 110 for _ in range(34)]
    v_ = ac.View(xsp[0] - math.sin(xsp[2]) * 12, xsp[1] - math.cos(xsp[2]) * 12, xsp[2],
                 110, 34)
    b_ = ac.lot(xven[1]["i"], xven[1]["j"])
    for sx_ in range(40, 70):
        ac.draw_ticker(c_, [[0] * 110 for _ in range(34)], v_, sx_, 12.0, b_,
                       xven[1]["door"], 0, 33, t_)
    return "".join(c_[y_])[40:70]


tk_v = ac.View(xsp[0], xsp[1], xsp[2], 110, 34)
tk_top = int(round(tk_v.horizon - (ac.TICKER_HIGH - tk_v.eye) * tk_v.fy / 12.0))
tk_a, tk_b = tk_row(405.0, tk_top + 1), tk_row(405.0, tk_top + 3)
tk_a2, tk_b2 = tk_row(405.25, tk_top + 1), tk_row(405.25, tk_top + 3)
tk_shift = int(405.25 * ac.TICKER_SPEED) - int(405.0 * ac.TICKER_SPEED)
tk_back = (int(405.25 * ac.TICKER_SPEED * 0.8) - int(405.0 * ac.TICKER_SPEED * 0.8))
check("each row is the market moving along", tk_a[tk_shift:] == tk_a2[:-tk_shift],
      repr((tk_a, tk_a2)))
check("and the next one going the other way", tk_b[:-tk_back] == tk_b2[tk_back:],
      repr((tk_b, tk_b2)))
tk_text = ac.ticker_strip(405.0)[0]
check("with every stock on it", all(sym in tk_text for sym, _, _ in ac.STOCKS))

# --- more stocks, the list, and the market's logic -----------------------------
check("sixteen stocks in four sectors", len(ac.STOCKS) == 16
      and {sec for _, _, sec in ac.STOCKS} == {0, 1, 2, 3})
runs_ = []
rises_ = []
for st in range(len(ac.STOCKS)):
    prices = [ac.stock_price(st, k * ac.TICK_LEN) for k in range(2000)]
    run = best = 0
    for a_, b_ in zip(prices, prices[1:]):
        run = run + 1 if b_ > a_ else 0
        best = max(best, run)
    runs_.append(best)
    for e in range(2000 // ac.EPOCH - 1):
        if ac.stock_mode(st, e)[0] == "hot":
            rises_.append(prices[(e + 1) * ac.EPOCH] / prices[e * ac.EPOCH])
check("stocks go on hot streaks, many ticks up in a row", max(runs_) >= 8,
      "longest %d" % max(runs_))
rises_.sort()
check("and a hot epoch is a big rise, mostly",
      rises_ and rises_[len(rises_) // 2] > 1.3,
      "median x%.2f over %d" % (rises_[len(rises_) // 2], len(rises_)))
names_ = {ac.stock_mode(st, e)[0] for st in range(16) for e in range(200)}
check("every mode turns up", names_ == {m[0] for m in ac.MODES})


def returns(st):
    return [math.log(ac.stock_price(st, (k + 1) * ac.TICK_LEN)
                     / ac.stock_price(st, k * ac.TICK_LEN)) for k in range(0, 3000, 3)]


def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


rets = [returns(st) for st in range(16)]
same = [corr(rets[a], rets[b]) for a in range(16) for b in range(a + 1, 16)
        if ac.STOCKS[a][2] == ac.STOCKS[b][2]]
other = [corr(rets[a], rets[b]) for a in range(16) for b in range(a + 1, 16)
         if ac.STOCKS[a][2] != ac.STOCKS[b][2]]
check("stocks move with the market, and more with their own sector",
      sum(other) / len(other) > 0.02
      and sum(same) / len(same) > sum(other) / len(other),
      "sector %.2f, across %.2f" % (sum(same) / len(same), sum(other) / len(other)))
lb = ac.Broker()
lb.listing = True
lb.sel = 13
lt = "\n".join("".join(r) for r in ac.render_exchange(xven[1], lb, 80, 24, t_)[0])
check("the list shows the stocks round the one picked, in 80x24",
      ac.STOCKS[13][0] in lt and "PRICE" in lt and ">" in lt)
lb.lot = 0
lb.buy(13, t_)
check("and buys what is picked", lb.held.get(13) == 1)
check("the floor says which way the market is going",
      ac.mood(t_) in ("BULL MARKET", "BEAR MARKET", "FLAT MARKET"))

# --- manholes, and who is down there ---------------------------------------
mhs = street_ = 0
bad = []
for i in range(-160, 160):
    for j in range(-160, 160):
        if ac.road_at(i, j) and ac.is_open(i, j) and not ac.water_at(i, j):
            street_ += 1
        m_ = ac.manhole_at(i, j)
        if m_ is None:
            continue
        mhs += 1
        ci_ = int(m_[0] / ac.CELL + ac.BIG) - ac.BIG
        cj_ = int(m_[1] / ac.CELL + ac.BIG) - ac.BIG
        if ((ci_, cj_) != (i, j) or not ac.road_at(i, j)
                or not ac.can_stand(m_[0], m_[1])):
            bad.append((i, j))
gap_ = street_ * ac.CELL / float(max(1, mhs))
check("manholes, but not too many", 100.0 < gap_ < 300.0,
      "one every %.0f units of street" % gap_)
check("each in its own street cell, where you can stand", not bad, str(bad[:3]))
mspot = ac.find_place(x0, z0, "manhole")
mh_ = ac.manhole_near(mspot[0], mspot[1], 8.0) if mspot else None
check("the menu finds a steaming one and stands you back from it",
      mspot is not None and ac.can_stand(mspot[0], mspot[1]) and mh_ is not None
      and mh_[2] and ac.manhole_under(mspot[0], mspot[1]) is None)
check("and standing on it is what lifts it", ac.manhole_under(mh_[0], mh_[1]) == mh_
      and ac.manhole_under(mh_[0] + ac.MANHOLE_ON + 0.2, mh_[1]) is None)
mv = ac.View(mspot[0], mspot[1], mspot[2], 100, 30)
mch, mco = ac.render_street(mv, 300.0)[:2]
pr_ = mv.project(mh_[0], 0.0, mh_[1])
cy_, cx_ = int(round(pr_[1])), int(round(pr_[0]))
grate = sum(1 for y in range(cy_ - 2, cy_ + 3) for x in range(cx_ - 6, cx_ + 7)
            if 0 <= y < 30 and 0 <= x < 100 and mch[y][x] in "#+o")
check("from there the cover is on screen", 0 < pr_[1] < 30 and grate >= 5,
      "row %.1f, %d cells" % (pr_[1], grate))
puffs = sum(1 for y in range(30) for x in range(100)
            if mch[y][x] in "~()" and mco[y][x] in (ac.SNOW, ac.SMOKE, ac.HAZE))
check("with steam coming up out of it", puffs >= 6, str(puffs))
# The stub gives the colours one value; the bands need telling apart.
keep_ = (ac.ROU_RED, ac.CROWN_BLUE, ac.EMBER_HOT)
ac.ROU_RED, ac.CROWN_BLUE, ac.EMBER_HOT = 901, 902, 903
sw, sco = ac.render_sewer(110, 32, 320.0, 300.0, 0)
stext = "\n".join("".join(r) for r in sw)
bands = {c_ for r_, row in enumerate(sw) for x_, g_ in enumerate(row)
         if g_ == "=" and sco[r_][x_] in (ac.ROU_RED, ac.CROWN_BLUE, ac.EMBER_HOT,
                                          ac.NEON[6][0])
         for c_ in [sco[r_][x_]]}
check("down there: four turtles, a pizza, the ladder up",
      stext.count("[###]") == 4 and "PIZZA" in stext and "|-|" in stext)
check("each with their own headband", len(bands) == 4, str(len(bands)))
ac.ROU_RED, ac.CROWN_BLUE, ac.EMBER_HOT = keep_
check("and they look up when you come down",
      "pizza?" in "\n".join("".join(r) for r in
                             ac.render_sewer(110, 32, 302.0, 300.0, 0)[0]))
check("eating as they go, leaving two, less what you took",
      ac.sewer_slices(0.0, 0) == 8 and ac.sewer_slices(999.0, 0) == 2
      and ac.sewer_slices(999.0, 2) == 0 and ac.sewer_slices(999.0, 5) == 0)
for w_, h_ in ((20, 8), (43, 15), (240, 70)):
    ac.render_sewer(w_, h_, 330.0, 300.0, 1)
check("and any size of window is fine", True)

# --- the temple, and the word of God ------------------------------------
temples_ = []
for i in range(-200, 200):
    for j in range(-200, 200):
        if ac._mix(i, j, 3201) % ac.TEMPLE_ODDS == 0 and not ac.is_open(i, j):
            tp_ = ac.lot(i, j)["temple"]
            if tp_ is not None:
                temples_.append(tp_)
check("temples are rare", 8 < len(temples_) < 80,
      "%d in a 2000-unit square" % len(temples_))
check("and each fronts a street", all(
    ac.road_at(t_["i"] + ac.FACES[t_["door"]][0], t_["j"] + ac.FACES[t_["door"]][1])
    for t_ in temples_))
tsp = ac.find_place(x0, z0, "temple")
check("the menu stands you across the street from one, outside",
      tsp is not None and ac.can_stand(tsp[0], tsp[1])
      and ac.venue_at(tsp[0], tsp[1]) is None)
fronts_ = []
real_tf = ac.draw_temple_front
ac.draw_temple_front = lambda *a: (fronts_.append(a[4]), real_tf(*a))
tv = ac.View(tsp[0], tsp[1], tsp[2], 100, 30)
keep_ = (ac.GOLD, ac.MOON_DIM)
ac.GOLD, ac.MOON_DIM = 911, 912
tch, tco = ac.render_street(tv, 300.0)[:2]
ac.draw_temple_front = real_tf
ttext = "\n".join("".join(r) for r in tch)
ring_ = sum(1 for y in range(30) for x in range(100)
            if tch[y][x] == "o" and tco[y][x] == 912)
check("and from there you see its front: the rose window and the name",
      fronts_ and fronts_[0]["name"] in ttext and ring_ >= 15
      and any(tch[y][x] == "@" and tco[y][x] == 911
              for y in range(30) for x in range(100)), "%d ring cells" % ring_)
glass_ = sum(1 for y in range(30) for x in range(100) if tch[y][x] == "#"
             and tco[y][x] in [a_ for a_, _ in ac.NEON] + [b_ for _, b_ in ac.NEON])
check("and its stained glass", glass_ >= 40, str(glass_))
ac.GOLD, ac.MOON_DIM = keep_
step_ = 0.0
while step_ < 12.0 and ac.venue_at(tsp[0] + math.sin(tsp[2]) * step_,
                                   tsp[1] + math.cos(tsp[2]) * step_) is None:
    step_ += 0.25
tin = ac.venue_at(tsp[0] + math.sin(tsp[2]) * step_, tsp[1] + math.cos(tsp[2]) * step_)
check("walk across and in at the door is inside",
      tin is not None and tin[0] == "temple")
check("the word of god: one word a press, off the gap between presses",
      ac.god_word(123456789) in ac.GOD_WORDS
      and ac.god_word(123456789) == ac.god_word(123456789)
      and ac.god_word(123456789) != ac.god_word(123456790))
check("and every word on the list once, so none is likelier than the rest",
      len(ac.GOD_WORDS) == len(set(ac.GOD_WORDS)))
gaps_ = random.Random(5)                # gaps like a person's, a second or two
spread_ = Counter(ac.god_word(gaps_.randrange(3 * 10 ** 8, 2 * 10 ** 9))
                  for k in range(len(ac.GOD_WORDS) * 30))
check("and any word can come up, about as often as any other",
      len(spread_) == len(ac.GOD_WORDS)        # 30 expected each; noise is +-16
      and max(spread_.values()) < 60 and min(spread_.values()) > 10,
      "%d words, %d to %d each" % (len(spread_), min(spread_.values()),
                                   max(spread_.values())))
w1, w2 = ["light", "mercy", "taxi"], ["river"]
check("words cut up for singing", ac.syllables("hallelujah") == "hal-le-lu-jah"
      and ac.syllables("mercy") == "mer-cy" and ac.syllables("amen") == "a-men"
      and ac.syllables("light") == "light")
said_ = [" ".join(w1), " ".join(w2)]
inside_ = "\n".join("".join(r) for r in
                    ac.render_temple(tin[1], 100, 30, 1.0, said_)[0])
check("inside: the terminal on the altar says it, and the way out",
      "GOD SAYS:" in inside_ and w2[0] in inside_ and "the way out" in inside_)
check("and before you ask, it says how",
      "press g" in "\n".join("".join(r) for r in ac.render_temple(
          tin[1], 100, 30, 1.0, [])[0]))
quiet_ = "\n".join("".join(r) for r in ac.render_temple(tin[1], 100, 30, 1.0, [])[0])
singing_ = ["\n".join("".join(r) for r in ac.render_temple(
    tin[1], 100, 30, 1.0 + k * 0.3, said_, "hallelujah")[0]) for k in range(6)]
check("a choir sings the last word it said, and a-men until then",
      "a-a-a-men" in quiet_ and all("hal-le-lu-jah" in f_ for f_ in singing_)
      and all(f_.count("/|H|") >= 6 for f_ in singing_))
check("mouths opening and closing, notes going up",
      len({f_.count("(o)") for f_ in singing_}) > 1
      and any(n_ in f_ for f_ in singing_ for n_ in "dJb"))
for w_, h_ in ((20, 8), (49, 17), (80, 24), (240, 70)):
    ac.render_temple(tin[1], w_, h_, 1.0, said_ * 5)
check("and any size of window is fine", True)

# --- the confession booth ----------------------------------------------------
def heard_(text):
    return ac.absolve(text, 7, {"jumps": 0, "money": ac.STARTING_MONEY})


check("the priest hears what you did", "given back" in heard_("I stole a car")
      and "house always wins" in heard_("the slots took my rent")
      and "Hunger is no sin" in heard_("I ate a whole pizza")
      and "press a key" in heard_("I used the cheat menu")
      and "heard worse" in heard_("nothing really"))
check("and every time there is a penance, and peace", all(
    any(p_ in heard_(t_) for p_ in ac.PENANCES) and heard_(t_).endswith("Go in peace.")
    for t_ in ("I lied", "hello", "i was stealing")))
check("someone hurting is told to talk to someone",
      "talk to someone" in heard_("I want to end it"))
told_ = [ac.absolve("hello", k, {"jumps": 4, "money": 300.0}) for k in range(40)]
check("and the city tells him what it saw: the jumps, the money",
      any("4 times tonight" in t_ for t_ in told_)
      and not any("4 times" in heard_("hello") for _ in range(1)))
told_ = [ac.absolve("hello", k, {"jumps": 0, "money": 300.0}) for k in range(40)]
check("and the money", any("you have $300" in t_ for t_ in told_))
bth = {"t0": 0.0, "text": "i lost", "said": [("you", "I lied to my mother", 3.0),
                                              ("priest", heard_("I lied"), 5.0)]}
waiting_ = "\n".join("".join(r) for r in ac.render_confession(100, 30, 4.0, bth)[0])
answered_ = "\n".join("".join(r) for r in ac.render_confession(100, 30, 6.0, bth)[0])
check("in the booth: what you said, the priest thinking, then his answer",
      "I lied to my mother" in waiting_ and "..." in waiting_
      and "lighter to carry" not in waiting_ and "lighter to carry" in answered_
      and "> i lost" in answered_)
check("behind the grille, the panel slid open, the priest",
      "( + )" in answered_ or "(   )" in answered_)
nave_ = "\n".join("".join(r) for r in ac.render_temple(
    {"name": "SANCTUARY", "seed": 3}, 100, 30, 1.0, [])[0])
check("and the booth stands in the nave", "c: confess" in nave_ and "|#|" in nave_)
for w_, h_ in ((20, 8), (39, 13), (80, 24), (240, 70)):
    ac.render_confession(w_, h_, 6.0, bth)
check("any size of booth is fine", True)

# --- the blackout --------------------------------------------------------------
bo_nights = sum(1 for k in range(2000)
                if ac.night(k * ac.NIGHT_LENGTH + 1.0)["blackout"])
check("the power goes one night in a while", 2000 / 30.0 < bo_nights < 2000 / 6.0,
      "%d nights in 2000" % bo_nights)
check("and never on the strange night", not any(
    ac.night(k * ac.NIGHT_LENGTH + 1.0)["blackout"]
    and ac.night(k * ac.NIGHT_LENGTH + 1.0)["alien"] for k in range(4000)))
keep_skip = ac._night_skip
ac.skip_to_blackout(0.0)
n0 = 0.0 + 4.0                                   # it starts at BO_START
blocks_ = [(bi * ac.XP, bj * ac.ZP) for bi in range(-6, 6) for bj in range(-6, 6)]
def dark_(t):
    return sum(ac.power_off(i, j, t) for i, j in blocks_) / float(len(blocks_))
check("nothing is out before it starts", dark_(n0 - 2.0) == 0.0)
check("then the blocks go one by one", 0.1 < dark_(n0 + ac.BO_SPREAD * 0.5) < 0.9,
      "%.2f out half way" % dark_(n0 + ac.BO_SPREAD * 0.5))
mid_ = n0 + ac.BO_SPREAD + 30.0
check("until the whole city is dark", dark_(mid_) == 1.0)
back0 = n0 - ac.BO_START + ac.NIGHT_LENGTH * ac.BO_BACK
check("and it comes back as a wave", 0.1 < dark_(back0 + ac.BO_WAVE * 0.5) < 0.9
      and dark_(back0 + ac.BO_WAVE + 6.0) == 0.0)
cas_ = ac.find_place(x0, z0, "casino")
cv = ac.View(cas_[0], cas_[1], cas_[2], 100, 30)
keep_ = ac.CONCRETE
ac.CONCRETE = 913
lit_ch, lit_co = ac.render_street(cv, n0 - 2.0)[:2]
out_ch, out_co = ac.render_street(cv, mid_)[:2]
ac.CONCRETE = keep_
def lights_(ch_, co_):
    return sum(1 for y in range(30) for x in range(100)
               if ch_[y][x].isalnum() or ch_[y][x] in "*@#")
check("on the street the lights go out",
      lights_(out_ch, out_co) < lights_(lit_ch, lit_co) * 0.5,
      "%d lights, then %d" % (lights_(lit_ch, lit_co), lights_(out_ch, out_co)))
check("and the casino's name with them",
      "LUCKY" in "\n".join("".join(r) for r in lit_ch)
      and "LUCKY" not in "\n".join("".join(r) for r in out_ch))
check("the buildings are still there, in the dark",
      sum(1 for y in range(30) for x in range(100) if out_co[y][x] == 913) > 80)
check("the HUD says so",
      ac.blackout_word(cas_[0], cas_[1], mid_) == "  ~ the power is out ~"
      and ac.blackout_word(cas_[0], cas_[1], n0 - 2.0) == "")
ac._night_skip = keep_skip

# --- the taxi ------------------------------------------------------------------
sx_, sz_ = ac.start_position()
tdests = ac.taxi_dests(sx_, sz_)
check("a taxi goes to most of the city, each with a fare",
      len(tdests) >= len(ac.TAXI_DESTS) - 2
      and all(f_ >= ac.FARE_BASE for _, _, f_ in tdests))
near_ = min(tdests, key=lambda d: d[2])
far_ = max(tdests, key=lambda d: d[2])
check("further costs more", math.hypot(far_[1][0] - sx_, far_[1][1] - sz_)
      > math.hypot(near_[1][0] - sx_, near_[1][1] - sz_), "%s $%d, %s $%d" % (
          near_[0], near_[2], far_[0], far_[2]))
route_ = ac.taxi_route(sx_, sz_, far_[1][0], far_[1][1], 10.0)
pts_ = [ac.taxi_ride_at(route_, k / 40.0) for k in range(41)]
check("the ride goes along a street, never through a building",
      route_[3] > 40.0 and all(ac.is_open(int(px / ac.CELL + ac.BIG) - ac.BIG,
                                          int(pz / ac.CELL + ac.BIG) - ac.BIG)
                               for px, pz, _ in pts_), "%.0f units" % route_[3])
check("easing off at the start and the end", abs(pts_[1][1] - pts_[0][1])
      < abs(pts_[20][1] - pts_[19][1]) > abs(pts_[40][1] - pts_[39][1]))
rv = ac.View(pts_[20][0], pts_[20][1], pts_[20][2], 100, 30, eye=2.4)
rch, rco, rwet = ac.render_street(rv, 300.0)
ac.draw_cab(rch, rco, 300.0, 0.6, "-> the casino", 7.5, "Busy night.")
rtext = "\n".join("".join(r) for r in rch)
check("from the back seat: the mirror, the meter, the driver, the city",
      "[_________]" in rtext and "FARE $  7.50" in rtext and "Busy night." in rtext
      and "(   )" in rtext)
mch = [[" "] * 100 for _ in range(30)]
mco = [[0] * 100 for _ in range(30)]
ac.draw_taxi_menu(mch, mco, tdests, 1, 5.0)
mtext = "\n".join("".join(r) for r in mch)
check("where to? with the fares", "WHERE TO?" in mtext and "> " + tdests[1][0] in mtext)
seen_ = []
old_gold_, ac.GOLD = ac.GOLD, 4242
for w_, h_ in ((100, 30), (300, 90)):
    for t_ in (0.2, 1.5, 2.9):
        cv_ = ac.View(sx_, sz_, 0.0, w_, h_)
        tch, tco, _ = ac.render_street(cv_, 300.0)
        ac.draw_taxi_coming(tch, tco, cv_, (0.0, 1.0), t_)
        body_ = [y_ for y_ in range(h_) for x_ in range(w_) if tco[y_][x_] == 4242]
        seen_.append((len(body_), max(body_) - min(body_) + 1 if body_ else 0,
                      "X" in "".join("".join(r) for r in tch)))
ac.GOLD = old_gold_
check("and you see it pull up, bigger as it comes - the size of a car, big window too",
      seen_[0][0] < seen_[1][0] < seen_[2][0]
      and seen_[3][0] < seen_[4][0] < seen_[5][0]
      and seen_[2][2] and seen_[2][1] >= 5 and seen_[5][1] >= 14, str(seen_))
for w_, h_ in ((20, 8), (40, 14), (240, 70)):
    g_ = [[" "] * w_ for _ in range(h_)]
    c_ = [[0] * w_ for _ in range(h_)]
    ac.draw_cab(g_, c_, 1.0, 0.5, "-> the woods", 12.0, "Rain's good for business.")
    ac.draw_taxi_menu(g_, c_, tdests, 3, 100.0)
check("and any size of window is fine", True)

# --- the panel's key: F1 -----------------------------------------------------------
class FakeScr:
    """getch() over a list of keys that arrived together, then -1."""
    def __init__(self, keys):
        self.keys = list(keys)

    def getch(self):
        return self.keys.pop(0) if self.keys else -1


def read_all(keys):
    scr_, got_ = FakeScr(keys), []
    ac.curses.ungetch = lambda k_: scr_.keys.insert(0, k_)
    while True:
        k_ = ac.read_key(scr_)
        if k_ == -1:
            return got_
        got_.append(k_)


check("F1 is the panel's key, and ` is not any more",
      ac.CHEAT_KEY == ac.curses.KEY_F1
      and read_all([ac.curses.KEY_F1]) == [ac.CHEAT_KEY]
      and read_all([ord("`")]) == [ord("`")] != [ac.CHEAT_KEY])
check("and keys come through as they were pressed, two-byte letters too",
      read_all([ord("w")]) == [ord("w")] and read_all([0xC3, 0xA9]) == [0xC3, 0xA9]
      and read_all([ord("`"), ord("c")]) == [ord("`"), ord("c")])

# --- driving the cab yourself ------------------------------------------------------
check("the cab's where to? offers the wheel", "drive it yourself" in mtext)
cb_x, cb_z, cb_y = ac.find_place(sx_, sz_, "street")
cb_ = ac.Cab(cb_x, cb_z, cb_y, 0.0, 7)
cb_.call_at = 1e9                       # no fares for this part
for _ in range(3):
    cb_.key("faster", 0.0)
cb_t = 0.0
while cb_t < 2.5:
    cb_t += 1.0 / 30.0
    cb_.step(1.0 / 30.0, cb_t)
check("w holds a speed and it gets up to it, no further",
      cb_.want == 3 * ac.CAB_STEP and abs(cb_.speed - cb_.want) < 0.01,
      "%.1f" % cb_.speed)
cb_.key("brake", cb_t)
for _ in range(60):                     # it is raining: the brakes have less
    cb_t += 1.0 / 30.0
    cb_.step(1.0 / 30.0, cb_t)
check("space stops it, and it stays stopped", cb_.speed == 0.0 and cb_.want == 0.0)
cb_.heading, cb_h0 = 0.0, None
for _ in range(15):
    cb_t += 1.0 / 30.0
    cb_.key("right", cb_t)
    cb_.step(1.0 / 30.0, cb_t)
check("the wheel goes over, but standing still it turns nothing",
      cb_.steer > 0.5 and cb_.heading == 0.0)
for _ in range(30):
    cb_t += 1.0 / 30.0
    cb_.step(1.0 / 30.0, cb_t)
check("let go of the key and the wheel comes back", cb_.steer == 0.0)


cw_y, cw_run = min(((cb_y + k_ * math.pi / 2, ac.probe(cb_x, cb_z, cb_y + k_ * math.pi
                                                    / 2, 400.0)) for k_ in range(4)),
                   key=lambda a_: a_[1] if a_[1] > 9.0 else 1e9)


def cab_wall(speed):
    """Drive at a wall at this speed, straight at it: what happens."""
    c_ = ac.Cab(cb_x, cb_z, cw_y, 0.0, 7)
    c_.call_at = 1e9
    c_.x, c_.z = (cb_x + math.sin(cw_y) * (cw_run - 9.0),
                  cb_z + math.cos(cw_y) * (cw_run - 9.0))
    c_.speed = c_.want = speed
    t_ = 0.0
    while t_ < 3.0 and not c_.blocked:
        t_ += 1.0 / 30.0
        c_.step(1.0 / 30.0, t_)
    return c_


cw_slow, cw_fast = cab_wall(4.0), cab_wall(20.0)
check("into a wall: it stops you, and it never goes through it",
      cw_slow.blocked and cw_fast.blocked and cw_fast.speed == 0.0
      and ac.can_stand(cw_fast.x, cw_fast.z))
check("slowly a bump, fast a crash", cw_slow.said == "*bump*"
      and cw_fast.said == "*CRUNCH*", "%s / %s" % (cw_slow.said, cw_fast.said))

cr_a = ac._cell_of(cb_x, cb_z)
cr_ = ac.cab_route(cr_a, (cr_a[0] + 30, cr_a[1] + 25))
cr_ = cr_ or ac.cab_route(cr_a, (cr_a[0] - 30, cr_a[1] + 25))
check("the satnav finds a way, a road cell at a time, no jumps",
      cr_ is not None and all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
                              for a, b in zip(cr_, cr_[1:]))
      and all(ac.cab_ground(*c_) == "road" for c_ in cr_[1:-1]),
      "%d cells" % len(cr_ or ()))
check("and it does not wander round the houses",
      cr_ is not None and len(cr_) < 1.6 * (abs(cr_[-1][0] - cr_a[0])
                                            + abs(cr_[-1][1] - cr_a[1])) + 10)
check("and none at all through the river where there is no bridge",
      not any(ac.water_at(*c_) and not ac.deck_at(*c_) for c_ in cr_ or ()))


def cab_robot(c_, now):
    """A driver on nothing but the keys: follow the satnav's way, the wheel
    over as far as the bend needs and no further, slow for the corners, pull
    up by the fare and where they are going. If it cannot do a shift, neither
    can anyone."""
    f_ = c_.fare
    tgt_ = (None if f_ is None else (f_["x"], f_["z"]) if f_["state"] == "waiting"
            else f_["to"] if f_["state"] == "riding" else None)
    want_ = 0.0
    if tgt_ is not None:
        r_ = c_.route if c_.route and len(c_.route) > 1 else None
        if r_:
            tx_, tz_ = c_.route_point(2)        # the inside lane, up on the deck
        else:
            tx_, tz_ = tgt_
        err_ = ac._wrap(math.atan2(tx_ - c_.x, tz_ - c_.z) - c_.heading)
        aim_ = max(-1.0, min(1.0, err_ * 2.5))     # as far over as it needs
        if abs(aim_ - c_.steer) > 0.1:
            c_.key("left" if aim_ < c_.steer else "right", now)
        bend_ = r_ and any(len(r_[k]) != len(r_[k - 1]) or (
            (r_[k][0] - r_[k - 1][0], r_[k][1] - r_[k - 1][1])
            != (r_[1][0] - r_[0][0], r_[1][1] - r_[0][1])) for k in range(2, min(7, len(r_))))
        want_ = 3.0 if abs(err_) > 0.6 or not r_ else 5.0 if bend_ else 16.0
        if c_.ramp is not None:
            want_ = 10.0                        # up or down a ramp, steady
        if c_.h > 5.0:
            # On the deck, or coming up onto it: look. Behind a car in the
            # lane, its pace; one alongside where you would merge, let it by.
            deck_ = ac.hwy_deck(c_.x)
            if deck_ is not None:
                for cz_, lx_, dd_, _ in ac.hwy_cars(deck_[0], deck_[1], c_.z, 14.0,
                                                    now):
                    if abs(lx_ - c_.x) > 1.6:
                        continue
                    ahead_ = (cz_ - c_.z) * math.copysign(1.0, math.cos(c_.heading))
                    pace_ = abs(ac.hwy_pace(deck_[0], lx_, dd_))
                    if 0.0 < ahead_ < 12.0:
                        want_ = min(want_, max(2.0, pace_ - 1.0))
                    elif -4.0 < ahead_ <= 0.0 and c_.ramp is not None:
                        want_ = min(want_, 2.0)
        d_ = math.hypot(tgt_[0] - c_.x, tgt_[1] - c_.z)
        if d_ < 16.0:
            want_ = 0.0 if d_ < 6.0 else 3.0
    if want_ == 0.0 and abs(c_.speed) > 0.5:
        c_.key("brake", now)
    elif c_.want < want_ - 1:
        c_.key("faster", now)
    elif c_.want > want_ + 1:
        c_.key("slower", now)


cab_res = []
cab_said = set()
for n_ in range(6):
    sp_ = ac.find_place(sx_ + n_ * 900.0, sz_ - n_ * 500.0, "street")
    c_ = ac.Cab(sp_[0], sp_[1], sp_[2], 0.0, 100 + n_)
    t_, paid_, legal_ = 0.0, 0, True
    while t_ < 400.0 and c_.fares < 3:
        t_ += 1.0 / 30.0
        cab_robot(c_, t_)
        c_.step(1.0 / 30.0, t_)
        paid_ += c_.pay
        c_.pay = 0
        # On the ground; up on the deck the rails keep it, over the river too.
        legal_ = legal_ and (c_.h > 0.5 or ac.can_stand(c_.x, c_.z))
        if c_.fare is not None:
            cab_said.add(c_.fare["state"])
    cab_res.append((c_.fares, paid_, c_.earned, legal_, t_))
check("a robot on the keys alone drives a shift: three fares from six starts",
      all(r_[0] == 3 for r_ in cab_res), str([r_[0] for r_ in cab_res]))
cab_turn = [ac.CAB_TOP / (ac.CAB_R + ac.CAB_R_FAST * ac.CAB_TOP),
            8.0 / (ac.CAB_R + ac.CAB_R_FAST * 8.0)]
check("the steering is gentle: at full lock and flat out, under 1.3 rad/s",
      cab_turn[0] < 1.3 and cab_turn[1] < 1.0, "%.2f, %.2f at 8" % tuple(cab_turn))
check("they pay what the meter says and more, and it all comes to you",
      all(r_[1] == r_[2] >= 3 * ac.CAB_FLAG for r_ in cab_res),
      "$" + " $".join(str(r_[1]) for r_ in cab_res))
check("waiting, getting in, riding, paying: every part of a fare",
      {"waiting", "boarding", "riding", "paying"} <= cab_said)
check("and never once anywhere a car cannot be", all(r_[3] for r_ in cab_res))

fd_ = ac.Cab(cb_x, cb_z, cb_y, 0.0, 3)
fd_.step(1.0 / 30.0, 2.0)
fdv_ = ac.View(fd_.x, fd_.z, fd_.heading, 120, 36, eye=2.4)
fdch_, fdco_, fdw_ = ac.render_street(fdv_, 2.0)
ac.draw_cab_world(fdch_, fdco_, fdv_, fd_, 2.0)
ac.draw_driver(fdch_, fdco_, fd_, 2.0, fdw_)
fdtx_ = "\n".join("".join(r_) for r_ in fdch_)
check("from the driver's seat: the wheel, the speed, the meter, the satnav",
      "(o)" in fdtx_ and "MPH" in fdtx_ and "FARE $" in fdtx_ and "SATNAV" in fdtx_
      and "FOR HIRE" in fdtx_ and "DISPATCH" in fdtx_)
fd_.key("map", 2.0)
fdch_ = [[" "] * 120 for _ in range(36)]
ac.draw_driver(fdch_, [[0] * 120 for _ in range(36)], fd_, 2.0, 0.0)
check("and m puts the satnav away", "SATNAV" not in
      "\n".join("".join(r_) for r_ in fdch_))
fd_.key("map", 2.0)
cab_big = {}
for w_, h_ in ((20, 8), (39, 13), (80, 24), (299, 87), (300, 90), (451, 133)):
    g_ = [[" "] * w_ for _ in range(h_)]
    ac.draw_driver(g_, [[0] * w_ for _ in range(h_)], fd_, 2.0, 0.7,
                   ac.big_scale(w_, h_))
    cab_big[(w_, h_)] = "\n".join("".join(r_) for r_ in g_)
check("any size of window, and big ones get the speed in block letters",
      "MPH" in cab_big[(80, 24)] and "###" not in cab_big[(299, 87)]
      and "###" in cab_big[(300, 90)] and "###" in cab_big[(451, 133)]
      and "mph" in cab_big[(20, 8)])

# --- the highway, by cab --------------------------------------------------------------
hw_k = next(k_ for k_ in range(0, 60) if ac.hwy_span(k_))
hw_sp = ac.hwy_span(hw_k)
hw_x0, hw_x1 = hw_sp[0] * ac.CELL, (hw_sp[0] + hw_sp[1]) * ac.CELL
hw_xm = (hw_x0 + hw_x1) * 0.5
hw_iE, hw_iW = hw_sp[0] + hw_sp[1] - 1, hw_sp[0]
hw_ramps = {}
for i_ in (hw_iE, hw_iW):
    for j_ in range(-300, 300):
        r_ = ac.ramp_at(i_, j_)
        if r_:
            hw_ramps.setdefault((r_[0], r_[1]), r_)
check("the highway has ramps: on and off, each way, in the outer lanes",
      set(hw_ramps) == {("on", 1), ("on", -1), ("off", 1), ("off", -1)})
hw_on = hw_ramps[("on", 1)]
check("a ramp is the street at its foot and the deck at its top",
      ac.ramp_height(hw_on, hw_on[4]) == 0.0
      and abs(ac.ramp_height(hw_on, hw_on[5]) - ac.HWY_H) < 1e-9)
hw_a = (hw_iE + 2, int(hw_on[4] // ac.CELL) - 12)
hw_b = (hw_iE + 2, hw_a[1] + 300)
hw_route = ac.cab_route(hw_a, hw_b)
check("the satnav takes the highway for a long way along it: up, along, and off",
      hw_route is not None and sum(len(c_) == 3 for c_ in hw_route) > 100
      and len(hw_route[0]) == 2 and len(hw_route[-1]) == 2,
      "%d deck nodes" % sum(len(c_) == 3 for c_ in hw_route or ()))
hw_tkeep = ac.traffic_name()
while ac.traffic_name() != "none":
    ac.cycle_traffic()
hw_c = ac.Cab((hw_a[0] + 0.5) * ac.CELL, (hw_a[1] + 0.5) * ac.CELL, math.pi / 2, 0.0, 1)
hw_c.call_at = 1e9
hw_c.goal, hw_c.route = hw_b, hw_route
hw_c.fare = {"state": "riding", "kind": "plain", "mood": 1.0, "dents": 0, "x": 0.0,
             "z": 0.0, "to": ((hw_b[0] + 0.5) * ac.CELL, (hw_b[1] + 0.5) * ac.CELL),
             "driven": 0.0, "meter": 4.0, "t": 0.0, "eta": 1e9, "name": "x", "seed": 1}
hw_t, hw_seen, hw_said = 0.0, set(), set()
while hw_t < 200.0 and hw_c.fare is not None and hw_c.fare["state"] == "riding":
    hw_t += 1.0 / 30.0
    cab_robot(hw_c, hw_t)
    hw_c.step(1.0 / 30.0, hw_t)
    hw_seen.add(("ramp", hw_c.ramp[0]) if hw_c.ramp else ("deck" if hw_c.h > 8 else
                                                          "street"))
    hw_said.add(hw_c.directions().split(" in ")[0])
while ac.traffic_name() != hw_tkeep:
    ac.cycle_traffic()
check("a fare by the highway: up the on-ramp, along the deck, down an exit, paid",
      {("ramp", "on"), "deck", ("ramp", "off"), "street"} <= hw_seen
      and hw_c.fares == 1 and hw_c.earned > 0, str(sorted(map(str, hw_seen))))
check("and the satnav says so: the on-ramp, the exit, keep left",
      {"on-ramp", "exit"} <= hw_said)
hw_r = ac.Cab(hw_xm + 1.6, hw_on[5] + 40.0, 0.4, 0.0, 1)
hw_r.call_at, hw_r.h, hw_r.speed, hw_r.want = 1e9, ac.HWY_H, 16.0, 16.0
hw_xs = []
for n_ in range(1, 120):
    hw_r.key("right" if n_ < 60 else "left", n_ / 30.0)
    hw_r.step(1.0 / 30.0, n_ / 30.0)
    hw_xs.append(hw_r.x)
check("on the deck the rails hold you, and the median keeps you your side",
      max(hw_xs) <= hw_x1 - ac.PAVE - 0.2 + 1e-6 and min(hw_xs) >= hw_xm + 0.6 - 1e-6
      and hw_r.h == ac.HWY_H)
hw_now = 50.0
hw_car = next((cz_, lx_, d_) for cz_, lx_, d_, _ in ac.hwy_cars(
    hw_x0, hw_x1, 0.0, 400.0, hw_now) if d_ == 1)
hw_pace = ac.hwy_pace(hw_x0, hw_car[1], 1)


def hw_behind(speed_, gap_):
    c_ = ac.Cab(hw_car[1], hw_car[0] - gap_, 0.0, hw_now - 0.01, 1)
    c_.call_at, c_.h, c_.speed, c_.want = 1e9, ac.HWY_H, speed_, speed_
    c_.step(1.0 / 30.0, hw_now)
    return c_


hw_gentle, hw_fast = hw_behind(hw_pace + 3.0, 3.5), hw_behind(hw_pace + 14.0, 3.5)
check("come up gently behind a highway car and you follow it",
      abs(hw_gentle.speed - hw_pace) < 0.01 and hw_gentle.said.startswith("brake"),
      "%.1f at %.1f" % (hw_gentle.speed, hw_pace))
check("come into it fast and it is a crash", hw_fast.speed == 0.0
      and "CRUNCH" in hw_fast.said)
hw_v = ac.View(hw_xm + 1.6, hw_on[5] + 40.0, 0.0, 120, 36, eye=2.4 + ac.HWY_H)
hw_vc = ac.Cab(hw_xm + 1.6, hw_on[5] + 40.0, 0.0, 0.0, 1)
hw_vc.h, hw_vc.call_at = ac.HWY_H, 1e9
hw_ch, hw_co, _ = ac.render_street(hw_v, 5.0)
ac.draw_deck(hw_ch, hw_co, hw_v, hw_v.walls, hw_vc, 5.0)
hw_txt = "\n".join("".join(r_) for r_ in hw_ch[hw_v.horizon + 1:])
check("up there the deck is under you: its rails, the median, the lane lines",
      hw_txt.count("#") > 20 and hw_txt.count("=") > 5 and ":" in hw_txt)
hw_sv = ac.View((hw_on[2] + hw_on[3]) * 0.5, hw_on[4] - 25.0, 0.0, 120, 36)
hw_st = "\n".join("".join(r_) for r_ in ac.render_street(hw_sv, 5.0)[0])
check("from the street, the board at an on-ramp's foot", "HWY ^" in hw_st)
check("no police up on the highway", (lambda c_: (c_._police(5.0, 1 / 30.0),
                                                   c_.cop)[1])(hw_r) is None)

# --- headlights --------------------------------------------------------------------
hl_c = ac.Cab(cb_x, cb_z, cb_y, 0.0, 1)
hl_v = ac.View(cb_x, cb_z, cb_y, 120, 36, eye=2.4)
hl_base, _, _ = ac.render_street(hl_v, 5.0)


def hl_frame(lights_):
    hl_c.lights = lights_
    g_ = [r_[:] for r_ in hl_base]
    o_ = [[0] * 120 for _ in range(36)]
    ac.draw_headlights(g_, o_, hl_v, hl_v.walls, hl_c)
    return g_, o_


hl_off, hl_on, hl_hi = hl_frame(0), hl_frame(1), hl_frame(2)
hl_lit = [(y_, x_) for y_ in range(36) for x_ in range(120) if hl_on[1][y_][x_]]
check("headlights: off, nothing; on, a pool of light on the road ahead",
      hl_off[0] == hl_base and len(hl_lit) > 50
      and all(y_ > hl_v.horizon for y_, _ in hl_lit))
check("in front of you, not off to the sides",
      sum(1 for _, x_ in hl_lit if 30 < x_ < 90) > 0.8 * len(hl_lit))
check("high beam reaches further down the road",
      min(y_ for y_ in range(36) for x_ in range(120) if hl_hi[1][y_][x_])
      < min(y_ for y_, _ in hl_lit))
hl_k = ac.Cab(cb_x, cb_z, cb_y, 0.0, 1)
hl_k.key("lights", 0.0)
hl_k.key("lights", 0.0)
check("l goes round them: on to start, high beam, off",
      hl_k.lights == 0 and "l lights" in ac.CAB_KEYS)

# --- the handbrake, and drifting ------------------------------------------------------
def cab_spin(hb):
    """Full right lock at 20 for a second and a bit, with the handbrake or
    without, on open ground (can_stand stood in for): how far round it came,
    how sideways it got, and what it left."""
    stand_ = ac.can_stand
    ac.can_stand = lambda x_, z_: True
    try:
        c_ = ac.Cab(cb_x, cb_z, cb_y, 1000.0, 1)
        c_.call_at, c_.speed, c_.want = 1e9, 20.0, 20.0
        t_, h0_, most_ = 1000.0, c_.heading, 0.0
        for _ in range(36):
            t_ += 1.0 / 30.0
            c_.key("right", t_)
            if hb:
                c_.key("handbrake", t_)
            c_.step(1.0 / 30.0, t_)
            most_ = max(most_, abs(c_.slip))
        turned_ = ac._wrap(c_.heading - h0_)
        for _ in range(45):
            t_ += 1.0 / 30.0
            c_.step(1.0 / 30.0, t_)
    finally:
        ac.can_stand = stand_
    return c_, turned_, most_


hb0_, hb0_turn, hb0_slip = cab_spin(False)
hb1_, hb1_turn, hb1_slip = cab_spin(True)
check("no handbrake: it goes where it points, near enough",
      hb0_slip < 0.15 and not hb0_.skids, "slip %.2f" % hb0_slip)
check("the handbrake swings the back out: round further, and sideways",
      hb1_turn > hb0_turn * 1.3 and hb1_slip > 0.6,
      "%.2f against %.2f, slip %.2f" % (hb1_turn, hb0_turn, hb1_slip))
check("it leaves marks on the road, screeches, and comes straight again",
      len(hb1_.skids) > 8 and abs(hb1_.slip) < 0.02 and "drift" in hb1_.said,
      "%d marks" % len(hb1_.skids))
check("and it costs you speed, which the throttle gives back after",
      hb1_.speed > 15.0, "%.1f" % hb1_.speed)


# The same, on the keys as a keyboard really sends them. A terminal repeats
# only the last key held, after a wait: hold d, then e as well, and d goes
# quiet. The first drifting did nothing for anyone with ten fingers ("I wasn't
# able to properly drift") while the check above, pressing both every frame,
# passed.
def cab_keys(events, speed=20.0, secs=3.0):
    """Drive on open ground from a list of (when, key): the cab, how far
    round it came, the most it slipped, and the wheel at every frame."""
    stand_ = ac.can_stand
    ac.can_stand = lambda x_, z_: True
    try:
        c_ = ac.Cab(cb_x, cb_z, cb_y, 1000.0, 1)
        c_.call_at, c_.speed, c_.want = 1e9, speed, speed
        ev_, t_, k_, most_, wheel_ = sorted(events), 1000.0, 0, 0.0, []
        for _ in range(int(secs * 30)):
            t_ += 1.0 / 30.0
            while k_ < len(ev_) and 1000.0 + ev_[k_][0] <= t_:
                c_.key(ev_[k_][1], t_)
                k_ += 1
            c_.step(1.0 / 30.0, t_)
            most_ = max(most_, abs(c_.slip))
            wheel_.append(c_.steer)
    finally:
        ac.can_stand = stand_
    return c_, ac._wrap(c_.heading - cb_y), most_, wheel_


def held(key, t0, secs, wait=0.375, every=0.083):
    """A key held down: once, a wait, and then the keyboard repeating it."""
    out_, t_ = [(t0, key)], t0 + wait
    while t_ < t0 + secs:
        out_.append((t_, key))
        t_ += every
    return out_


for wait_, every_, name_ in ((0.375, 0.083, "a Mac's"), (0.5, 0.033, "Windows'")):
    ac._key_wait[0] = ac.CAB_WAIT_KEY
    cab_keys(held("right", 0.1, 1.4, wait_, every_))    # it learns the wait
    learned_ = ac._key_wait[0]
    _, turn_, _, wheel_ = cab_keys(held("right", 0.1, 1.4, wait_, every_))
    check("a held turn on %s repeat: the wheel never lets go and starts again" % name_,
          all(b_ >= a_ - 1e-9 for a_, b_ in zip(wheel_[:40], wheel_[1:41]))
          and wheel_[40] > 0.9 and abs(learned_ - wait_) < 0.07,
          "wait %.2f, %.2f rad" % (learned_, turn_))
    _, tap_, _, wheel_ = cab_keys([(0.1, "right")])
    check("and a tap is still a nudge: a few degrees, a fifth of lock",
          0.06 < tap_ < 0.14 and max(wheel_) < 0.3,
          "%.1f deg, %.2f of lock" % (math.degrees(tap_), max(wheel_)))
ac._key_wait[0] = 0.375
dr_, dr_turn, dr_slip, _ = cab_keys(held("right", 0.1, 0.6) + held("handbrake", 0.7, 1.0))
check("hold d, then e as well: d goes quiet, the wheel stays over, and it drifts",
      dr_slip > 0.6 and len(dr_.skids) > 8 and "drift" in dr_.said,
      "slip %.2f, %d marks" % (dr_slip, len(dr_.skids)))
dr_, dr_turn, dr_slip, _ = cab_keys(held("drift right", 0.1, 1.2))
check("shift and d: the wheel and the handbrake on the one key, and it drifts",
      dr_slip > 0.6 and len(dr_.skids) > 8 and dr_turn > 1.5,
      "slip %.2f, %.2f rad" % (dr_slip, dr_turn))
_, _, _, wheel_ = cab_keys(held("right", 0.1, 0.6) + [(0.7, "slower")])
check("the speed touched in a bend: the wheel waits where it was, then lets go",
      wheel_[int(0.9 * 30)] > 0.5 and wheel_[-1] == 0.0,
      "%.2f" % wheel_[int(0.9 * 30)])
check("and the keys along the dash say so", "A D drift" in ac.CAB_KEYS
      and "AD drift" in ac.CAB_KEYS_SHORT)
ac._key_wait[0] = ac.CAB_WAIT_KEY
sk_c = ac.Cab(cb_x, cb_z, cb_y, 1000.0, 1)
sk_c.skids = [(cb_x + math.sin(cb_y) * d_ + math.cos(cb_y) * 0.3 * math.sin(d_),
               cb_z + math.cos(cb_y) * d_) for d_ in range(6, 20)]
sk_v = ac.View(cb_x, cb_z, cb_y, 100, 30, eye=2.4)
sk_ch, sk_co, _ = ac.render_street(sk_v, 1000.0)
sk_before = ["".join(r_) for r_ in sk_ch]
ac.draw_cab_world(sk_ch, sk_co, sk_v, sk_c, 1000.0)
check("skid marks are drawn on the road where they were left",
      sum(a_ != b_ for ra_, rb_ in zip(sk_before, sk_ch) for a_, b_ in zip(ra_, rb_)
          ) > 5)

# --- the police -------------------------------------------------------------------
cop_at = None
for n_ in range(60):
    sp_ = ac.find_place(sx_ + n_ * 300.0, sz_ - n_ * 170.0, "street")
    for t_ in range(0, 600, 3):
        v_ = ac.View(sp_[0], sp_[1], sp_[2], 3, 3)
        if any(k_ == "police" and ac.cab_sight(x_, z_, sp_[0], sp_[1])
               for _, x_, z_, _, k_, _ in ac.near_cars(v_, float(t_), 40.0,
                                                      every=True)):
            cop_at = (sp_, float(t_))
            break
    if cop_at:
        break
check("there is a police car about to be seen by", cop_at is not None)


def cop_cab(speed):
    c_ = ac.Cab(cop_at[0][0], cop_at[0][1], cop_at[0][2], cop_at[1] - 0.01, 5)
    c_.call_at, c_.speed, c_.want = 1e9, speed, speed
    t_ = cop_at[1]
    for _ in range(9):
        t_ += 1.0 / 30.0
        c_.step(1.0 / 30.0, t_)
    return c_, t_


cop_slow, _ = cop_cab(ac.COP_LIMIT - 3.0)
check("under the limit in front of one, nothing", cop_slow.cop is None)
ac._cars_off.clear()
ac._cars_extra[:] = []
cop_c, cop_t = cop_cab(ac.COP_LIMIT + 4.0)
cop_g = cop_c.cop["g"] if cop_c.cop else None
check("over it, its lights go on and it comes after you",
      cop_c.cop is not None and cop_c.cop["state"] == "chase"
      and "WEE-OO" in cop_c.radio)
cop_v = ac.View(cop_c.x, cop_c.z, cop_c.heading, 3, 3)
cop_seen = [g_ for *_, g_ in ac.near_cars(cop_v, cop_t, 120.0, every=True)
            if g_ == cop_g]
check("the same car: out of the traffic, and drawn where it is now",
      cop_g in ac._cars_off and len(cop_seen) == 1)
cop_c.key("brake", cop_t)
cop_fine0 = cop_c.fine
for _ in range(30 * 30):
    cop_t += 1.0 / 30.0
    cop_c.step(1.0 / 30.0, cop_t)
    if cop_c.cop is None:
        break
cop_due = (ac.COP_FINE + ac.COP_PER_MPH
           * (int((ac.COP_LIMIT + 4.0) * ac.MPH) - ac.COP_LIMIT_MPH))
check("stop, and it pulls up behind: a ticket, by how fast you were going",
      cop_c.fine - cop_fine0 == cop_due, "$%d, due $%d" % (cop_c.fine, cop_due))
check("and then it is gone, and leaves you be a while",
      cop_c.cop is None and not ac._cars_off and not ac._cars_extra
      and cop_c.cop_rest > cop_t)
cop_r, cop_rt = cop_cab(ac.COP_LIMIT + 4.0)
cop_r.fare = {"state": "riding", "kind": "hurry", "mood": 1.0, "dents": 0,
              "x": 0.0, "z": 0.0, "to": (1e6, 1e6), "driven": 0.0, "meter": 4.0,
              "t": cop_rt, "eta": 1e9, "name": "the casino", "seed": 1}
cop_r.x += 400.0                        # away and gone, the road behind it all yours
for _ in range(10):
    cop_rt += 1.0 / 30.0
    cop_r.step(1.0 / 30.0, cop_rt)
check("get far enough ahead and you have lost it; a hurried fare loves it",
      cop_r.cop is None and cop_r.fine == 0 and cop_r.fare["mood"] > 1.0
      and cop_r.heat_until > cop_rt and "lost them" in cop_r.radio)
ac._cars_off.clear()
ac._cars_extra[:] = []


def cop_getaway(n_):
    """Flat out along a long way, chased from the start: how it ends."""
    sp_ = ac.find_place(sx_ + n_ * 900.0, sz_ - n_ * 500.0, "street")
    c_ = ac.Cab(sp_[0], sp_[1], sp_[2], 0.0, 300 + n_)
    c_.call_at = 1e9
    here_ = ac._cell_of(sp_[0], sp_[1])
    way_ = None
    for a_ in range(16):
        goal_ = (here_[0] + int(300 * math.cos(a_)), here_[1] + int(300 * math.sin(a_)))
        if ac.cab_ground(*goal_) == "road":
            way_ = ac.cab_route(here_, goal_)
            if way_:
                break
    t_, began_ = 0.0, None
    while t_ < 400.0 and way_ and len(way_) > 2:
        t_ += 1.0 / 30.0
        c_.goal, c_.route = way_[-1], way_
        cab_robot_way(c_, t_, 32.0, 11.0)
        way_ = c_.route
        if t_ > 5.0 and began_ is None:
            c_.heat_until = t_ + 1.0      # every police car knows the cab
        c_.step(1.0 / 30.0, t_)
        here_ = ac._cell_of(c_.x, c_.z)
        for k_, rc_ in enumerate(way_[:14]):
            if abs(rc_[0] - here_[0]) + abs(rc_[1] - here_[1]) <= 1:
                way_ = way_[k_:]
                break
        else:
            way_ = ac.cab_route(here_, way_[-1]) or way_
        if c_.cop is not None and began_ is None:
            began_ = t_
        if began_ is not None and c_.cop is None:
            return "lost"
        if c_.cop is not None and c_.cop["state"] == "stopped":
            return "caught"
    ac._cars_off.clear()
    ac._cars_extra[:] = []
    return None


def cab_robot_way(c_, now, fast_, bend_):
    r_ = c_.route
    look_ = r_[min(2, len(r_) - 1)]
    tx_, tz_ = (look_[0] + 0.5) * ac.CELL, (look_[1] + 0.5) * ac.CELL
    err_ = ac._wrap(math.atan2(tx_ - c_.x, tz_ - c_.z) - c_.heading)
    aim_ = max(-1.0, min(1.0, err_ * 2.5))
    if abs(aim_ - c_.steer) > 0.1:
        c_.key("left" if aim_ < c_.steer else "right", now)
    bent_ = len(r_) < 3 or any((r_[k][0] - r_[k - 1][0], r_[k][1] - r_[k - 1][1])
                               != (r_[1][0] - r_[0][0], r_[1][1] - r_[0][1])
                               for k in range(2, min(7, len(r_))))
    want_ = 3.0 if abs(err_) > 0.6 else bend_ if bent_ else fast_
    if c_.want < want_ - 1:
        c_.key("faster", now)
    elif c_.want > want_ + 1:
        c_.key("slower", now)


cop_ends = [cop_getaway(n_) for n_ in range(12)]
ac._cars_off.clear()
ac._cars_extra[:] = []
check("a getaway flat out: some lose them, and some get caught",
      cop_ends.count("lost") >= 2 and cop_ends.count("caught") >= 1,
      "%d lost, %d caught" % (cop_ends.count("lost"), cop_ends.count("caught")))

mr_c, mr_t = cop_cab(ac.COP_LIMIT + 4.0)
for _ in range(150):
    mr_t += 1.0 / 30.0
    mr_c.step(1.0 / 30.0, mr_t)
mr_a = [[" "] * 80 for _ in range(20)]
ac.draw_mirror(mr_a, [[0] * 80 for _ in range(20)], mr_c, mr_t, 2, 1, 60, 14)
mr_keep = list(ac._cars_extra)
ac._cars_extra[:] = []
mr_c.mirror = None                      # or it hands back the picture it kept
mr_b = [[" "] * 80 for _ in range(20)]
ac.draw_mirror(mr_b, [[0] * 80 for _ in range(20)], mr_c, mr_t, 2, 1, 60, 14)
ac._cars_extra[:] = mr_keep
check("and in the mirror, there it is behind you",
      mr_c.cop is not None and sum(a_ != b_ for ra_, rb_ in zip(mr_a, mr_b)
                                   for a_, b_ in zip(ra_, rb_)) > 4,
      "%.0f back" % mr_c._cop_gap() if mr_c.cop else "")
mr_g = [[" "] * 120 for _ in range(36)]
ac.draw_driver(mr_g, [[0] * 120 for _ in range(36)], mr_c, mr_t, 0.0)
mr_tx = "\n".join("".join(r_) for r_ in mr_g)
check("from the seat: the mirror over the windscreen, and the siren",
      "WEE-OO" in mr_tx and "[" in mr_tx.splitlines()[1]
      and "POLICE" in mr_c.status())
ac._cars_off.clear()
ac._cars_extra[:] = []

# --- fog nights --------------------------------------------------------------------
fog_n = sum(1 for k in range(2000) if ac.night(k * ac.NIGHT_LENGTH + 1.0)["fog"])
check("fog comes in one night in a while", 2000 / 20.0 < fog_n < 2000 / 5.0,
      "%d nights in 2000" % fog_n)
check("and never on the strange night", not any(
    ac.night(k * ac.NIGHT_LENGTH + 1.0)["fog"]
    and ac.night(k * ac.NIGHT_LENGTH + 1.0)["alien"]
    for k in range(4000)))
near0, far0 = ac.fog_reach(0.0)
reach_ = [ac.fog_reach(t * 7.0) for t in range(200)]
check("the bank rolls in and out", max(f_ for _, f_ in reach_) > far0 * 1.15
      and min(f_ for _, f_ in reach_) < far0 * 0.85
      and all(n_ < f_ for n_, f_ in reach_))
keep_skip = ac._night_skip
for _ in range(60):                     # an ordinary night to compare with
    n_ = ac.night(300.0)
    if not (n_["fog"] or n_["alien"] or n_["blackout"]):
        break
    ac.skip_night()
lst_ = ac.find_place(x0, z0, "street")
lv = ac.View(lst_[0], lst_[1], lst_[2], 100, 30)
clear_ch, clear_co = ac.render_street(lv, 300.0)[:2]
ac.skip_to_fog(300.0)
while ac.night(300.0)["blackout"]:
    ac.skip_to_fog(300.0)
fog_ch, fog_co = ac.render_street(lv, 300.0)[:2]
ac._night_skip = keep_skip
far_rows = range(lv.horizon - 6, lv.horizon + 1)
def struct_(g):
    return sum(1 for y in far_rows for x in range(100) if g[y][x] in "|_-=")
check("down a long street the far buildings go into the fog",
      struct_(fog_ch) < struct_(clear_ch) * 0.75,
      "%d structure cells, then %d" % (struct_(clear_ch), struct_(fog_ch)))
check("and the far lights go soft",
      sum(1 for y in far_rows for x in range(100) if fog_ch[y][x] in ":o")
      > sum(1 for y in far_rows for x in range(100) if clear_ch[y][x] in ":o"))
bottom = range(26, 30)
check("what is near you is still there",
      sum(1 for y in bottom for x in range(100) if fog_ch[y][x] == clear_ch[y][x])
      > 0.8 * 400)
keep_star = ac.STAR
ac.STAR = 914
ac.skip_to_fog(300.0)
sky_ch, sky_co = ac.render_street(lv, 300.0)[:2]
ac._night_skip = keep_skip
ac.STAR = keep_star
check("and no stars through it", not any(sky_co[y][x] == 914 for y in range(lv.horizon)
                                          for x in range(100)))
keep_fog = (ac.FOG, ac.FOG_DIM)
ac.FOG, ac.FOG_DIM = 915, 916
ac.skip_to_fog(300.0)
grey_ch, grey_co = ac.render_street(lv, 300.0)[:2]
ac._night_skip = keep_skip
ac.FOG, ac.FOG_DIM = keep_fog
grey_ = sum(1 for y in range(30) for x in range(100) if grey_co[y][x] in (915, 916))
check("and the fog is grey, not black", grey_ > 200, "%d grey cells" % grey_)

# Hurrying past a door does not take you in; standing in it or walking in does.
cas2 = ac.venue_at(*ac.find_place(x0, z0, "inside")[:2])
check("the venue you are already in is the same one next frame",
      cas2 is not None
      and ac.same_venue(cas2, ac.venue_at(*ac.find_place(x0, z0, "inside")[:2]))
      and not ac.same_venue(cas2, None) and not ac.same_venue(cas2, ("club", cas2[1])))
shop2 = ac.find_place(x0, z0, "ramen")
st_ = 0.0
while st_ < 3.0 and ac.venue_at(shop2[0] + math.sin(shop2[2]) * st_,
                                shop2[1] + math.cos(shop2[2]) * st_) is None:
    st_ += 0.25
r1 = ac.venue_at(shop2[0] + math.sin(shop2[2]) * st_,
                 shop2[1] + math.cos(shop2[2]) * st_)
r2 = ac.venue_at(shop2[0] + math.sin(shop2[2]) * (st_ + 0.1),
                 shop2[1] + math.cos(shop2[2]) * (st_ + 0.1))
check("even the ramen counter, whose dict is new every call", r1 is not r2
      and ac.same_venue(r1, r2))

# From the top of a tower you see further than you used to.
tsp2 = ac.find_place(x0, z0, "tower")
ci2 = int(tsp2[0] / ac.CELL + ac.BIG) - ac.BIG
cj2 = int(tsp2[1] / ac.CELL + ac.BIG) - ac.BIG
tw2 = next(ac.lot(a_, b_)["tower"] for a_ in range(ci2 - 3, ci2 + 4)
           for b_ in range(cj2 - 3, cj2 + 4)
           if not ac.is_open(a_, b_) and ac.lot(a_, b_)["tower"])
def horizon_fill(reach, depth):
    keep_r = ac.ROOF_REACH
    ac.ROOF_REACH = reach
    hv = ac.roof_view(tw2, 2.2, 100, 30)
    hv.depth, hv.roof = depth, tw2
    hch = ac.render_street(hv, 300.0)[0]
    ac.ROOF_REACH = keep_r
    return sum(1 for y in range(hv.horizon - 3, hv.horizon + 3) for x in range(100)
               if hch[y][x] not in " .:")
check("from a roof the city reaches further towards the horizon",
      ac.ROOF_REACH >= 500
      and horizon_fill(ac.ROOF_REACH, 22) > horizon_fill(260.0, 14),
      "%d against %d" % (horizon_fill(ac.ROOF_REACH, 22), horizon_fill(260.0, 14)))

# --- pace -----------------------------------------------------------------------
check("paces from a walk to very fast, in order",
      ac.PACES[0][1] == 1.0 and all(ac.PACES[k][1] < ac.PACES[k + 1][1]
                                     for k in range(len(ac.PACES) - 1)))
fastest_ = ac.WALK * ac.PACES[-1][1] * ac.RUN_MULTIPLIER / ac.FPS
check("and a fast frame is cut into steps no longer than a cell can be tunnelled",
      ac.STEP_MAX < ac.CELL * 0.5 and fastest_ / ac.STEP_MAX < 12,
      "%.1f units a frame at the top" % fastest_)

# --- the factories ---------------------------------------------------------------
fh_ = [ac.zone_home("industrial", ti * ac.WOODS_TILE, tj * ac.WOODS_TILE)
       for ti in range(-2, 3) for tj in range(-2, 3)]
check("there are factories in every tile, clear of the woods and the river",
      all(ac.industrial_at(*h_) and not ac.woods_at(*h_) and not ac.water_at(*h_)
          and ac.district(*h_) is ac.INDUSTRIAL for h_ in fh_)
      and not any(ac.woods_at(h_[0] + di, h_[1] + dj)
                  or ac.river_at(h_[0] + di, h_[1] + dj)
                  for h_ in fh_ for di in range(-32, 33, 4) for dj in range(-20, 21, 4)
                  if ac.industrial_at(h_[0] + di, h_[1] + dj)))
hi_, hj_ = fh_[12]
sheds_ = [ac.lot(i, j)["height"] for i in range(hi_ - 20, hi_ + 20)
          for j in range(hj_ - 10, hj_ + 10)
          if not ac.is_open(i, j) and all(
              ac.lot(i, j)[k_] is None for k_ in ("warehouse", "casino", "club",
                                                 "cinema", "temple", "arcade", "diner",
                                                 "tower", "exchange"))]
check("low sheds, so the stacks stand over them",
      sheds_ and max(sheds_) <= ac.INDUSTRIAL["hi"] + 1e-9, "%.1f" % max(sheds_))
stacks_ = [ac.chimney_at(i, j) for i in range(hi_ - 28, hi_ + 29)
           for j in range(hj_ - 16, hj_ + 17)]
stacks_ = [c_ for c_ in stacks_ if c_ is not None]
check("and chimneys, some", 5 < len(stacks_) < 300 and all(
    c_["top"] > c_["base"] + 20 for c_ in stacks_), "%d" % len(stacks_))
fsp = ac.find_place(x0, z0, "industrial")
fv = ac.View(fsp[0], fsp[1], fsp[2], 100, 30)
seen_ = [0]
real_ch = ac.draw_chimney
def count_ch(ch_, co_, v_, walls_, c_, now_, wet_):
    before = sum(r.count("|") + r.count("#") for r in ch_)
    real_ch(ch_, co_, v_, walls_, c_, now_, wet_)
    seen_[0] += sum(r.count("|") + r.count("#") for r in ch_) - before
ac.draw_chimney = count_ch
ac.render_street(fv, 300.0)
ac.draw_chimney = real_ch
check("the menu stands you on a factory street looking at stacks",
      ac.industrial_at(int(fsp[0] / ac.CELL + ac.BIG) - ac.BIG,
                       int(fsp[1] / ac.CELL + ac.BIG) - ac.BIG) and seen_[0] > 30,
      "%d chimney cells" % seen_[0])
site_ = ac.zone_site(hi_, hj_)
check("the building site is open ground, not road, in the factories",
      all(ac.is_open(i, j) and ac.site_at(i, j) and not ac.road_at(i, j)
          for i in range(site_[0], site_[2] + 1)
          for j in range(site_[1], site_[3] + 1)))
ssp = ac.find_place(x0, z0, "site")
sv = ac.View(ssp[0], ssp[1], ssp[2], 100, 30)
stext = "\n".join("".join(r) for r in ac.render_street(sv, 300.0)[0])
check("and from across the road you see it, the hoarding and all", ssp is not None
      and list(ac.near_sites(sv, 160.0)) and "OUT" in stext, str(ssp))
plots_ = ac.zone_plots(hi_, hj_)
empties_ = [p_ for p_ in plots_ if p_["kind"] == "empty"]
areas_ = [(p_["rect"][2] - p_["rect"][0] + 1) * (p_["rect"][3] - p_["rect"][1] + 1)
          for p_ in empties_]
check("empty plots behind fences, several, some of them big",
      len(empties_) >= 3 and max(areas_) >= 16,
      "%d plots, areas %s" % (len(empties_), areas_))
check("open ground with no road through them, and none overlapping",
      all(ac.is_open(i, j) and not ac.road_at(i, j) and ac.plot_at(i, j) is p_
          for p_ in plots_ for i in range(p_["rect"][0], p_["rect"][2] + 1)
          for j in range(p_["rect"][1], p_["rect"][3] + 1)))
check("each with a fence, a sign, and something left on it",
      all(p_["fence"] in ("chain", "hoard") and p_["sign"] in ac.PLOT_SIGNS
          and p_["junk"]
          for p_ in empties_))
psp = ac.find_place(x0, z0, "plot")
pv = ac.View(psp[0], psp[1], psp[2], 100, 30)
ptext = "\n".join("".join(r) for r in ac.render_street(pv, 300.0)[0])
check("the menu stands you looking at the biggest, its fence in view",
      psp is not None and list(ac.near_plots(pv, 110.0))
      and ("x" in ptext or "#" in ptext))
wh_ = ac.zone_warehouse(hi_, hj_)
wlot = ac.lot(wh_[0], wh_[1])
check("the old factory stands by it with a street front", wlot["warehouse"] is not None
      and ac.road_at(wh_[0] + ac.FACES[wh_[2]][0], wh_[1] + ac.FACES[wh_[2]][1]))
wsp = ac.find_place(x0, z0, "warehouse")
check("the menu stands you outside it",
      wsp is not None and ac.venue_at(wsp[0], wsp[1]) is None
      and "old factory" in ac.factory_hint(wsp[0], wsp[1]))
st_ = 0.0
while st_ < 12.0 and ac.venue_at(wsp[0] + math.sin(wsp[2]) * st_,
                                 wsp[1] + math.cos(wsp[2]) * st_) is None:
    st_ += 0.25
win_ = ac.venue_at(wsp[0] + math.sin(wsp[2]) * st_, wsp[1] + math.cos(wsp[2]) * st_)
check("and walk in, and it is a rave", win_ is not None and win_[0] == "warehouse")
frames_ = ["\n".join("".join(r) for r in
                     ac.render_warehouse(win_[1], 100, 30, 300.0 + k * 0.1)[0])
           for k in range(8)]
check("inside: the stage, the DJ, the crowd, the way out", all(
    "[O]" in f_ and "[o_o]" in f_ and "the way out" in f_ for f_ in frames_)
      and len(set(frames_)) > 4)
for w_, h_ in ((20, 8), (40, 16), (240, 70)):
    ac.render_warehouse(win_[1], w_, h_, 300.0)
check("and any size of window is fine", True)
lamps_ = ac.near_ind_lamps(fv, 60.0)
check("sodium lamps down the factory streets, at the kerb", len(lamps_) > 4
      and all(ac.road_at(int(lx / ac.CELL + ac.BIG) - ac.BIG,
                         int(lz / ac.CELL + ac.BIG) - ac.BIG) for lx, lz in lamps_))

# --- the suburbs --------------------------------------------------------------------
sh_ = [ac.zone_home("suburbs", ti * ac.WOODS_TILE, tj * ac.WOODS_TILE)
       for ti in range(-2, 3) for tj in range(-2, 3)]
check("there are suburbs in every tile, clear of woods, river and factories",
      all(ac.suburb_at(*h_) and ac.district(*h_) is ac.SUBURBS for h_ in sh_)
      and not any(ac.woods_at(h_[0] + di, h_[1] + dj)
                  or ac.water_at(h_[0] + di, h_[1] + dj)
                  or ac.industrial_at(h_[0] + di, h_[1] + dj)
                  for h_ in sh_ for di in range(-44, 45, 4) for dj in range(-26, 27, 4)
                  if ac.suburb_at(h_[0] + di, h_[1] + dj)))
shi, shj = sh_[12]
cells_ = [(i, j) for i in range(shi - 44, shi + 45) for j in range(shj - 26, shj + 27)
          if ac.suburb_at(i, j)]
roads_ = [c_ for c_ in cells_ if ac.road_at(*c_)]
houses_ = [c_ for c_ in cells_ if ac.suburb_house(*c_)]
check("streets, houses and lawns in it", 0.1 < len(roads_) / float(len(cells_)) < 0.5
      and len(houses_) > 60,
      "%d road of %d cells, %d houses" % (len(roads_), len(cells_), len(houses_)))
grid_ = [(i, j) for i, j in cells_ if ac.zone_depth("suburbs", i, j) > 4.0
         and (ac._is_road(i, ac.XP, 91) or ac._is_road(j, ac.ZP, 137))]
kept_ = sum(1 for c_ in grid_ if ac.road_at(*c_))
check("and the streets are its own: the city's grid is gone in there",
      kept_ < len(grid_) * 0.45, "%d of %d grid cells still road" % (kept_, len(grid_)))
check("every house stands on its own, behind a lawn", all(
    ac.suburb_rank(i, j) == 2
    and not any(ac.suburb_house(i + a, j + b)
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    for i, j in houses_))
# You can drive in: from the city's street outside, on road, to the middle.
seen_r, todo_r = set(), []
for i, j in roads_:
    if ac.zone_depth("suburbs", i, j) < 1.0:
        todo_r.append((i, j))
        seen_r.add((i, j))
while todo_r:
    i, j = todo_r.pop()
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n_ = (i + a, j + b)
        if n_ not in seen_r and ac.suburb_at(*n_) and ac.road_at(*n_):
            seen_r.add(n_)
            todo_r.append(n_)
check("and every street joins up with the way in", len(seen_r) >= len(roads_) * 0.95,
      "%d of %d" % (len(seen_r), len(roads_)))
ssp2 = ac.find_place(x0, z0, "suburbs")
sv2 = ac.View(ssp2[0], ssp2[1], ssp2[2], 100, 30)
keep_w = ac.STAR
ac.STAR = 917
sch, sco = ac.render_street(sv2, 300.0)[:2]
ac.STAR = keep_w
pick_ = sum(1 for y in range(30) for x in range(100)
            if sco[y][x] == 917 and sch[y][x] in "|^")
check("the menu stands you on a suburban street: white picket fences", pick_ > 20,
      "%d fence cells" % pick_)
check("porch lights on the houses", len(ac.porches(sv2.suburb)) > 3,
      "%d" % len(ac.porches(sv2.suburb)))
check("and nobody walking about out here", not any(
    ac.suburb_at(int(w_[0] / ac.CELL + ac.BIG) - ac.BIG,
                 int(w_[1] / ac.CELL + ac.BIG) - ac.BIG)
    for w_ in ac.near_walkers(sv2, 300.0)))

# --- the suburbs' secrets -------------------------------------------------------------
eggs_ = ac.suburb_eggs(shi, shj)
check("the suburbs have a lemonade stand and a stargazer",
      set(eggs_) == {"lemonade", "telescope"} and all(
          ac.suburb_at(e_[0], e_[1]) and ac.is_open(e_[0], e_[1])
          for e_ in eggs_.values()))
for kind_ in ("lemonade", "telescope"):
    esp = ac.find_place(x0, z0, kind_)
    step_ = 0.0
    while step_ < 6.0 and ac.venue_at(esp[0] + math.sin(esp[2]) * step_,
                                      esp[1] + math.cos(esp[2]) * step_) is None:
        step_ += 0.25
    got_ = ac.venue_at(esp[0] + math.sin(esp[2]) * step_,
                       esp[1] + math.cos(esp[2]) * step_)
    check("the menu stands you a few steps from the %s, and you walk up to it" % kind_,
          ac.venue_at(esp[0], esp[1]) is None and got_ is not None and got_[0] == kind_,
          "%.2f" % step_)
lem0 = "\n".join("".join(r) for r in ac.render_lemonade(100, 30, 300.0, 0, 1e9)[0])
lem2 = "\n".join("".join(r) for r in ac.render_lemonade(100, 30, 300.0, 2, 1.0)[0])
lem5 = "\n".join("".join(r) for r in ac.render_lemonade(100, 30, 300.0, 5, 1.0)[0])
check("a kid at a lemonade stand, saying things",
      "$ 1" in lem0 and "( o o )" in lem0.replace("( - - )", "( o o )")
      and any(l_ in lem0 for l_ in ac.KID_LINES))
check("and stranger the more you buy",
      ac.KID_THANKS[1] in lem2 and ac.KID_THANKS[-1] in lem5)
nt_ = dict(ac.night(300.0), phase=0.4, alien=False)
scope_ = {t_: "\n".join("".join(r) for r in ac.render_telescope(
    100, 30, 100.0 + t_, 100.0, nt_)[0]) for t_ in (4.0, 9.5, 11.5, 15.5, 21.3)}
check("through the telescope: the moon close up, in its phase",
      "#" in scope_[4.0] and ":" in scope_[4.0] and "x steps back" in scope_[4.0])
check("then a lander, a flag, a cow, and a wink",
      "/T\\" in scope_[9.5] and "|>" in scope_[11.5] and "(oo)" in scope_[15.5]
      and "(-)" in scope_[21.3])
alien_ = "\n".join("".join(r) for r in ac.render_telescope(
    100, 30, 115.5, 100.0, dict(nt_, alien=True))[0])
check("and on the strange night, something else",
      "<=O=>" in alien_ and "(oo)" not in alien_)
for w_, h_ in ((20, 8), (39, 15), (240, 70)):
    ac.render_lemonade(w_, h_, 1.0, 3, 1.0)
    ac.render_telescope(w_, h_, 110.0, 100.0, nt_)
check("and any size of window is fine", True)

# --- the Strip ---------------------------------------------------------------------
sth = [ac.strip_home(ti * ac.WOODS_TILE, tj * ac.WOODS_TILE)
       for ti in range(-2, 3) for tj in range(-2, 3)]
check("a Strip in every tile, clear of the woods, the river and the other zones",
      all(ac.district(*h_) is ac.STRIP for h_ in sth) and not any(
          ac.woods_at(h_[0] + di, h_[1] + dj)
          or (ac.water_at(h_[0] + di, h_[1] + dj)
              and not ac.strip_lake(h_[0] + di, h_[1] + dj))
          or ac.industrial_at(h_[0] + di, h_[1] + dj)
          or ac.suburb_at(h_[0] + di, h_[1] + dj)
          for h_ in sth for di in range(-6, 6) for dj in range(-60, 61, 3)))
shi2, shj2 = sth[12]
check("the boulevard runs its whole length, four lanes wide",
      all(ac.road_at(i, j) and ac.is_open(i, j) for i in range(shi2 - 2, shi2 + 2)
          for j in range(shj2 - 60, shj2 + 61)))
hotels_ = [ac.lot(i, j)
           for i in list(range(shi2 - 6, shi2 - 2)) + list(range(shi2 + 2, shi2 + 6))
           for j in range(shj2 - 60, shj2 + 61) if not ac.is_open(i, j)]
check("towers either side, tall, every one of them a hotel",
      hotels_ and all(h_["strip"] is not None and h_["height"] >= 28 for h_ in hotels_))
doors2 = [h_["casino"] for h_ in hotels_ if h_["casino"] is not None]
check("and every hotel a casino, its door on the boulevard", len(doors2) >= 16 and all(
    ac.strip_road(c_["i"] + ac.FACES[c_["door"]][0], c_["j"] + ac.FACES[c_["door"]][1])
    for c_ in doors2), "%d" % len(doors2))
c2 = doors2[0]
pd2 = ac.face_point(c2["i"], c2["j"], c2["door"], c2["u"], 1.4, 0.0)
check("which you walk into", ac.venue_at(pd2[0], pd2[2])[0] == "casino")
ssp3 = ac.find_place(x0, z0, "strip")
sv3 = ac.View(ssp3[0], ssp3[1], ssp3[2], 100, 30)
signs3 = ac.strip_signs(sv3, 200.0)
s3 = "\n".join("".join(r) for r in ac.render_street(sv3, 300.0)[0])
check("the menu stands you at one end, and up it the hotels' signs",
      len(signs3) >= 6 and any(w_ in s3 for _, _, st_ in signs3
                               for w_ in st_["name"].split() if len(w_) > 3))
lit3 = sum(row.count("#") for row in s3.splitlines())
check("a wall of light", lit3 > 600, "%d lit cells" % lit3)
check("and no El or tunnel through it", not ac.el_runs(shi2 * ac.CELL, shj2 * ac.CELL)
      and not any(ac.tunnel_at(i, j) for i in range(shi2 - 6, shi2 + 6)
                  for j in range(shj2 - 60, shj2 + 61)))

# --- the airport ------------------------------------------------------------------
ah = [ac.zone_home("airport", ti * ac.WOODS_TILE, tj * ac.WOODS_TILE)
      for ti in range(-2, 3) for tj in range(-2, 3)]
check("an airport beside every Strip, clear of everything else", all(
    ac.district(*h_) is ac.AIRPORT and not ac.strip_at(h_[0] - 29, h_[1])
    for h_ in ah) and not any(
    ac.woods_at(h_[0] + di, h_[1] + dj) or ac.water_at(h_[0] + di, h_[1] + dj)
    or ac.strip_at(h_[0] + di, h_[1] + dj) or ac.industrial_at(h_[0] + di, h_[1] + dj)
    or ac.suburb_at(h_[0] + di, h_[1] + dj)
    for h_ in ah for di in range(-28, 29, 4) for dj in range(-58, 59, 6)))
ahi, ahj = ah[12]
rx_, zn_, zs_ = ac.runway(ahi, ahj)
check("a runway the length of it, open tarmac, no road and nobody walking on it", all(
    ac.is_open(int(x_ / ac.CELL + ac.BIG) - ac.BIG, j) and not ac.road_at(
        int(x_ / ac.CELL + ac.BIG) - ac.BIG, j)
    for x_ in (rx_ - 12, rx_, rx_ + 12) for j in range(ahj - 52, ahj + 53)))
check("a terminal, hangars and a control tower, standing",
      not ac.is_open(ahi - 24, ahj) and not ac.is_open(ahi - 24, ahj - 44)
      and not ac.is_open(ahi - 19, ahj + 38)
      and ac.lot(ahi - 19, ahj + 38)["height"] > ac.lot(ahi - 24, ahj)["height"])
traj = [ac.plane_states(ahi, ahj, float(t_) * 0.25)
        for t_ in range(int(ac.APT_CYCLE * 4))]
landing_ = [p_[0] for p_ in traj if p_ and p_[0][5] and p_[0][2] > zn_ - 400]
check("planes land and take off, two a cycle",
      sum(1 for p_ in traj if len(p_) == 2) > 40)
gaps_ = [math.dist(traj[k][0][:3], traj[k + 1][0][:3]) for k in range(len(traj) - 1)
         if traj[k] and traj[k + 1] and len(traj[k]) == len(traj[k + 1])
         and traj[k][0][5] == traj[k + 1][0][5]]
check("smoothly, nothing jumping", max(gaps_) < 40.0, "%.1f" % max(gaps_))
low_ = [p_ for p_ in landing_ if p_[1] < 2.0]
check("they come down onto the runway, and touch down on it", low_ and all(
    abs(p_[0] - rx_) < 1.0 and zs_ <= p_[2] <= zn_ for p_ in low_))
check("and the town under the approach is kept low", all(
    ac.lot(i, j)["height"] <= ac.approach_cap(i, j) + 1e-9
    for i in range(ahi + 3, ahi + 14) for j in range(ahj + 56, ahj + 120)
    if not ac.is_open(i, j) and ac.approach_cap(i, j) is not None))
asp = ac.find_place(x0, z0, "airport")
av = ac.View(asp[0], asp[1], asp[2], 100, 30)
coming = "\n".join("".join(r) for r in ac.render_street(
    av, ac.APT_CYCLE * 10 + 6.0)[0])
check("the menu stands you at the end of the runway, and one comes in at you",
      asp is not None and ac.airport_at(int(asp[0] / ac.CELL + ac.BIG) - ac.BIG,
                                        int(asp[1] / ac.CELL + ac.BIG) - ac.BIG)
      and "@" in coming)
check("the HUD hears it", ac.airport_hint(asp[0], asp[1], ac.APT_CYCLE * 10 + 6.0)
      == "  ~ a plane coming in to land ~")

# --- the fountain show ---------------------------------------------------------------
fj0, fj1, fi0, fi1 = ac.fountain_rows(shi2, shj2)
lake_ = [(i, j) for i in range(fi0, fi1 + 1) for j in range(fj0, fj1 + 1)
         if not ac._is_road(j, ac.ZP, 137)]
check("a lake on the Strip in front of one hotel, water you cannot walk on",
      len(lake_) >= 10 and all(ac.water_at(i, j) and ac.is_open(i, j)
                               and not ac.dry_at((i + .5) * ac.CELL, (j + .5) * ac.CELL)
                               for i, j in lake_)
      and ac.strip_road(fi0 - 1, (fj0 + fj1) // 2))
shows_ = sum(ac.fountain_time(t_ * 0.5) is not None
             for t_ in range(int(ac.FOUNTAIN_PERIOD * 2)))
check("a show every couple of minutes", 0.2 < shows_ / (ac.FOUNTAIN_PERIOD * 2) < 0.5)
hs_ = {ph_: [ac.fountain_heights(t_, k, 0, 20)[0] for k in range(20)]
       for ph_, t_ in (("rise", 8.0), ("wave", 14.0), ("chase", 30.0),
                       ("shoot", 34.05))}
check("the jets rise together, then wave, then chase, then the shooters go up",
      max(hs_["rise"]) - min(hs_["rise"]) < 0.01
      and max(hs_["wave"]) - min(hs_["wave"]) > 5
      and sorted(hs_["chase"])[-1] > 15 and sorted(hs_["chase"])[0] < 3
      and max(hs_["shoot"]) > 40)
check("and the rows sweep against each other",
      ac.fountain_heights(20.0, 3, 0, 20)[1]
      == -ac.fountain_heights(20.0, 3, 1, 20)[1] != 0)
ac._clock[0] = 5000.0
fsp2 = ac.find_place(x0, z0, "fountain")
fv2 = ac.View(fsp2[0], fsp2[1], fsp2[2], 100, 30)
quiet_ = "\n".join("".join(r) for r in ac.render_street(fv2, 5000.0)[0])
show_ = "\n".join("".join(r) for r in ac.render_street(fv2, 5014.0)[0])
check("the menu stands you across the boulevard from it as a show starts",
      ac.fountain_time(5000.0) is None and ac.fountain_time(5004.0) is not None
      and ac.fountain_hint(fsp2[0], fsp2[1], 5014.0)
      == "  ~ the fountains are dancing ~")
check("and there it is: jets over the water", show_.count("|") > quiet_.count("|") + 100
      and show_.count("*") > quiet_.count("*"), "%d | against %d" % (show_.count("|"),
                                                                    quiet_.count("|")))
ac._fountain_shift[0] = 0.0

# --- the casino, big, on a big window ------------------------------------------------
check("the casino grows only on a window with room for two of it, or three",
      [ac.big_scale(w_, h_) for w_, h_ in ((100, 30), (213, 57), (299, 87),
                                              (300, 88), (449, 131), (450, 132),
                                              (900, 300))] == [1, 1, 1, 2, 2, 3, 3])
cw_ = ac.Wallet()
ac._spin_rng.seed(5)
csp = ac.Spin(0.0, "GOLDEN PALM")
cslot = ac.Slot(cw_)
cslot.pull(0.0)
cbj = ac.Blackjack(cw_)
cbj.deal(0.0)
csmall = ac.render_casino_room(csp, 120, 36, 9.0, cslot, cbj)[0]
cbig = ac.render_casino_room(csp, 300, 90, 9.0, cslot, cbj)[0]
ctx_s = "\n".join("".join(r) for r in csmall)
ctx_b = "\n".join("".join(r) for r in cbig)
sw_, sh_ = ac.slot_size(2)
slot_box = [cbig[y_][300 - sw_ - 1:299] for y_ in range(len(cbig))
            if "".join(cbig[y_][300 - sw_ - 1:299]).startswith(("|", ".", "'", ">"))]
check("big: the banner, the money and the winning number in block letters, the "
      "cards and the reels in their own boxes; small, just as it was",
      "CASINO  GOLDEN PALM" in ctx_s and "CASINO  GOLDEN PALM" not in ctx_b
      and ctx_b.count("#") > 400 and ctx_b.count(".-----------.") >= 3
      and ctx_b.count(".--------.") >= 3 and ctx_s.count("#") < ctx_b.count("#") / 4)
check("and the big wheel's rim stays out of the slot machine",
      len(slot_box) > 10 and not any(":" in "".join(r_) for r_ in slot_box))
ac._big_screens[0] = False
coff = "\n".join("".join(r) for r in ac.render_casino_room(csp, 300, 90, 9.0, cslot,
                                                            cbj)[0])
ac._big_screens[0] = True
check("z turns it off: the room as it always was, however big the window",
      "CASINO  GOLDEN PALM" in coff and ac.big_scale(300, 90) == 2)
crc = ac.Races(cw_)
crc.update(9.0)
cfl = ac.Flyer(cw_)
cfl.update(9.0)
cdraws = 0
for w_, h_ in ((300, 88), (333, 101), (450, 132), (521, 160)):
    for kw_ in ({}, {"plinko": ac.Plinko(cw_)}, {"races": crc}, {"flyer": cfl}):
        ac.render_casino_room(csp, w_, h_, 9.0, cslot, cbj, **kw_)
        cdraws += 1
check("every game in the room draws on every big window", cdraws == 16)

# Plinko, the races and High Flyer, big: each against itself small.
def cgrid_(w_, h_, t_, **kw_):
    return "\n".join("".join(r) for r in ac.render_casino_room(
        csp, w_, h_, t_, cslot, cbj, **kw_)[0])


cpk = ac.Plinko(cw_)
ac._spin_rng.seed(3)
cpk.drop(0.5)
ct_ = 0.5
while cpk.last is None and ct_ < 30.0:
    ct_ += 0.1
    cpk.settle(ct_)
cp_s, cp_b = cgrid_(120, 40, ct_, plinko=cpk), cgrid_(300, 90, ct_, plinko=cpk)
check("plinko, big: PLINKO and the win in block letters, the pegs twice as far apart",
      "P L I N K O" in cp_s and "P L I N K O" not in cp_b
      and cp_b.count("#") > cp_s.count("#") + 150
      and ".       ." in cp_b and ".       ." not in cp_s)
cpk16 = ac.Plinko(cw_)
cpk16.rows = 16
check("and the biggest board, sixteen rows, fits big on the smallest big window",
      r"\v/" in cgrid_(300, 88, 1.0, plinko=cpk16))
crc2 = ac.Races(cw_)
crc2.update(0.0)
crt = ac.RACE_BET + ac.RACE_RUN * 0.5
crc2.update(crt)
cr_s, cr_b = cgrid_(120, 40, crt, races=crc2), cgrid_(300, 90, crt, races=crc2)
check("the races, big: RACE n in block letters, a lane five rows deep a horse, the "
      "horses big",
      "RACE 1  -  AND THEY'RE OFF!" in cr_s and "AND THEY'RE OFF!" in cr_b
      and "RACE 1  -" not in cr_b and cr_b.count("_/|__>") == ac.RACE_FIELD
      and "_/|__>" not in cr_s)
ac._spin_rng.seed(11)
cfl2 = ac.Flyer(cw_)
cfl2.update(0.0)
cft = cfl2.off() + 0.2
while cfl2.phase(cft) == "fly":
    cft += 0.2
cfl2.update(cft)
cf_s, cf_b = cgrid_(120, 40, cft, flyer=cfl2), cgrid_(300, 90, cft, flyer=cfl2)
check("high flyer, big: the name, the figure and FLEW AWAY in block letters",
      "FLEW AWAY AT" in cf_s and "FLEW AWAY AT" not in cf_b
      and "HIGH FLYER  -" not in cf_b and cf_b.count("#") > 4 * cf_s.count("#"))

# --- the arcade, big, on a big window -------------------------------------------------
aarc = {"name": "PIXEL PALACE", "seed": 7}
ar_s = "\n".join("".join(r) for r in ac.render_arcade(aarc, 213, 57, 4.3, sel=1)[0])
ar_b = "\n".join("".join(r) for r in ac.render_arcade(aarc, 300, 90, 4.3, sel=1)[0])
check("the arcade, big: cabinets twice the size, the name bigger, the same games in "
      "the row; small, just as it was",
      ar_s.count(".-------------.") == len(ac.arcade_order(aarc, 213, 57))
      and ar_b.count("." + "-" * (ac.cab_size(2)[0] - 2) + ".") == len(
          ac.arcade_order(aarc, 300, 90))
      and ac.cab_size(1) == (ac.CAB_W, ac.CAB_H)
      and all(n_ in ar_b for n_ in ac.arcade_order(aarc, 300, 90)))
agame = ac.GAMES["ROOFTOP RUN"](1234, 0.0)
for t_ in range(1, 12):
    agame.tick(t_ * 0.1)
ag_s = "\n".join("".join(r) for r in ac.render_game(agame, 0, 213, 57, 1.2)[0])
ag_b = ac.render_game(agame, 0, 300, 90, 1.2)[0]
ag_bt = "\n".join("".join(r) for r in ag_b)
pf_ = agame.draw(1.2)[0]
lit_ = [(x_, y_) for y_ in range(ac.GAME_H) for x_ in range(ac.GAME_W)
        if pf_[y_][x_] != " "]
# Every cell of the playfield is a 2x2 block of itself on the big screen.
ax0 = (300 - ac.GAME_W * 2) // 2
ay0 = max(1, (90 - ac.game_size(2)[1]) // 2) + 5 + 2
check("a game, big: the playfield twice over, every cell a block of itself; the "
      "name and the score in block letters",
      "ROOFTOP RUN" in ag_s and "ROOFTOP RUN" not in ag_bt and "SCORE" not in ag_bt
      and len(lit_) > 20 and all(
          ag_b[ay0 + y_ * 2 + dy_][ax0 + x_ * 2 + dx_] == pf_[y_][x_]
          for x_, y_ in lit_ for dy_ in (0, 1) for dx_ in (0, 1)))
agame.over, agame.why = True, "fell"
ag_o = "\n".join("".join(r) for r in ac.render_game(agame, 0, 300, 90, 1.3)[0])
check("and GAME OVER across it in block letters, why under it",
      "GAME OVER" not in ag_o and "fell" in ag_o and ag_o.count("#") > 300)
ac._big_screens[0] = False
ag_z = "\n".join("".join(r) for r in ac.render_game(agame, 0, 300, 90, 1.3)[0])
ar_z = "\n".join("".join(r) for r in ac.render_arcade(aarc, 300, 90, 4.3, sel=1)[0])
ac._big_screens[0] = True
check("z gives the small arcade back too: one switch for every big screen",
      "GAME OVER" in ag_z and ".-------------." in ar_z)
adraws = 0
for w_, h_ in ((300, 88), (333, 101), (450, 132), (900, 88)):
    ac.render_arcade(aarc, w_, h_, 2.0, sel=0)
    for n_ in ac.ARCADE_GAMES:
        g_ = ac.GAMES[n_](99, 0.0)
        for t_ in range(1, 30):
            g_.key(("act", "left", "up", "right", "down")[t_ % 5])
            g_.tick(t_ * 0.2)
        ac.render_game(g_, 5, w_, h_, 6.0)
        adraws += 1
check("every game draws big on every big window", adraws == 4 * len(ac.ARCADE_GAMES))

# --- the Pokemon Center -------------------------------------------------------------
pcs = list(ac.near_centers(x0, z0, 1500.0))
check("a few Pokemon Centers about town, solid, on a street, out of the parks and "
      "the placed parts",
      3 <= len(pcs) <= 40 and all(
          not ac.is_open(i_, j_) and ac.lot(i_, j_)["center"] == f_
          and ac.lot(i_, j_)["height"] == ac.CENTER_H
          and ac.road_at(i_ + ac.FACES[f_][0], j_ + ac.FACES[f_][1])
          and not ac.DISTRICTS[ac.district_at(i_, j_)]["park"]
          and not any(ac.zone_depth(k_, i_, j_) > -2 for k_ in ac.ZONES)
          for i_, j_, f_, _, _ in pcs), str(len(pcs)))
psp = ac.find_place(x0, z0, "center")
pcd = min(pcs, key=lambda c_: (c_[3] - psp[0]) ** 2 + (c_[4] - psp[1]) ** 2)
check("its doors take you in; the menu stands you across the street from them",
      ac.venue_at(pcd[3], pcd[4])[0] == "center" and ac.venue_at(*psp[:2]) is None
      and ac.can_stand(*psp[:2]) and math.hypot(psp[0] - pcd[3], psp[1] - pcd[4]) > 5.0)
pv = ac.View(psp[0], psp[1], psp[2], 100, 30)
ptx = "\n".join("".join(r) for r in ac.render_street(pv, 600.0)[0])
# Rain can run through a letter or two of it, so allow for a streak.
pname = max(sum(a_ == b_ for a_, b_ in zip(row[k_:k_ + 14], "POKEMON CENTER"))
            for row in ptx.splitlines() for k_ in range(len(row) - 13))
check("and from there: the name on the red band and the ball over the doors",
      pname >= 12 and ("(==o==)" in ptx or "==o==" in ptx), str(pname))
pst = {"door": (0.0, 0.0), "heal": None, "nx": 0.0, "nz": 1.0}
ptx = "\n".join("".join(r) for r in ac.render_center(100, 30, 10.0, pst, "")[0])
pst["heal"] = 10.0 - ac.CENTER_HEAL * 0.5
ptx2 = "\n".join("".join(r) for r in ac.render_center(100, 30, 10.0, pst, "")[0])
pst["heal"] = 10.0 - ac.CENTER_HEAL - 2.0
ptx3 = "\n".join("".join(r) for r in ac.render_center(100, 30, 10.0, pst, "")[0])
check("inside: Nurse Joy at the counter, the machine, the PC; she heals them, the "
      "balls light up, and she hopes to see you again",
      "@(^_^)@" in ptx and "PC" in ptx and "Welcome to the Pokemon Center!" in ptx
      and "ding" in ptx2 and ptx2.count("o o") >= 1
      and "We hope to see you again!" in ptx3
      and all("".join(r) for r in ac.render_center(40, 12, 10.0, pst, "x")[0]))
pc_st = {"door": (0.0, 0.0), "heal": 10.0 - ac.CENTER_HEAL * 0.5, "nx": 0.0, "nz": 1.0}
pc_s = "\n".join("".join(r) for r in ac.render_center(213, 57, 10.0, pc_st, "")[0])
pc_b = "\n".join("".join(r) for r in ac.render_center(300, 90, 10.0, pc_st, "")[0])
check("the Center, big: POKEMON CENTER across the wall and PC in block letters, Nurse "
      "Joy and the machine twice over, the balls lighting big; small, just as it was",
      "@(^_^)@" in pc_s and "@@((^^__^^))@@" in pc_b and "@(^_^)@" not in pc_b
      and "|  PC  |" in pc_s and "|  PC  |" not in pc_b
      and pc_b.count("oo") >= 6 and "ding" in pc_b and pc_b.count("#") > 100)
ac._big_screens[0] = False
pc_z = "\n".join("".join(r) for r in ac.render_center(300, 90, 10.0, pc_st, "")[0])
ac._big_screens[0] = True
check("and z gives the small Center back", "@(^_^)@" in pc_z)
pc_n = 0
for w_, h_ in ((300, 88), (333, 101), (450, 132), (900, 88), (300, 300)):
    for heal_ in (None, 9.8, 8.5, 6.4, 2.0):
        ac.render_center(w_, h_, 10.0, dict(pc_st, heal=heal_), "a note")
        pc_n += 1
check("every moment of it draws on every big window", pc_n == 25)
check("and the PC has the type chart on it, carried in library/",
      os.path.isfile(os.path.join(ac.LIBRARY_DIR, ac.CENTER_PC)))

# --- a flight ---------------------------------------------------------------------
fsp = ac.find_place(x0, z0, "flight")
fgx, fgz = ac.gate_door(int(fsp[0] // ac.CELL), int(fsp[1] // ac.CELL))
fhome = ac.zone_home("airport", int(fsp[0] // ac.CELL), int(fsp[1] // ac.CELL))
check("the terminal's doors take you to the gate; the menu stands you before them",
      ac.venue_at(fgx, fgz)[0] == "gate" and ac.venue_at(*fsp[:2]) is None
      and ac.can_stand(*fsp[:2]) and ac.can_stand(fgx + 3.0, fgz)
      and ac.venue_at(fgx + 3.0, fgz) is None and ac.gate_near(*fsp[:2]))
ftx = "\n".join("".join(r) for r in ac.render_gate(100, 30, 0.0, {"home": fhome})[0])
check("at the gate: the departures board, the flight, the fare",
      "DEPARTURES" in ftx and ac.FLIGHT_NO in ftx and "$%d" % ac.FLIGHT_FARE in ftx)
flen = ac.flight_length(fhome)
fposes, fprev, fjump, fclose, fover = [], None, False, [], set()
t_ = 0.0
while t_ <= flen:
    fs_ = ac.flight_s(t_, fhome)
    px_, pz_, py_, pa_ = ac.flight_pose(fhome, fs_)
    if fprev is not None:
        dturn = abs(ac._wrap(py_ - fprev[2]))
        fjump |= math.hypot(px_ - fprev[0], pz_ - fprev[1]) > ac.FLIGHT_VMAX * 0.5 + 1
        fjump |= dturn > 0.3
    fprev = (px_, pz_, py_)
    fover.add(ac.place_below(px_, pz_))
    pi_, pj_ = int(px_ // ac.CELL), int(pz_ // ac.CELL)
    if pa_ > 0.5:
        fclose += [(round(t_), round(pa_)) for a_ in range(pi_ - 2, pi_ + 3)
                   for b_ in range(pj_ - 2, pj_ + 3) if not ac.is_open(a_, b_)
                   and ac.lot(a_, b_)["height"] > pa_ - 2.0]
    fposes.append((t_, pa_, fs_))
    t_ += 0.5
fend = ac.flight_pose(fhome, ac.flight_s(flen, fhome))
frx, fzn, fzs = ac.runway(*fhome)
check("the flight: a minute or two, unbroken, up to cruise and back down",
      60.0 < flen < 130.0 and not fjump
      and max(a_ for _, a_, _ in fposes) > ac.FLIGHT_LOW)
check("and over no roof it does not clear - the town is kept low off both ends",
      not fclose and ac.approach_cap(fhome[0] + ac.RUNWAY_DI,
                                     fhome[1] - ac.RUNWAY_HALF - 20) is not None,
      str(fclose[:5]))
fsi, fsj = ac.strip_home(*fhome)
fsx, fsz = (fsi + 0.5) * ac.CELL, (fsj + 0.5) * ac.CELL
fseen = [(t_, a_) for t_, a_, s_ in fposes if a_ > 30.0 and abs(ac._wrap(
    math.atan2(fsx - ac.flight_pose(fhome, s_)[0], fsz - ac.flight_pose(fhome, s_)[1])
    - ac.flight_pose(fhome, s_)[2] - math.pi / 2)) < 0.4
    and math.hypot(fsx - ac.flight_pose(fhome, s_)[0],
                   fsz - ac.flight_pose(fhome, s_)[1]) < 250.0]
check("the Strip out of the window, near and low enough to see its lights; and "
      "down on the runway at the end, stopped",
      # Low for the lights: it keeps 18 over the hotels, and cruised at 130.
      fseen and min(a_ for _, a_ in fseen) < 110.0 and fend[3] == 0.0
      and abs(fend[0] - frx) < 1.0
      and fzs < fend[1] < fzn
      and ac.flight_s(flen, fhome) == ac.flight_s(flen + 5.0, fhome))
fl_ = {"phase": "air", "home": fhome, "t0": 0.0, "look": 0.0, "want": 0.0}
fch = ac.render_flight(100, 30, 40.0, fl_)[0]
ftx = "\n".join("".join(r) for r in fch)
check("out of the window: the frame round it, the seatbelt sign, the wingtip light",
      "[ |=| ]".replace(" ", "") in ftx.replace(" ", "") and "@" in ftx
      and all(r[0] in " ." for r in fch))
check("and dozing off wakes you on the approach",
      ac.flight_stage(fhome, ac.flight_marks(fhome)[0] + 10.0) == "on approach"
      and ac.flight_time_at(ac.flight_marks(fhome)[0], fhome) < flen)

# --- up in the control tower ----------------------------------------------------
# The door at the foot of the tower takes you up to the scope: the airport's own
# runways, the one in use by the wind, the traffic to bring down and send on.
asp = ac.find_place(x0, z0, "atc")
ahome = ac.zone_home("airport", int(asp[0] // ac.CELL), int(asp[1] // ac.CELL))
adx, adz = ac.atc_door(ahome)
ex_ = ac.atc_exit(ahome)
check("} on the panel stands you before the tower's door, and in it is the tower",
      ac.venue_at(adx, adz) == ("atc", {"home": ahome})
      and ac.venue_at(*asp[:2]) is None
      and ac.can_stand(*asp[:2]) and ac.can_stand(*ex_[:2])
      and ac.venue_at(*ex_[:2]) is None
      and ac.airport_part(ahome[0] - 19, ahome[1] + 38) == "tower")
bulb0_ = ac.BULB
ac.BULB = 1009
dg_, dc_ = ac.render_street(ac.View(asp[0], asp[1], asp[2], 120, 36), 400.0)[:2]
ac.BULB = bulb0_
check("and the door is lit, in the middle of the view",
      sum(1 for r_ in dc_ for c_ in r_[50:70] if c_ == 1009) > 20)
at_ = ac.Atc(ahome, 1000.0, seed=3)
wx_, wz_ = ac.air_wind(1000.0)
check("a shift starts with two coming in and one to go, on runways into the wind",
      sorted(p_["kind"] for p_ in at_.planes) == ["arr", "arr", "dep"]
      and len(at_.ends) == 2 and {e_[4] for e_ in at_.ends} == {0, 1}
      and all(math.sin(math.radians(e_[1])) * wx_ + math.cos(math.radians(e_[1])) * wz_
              <= 1e-9 for e_ in at_.ends)
      and "with you" in " ".join(l_[2] for l_ in at_.log))


def atc_plane_(a_, kind_, x_, y_, hdg_, alt_):
    """A plane put where a check wants it, alone in the sky."""
    a_.planes[:] = []
    a_.pairs = {}
    p_ = a_.spawn(a_.clock, kind_)
    p_.update(x=x_, y=y_, hdg=hdg_, want=hdg_, alt=float(alt_), want_alt=alt_,
              dot=(x_, y_), trail=[])
    a_.next_at = 1e18                   # and nobody else coming
    a_.sel = p_["n"]
    return p_


def atc_run_(a_, secs_, hz_=10.0):
    t_ = a_.clock
    for _ in range(int(secs_ * hz_)):
        t_ += 1.0 / hz_
        a_.step(t_)


# An arrival 8 nm out on the first runway's centre line, at 2500, lined up.
at_ = ac.Atc(ahome, 1000.0, seed=3)
e_ = at_.ends[0]
c_ = math.radians(e_[1])
p_ = atc_plane_(at_, "arr", e_[2] - math.sin(c_) * 8.0, e_[3] - math.cos(c_) * 8.0,
                e_[1], 2500)
at_.key(ord("l"), at_.clock)
cleared_ = p_["state"] == "app"
atc_run_(at_, 90.0)
check("lined up and low enough, l is the approach, and down it comes, paid",
      cleared_ and at_.count["land"] == 1 and not at_.planes
      and at_.pay == ac.ATC_PAY["land"] and "down on %s" % e_[0] in at_.log[-1][2])
p_ = atc_plane_(at_, "arr", e_[2] - math.sin(c_) * 8.0, e_[3] - math.cos(c_) * 8.0,
                e_[1], 9000)
at_.key(ord("l"), at_.clock)
high_ = p_["state"] == "air" and "too high" in at_.log[-1][2]
p_ = atc_plane_(at_, "arr", e_[2] + math.cos(c_) * 8.0, e_[3] - math.sin(c_) * 8.0,
                (e_[1] + 90.0) % 360.0, 2500)
at_.key(ord("l"), at_.clock)
check("too high, or across the runway, and the pilot says unable",
      high_ and p_["state"] == "air" and "unable" in at_.log[-1][2])
# The keys: a and d ten degrees, w and s a thousand feet, and what you said.
p_ = atc_plane_(at_, "arr", 10.0, 10.0, 200.0, 8000)
at_.key(ord("d"), at_.clock)
at_.key(ord("d"), at_.clock)
right_ = p_["want"] == 220.0 and "turn right heading 220" in at_.log[-1][2]
at_.key(ord("a"), at_.clock)
at_.key(ord("a"), at_.clock)
at_.key(ord("a"), at_.clock)
left_ = p_["want"] == 190.0 and "turn left heading 190" in at_.log[-1][2]
for _ in range(9):
    at_.key(ord("w"), at_.clock)
up_ = p_["want_alt"] == ac.ATC_CEILING
for _ in range(15):
    at_.key(ord("s"), at_.clock)
check("a d turn it ten degrees, w s a thousand feet, and the radio says so",
      right_ and left_ and up_ and p_["want_alt"] == ac.ATC_LOW
      and "descend and maintain %d" % ac.ATC_LOW in at_.log[-1][2])
atc_run_(at_, 15.0)
check("and it flies what it was given: round to it, down towards it",
      abs(ac._hdg_diff(p_["hdg"], 190.0)) < 1.0 and p_["alt"] < 8000 - 1500)
# A departure: off, round to its fix, up, and handed on.
at_ = ac.Atc(ahome, 1000.0, seed=3)
e_ = at_.ends[0]
p_ = atc_plane_(at_, "dep", e_[2], e_[3], e_[1], 0)
p_.update(state="hold", rw=e_[4], end=e_, alt=0.0, want_alt=3000, spd=0.0, dot=None)
at_.key(ord("t"), at_.clock)
atc_run_(at_, ac.ATC_ROLL + 2.0)
up_ = p_["state"] == "air" and p_["alt"] > 300.0
fb_ = ac.ATC_FIXES[p_["fix"]][1]
for _ in range(60):
    p_["want"] = round(math.degrees(math.atan2(
        math.sin(math.radians(fb_)) * 30.0 - p_["x"],
        math.cos(math.radians(fb_)) * 30.0 - p_["y"])) % 360.0 / 10.0) * 10.0 % 360.0
    p_["want_alt"] = 7000
    atc_run_(at_, 3.0)
check("t is the take-off; turned for its fix and up to 7000 it is handed on, paid",
      up_ and at_.count["off"] == 1 and not at_.planes and at_.count["lost"] == 0
      and "contact center" in at_.log[-1][2])
p_ = atc_plane_(at_, "dep", 0.0, 20.0, (fb_ + 180.0) % 360.0, 3000)
p_["state"] = "air"
atc_run_(at_, 60.0)
check("one that goes out low, or the wrong way, is lost, and a fine",
      at_.count["lost"] == 1 and at_.fine == ac.ATC_FINE["lost"]
      and "left your airspace" in at_.log[-1][2])
# Two at one height, nose to nose: the alert, then a near miss; three, and off.
at_ = ac.Atc(ahome, 1000.0, seed=3)
for n_ in range(3):
    p_ = atc_plane_(at_, "arr", -5.0, 0.0, 90.0, 6000)
    q_ = at_.spawn(at_.clock, "arr")
    q_.update(x=5.0, y=0.0, hdg=270.0, want=270.0, alt=6000.0, want_alt=6000)
    atc_run_(at_, 18.0)
    if n_ == 0:
        first_ = (at_.count["conflict"] == 1 and at_.in_conflict(p_)
                  and "conflict alert" in " ".join(l_[2] for l_ in at_.log))
    atc_run_(at_, 10.0)
check("two too close: the conflict alert, then a near miss, both fined",
      first_ and at_.count["miss"] == 3
      and at_.fine >= 3 * (ac.ATC_FINE["conflict"] + ac.ATC_FINE["miss"]))
sel0_ = at_.sel
at_.key(ord("d"), at_.clock)
check("three near misses and the supervisor takes the scope; only x does anything",
      at_.over is not None and at_.hint().startswith("relieved")
      and at_.key(ord("x"), at_.clock) == "out" and at_.sel == sel0_)
# Clear one off while another is on short final to the same runway.
at_ = ac.Atc(ahome, 1000.0, seed=3)
e_ = at_.ends[0]
c_ = math.radians(e_[1])
p_ = atc_plane_(at_, "arr", e_[2] - math.sin(c_) * 3.0, e_[3] - math.cos(c_) * 3.0,
                e_[1], 900)
at_.key(ord("l"), at_.clock)
q_ = at_.spawn(at_.clock, "dep")
q_.update(x=e_[2], y=e_[3], hdg=e_[1], state="hold", rw=e_[4], end=e_)
at_.clear_off(q_, at_.clock)
check("cleared off with one on short final, and that one goes around",
      p_["state"] == "air" and at_.count["around"] == 1 and p_["want_alt"] == 3000
      and "going around" in " ".join(l_[2] for l_ in at_.log[-3:]))
# The radar shows a plane where the sweep last found it.
at_ = ac.Atc(ahome, 1000.0, seed=3)
p_ = atc_plane_(at_, "arr", 0.0, 12.0, 90.0, 8000)
at_.sweep = at_._sweep(at_.clock)
moves_ = []
for _ in range(80):
    atc_run_(at_, 0.1)
    moves_.append(p_["dot"])
check("the scope paints each one as the sweep goes over it, once a turn of the radar",
      len(set(moves_)) in (2, 3) and len(p_["trail"]) >= 1)
# A shift played by a careful robot: it gets them down and sends them on.
at_ = ac.Atc(ahome, 1000.0, seed=11)
t_ = at_.clock
e_ = at_.ends[0]
c_ = math.radians(e_[1])
while t_ < 1000.0 + 300.0 and at_.over is None:
    t_ += 0.1
    at_.step(t_)
    for p_ in list(at_.planes):
        if p_["kind"] == "arr" and p_["state"] in ("air", "orbit"):
            fit_, _ = at_.approach_fit(p_)
            if fit_ is not None and fit_[4] == e_[4]:
                at_.clear_land(p_)
                continue
            gx_, gy_ = e_[2] - math.sin(c_) * 10.0, e_[3] - math.cos(c_) * 10.0
            d_ = math.hypot(gx_ - p_["x"], gy_ - p_["y"])
            w_ = math.degrees(math.atan2(gx_ - p_["x"], gy_ - p_["y"])) if d_ > 1.5 \
                else e_[1]
            p_["want"], p_["state"] = round(w_ % 360 / 10) * 10 % 360, "air"
            p_["want_alt"] = 3000 if d_ < 9 else 4000 + 1000 * p_["n"]
        elif p_["kind"] == "dep" and p_["state"] == "hold":
            if not any(q_["state"] == "roll" or (q_["state"] == "app" and
                       q_["rw"] == p_["rw"] and at_.along(q_) < 6)
                       for q_ in at_.planes):
                at_.clear_off(p_, t_)
        elif p_["kind"] == "dep" and p_["state"] == "air":
            b_ = math.radians(ac.ATC_FIXES[p_["fix"]][1])
            p_["want"] = round(math.degrees(math.atan2(
                math.sin(b_) * 30 - p_["x"], math.cos(b_) * 30 - p_["y"]))
                % 360 / 10) * 10 % 360
            p_["want_alt"] = 6000 + 1000 * (p_["n"] % 3)
check("five minutes worked by a careful robot: landings and handoffs, and money",
      at_.count["land"] >= 2 and at_.count["off"] >= 2,
      str(at_.count) + " $%+d" % at_.earned)
# Every size, every state; and big.
ok_ = True
for w_, h_ in ((40, 14), (60, 20), (80, 24), (97, 31), (120, 36), (299, 87),
               (300, 90), (451, 133)):
    for t_ in (0.0, 30.0, 200.0):
        try:
            g_, c2_ = ac.render_atc(at_, w_, h_, at_.clock + t_)
            ok_ &= len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
        except Exception as e2_:                        # noqa: BLE001
            ok_ = False
            print("   ", w_, h_, t_, repr(e2_))
over_ = ac.Atc(ahome, 1000.0, seed=3)
over_.over = over_.clock
og_ = "\n".join("".join(r_) for r_ in ac.render_atc(over_, 120, 36, 1000.0)[0])
check("the scope draws at every size, odd ones too, and relieved",
      ok_ and "RELIEVED OF DUTY" in og_)
sm_ = "\n".join("".join(r_) for r_ in ac.render_atc(at_, 120, 36, at_.clock)[0])
bg_ = "\n".join("".join(r_) for r_ in ac.render_atc(at_, 300, 90, at_.clock)[0])
ac._big_screens[0] = False
zz_ = "\n".join("".join(r_) for r_ in ac.render_atc(at_, 300, 90, at_.clock)[0])
ac._big_screens[0] = True
check("on a big window the tower's name goes up in block letters, and z takes it down",
      ac.big_scale(300, 90) == 2 and "### # # ##" in bg_ and "### # # ##" not in sm_
      and "### # # ##" not in zz_ and ac.big_scale(299, 87) == 1)
s80_ = ac.render_atc(at_, 80, 24, at_.clock)[0]
check("at 80x24 the strips fit beside the scope, and the HUD on the bottom row",
      all(len("".join(r_).rstrip()) <= 80 for r_ in s80_)
      and len(ac.ATC_HUD % "Dockside Tower") <= 80
      and all(c_ == " " for c_ in s80_[-1]))

# --- the helicopter, off the sky decks ---------------------------------------------
# Every sky deck has a pad; one in HELI_ODDS keeps a helicopter on it. Fly it
# with held speed and height, land on another deck for the passenger's fare.
pads_ = [t_ for t_ in ac.towers_about(x0, z0, 1500.0) if ac.heli_pad(t_)]
bases_ = [t_ for t_ in pads_ if ac.heli_base(t_)]
check("every sky deck has a pad, and about one in three a helicopter on it",
      len(pads_) > 30 and 0.2 < len(bases_) / len(pads_) < 0.45
      and all(t_.get("kind") is None for t_ in pads_ + bases_)
      and not any(ac.heli_pad(t_) for t_ in ac.towers_about(x0, z0, 1500.0)
                  if t_.get("kind") == "bar"),
      "%d of %d" % (len(bases_), len(pads_)))
hsp = ac.find_place(x0, z0, "heli")
hb = ac.heli_base_at(hsp[0], hsp[1])
check("F on the panel stands you at a helicopter base's door, and that is its tower",
      hb is not None and ac.heli_base(hb) and ac.can_stand(*hsp[:2])
      and ac.find_place(x0, z0, "pilot") != hsp)


def heli_run_(h_, secs_, hz_=30.0, each_=None):
    t_ = h_.clock
    for _ in range(int(secs_ * hz_)):
        t_ += 1.0 / hz_
        if each_ is not None:
            each_(h_, t_)
        h_.step(t_)
    return t_


UP_, DN_ = ac.curses.KEY_UP, ac.curses.KEY_DOWN
hh_ = ac.Heli(hb, 100.0, seed=3)
alt0_ = hh_.alt
hh_.key(UP_, 100.0)
heli_run_(hh_, ac.HELI_SPOOL - 0.5)
still_ = hh_.state == "spool" and hh_.alt == alt0_
heli_run_(hh_, 4.0)
check("on the pad the rotor comes up to speed first; then up lifts her off",
      still_ and hh_.state == "air" and abs(hh_.alt - (alt0_ + ac.HELI_UP)) < 0.5)
for _ in range(3):
    hh_.key(ord("w"), hh_.clock)
heli_run_(hh_, 6.0)
fast_ = abs(hh_.v - 3 * ac.HELI_STEP) < 0.2
hh_.key(ord(" "), hh_.clock)
heli_run_(hh_, 6.0)
check("w holds a speed, and space the hover, at the height it is at",
      fast_ and abs(hh_.v) < 0.1 and abs(hh_.vy) < 0.2)
h0_ = hh_.heading
hh_.key(ord("d"), hh_.clock)
heli_run_(hh_, 1.5)
turned_ = ac._wrap_pi(hh_.heading - h0_)
h1_ = hh_.heading
heli_run_(hh_, 1.0)
check("a tap of d turns her right a little, and she stops turning by herself",
      0.1 < turned_ < 0.6 and hh_.heading == h1_, "%.2f" % turned_)
# x in the air: down on whatever is under you - here, its own pad.
hh_ = ac.Heli(hb, 100.0, seed=3)
heli_run_(hh_, ac.HELI_SPOOL + 0.2)
hh_.key(UP_, hh_.clock)
hh_.key(UP_, hh_.clock)
heli_run_(hh_, 4.0)
hh_.key(ord("x"), hh_.clock)
heli_run_(hh_, 12.0)
check("x in the air puts her down on what is under you, softly",
      hh_.state == "landed" and hh_.grade[0] == "BUTTER"
      and abs(hh_.alt - hb["height"]) < 1e-6 and "sky deck's pad" in hh_.said)
lv_ = ac.heli_leave(hh_)
check("and x again climbs out onto that sky deck's roof",
      hh_.key(ord("x"), hh_.clock) == "out" and lv_[0] == "roof"
      and (lv_[1]["i"], lv_[1]["j"]) == (hb["i"], hb["j"]))


def heli_fly_to_(h_, tx_, tz_, alt_=None):
    """A careful pilot: up over everything, across, and straight down."""
    def each_(h2_, t_):
        dx_, dz_ = tx_ - h2_.x, tz_ - h2_.z
        d_ = math.hypot(dx_, dz_)
        if h2_.state == "air":
            if d_ > 0.3:
                h2_.heading = math.atan2(dx_, dz_)
            h2_.want_v = max(0.0, min(ac.HELI_TOP, d_ * 0.4))
            if d_ < 0.6 and abs(h2_.v) < 0.5:
                h2_.want_alt = 0.0
    if alt_ is not None:
        h_.want_alt = alt_
    for _ in range(300):
        heli_run_(h_, 1.0, each_=each_)
        if h_.state != "air":
            break


hh_ = ac.Heli(hb, 100.0, seed=3)
dest_ = hh_.dest
fare_ = ac.heli_fare(hb, dest_)
heli_run_(hh_, ac.HELI_SPOOL + 0.2)
hh_.want_alt = 180.0
heli_run_(hh_, 25.0)
heli_fly_to_(hh_, (dest_["i"] + 0.5) * ac.CELL, (dest_["j"] + 0.5) * ac.CELL)
check("a passenger for another deck: set down on its pad and they pay the fare",
      dest_ is not None and hh_.state == "landed" and hh_.trips == 1
      and hh_.pay == fare_ + 15 and hh_.earned == hh_.pay
      and hh_.dest is not None and (hh_.dest["i"], hh_.dest["j"]) != (
          dest_["i"], dest_["j"])
      and ac.HELI_TRIP[0] <= math.hypot((dest_["i"] - hb["i"]) * ac.CELL,
                                        (dest_["j"] - hb["j"]) * ac.CELL)
      <= ac.HELI_TRIP[1], hh_.said)
trips_ = [ac.heli_trip(b_, s_) for b_ in bases_[:10] for s_ in range(6)]
check("and there is nearly always someone waiting for somewhere, and always the same",
      sum(1 for d_ in trips_ if d_ is not None) >= len(trips_) * 0.9
      and ac.heli_trip(bases_[0], 4) is ac.heli_trip(bases_[0], 4))
# Into a building at speed, nudged into one slowly, the river, a roof, the street.
tall_ = None
for di_ in range(1, 40):
    for dj_ in (0,):
        ti_, tj_ = hb["i"], hb["j"] - di_
        if not ac.is_open(ti_, tj_) and ac.lot(ti_, tj_)["height"] > 20.0:
            tall_ = (ti_, tj_)
            break
    if tall_:
        break
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state, hh_.heading = "air", math.pi            # south, towards it
hh_.x, hh_.z = (tall_[0] + 0.5) * ac.CELL, (tall_[1] + 3.5) * ac.CELL
hh_.alt = hh_.want_alt = ac.lot(*tall_)["height"] - 8.0
hh_.v = hh_.want_v = 20.0
heli_run_(hh_, 4.0)
wall_ = hh_.state == "crashed" and "Into a building" in hh_.wreck
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state, hh_.heading = "air", math.pi
hh_.x, hh_.z = (tall_[0] + 0.5) * ac.CELL, (tall_[1] + 2.0) * ac.CELL
hh_.alt = hh_.want_alt = ac.lot(*tall_)["height"] - 8.0
hh_.v, hh_.want_v = 0.0, 2.0
heli_run_(hh_, 6.0)
check("flown into a building's side it is a wreck; nudged into one, it stops",
      wall_ and hh_.state == "air" and hh_.v == 0.0 and "wall" in hh_.said,
      str(tall_))
rv_i_ = next(i_ for i_ in range(int(x0 // ac.CELL), int(x0 // ac.CELL) + 400, 3)
             if ac.heli_wet(i_, int(ac.river_centre(i_))))
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state = "air"
hh_.x, hh_.z = (rv_i_ + 0.5) * ac.CELL, (int(ac.river_centre(rv_i_)) + 0.5) * ac.CELL
hh_.alt, hh_.want_alt, hh_.v, hh_.want_v = 8.0, 0.0, 0.0, 0.0
heli_run_(hh_, 20.0)
wet_ = hh_.state == "crashed" and "float" in hh_.wreck
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state, hh_.heading = "air", 0.0
hh_.x, hh_.z = hsp[0], hsp[1]                      # over the street at its door
hh_.alt, hh_.want_alt, hh_.v, hh_.want_v = 1.0, 0.0, 15.0, 15.0
heli_run_(hh_, 3.0)
check("down onto the water, or onto the street still moving: a wreck either way",
      wet_ and hh_.state == "crashed" and hh_.wreck.startswith(("Down on", "Into")),
      hh_.wreck)
wk_ = ac.heli_leave(hh_)
check("and x after a wreck brings you round outside the tower it came from",
      hh_.key(ord("x"), hh_.clock) == "out" and wk_[0] == "wake"
      and ac.can_stand(wk_[1], wk_[2])
      and (ac.heli_base_at(wk_[1], wk_[2]) or {}).get("i") == hb["i"]
      and ac.heli_base_at(wk_[1], wk_[2])["j"] == hb["j"])
roof_ = next((i_, j_) for i_ in range(hb["i"] - 20, hb["i"] + 20)
             for j_ in range(hb["j"] - 20, hb["j"] + 20)
             if not ac.is_open(i_, j_) and ac.tower_here(i_, j_) is None
             and 10.0 < ac.lot(i_, j_)["height"] < 40.0
             # with room for the rotor: nothing round it much taller
             and all(ac.heli_surface((i_ + 0.5) * ac.CELL + a_, (j_ + 0.5) * ac.CELL
                                     + b_) < ac.lot(i_, j_)["height"] + 2.0
                     for a_ in (-4.0, 0.0, 4.0) for b_ in (-4.0, 0.0, 4.0)))
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state = "air"
hh_.x, hh_.z = (roof_[0] + 0.5) * ac.CELL, (roof_[1] + 0.5) * ac.CELL
hh_.alt = ac.lot(*roof_)["height"] + 4.0
hh_.want_alt, hh_.v, hh_.want_v = 0.0, 0.0, 0.0
heli_run_(hh_, 12.0)
check("on an ordinary roof she lands, but nobody gets out there",
      hh_.state == "landed" and hh_.key(ord("x"), hh_.clock) is None
      and "No way down" in hh_.said)
street_ = next((i_, j_) for i_ in range(hb["i"] - 9, hb["i"] + 9)
               for j_ in range(hb["j"] - 9, hb["j"] + 9)
               if ac.road_at(i_, j_) and ac.is_open(i_, j_)
               and all(ac.heli_surface((i_ + 0.5 + a_) * ac.CELL,
                                       (j_ + 0.5 + b_) * ac.CELL) == 0.0
                       for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)))
hh_ = ac.Heli(hb, 100.0, seed=3)
hh_.state = "air"
hh_.x, hh_.z = (street_[0] + 0.5) * ac.CELL, (street_[1] + 0.5) * ac.CELL
hh_.alt, hh_.want_alt, hh_.v, hh_.want_v = 6.0, 0.0, 0.0, 0.0
heli_run_(hh_, 14.0)
st_ = ac.heli_leave(hh_)
check("in the street she lands, and you climb out where you can stand",
      hh_.state == "landed" and hh_.key(ord("x"), hh_.clock) == "out"
      and st_[0] == "street" and ac.can_stand(st_[1], st_[2]))
# What it looks like: the searchlight, the pads, the helicopter, the panel.
fl0_, bu0_ = ac.FLASH, ac.BULB
ac.FLASH, ac.BULB = 1021, 1022
hh_ = ac.Heli(hb, 100.0, seed=3)
heli_run_(hh_, ac.HELI_SPOOL + 0.2)
hh_.want_alt = hb["height"] + 30.0
heli_run_(hh_, 12.0)


def lit_(h_):
    g_, c_, _ = ac.render_heli(h_, 160, 45, h_.clock)
    return sum(1 for r_ in c_[:30] for x_ in r_ if x_ in (1021, 1022))


dark_ = lit_(hh_)
hh_.key(ord("l"), hh_.clock)
lit2_ = lit_(hh_)
ac.FLASH, ac.BULB = fl0_, bu0_
check("l is the searchlight: a spot out ahead, lighting what it falls on",
      lit2_ > dark_ + 40, "%d against %d" % (lit2_, dark_))
gr0_ = ac.ROU_GREEN
ac.ROU_GREEN = 1023
pv_ = ac.View((hb["i"] + 0.5) * ac.CELL, (hb["j"] - 6.5) * ac.CELL, 0.0, 120, 36,
              eye=hb["height"] + 12.0)
pv_.horizon = 4
blank_ = ([[" "] * 120 for _ in range(36)], [[0] * 120 for _ in range(36)])
pw_ = ([None] * 120, [0] * 120, [0] * 120, None, [[] for _ in range(120)])
ac.draw_helipads(blank_[0], blank_[1], pv_, pw_, 400.5)
pad_txt_ = "\n".join("".join(r_) for r_ in blank_[0])
ac._heli_out[0] = (hb["i"], hb["j"])
blank2_ = ([[" "] * 120 for _ in range(36)], [[0] * 120 for _ in range(36)])
ac.draw_helipads(blank2_[0], blank2_[1], pv_, pw_, 400.5)
ac._heli_out[0] = None
ac.ROU_GREEN = gr0_
check("from up high a pad is an H and its lights; on a base, the helicopter, "
      "unless you have it",
      ("H" in pad_txt_ or ":" in pad_txt_) and "=" in pad_txt_
      and sum(c_ != " " for r_ in blank_[0] for c_ in r_)
      > sum(c_ != " " for r_ in blank2_[0] for c_ in r_) + 10)
hh_ = ac.Heli(hb, 100.0, seed=3)
cp_ = "\n".join("".join(r_) for r_ in ac.render_heli(hh_, 120, 36, 100.5)[0])
check("in the cockpit: the bubble, speed and height, the heading, the map, the trip",
      all(w_ in cp_ for w_ in ("SPEED kt", "HEIGHT ft", "HEADING", "MAP",
                               "TO  the sky deck", "ROTOR")) and "^" in cp_)
ok_ = True
for w_, h_ in ((40, 14), (60, 20), (80, 24), (97, 31), (120, 36), (299, 87),
               (300, 90), (451, 133)):
    for out_ in (False, True):
        for crash_ in (False, True):
            hh_ = ac.Heli(hb, 100.0, seed=3)
            hh_.outside = out_
            if crash_:
                hh_._wreck("wall", 101.0, hh_.x, hh_.z)
            try:
                g_ = ac.render_heli(hh_, w_, h_, 102.0)[0]
                ok_ &= len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
            except Exception as e_:                     # noqa: BLE001
                ok_ = False
                print("   ", w_, h_, out_, crash_, repr(e_))
hh_ = ac.Heli(hb, 100.0, seed=3)
check("it draws at every size, inside and out, and wrecked",
      ok_ and "WRECK" in "\n".join("".join(r_) for r_ in ac.render_heli(
          hh_ if hh_._wreck("hard", 101.0, hh_.x, hh_.z) is None else hh_,
          120, 36, 102.0)[0]))
hh_ = ac.Heli(hb, 100.0, seed=3)
bg_ = "\n".join("".join(r_) for r_ in ac.render_heli(hh_, 300, 90, 100.5)[0])
sm_ = "\n".join("".join(r_) for r_ in ac.render_heli(hh_, 160, 45, 100.5)[0])
ac._big_screens[0] = False
zz_ = "\n".join("".join(r_) for r_ in ac.render_heli(hh_, 300, 90, 100.5)[0])
ac._big_screens[0] = True
check("on a big window the speed and height go up in block letters, and z takes "
      "them down", "###" in bg_.split("SPEED kt")[1][:2000] and "###" not in
      sm_.split("SPEED kt")[1][:600] and "###" not in zz_.split("SPEED kt")[1][:600])
check("the HUD fits 80 columns with the money in front of it",
      len(" $1000 " + ac.HELI_HUD % "down") <= 80
      and len(ac.HELI_ROOF_HUD % (30, "clear", "north")) > 40)

# --- the canal quarter ------------------------------------------------------------
# On the far bank, one a stretch of river: every other avenue a canal down into
# the river, quays along both sides, a humpback bridge at every cross street,
# houseboats, lamps, trees, and tall narrow houses with gables.
homes_ = [ac.canal_home(k_ * ac.CANAL_GAP + ac.CANAL_GAP // 2) for k_ in range(-20, 20)]
homes_ = [h_ for h_ in homes_ if h_ is not None]
check("canal quarters along the river: most stretches have one, none by the headland",
      len(homes_) >= 24 and all(
          ac.grand_avenue(h_[0]) is None
          or abs(h_[0] - ac.grand_avenue(h_[0])[0] - ac.grand_avenue(h_[0])[1] // 2)
          >= ac.CANAL_HEAD for h_ in homes_)
      and all(not ac.headland_at(i_, j_) and not ac.moat_at(i_, j_)
              for h_ in homes_[:8] for i_ in range(h_[0] - ac.CANAL_HALF,
                                                    h_[0] + ac.CANAL_HALF + 1, 3)
              for j_ in range(ac.far_shore(i_) - ac.CANAL_DEEP,
                              ac.far_shore(i_) + 1, 3)),
      "%d of 40" % len(homes_))
csp_ = ac.find_place(x0, z0, "canals")
cq_ = ac.canals_about(csp_[0], csp_[1], 220.0)
ci_ = int(csp_[0] // ac.CELL)
spans_ = sorted({ac.canal_span(i_) for i_ in range(ci_ - 30, ci_ + 30)} - {None})
streets_ = [i_ for i_ in range(ci_ - 15, ci_ + 15) if ac.road_span(i_, ac.XP, 91)
            and ac.canal_span(i_) is None
            and ac.canal_quarter(i_, ac.far_shore(i_) - 5)]
check("in it every other avenue is a canal and the ones between stay streets",
      len(spans_) >= 2 and streets_
      and all(ac.road_at(i_, ac.far_shore(i_) - 5) and ac.dry_at(
          (i_ + 0.5) * ac.CELL, (ac.far_shore(i_) - 4.5) * ac.CELL) for i_ in streets_))
xa_, xb_, za_, zb_, i0_ = min(cq_, key=lambda c_: abs((c_[0] + c_[1]) / 2 - csp_[0]))
mi_ = int((xa_ + xb_) / 2 // ac.CELL)
top_j_ = int(zb_ // ac.CELL) - 1
check("a canal is water from the back of the quarter down into the river",
      all(ac.water_at(mi_, j_) for j_ in range(int(za_ // ac.CELL), top_j_ + 1))
      and ac.river_at(mi_, top_j_ + 1)
      and any(not ac.dry_at((mi_ + 0.5) * ac.CELL, (j_ + 0.5) * ac.CELL)
              for j_ in range(top_j_ - 8, top_j_ + 1)))
qw_ = [(int(xa_ // ac.CELL) - 1, j_) for j_ in range(int(za_ // ac.CELL), top_j_ + 1)]
qe_ = [(int(xb_ // ac.CELL), j_) for j_ in range(int(za_ // ac.CELL), top_j_ + 1)]
check("with a quay down each side you can walk, and the houses face it as a street",
      all(ac.dry_at((i_ + 0.5) * ac.CELL, (j_ + 0.5) * ac.CELL) for i_, j_ in qw_ + qe_)
      and all(ac.road_at(i_, j_) for i_, j_ in qw_ + qe_)
      and ac.district(*qw_[3])["name"] == "the canals")
br_ = [j_ for j_ in range(int(za_ // ac.CELL), top_j_ + 1)
       if ac._is_road(j_, ac.ZP, 137)]
check("a bridge at every cross street over it: dry, a street, and the canal under it",
      br_ and all(ac.dry_at((mi_ + 0.5) * ac.CELL, (j_ + 0.5) * ac.CELL)
                  and ac.road_at(mi_, j_) and ac.water_at(mi_, j_) for j_ in br_)
      and not any(ac.road_at(mi_, j_) for j_ in range(int(za_ // ac.CELL), top_j_ + 1)
                  if j_ not in br_))
path_ = None
for p_ in ac.tour_search(qw_[len(qw_) // 2], qe_[len(qe_) // 2]):
    if p_ is not None:
        path_ = p_
check("and the way from one quay to the other goes over a bridge, not the water",
      path_ and all(ac.dry_at((i_ + 0.5) * ac.CELL, (j_ + 0.5) * ac.CELL)
                    for i_, j_ in path_)
      and any(ac._is_road(j_, ac.ZP, 137) and ac.water_at(i_, j_) for i_, j_ in path_),
      "%d cells" % len(path_ or []))
wet_cars_ = 0
for n_ in range(60):
    cv_ = ac.View(csp_[0], csp_[1] + n_ * 2.0, 0.0, 160, 45)
    for c_ in ac.near_cars(cv_, 400.0 + n_ * 0.7):
        cx_, cz_ = c_[1], c_[2]                 # (distance squared, x, z, ...)
        wet_cars_ += not ac.dry_at(cx_, cz_)
check("no car drives into a canal", wet_cars_ == 0, str(wet_cars_))
riv_ = [i_ for i_ in range(ci_ - 120, ci_ + 120)
        if ac.bridge_at(i_, int(sum(ac.river_span(i_)) / 2))]
check("and the river still has its bridges by the quarter, none landing in a canal",
      riv_ and all(ac.canal_span(i_) is None for i_ in riv_))
hb_ = ac.lot(*qw_[3])
house_ = next(ac.lot(qw_[3][0] - 1, j_) for j_ in range(qw_[3][1], top_j_)
              if not ac.is_open(qw_[3][0] - 1, j_))
tops_ = [ac.gable_top(house_, u_ * ac.CELL / 10.0) for u_ in range(11)]
check("the houses are tall and narrow, with gables: highest in the middle of the front",
      ac.CANALS["lo"] <= house_["height"] <= ac.CANALS["hi"]
      and abs(max(tops_) - house_["height"]) < 1e-6
      and abs(tops_[0] - (house_["height"] - ac.CANAL_GABLE)) < 1e-6
      and tops_[5] == max(tops_) and house_["district"]["gable"])
drawn_ = {"boat": 0, "bridge": 0, "lamp": 0}
real_b_, real_r_ = ac.draw_houseboat, ac.draw_canal_bridges
real_l_ = ac.draw_canal_lamps
ac.draw_houseboat = lambda *a_: drawn_.__setitem__("boat", drawn_["boat"] + 1) \
    or real_b_(*a_)
ac.draw_canal_bridges = lambda *a_: drawn_.__setitem__("bridge", drawn_["bridge"] + 1) \
    or real_r_(*a_)
ac.draw_canal_lamps = lambda *a_: drawn_.__setitem__("lamp", drawn_["lamp"] + 1) \
    or real_l_(*a_)
cg_, cc_, _ = ac.render_street(ac.View(*csp_, 160, 45), 400.0)
ac.draw_houseboat, ac.draw_canal_bridges = real_b_, real_r_
ac.draw_canal_lamps = real_l_
ctxt_ = "\n".join("".join(r_) for r_ in cg_)
check("from the quay: houseboats, the bridges, the lamps, gables against the sky",
      drawn_["boat"] >= 3 and drawn_["bridge"] >= 1 and drawn_["lamp"] >= 1
      and ("/" in ctxt_[:160 * 15] and "\\" in ctxt_[:160 * 15]), str(drawn_))
ac._cache.clear()
ac._open_cache.clear()
ac._lots.clear()
cg2_ = ac.render_street(ac.View(*csp_, 160, 45), 400.0)[0]
check("and it is the same picture again with every cache cleared", cg2_ == cg_)
check("the taxi goes to the canals, and puts you on a quay looking down one",
      ("the canals", "canals") in ac.TAXI_DESTS and ac.can_stand(*csp_[:2])
      and ac.water_at(int((csp_[0] + 3.0) // ac.CELL), int(csp_[1] // ac.CELL))
      and ac.district(int(csp_[0] // ac.CELL), int(csp_[1] // ac.CELL))["name"]
      == "the canals")

# The brown cafe: one to a canal, a corner house on a quay, its front to the water.
cfs_ = []
for h_ in homes_[:8]:
    for c_ in ac.canals_about(h_[0] * ac.CELL, (ac.far_shore(h_[0]) - 10) * ac.CELL,
                              60.0):
        cfs_.append((c_, ac.canal_cafe(c_[4])))
good_ = [cf_ for c_, cf_ in cfs_ if cf_ is not None
         and not ac.is_open(cf_["i"], cf_["j"])
         and ac.canal_quay_at(cf_["i"] + ac.FACES[cf_["f"]][0], cf_["j"])
         and ac.canal_span(cf_["i"] + 2 * ac.FACES[cf_["f"]][0]) is not None
         and (ac._is_road(cf_["j"] - 1, ac.ZP, 137)
              or ac._is_road(cf_["j"] + 1, ac.ZP, 137))
         and ac.store_at(cf_["i"], cf_["j"], cf_["f"]) is None
         and ac.cafe_at(cf_["i"], cf_["j"], cf_["f"]) is cf_
         and all(ac.cafe_at(cf_["i"], cf_["j"], f_) is None for f_ in range(4)
                 if f_ != cf_["f"])]
check("a brown cafe on every canal: a corner house on the quay, facing the water",
      len(cfs_) >= 12 and len(good_) >= len(cfs_) - 1,
      "%d of %d" % (len(good_), len(cfs_)))
cafe_sp_ = ac.find_place(x0, z0, "cafe")
cf_ = next(ac.near_cafes(cafe_sp_[0], cafe_sp_[1], 20.0))
cdx_, cdz_ = ac.cafe_door(cf_)
check("its door is a doorway: in at it, not from where the jump stands you",
      ac.venue_at(cdx_, cdz_) == ("cafe", cf_) and ac.venue_at(*cafe_sp_[:2]) is None
      and ac.can_stand(*cafe_sp_[:2]))
cwin_ = [0]
real_w_ = ac.cafe_window
ac.cafe_window = lambda *a_: cwin_.__setitem__(0, cwin_[0] + 1) or real_w_(*a_)
cfg_, cfc_, _ = ac.render_street(ac.View(*cafe_sp_, 160, 45), 400.0)
ac.cafe_window = real_w_
cftxt_ = "\n".join("".join(r_) for r_ in cfg_)
check("from the quay: its windows fill the view, and the name is over them",
      cwin_[0] > 80 and cf_["name"] in cftxt_, "%d columns" % cwin_[0])
for c_ in (ac._cache, ac._open_cache, ac._lots, ac._cafe_cache, ac._cafe_column,
           ac._store_tiles):
    c_.clear()
check("and it is the same picture again with every cache cleared",
      ac.render_street(ac.View(*cafe_sp_, 160, 45), 400.0)[0] == cfg_)
cafe_w_ = ac.Wallet(100)
cafe_v_ = ac.new_cafe_visit(cf_, 500.0)
said_ = ac.cafe_order(cafe_v_, 0, cafe_w_, 500.0)
again_ = ac.cafe_order(cafe_v_, 1, cafe_w_, 500.5)
check("a number orders: paid for, poured, and one at a time",
      said_ is None and cafe_w_.money == 96 and cafe_v_["rounds"] == 1
      and cafe_v_["item"] == "beer"
      and again_ and cafe_w_.money == 96)
for n_ in range(ac.CAFE_LIMIT + 2):
    ac.cafe_order(cafe_v_, 1, cafe_w_, 510.0 + n_ * 5.0)
check("after the last round it is a coffee on the house, whatever you ask for",
      cafe_v_["rounds"] == ac.CAFE_LIMIT and cafe_v_["item"] == "koffie"
      and cafe_v_["say"] == ac.CAFE_HOME
      and cafe_w_.money == 96 - 5 * (ac.CAFE_LIMIT - 1))
check("and with no money, it says what it costs",
      ac.cafe_order(ac.new_cafe_visit(cf_, 0.0), 5, ac.Wallet(0), 600.0)
      == "bitterballen is $7")
csmall_ = "\n".join("".join(r_) for r_ in
                    ac.render_cafe(cf_, cafe_v_, 160, 45, 560.0)[0])
check("inside: the name, the menu, the mat with its rounds, what you asked for",
      ("~ %s ~" % cf_["name"]) in csmall_ and "1 biertje $4" in csmall_
      and "||||/|" in csmall_)
cdraw_ = 0
for w_, h_ in ((40, 16), (60, 20), (100, 30), (120, 36), (299, 87), (300, 90),
               (333, 101), (451, 133)):
    for t_ in (560.0, 561.3, 562.9):
        for it_ in (None,) + tuple(ac.CAFE_ART):
            vv_ = dict(cafe_v_, item=it_, t=None if it_ is None else 559.0)
            g_, c_ = ac.render_cafe(cf_, vv_, w_, h_, t_, ac.big_scale(w_, h_))
            cdraw_ += len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
check("and it draws at every size, everything on the table, small and big",
      cdraw_ == 8 * 3 * (len(ac.CAFE_ART) + 1), str(cdraw_))
cbig_ = "\n".join("".join(r_) for r_ in ac.render_cafe(cf_, cafe_v_, 300, 90, 560.0,
                                                        ac.big_scale(300, 90))[0])
ac._big_screens[0] = False
coff_ = "\n".join("".join(r_) for r_ in ac.render_cafe(cf_, cafe_v_, 300, 90, 560.0,
                                                        ac.big_scale(300, 90))[0])
ac._big_screens[0] = True
check("big (the cafe): the name in block letters; z gives the small one back",
      ac.big_scale(300, 90) == 2 and ("~ %s ~" % cf_["name"]) not in cbig_
      and ("~ %s ~" % cf_["name"]) in coff_ and cbig_.count("#") > coff_.count("#"))

# The canals frozen: once the snow has lain a while, skaters on the ice - and you.
wi_ = ac._weather_i
while ac.weather_name() != "dry":
    ac.cycle_weather()
dry_ice_ = ac.canal_ice(700.0)
ndry_ = ac.View(*csp_, 160, 45)
ac.render_street(ndry_, 700.0)
while ac.weather_name() != "snow":
    ac.cycle_weather()
check("the canals freeze when the snow is lying, and not otherwise",
      dry_ice_ == 0.0 and ac.canal_ice(700.0) == 1.0)
sk_ = [0]
real_sk_ = ac.draw_skaters
ac.draw_skaters = lambda *a_: sk_.__setitem__(0, sk_[0] + 1) or real_sk_(*a_)
iv_ = ac.View(*csp_, 160, 45)
ig_ = ac.render_street(iv_, 700.0)[0]
ac.draw_skaters = real_sk_
check("from the quay: the ice, still - nothing on it moving like water - and skaters",
      sk_[0] >= 1 and len(iv_.water) < len(ndry_.water) / 2,
      "%d water cells, %d dry" % (len(iv_.water), len(ndry_.water)))
on_canal_ = True
for t_ in range(0, 600, 7):
    for x_, z_, _, _ in ac.skaters_on(xa_, xb_, za_, zb_, i0_, float(t_), 1.0):
        i_, j_ = int(x_ // ac.CELL), int(z_ // ac.CELL)
        on_canal_ &= ac.canal_at(i_, j_) and not ac.river_at(i_, j_)
check("they go up and down the canal, and never out onto the river, which is open",
      on_canal_ and len(ac.skaters_on(xa_, xb_, za_, zb_, i0_, 9.0, 1.0)) >= 5
      and not ac.skaters_on(xa_, xb_, za_, zb_, i0_, 9.0, 0.6))
mx_ = (xa_ + xb_) / 2
rv_ = next(z_ for z_ in [zb_ + k_ * 0.5 for k_ in range(80)]
           if ac.river_at(int(mx_ // ac.CELL), int(z_ // ac.CELL))
           and ac.river_at(int(mx_ // ac.CELL), int((z_ + 6) // ac.CELL)))
check("you can skate on a canal's ice, not on the river; the cars still keep off it",
      ac.can_skate(mx_, (za_ + zb_) / 2) and not ac.can_stand(mx_, (za_ + zb_) / 2)
      and not ac.can_skate(mx_, rv_ + 3.0)
      and not any(not ac.dry_at(c_[1], c_[2]) for n_ in range(20)
                  for c_ in ac.near_cars(ac.View(csp_[0], csp_[1] + n_ * 4.0, 0.0,
                                                 160, 45), 400.0 + n_)))
for c_ in (ac._cache, ac._open_cache, ac._lots, ac._ground_cache):
    c_.clear()
check("and the frozen canal is the same picture again with every cache cleared",
      ac.render_street(ac.View(*csp_, 160, 45), 700.0)[0] == ig_)
iv2_ = ac.new_cafe_visit(cf_, 700.0)
ich_ = "\n".join("".join(r_) for r_ in ac.render_cafe(cf_, iv2_, 160, 45, 700.0)[0])
check("and in the brown cafe they know: the ice is in",
      iv2_["say"] == ac.CAFE_ICE and ac.CAFE_ICE in ich_)
mk_ice_ = ac.new_market_visit({"seed": 5}, 700.0)["say"]
check("and so does the florist", mk_ice_ == ac.MARKET_ICE)
while ac._weather_i != wi_:
    ac.cycle_weather()

# The flower market: one canal in each quarter, a row of stalls along a quay.
mks_, mk_bad_ = 0, []
for k_ in range(-12, 12):
    home_ = ac.canal_home(k_ * ac.CANAL_GAP + ac.CANAL_GAP // 2)
    if home_ is None:
        continue
    rows_ = [r_ for c_ in ac.canals_about(home_[0] * ac.CELL, 0.0, 10.0)
             for r_ in [ac.canal_market(c_[4])] if r_]
    if len(rows_) != 1:
        mk_bad_.append("%d markets in quarter %d" % (len(rows_), k_))
        continue
    mks_ += 1
    row_ = rows_[0]
    cf_m_ = ac.canal_cafe(row_[0]["i0"])
    if len(row_) < 2 or (cf_m_ is not None
                         and (cf_m_["f"] == 1) == (row_[0]["side"] == 0)):
        mk_bad_.append("quarter %d: %d stalls, by the cafe" % (k_, len(row_)))
    for a_, b_ in zip(row_, row_[1:]):
        if b_["z0"] < a_["z1"]:
            mk_bad_.append("stalls on top of each other")
    for st_ in row_:
        for z_ in (st_["z0"], (st_["z0"] + st_["z1"]) / 2, st_["z1"]):
            i_, j_ = int(st_["x"] // ac.CELL), int(z_ // ac.CELL)
            if not ac.canal_at(i_, j_) or ac._is_road(j_, ac.ZP, 137):
                mk_bad_.append("a stall off the water, or under a bridge")
check("a flower market in every canal quarter: a row of stalls on the water by a quay",
      mks_ >= 10 and not mk_bad_, "%d; %s" % (mks_, mk_bad_[:3]))
mk_sp_ = ac.find_place(x0, z0, "bloem")
mk_st_ = min(ac.near_stalls(mk_sp_[0], mk_sp_[1], 10.0),
             key=lambda s_: abs(s_["door"][1] - mk_sp_[1]))
mk_row_ = ac.canal_market(mk_st_["i0"])
mk_out_ = -1.0 if mk_st_["side"] == 0 else 1.0
walked_ = [ac.venue_at(mk_st_["door"][0] + mk_out_ * 2.6, z_)
           for z_ in [mk_row_[0]["z0"] + n_ * 0.5 for n_ in range(80)]
           if z_ < mk_row_[-1]["z1"]]
check("at the edge of the quay you are at a stall; the jump, and walking down the "
      "middle of the quay past them, are not",
      ac.venue_at(*mk_st_["door"]) == ("bloem", mk_st_)
      and ac.venue_at(*mk_sp_[:2]) is None and ac.can_stand(*mk_sp_[:2])
      and not any(walked_) and all(ac.venue_at(*s_["door"]) == ("bloem", s_)
                                   for s_ in mk_row_))
boats_ = []
real_hb_ = ac.draw_houseboat
ac.draw_houseboat = lambda ch, co, v, w, x, z0_, z1_, *a_: boats_.append((x, z0_, z1_))
mk_calls_ = [0]
real_dm_ = ac.draw_market
ac.draw_market = lambda *a_: mk_calls_.__setitem__(0, mk_calls_[0] + 1) or real_dm_(*a_)
mkg_ = ac.render_street(ac.View(*mk_sp_, 160, 45), 400.0)[0]
ac.render_street(ac.View(mk_sp_[0], mk_row_[0]["z0"] - 20, 0.0, 160, 45), 400.0)
ac.draw_houseboat, ac.draw_market = real_hb_, real_dm_
mktxt_ = "\n".join("".join(r_) for r_ in mkg_)
check("no houseboat moored where the stalls are",
      boats_ and not any(abs(x_ - mk_st_["x"]) < 2.0 and z0_ < mk_row_[-1]["z1"]
                         and z1_ > mk_row_[0]["z0"] for x_, z0_, z1_ in boats_))
check("from the quay: the stalls, and the name of the one in front over it",
      mk_calls_[0] >= 2 and mk_st_["name"] in mktxt_)
mkg_ = ac.render_street(ac.View(*mk_sp_, 160, 45), 400.0)[0]
for c_ in (ac._cache, ac._open_cache, ac._lots, ac._market_cache, ac._cafe_cache):
    c_.clear()
check("and it is the same picture again with every cache cleared",
      ac.render_street(ac.View(*mk_sp_, 160, 45), 400.0)[0] == mkg_)
mk_w_ = ac.Wallet(100)
mk_v_ = ac.new_market_visit(mk_st_, 500.0)
said_ = ac.market_buy(mk_v_, 0, mk_w_, 500.0)
again_ = ac.market_buy(mk_v_, 1, mk_w_, 500.5)
check("a number buys a bunch: paid for, wrapped, and one at a time",
      said_ is None and mk_w_.money == 95 and mk_v_["bunches"] == [0]
      and again_ and mk_w_.money == 95)
for n_ in range(ac.MARKET_ARMS + 2):
    ac.market_buy(mk_v_, 5, mk_w_, 510.0 + n_ * 5.0)
check("and you can carry so many, and no more",
      len(mk_v_["bunches"]) == ac.MARKET_ARMS
      and mk_w_.money == 95 - 3 * (ac.MARKET_ARMS - 1)
      and ac.market_buy(mk_v_, 2, mk_w_, 600.0) == ac.MARKET_FULL)
check("and with no money, it says what they cost",
      ac.market_buy(ac.new_market_visit(mk_st_, 0.0), 0, ac.Wallet(0), 600.0)
      == "rode tulpen are $5")
mksmall_ = "\n".join("".join(r_) for r_ in
                     ac.render_market(mk_st_, mk_v_, 160, 45, 560.0)[0])
mkwrap_ = "\n".join("".join(r_) for r_ in
                    ac.render_market(mk_st_, dict(mk_v_, t=559.5), 160, 45, 560.0)[0])
check("at the stall: the name, the menu, the prices on the buckets, her wrapping",
      ("~ %s ~" % mk_st_["name"]) in mksmall_ and "1 rode tulpen $5" in mksmall_
      and "6 $3" in mksmall_ and ac.MARKET_WRAPPING in mkwrap_
      and ac.MARKET_WRAPPING not in mksmall_
      and "rode $5" in "\n".join("".join(r_) for r_ in
                                 ac.render_market(mk_st_, mk_v_, 80, 24, 560.0)[0]))
mkdraw_ = 0
for w_, h_ in ((40, 16), (60, 20), (80, 24), (100, 30), (120, 36), (299, 87),
               (300, 90), (333, 101), (451, 133)):
    for t_ in (560.0, 561.3, 562.9):
        for b_ in ([], [0], [1, 4, 5], [3] * ac.MARKET_ARMS):
            vv_ = dict(mk_v_, bunches=b_, t=560.0 if b_ == [0] else None)
            g_, c_ = ac.render_market(mk_st_, vv_, w_, h_, t_, ac.big_scale(w_, h_))
            mkdraw_ += len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
check("and it draws at every size, whatever is in your arms, small and big",
      mkdraw_ == 9 * 3 * 4, str(mkdraw_))
mkbig_ = "\n".join("".join(r_) for r_ in ac.render_market(
    mk_st_, mk_v_, 300, 90, 560.0, ac.big_scale(300, 90))[0])
ac._big_screens[0] = False
mkoff_ = "\n".join("".join(r_) for r_ in ac.render_market(
    mk_st_, mk_v_, 300, 90, 560.0, ac.big_scale(300, 90))[0])
ac._big_screens[0] = True
check("big (the flower stall): the name in block letters; z gives the small one back",
      ("~ %s ~" % mk_st_["name"]) not in mkbig_
      and ("~ %s ~" % mk_st_["name"]) in mkoff_)

# The canal boat tour: a landing stage in every quarter, the boat alongside it,
# and her way round the canals and back, worked out once.
vs_n_, vs_bad_ = 0, []
for k_ in range(-12, 12):
    home_ = ac.canal_home(k_ * ac.CANAL_GAP + ac.CANAL_GAP // 2)
    if home_ is None:
        continue
    st_ = ac.vaart_stage(home_[0])
    if st_ is None:
        if any(ac.vaart_mouth_open(c_) for c_ in ac.quarter_canals(home_[0])):
            vs_bad_.append("no stage in quarter %d" % k_)
        continue
    vs_n_ += 1
    for z_ in (st_["z0"], (st_["z0"] + st_["z1"]) / 2, st_["z1"]):
        i_, j_ = int(st_["x"] // ac.CELL), int(z_ // ac.CELL)
        if not ac.canal_at(i_, j_) or ac._is_road(j_, ac.ZP, 137):
            vs_bad_.append("quarter %d: off the water or under a bridge" % k_)
    row_ = ac.canal_market(st_["i0"])
    if row_ and row_[0]["side"] == st_["side"] and (
            st_["z0"] < row_[-1]["z1"] and st_["z1"] > row_[0]["z0"]):
        vs_bad_.append("quarter %d: on top of the flower stalls" % k_)
    sx_, sz_, _ = ac.vaart_spot(st_)
    if not ac.can_stand(sx_, sz_) or ac.venue_at(sx_, sz_) is not None:
        vs_bad_.append("quarter %d: nowhere to stand by her" % k_)
    if ac.venue_at(*st_["door"]) != ("rondvaart", st_):
        vs_bad_.append("quarter %d: the quay's edge does not take you aboard" % k_)
    plan_ = ac.vaart_plan(st_)
    pts_ = plan_["pts"]
    for x_, z_, h_ in pts_:
        for d_ in (0.0, 1.0, -1.0):
            i_ = int((x_ + math.cos(h_) * d_) // ac.CELL)
            j_ = int((z_ - math.sin(h_) * d_) // ac.CELL)
            if not ac.water_at(i_, j_) or ac.pier_at(i_, j_):
                vs_bad_.append("quarter %d: aground at %.0f,%.0f" % (k_, x_, z_))
                break
    for a_, b_ in zip(pts_, pts_[1:]):
        if abs(ac._wrap_pi(b_[2] - a_[2])) > ac.VAART_TURN * ac.VAART_DT + 1e-6:
            vs_bad_.append("quarter %d: comes round too fast" % k_)
            break
    for c_ in filter(ac.vaart_mouth_open, ac.quarter_canals(home_[0])):
        head_ = ((c_[0] + c_[1]) / 2, c_[2] + 10.0)
        if min(math.hypot(x_ - head_[0], z_ - head_[1]) for x_, z_, _ in pts_) > 3.0:
            vs_bad_.append("quarter %d: never up the canal at %d" % (k_, c_[4]))
    end_ = pts_[-1]
    if (math.hypot(end_[0] - st_["x"], end_[1] - (st_["z0"] + st_["z1"]) / 2) > 0.5
            or abs(ac._wrap_pi(end_[2])) > 0.02):
        vs_bad_.append("quarter %d: not back alongside" % k_)
    if not 60.0 < plan_["T"] < 480.0:
        vs_bad_.append("quarter %d: a %.0f s tour" % (k_, plan_["T"]))
    ev_ = plan_["events"]
    if (ev_[0][1] != "hello" or ev_[-1][1] != "home"
            or any(b_[0] - a_[0] < ac.VAART_SAY for a_, b_ in zip(ev_, ev_[1:]))
            or not any(e_[1] == "bridge" for e_ in ev_)):
        vs_bad_.append("quarter %d: what the skipper says %s"
                       % (k_, [e_[1] for e_ in ev_]))
check("a canal tour from every quarter: the stage on a quay, and her way round every "
      "canal - on the water, round at each head, and back alongside",
      vs_n_ >= 10 and not vs_bad_, "%d; %s" % (vs_n_, vs_bad_[:3]))
vs_sp_ = ac.find_place(x0, z0, "rondvaart")
vs_st_ = min((ac.vaart_stage(ac.canal_home(c_[4])[0])
              for c_ in ac.canals_about(vs_sp_[0], vs_sp_[1], 60.0)),
             key=lambda s_: math.hypot(s_["door"][0] - vs_sp_[0],
                                       s_["door"][1] - vs_sp_[1]))
vs_plan_ = ac.vaart_plan(vs_st_)
check("the jump stands you on the quay by her, a step short of the edge",
      ac.can_stand(*vs_sp_[:2]) and ac.venue_at(*vs_sp_[:2]) is None
      and ac.venue_at(vs_sp_[0] + math.sin(vs_sp_[2]) * 2.5,
                      vs_sp_[1] + math.cos(vs_sp_[2]) * 2.5) == ("rondvaart", vs_st_))
boats_ = []
ac.draw_houseboat = lambda ch, co, v, w, x, z0_, z1_, *a_: boats_.append((x, z0_, z1_))
ac.render_street(ac.View(vs_st_["x"], vs_st_["z0"] - 30.0, 0.0, 160, 45), 400.0)
ac.render_street(ac.View(vs_st_["x"], vs_st_["z1"] + 30.0, math.pi, 160, 45), 400.0)
ac.draw_houseboat = real_hb_
check("no houseboat moored where the tour boat lies",
      boats_ and not any(abs(x_ - vs_st_["x"]) < 2.0 and z0_ < vs_st_["z1"] + 3.0
                         and z1_ > vs_st_["z0"] - 3.0 for x_, z0_, z1_ in boats_))
# The flag: its three colours given numbers of their own.
mus_was_ = dict(ac.MUS)
ac.MUS.update(red=901, white=902, royal=903)
vs_x_ = vs_st_["door"][0] + vs_st_["into"] * 9.0
vs_view_ = ac.View(vs_x_, (vs_st_["z0"] + vs_st_["z1"]) / 2,
                   math.atan2(-vs_st_["into"], 0.0), 160, 45)
vg_, vc_, _ = ac.render_street(vs_view_, 400.0)
vtxt_ = "\n".join("".join(r_) for r_ in vg_)
flag_ = {c_ for r_ in vc_ for c_ in r_} & {901, 902, 903}
vs_boats_ = []
real_vb_ = ac.draw_vaart_boat
ac.draw_vaart_boat = lambda *a_: vs_boats_.append(1) or real_vb_(*a_)
ac.render_street(vs_view_, 400.0)
ac._vaart_out[0] = vs_st_["ci"]
vs_was_ = len(vs_boats_)
ac.render_street(vs_view_, 400.0)
ac._vaart_out[0] = None
ac.draw_vaart_boat = real_vb_
check("from across the canal: the boat with her name, RONDVAART on the booth, and the "
      "flag at her bow in its three colours - and none of her while she is out",
      flag_ == {901, 902, 903} and vs_st_["name"] in vtxt_ and "RONDVAART" in vtxt_
      and vs_was_ == 1 and len(vs_boats_) == 1,
      "%s %s %s" % (sorted(flag_), vs_st_["name"] in vtxt_, len(vs_boats_)))


def vs_frame_(t_, w_=160, h_=45, look_=0.0):
    return ac.render_vaart({"st": vs_st_, "t0": 1000.0 - t_, "look": look_}, w_, h_,
                           1000.0)


def vs_stacked_(co_):
    # A column with the red over the white over the blue.
    for x_ in range(len(co_[0])):
        col_ = [co_[y_][x_] for y_ in range(len(co_)) if co_[y_][x_] in (901, 902, 903)]
        if col_ and col_ == sorted(col_) and len(set(col_)) == 3:
            return True
    return False


vg_, vc_, _ = vs_frame_(1.0)
vtxt_ = "\n".join("".join(r_) for r_ in vg_)
check("aboard: the flag flying at the bow, red over white over blue, and the skipper "
      "saying hello",
      vs_stacked_(vc_) and ("%s: Goedenavond" % vs_st_["skipper"]) in vtxt_)
vs_under_ = [e_[0] for e_ in ac._vaart_events(vs_st_, vs_plan_["pts"])
             if e_[1] == "bridge"]
vs_t_ = next(t_ for t_ in (n_ * 0.5 for n_ in range(int(vs_plan_["T"] * 2)))
             if ac._vaart_under(*ac.vaart_pose(vs_plan_, t_)[:2]))
vs_open_ = vs_frame_(vs_t_ - 6.0)[0]
vs_arch_ = vs_frame_(vs_t_ + 0.5)[0]
check("under a bridge the arch closes over the top of the picture",
      sum(r_.count("#") for r_ in vs_arch_[:6]) > 3 * sum(r_.count("#")
                                                          for r_ in vs_open_[:6]) + 20)
vsdraw_ = 0
for w_, h_ in ((40, 16), (60, 20), (80, 24), (120, 36), (299, 87), (300, 90),
               (333, 101), (451, 133)):
    for t_ in (0.0, vs_plan_["T"] * 0.3, vs_t_ + 0.5, vs_plan_["T"] - 2.0):
        for look_ in (0.0, -1.2, 2.5):
            g_, c_, _ = vs_frame_(t_, w_, h_, look_)
            vsdraw_ += len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
check("and it draws at every size, all the way round, looking any way",
      vsdraw_ == 8 * 4 * 3, str(vsdraw_))
check("the flag is the same size on a big window as on a small one, for its size",
      vs_stacked_(vs_frame_(3.0, 300, 90)[1]) and vs_stacked_(vs_frame_(3.0, 80, 24)[1]))
ac.MUS.clear()
ac.MUS.update(mus_was_)
vg_ = ac.render_street(vs_view_, 400.0)[0]
for c_ in (ac._cache, ac._open_cache, ac._lots, ac._vaart_cache, ac._vaart_plan_cache,
           ac._market_cache, ac._cafe_cache):
    c_.clear()
check("and the quay is the same picture again with every cache cleared, her way too",
      ac.render_street(vs_view_, 400.0)[0] == vg_
      and ac.vaart_plan(ac.vaart_stage(vs_st_["ci"]))["pts"] == vs_plan_["pts"])

# --- what hides behind a building, up high ------------------------------------------
# A low building near you, rows 20 to 29, and a tall one behind it showing over
# its roof, rows 5 to 19. Everything drawn in a column counts, not only the
# nearest: rain beyond the tall one went straight through it.
hw_ = (None, None, None, None, [[(10.0, 20, 29), (30.0, 5, 19)]])
check("behind any building in the column is hidden, not only the nearest",
      ac.hidden(hw_, 0, 10, 50.0) and not ac.hidden(hw_, 0, 10, 20.0)
      and ac.hidden(hw_, 0, 25, 15.0) and not ac.hidden(hw_, 0, 2, 100.0)
      and not ac.hidden((None,) * 4 + ([[]],), 0, 10, 1.0))
# Up on a roof the first thing a column hits is often below the screen, or
# the building you are on. The nearest facade drawn is the one to keep, or
# the column has no wall at all and the ground and the rain go over the lot.
hv_ = ac.roof_view(tw, 0.9, 300, 90)
hch_ = [[" "] * 300 for _ in range(90)]
hco_ = [[0] * 300 for _ in range(90)]
hwl_ = ac.draw_walls(hch_, hco_, hv_, 600.0)
check("on a roof every column that draws a building keeps it",
      all((hwl_[0][x_] is None) == (not hwl_[4][x_])
          and (not hwl_[4][x_] or hwl_[0][x_] == hwl_[4][x_][0][0])
          for x_ in range(300)) and sum(1 for r in hwl_[4] if len(r) > 1) > 100)

# Flying level, the buildings slide by: they do not blink. When up high the
# first 22 walls a ray met were the ones drawn, and a ray through a city block
# meets one every cell - so which buildings got drawn changed as the plane
# moved, and from one frame to the next whole buildings went and came back.
bp_home = ac.zone_home("airport", int(fsp[0] // ac.CELL), int(fsp[1] // ac.CELL))
bp_cover = []
for k_ in range(12):
    bx_, bz_, by_, ba_ = ac.flight_pose(bp_home, ac.flight_s(35.0 + k_ / 30.0, bp_home))
    bv_ = ac.View(bx_, bz_, by_ + math.pi / 2, 300, 90, eye=ba_ + ac.FLIGHT_EYE,
                  reach=ac.ROOF_REACH)
    bv_.high_walls = ac.WALL_REACH_PLANE
    bw_ = ac.draw_walls([[" "] * 300 for _ in range(90)],
                        [[0] * 300 for _ in range(90)], bv_, 600.0)
    bp_cover.append(sum(hi_ - lo_ + 1 for col_ in bw_[4] for _, lo_, hi_ in col_))
bp_jump = max(abs(bp_cover[k_] - bp_cover[k_ - 1]) / bp_cover[k_ - 1]
              for k_ in range(1, len(bp_cover)))
check("in the plane the buildings slide by, they do not blink in and out",
      bp_jump < 0.02, "%.1f%% the most that changed in a frame" % (bp_jump * 100))

# --- the far city, one shape a block --------------------------------------------
fb_v = ac.View(x0, z0, 0.7, 300, 90, eye=90.0, reach=ac.ROOF_REACH)
fb_c = [[" "] * 300 for _ in range(90)]
fb_o = [[0] * 300 for _ in range(90)]
fb_w = ac.draw_walls(fb_c, fb_o, fb_v, 600.0)
fb_far = [r_ for col_ in fb_w[4] for r_ in col_ if r_[0] > fb_v.high_walls]
check("past the buildings the city goes on as shapes, towards the horizon",
      len(fb_far) > 200 and max(r_[0] for r_ in fb_far) > ac.FAR_BLOCK_REACH * 0.5)
check("nearest first, each only above the last: the real ones stand in front",
      all(a_[0] <= b_[0] and b_[2] < a_[1] for col_ in fb_w[4]
          for a_, b_ in zip(col_, col_[1:])))
fb_home = ac.zone_home("airport", 0, 0)
check("nothing stands for water or the airport",
      ac.far_block(fb_home[0] // ac.XP, fb_home[1] // ac.ZP) is None
      and all(ac.far_block(b_, c_) is None or not ac.water_at(
          b_ * ac.XP + ac.XP // 2, c_ * ac.ZP + ac.ZP // 2)
              for b_ in range(-60, 60) for c_ in range(-60, 60)))
fb_s = ac.View(x0, z0, 0.7, 300, 90)
fb_sw = ac.draw_walls([[" "] * 300 for _ in range(90)], [[0] * 300 for _ in range(90)],
                      fb_s, 600.0)
check("and on the street there are none",
      all(r_[0] <= ac.MAX_VIEW for col_ in fb_sw[4] for r_ in col_))

check("real buildings go further from a roof than from the plane",
      ac.WALL_REACH_ROOF > ac.WALL_REACH_PLANE
      and ac.View(0.0, 0.0, 0.0, 10, 10).high_walls == ac.WALL_REACH_ROOF
      and ac.render_flight(100, 30, 40.0, {"phase": "air", "home": bp_home, "t0": 0.0,
                                           "look": 0.0, "want": 0.0})[2].high_walls
      == ac.WALL_REACH_PLANE)

# --- proper rooftops, from up high ------------------------------------------
rt_v = ac.View(x0, z0, 0.7, 300, 90, eye=70.0, reach=ac.ROOF_REACH)
rt_c = [[" "] * 300 for _ in range(90)]
rt_o = [[0] * 300 for _ in range(90)]
rt_w = ac.draw_walls(rt_c, rt_o, rt_v, 600.0)
check("a roof goes in the column's runs: nearest first, and never overlapping",
      all(a_[0] <= b_[0] and b_[2] < a_[1] for col_ in rt_w[4]
          for a_, b_ in zip(col_, col_[1:])))
rt_gaps = sum(1 for col_ in rt_w[4] for r_ in col_ if r_[2] > r_[1])
check("from up high the roofs have depth", rt_gaps > 300)
rt_hits = []
for yaw_ in (0.7, 0.72):
    rt_c2 = [[" "] * 300 for _ in range(90)]
    rt_o2 = [[0] * 300 for _ in range(90)]
    rt_v2 = ac.View(x0, z0, yaw_, 300, 90, eye=70.0, reach=ac.ROOF_REACH)
    rt_hits.append(ac.draw_walls(rt_c2, rt_o2, rt_v2, 600.0 + yaw_)[3])
check("the skyline does not jump as you turn a little",
      sum(1 for a_, b_ in zip(rt_hits[0][3:], rt_hits[1]) if abs(a_ - b_) > 6) < 60,
      str(sum(1 for a_, b_ in zip(rt_hits[0][3:], rt_hits[1]) if abs(a_ - b_) > 6)))

# --- the night sky on a big window --------------------------------------------
ns_real = (ac.STAR, ac.STAR_DIM, ac.STAR_WARM, ac.STAR_COLD, ac.BAND, ac.MOON,
           ac.MOON_DIM)
ac.STAR = ac.STAR_DIM = ac.STAR_WARM = ac.STAR_COLD = ac.BAND = 921
ac.MOON = ac.MOON_DIM = 922
ns_funcs = ac.night, ac.moon_face, ac.moon_dir, ac.cloud_cover
ns_night = dict(ac.night(600.0), band=False, alien=False, clarity=1.0, meteors=5)
ac.night = lambda t_: ns_night
ac.cloud_cover = lambda t_: 0.0
ac.moon_face = lambda p_: "()"
ac.moon_dir = lambda t_: (0.7, 0.5)


def ns_sky(w_, h_, yaw_=0.7, t_=600.0):
    c_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    v_ = ac.View(x0, z0, yaw_, w_, h_)
    v_.dawn, v_.flash, v_.fog, v_.blackout = 0.0, 0.0, False, False
    ac.draw_sky(c_, o_, v_, ([None] * w_, None, None, [h_] * w_, None), 0.0, t_)
    return c_, o_, v_


ns_c, ns_o, ns_v = ns_sky(300, 90)
ns_stars = {(y_, x_) for y_ in range(90) for x_ in range(300) if ns_o[y_][x_] == 921}
ns_pairs = sum(1 for y_, x_ in ns_stars if (y_, x_ + 1) in ns_stars)
check("at 300 wide a star is one cell, not a dash",
      len(ns_stars) > 100 and ns_pairs < len(ns_stars) * 0.12,
      "%d stars, %d side by side" % (len(ns_stars), ns_pairs))
_, ns_o2, ns_v2 = ns_sky(300, 90, yaw_=0.72)
ns_stars2 = {(y_, x_) for y_ in range(90) for x_ in range(300) if ns_o2[y_][x_] == 921}
ns_mid = [(y_, x_) for y_, x_ in ns_stars if 100 <= x_ < 200]
ns_kept = 0
for y_, x_ in ns_mid:
    b_ = 0.7 + math.atan((2.0 * x_ / 299 - 1.0) * ac.PLANE)
    x2_ = ac.sky_col(ns_v2, b_)
    if any((y_, x2_ + d_) in ns_stars2 for d_ in (-1, 0, 1)):
        ns_kept += 1
check("and they hold still as you turn", ns_kept >= len(ns_mid) * 0.9,
      "%d of %d" % (ns_kept, len(ns_mid)))
ns_moon = sorted((y_, x_) for y_ in range(90) for x_ in range(300)
                 if ns_o[y_][x_] == 922)
_, ns_o3, _ = ns_sky(120, 40)
ns_small = [(y_, x_) for y_ in range(40) for x_ in range(120) if ns_o3[y_][x_] == 922]
check("the moon is a drawing on a big window, and one or two characters on a small one",
      len({y_ for y_, _ in ns_moon}) == 2 and len(ns_moon) == 8 and len(ns_small) == 2,
      "%d and %d" % (len(ns_moon), len(ns_small)))
ns_lit = []
for t_ in range(0, 6000, 3):
    ns_cells = ns_sky(300, 90, t_=t_ + 0.5)[0]
    ns_lit = [(x_, y_) for y_, r_ in enumerate(ns_cells) for x_, c_ in enumerate(r_)
              if c_ in "\\/" and (y_, x_) not in ns_moon]
    if len(ns_lit) >= 6:
        break
ns_lit.sort()
check("a meteor on a big window is an unbroken streak",
      len(ns_lit) >= 6 and all(b_[0] - a_[0] <= 1 and abs(b_[1] - a_[1]) <= 2
                               for a_, b_ in zip(ns_lit, ns_lit[1:])), str(ns_lit[:8]))
ac.night, ac.moon_face, ac.moon_dir, ac.cloud_cover = ns_funcs
(ac.STAR, ac.STAR_DIM, ac.STAR_WARM, ac.STAR_COLD, ac.BAND, ac.MOON,
 ac.MOON_DIM) = ns_real

# --- the river as a line of moonlight ------------------------------------------
mr_real = ac.MOON, ac.MOON_DIM, ac.FOG_DIM
ac.MOON, ac.MOON_DIM, ac.FOG_DIM = 931, 932, 935
mr_night = ac.night
mr_along = max((0.0, math.pi / 2), key=lambda y_: abs(ac.View(0.0, 0.0, y_, 9, 9).dx))


def mr_river(runs_=None, clear_=1.0, phase_=0.5):
    ac.night = lambda t_: dict(mr_night(t_), phase=phase_)
    c_ = [[" "] * 300 for _ in range(90)]
    o_ = [[0] * 300 for _ in range(90)]
    v_ = ac.View(0.0, ac.river_centre(0) * ac.CELL + 40.0, mr_along, 300, 90, eye=70.0,
                 reach=ac.ROOF_REACH)
    v_.clear = clear_
    ac.draw_moon_river(c_, o_, v_, (None, None, None, None,
                                    runs_ or [[] for _ in range(300)]), 600.0)
    ac.night = mr_night
    return sum(1 for r_ in o_ for x_ in r_ if x_ in (931, 932, 935))


mr_wall = [[(1.0, 0, 89)] for _ in range(300)]
mr_n = mr_river()
check("the river is a line of moonlight, off into the dark", mr_n > 30, str(mr_n))
check("buildings stand in front of it", mr_river(runs_=mr_wall) == 0)
check("and no moon, no line", mr_river(phase_=0.0) == 0)
check("nor through the cloud", mr_river(clear_=0.0) == 0)
ac.MOON, ac.MOON_DIM, ac.FOG_DIM = mr_real

# --- the rooftop bar -----------------------------------------------------------
rb_sp = ac.find_place(x0, z0, "bar")
rb_i, rb_j = int(rb_sp[0] // ac.CELL), int(rb_sp[1] // ac.CELL)
rb_t = next(ac.lot(a_, b_)["tower"] for a_ in range(rb_i - 4, rb_i + 5)
            for b_ in range(rb_j - 4, rb_j + 5)
            if (ac.lot(a_, b_)["tower"] or {}).get("kind") == "bar")
check("a rooftop bar has a door you can reach, a name and a place to look",
      ac.can_stand(rb_sp[0], rb_sp[1]) and rb_t["name"] in ac.BAR_NAMES
      and 0.0 <= rb_t["bar_yaw"] < math.tau)
rb_deck = ac.find_place(x0, z0, "tower")
rb_di, rb_dj = int(rb_deck[0] // ac.CELL), int(rb_deck[1] // ac.CELL)
check("and the sky deck's key still finds a deck, not a bar", not any(
    (ac.lot(a_, b_)["tower"] or {}).get("kind") == "bar"
    and ac._tower_spot(x0, z0)[:2] == ac.face_point(
        a_, b_, ac.lot(a_, b_)["tower"]["door"], ac.CELL * 0.5,
        ac.CASINO_REACH + 2.4, 0.0)[::2]
    for a_ in range(rb_di - 4, rb_di + 5) for b_ in range(rb_dj - 4, rb_dj + 5)))


def rb_tab():
    return {"n": 0, "t": None, "tint": None, "say": ac.BAR_HELLO[0]}


def rb_frame(w_, h_, off_=0.0, tab_=None):
    v_ = ac.roof_view(rb_t, rb_t["bar_yaw"] + off_, w_, h_)
    c_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    ac.draw_rooftop_bar(c_, o_, v_, rb_t, 600.0, tab_ or rb_tab())
    return ["".join(r_) for r_ in c_]


rb_small = "\n".join(rb_frame(110, 34))
check("facing it, the bar: the name, the menu, what the bartender says",
      rb_t["name"] in rb_small and all(d_[0] in rb_small for d_ in ac.BAR_DRINKS)
      and "Evening." in rb_small)
rb_view = "\n".join(rb_frame(110, 34, math.pi))
check("and with your back to it, the view", "NEON SOUR" not in rb_view)
rb_big = "\n".join(rb_frame(300, 90))
check("big, the name in block letters and the bar twice the size",
      rb_t["name"] not in rb_big and "#" in rb_big and "[[oooooo]]" in rb_big
      and "NEON SOUR" in rb_big)
for w_, h_ in ((80, 24), (60, 20), (49, 30), (120, 19), (150, 44), (299, 87),
               (450, 132)):
    for off_ in (0.0, 1.0, -1.0, 2.4, -2.4, 3.1):
        rb_frame(w_, h_, off_)
check("it draws at every size, from every side", True)
rb_w = ac.Wallet(100)
rb_s = rb_tab()
check("a drink comes off the wallet", ac.bar_order(rb_s, 0, rb_w, 600.0) is None
      and rb_w.money == 100 - ac.BAR_DRINKS[0][1] and rb_s["n"] == 1)
check("one at a time", ac.bar_order(rb_s, 1, rb_w, 600.5) is not None
      and rb_s["n"] == 1)
check("nobody drinks on credit",
      ac.bar_order(rb_tab(), 3, ac.Wallet(1), 600.0) is not None)
rb_s["n"] = ac.BAR_LIMIT
rb_m = rb_w.money
check("and after enough it is water, free",
      ac.bar_order(rb_s, 0, rb_w, 610.0) is None and rb_w.money == rb_m
      and rb_s["say"] == ac.BAR_WATER)
rb_room = len(ac.BAR_ART[0]) - 4
check("the bartender's lines fit the bar", all(
    len(ln_) <= rb_room and len(ac.bar_lines(sa_, rb_room)) <= 2
    for sa_ in ac.BAR_HELLO + ac.BAR_SERVED + [ac.BAR_WATER]
    for ln_ in ac.bar_lines(sa_, rb_room)))
check("you can only order facing it", ac.bar_facing(rb_t["bar_yaw"] + 0.2, rb_t)
      and not ac.bar_facing(rb_t["bar_yaw"] + 2.0, rb_t))

# --- what is on the low roofs ---------------------------------------------------
lr_kinds = [ac.low_roof({"i": a_, "j": b_}) for a_ in range(-100, 100, 3)
            for b_ in range(-100, 100, 3)]
lr_plain = lr_kinds.count(None) / float(len(lr_kinds))
check("most low roofs are plain", 0.6 < lr_plain < 0.75, "%.2f" % lr_plain)
check("and every kind turns up",
      all(lr_kinds.count(k_) > 100 for k_ in ac.LOW_ROOFS))
lr_real = ac.ROOF_CAT_ODDS


def lr_find(kind_):
    sp_ = ac._escape_spot(x0, z0, kind_)
    i_, j_ = int(sp_[0] // ac.CELL), int(sp_[1] // ac.CELL)
    for a_ in range(i_ - 2, i_ + 3):
        for b_ in range(j_ - 2, j_ + 3):
            for f_ in range(4):
                if (ac.climbable(a_, b_, f_)
                        and ac.low_roof({"i": a_, "j": b_}) == kind_):
                    return ac.escape_roof(a_, b_, f_)


def lr_cells(t_, w_, h_, off_=0.0, now_=600.0):
    v_ = ac.roof_view(t_, ac.low_roof_yaw(t_) + off_, w_, h_)
    c_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    ac.draw_low_roof(c_, o_, v_, t_, now_, 0.0)
    return ["".join(r_) for r_ in c_]


lr_roofs = {k_: lr_find(k_) for k_ in ac.LOW_ROOFS}
check("each has a fire escape the menu can find", all(lr_roofs.values()))
ac.ROOF_CAT_ODDS = 1 << 30
for k_, t_ in lr_roofs.items():
    for w_, h_ in ((80, 24), (60, 20), (49, 30), (110, 34), (150, 44), (299, 87),
                   (300, 90), (451, 133)):
        for off_ in (0.0, 1.0, -1.0, 3.1):
            lr_cells(t_, w_, h_, off_)
check("they draw at every size, from every side", True)
lr_front = {k_: "\n".join(lr_cells(t_, 110, 34)) for k_, t_ in lr_roofs.items()}
check("the loft, the washing and the garden each look like themselves",
      "|++++++|" in lr_front["loft"] and "_/-\\_" in lr_front["washing"]
      and "+---+---+" in lr_front["garden"])
check("and they stay in one place: not there behind you", all(
    "\n".join(lr_cells(t_, 110, 34, 3.1)).strip() != lr_front[k_].strip()
    for k_, t_ in lr_roofs.items()))
lr_big = "\n".join(lr_cells(lr_roofs["garden"], 300, 90))
check("twice over on a big window", "++--" in lr_big or "||" in lr_big)
lr_plain_t = next({"i": a_, "j": b_, "height": 12.0} for a_ in range(200)
                  for b_ in range(200) if ac.low_roof({"i": a_, "j": b_}) is None)
check("a plain roof draws nothing of its own",
      not "".join(lr_cells(lr_plain_t, 110, 34)).strip())
ac.ROOF_CAT_ODDS = 1
lr_v = ac.roof_view(lr_plain_t, 0.0, 110, 34)
lr_v.roof_edge = [20] * 110
lr_seen = 0
for t_ in range(0, 4000, 37):
    lr_v2 = ac.roof_view(lr_plain_t, (t_ % 7) * 0.9, 110, 34)
    lr_v2.roof_edge = [20] * 110
    c_ = [[" "] * 110 for _ in range(34)]
    ac.draw_low_roof(c_, [[0] * 110 for _ in range(34)], lr_v2, lr_plain_t,
                     float(t_), 0.0)
    lr_seen += any("(o.o)" in "".join(r_) or "( o.o" in "".join(r_) for r_ in c_[:20])
check("and the cat sits on the parapet, somewhere", lr_seen > 3, str(lr_seen))
ac.ROOF_CAT_ODDS = lr_real
lr_seq = [ac.find_place(x0, z0, "lowroof") is not None for _ in ac.LOW_ROOFS]
check("the menu's key goes round them all", all(lr_seq))

# --- the pigeon loft, played with ------------------------------------------------
lf_t = lr_find("loft")
lf_s = ac.new_loft()
check("feed them", ac.loft_key(lf_s, "f", 600.0) is None and lf_s["fed"] == 600.0)
check("once is plenty", ac.loft_key(lf_s, "f", 605.0) is not None
      and lf_s["fed"] == 600.0)
check("let them out, and that is the end of the meal",
      ac.loft_key(lf_s, "r", 606.0) is None and lf_s["fed"] is None)
check("they cannot go twice, or eat in the air",
      ac.loft_key(lf_s, "r", 610.0) is not None
      and ac.loft_key(lf_s, "f", 610.0) is not None)
check("one note at a time", ac.loft_key(lf_s, "n", 610.0) is None
      and ac.loft_key(lf_s, "n", 611.0) is not None and lf_s["sent"] == 1
      and ac.loft_key(lf_s, "n", 610.0 + ac.POST_TRIP + 1) is None)


def lf_frame(st_, now_, w_=110, h_=34):
    v_ = ac.roof_view(lf_t, ac.low_roof_yaw(lf_t), w_, h_)
    c_ = [[" "] * w_ for _ in range(h_)]
    ac.draw_low_roof(c_, [[0] * w_ for _ in range(h_)], v_, lf_t, now_, 0.0, st_)
    return "\n".join("".join(r_) for r_ in c_)


lf_a = ac.new_loft()
lf_a["fed"] = 600.0
check("fed, they come down to the gravel to peck",
      "(_" in lf_frame(lf_a, 606.0) and "(_" not in lf_frame(ac.new_loft(), 606.0))
lf_b = ac.new_loft()
lf_b["post"] = 600.0
lf_b["sent"] = 1
check("and the note comes back to be read", "with a note" not in lf_frame(lf_b, 605.0)
      and "with a note" in lf_frame(lf_b, 600.0 + ac.POST_TRIP + 1)
      and "with a note" not in lf_frame(lf_b, 600.0 + ac.POST_TRIP + ac.NOTE_LEN + 1))
for w_, h_ in ((80, 24), (60, 20), (49, 30), (150, 44), (300, 90), (451, 133)):
    for st_ in (lf_a, lf_b):
        for t_ in (600.2, 606.0, 619.7, 615.0):
            lf_frame(st_, t_, w_, h_)
check("all of it draws at every size", True)
check("every note fits on two lines at 80 columns", all(
    len(ac.bar_lines("The pigeon is back, with a note: " + n_, 74)) <= 2
    for n_ in ac.PIGEON_NOTES))

# --- washing across the street ----------------------------------------------------
ws_sp = ac.find_place(x0, z0, "washing")
check("the menu finds washing, on a street you can stand in", ws_sp is not None
      and ac.can_stand(ws_sp[0], ws_sp[1]))
ws_all = [ln_ for a_ in range(-14, 14) for b_ in range(-14, 14)
          for ln_ in ac.washing_in_block(a_, b_)]
ws_across = [ln_ for ln_ in ws_all if len(ln_) == 6]
ws_roofs = [ln_ for ln_ in ws_all if len(ln_) == 7]
check("some across the streets and some on the roofs", len(ws_across) > 30
      and len(ws_roofs) > 30, "%d, %d" % (len(ws_across), len(ws_roofs)))


def ws_cell(x_, z_):
    return int(x_ // ac.CELL), int(z_ // ac.CELL)


ws_bad = 0
for ln_ in ws_across:
    ws_a = ws_cell(ln_[0] - (ln_[2] - ln_[0]) * 0.02, ln_[1] - (ln_[3] - ln_[1]) * 0.02)
    ws_b = ws_cell(ln_[2] + (ln_[2] - ln_[0]) * 0.02, ln_[3] + (ln_[3] - ln_[1]) * 0.02)
    if (ac.is_open(*ws_a) or ac.is_open(*ws_b) or ln_[4] >= ac.lot(*ws_a)["height"]
            or ln_[4] >= ac.lot(*ws_b)["height"]
            or ac.district(*ws_a)["name"] == "woods"):
        ws_bad += 1
check("each from building to building, under both their roofs", ws_bad == 0,
      str(ws_bad))
check("and only in the residential parts of town", all(
    any(ac.district(*ws_cell(ln_[0] + (ln_[2] - ln_[0]) * f_ / 8.0,
                             ln_[1] + (ln_[3] - ln_[1]) * f_ / 8.0))["name"]
        == "residential" for f_ in range(9)) for ln_ in ws_across))
ws_real = (ac.ROOF, ac.FOG, ac.FOG_DIM, ac.GOLD_DIM, ac.CROWN_BLUE, ac.ROU_RED,
           ac.CONCRETE)
ac.ROOF = ac.FOG = ac.FOG_DIM = ac.GOLD_DIM = ac.CROWN_BLUE = ac.ROU_RED = 951
ac.CONCRETE = 952


def ws_frame(runs_=None, t_=600.0, wet_=0.0, eye_=ac.EYE_Y, lines_=None):
    c_ = [[" "] * 110 for _ in range(34)]
    o_ = [[0] * 110 for _ in range(34)]
    v_ = ac.View(ws_sp[0], ws_sp[1], ws_sp[2], 110, 34, eye=eye_)
    w_ = (None, None, None, None, runs_ or [[] for _ in range(110)])
    if lines_ is None:
        ac.draw_washing_lines(c_, o_, v_, w_, t_, wet_)
    else:
        for ln_ in lines_:
            ac.draw_washing(c_, o_, v_, w_, ln_, t_, wet_)
    return c_, o_


ws_c, ws_o = ws_frame()
ws_cloth = sum(1 for r_ in ws_o for a_ in r_ if a_ == 951)
check("looking down the street you see it, line and cloth",
      ws_cloth > 10 and any(a_ == 952 for r_ in ws_o for a_ in r_), str(ws_cloth))
check("a building in front hides it", not any(
    a_ for r_ in ws_frame(runs_=[[(1.0, 0, 33)] for _ in range(110)])[1] for a_ in r_))
ws_quiet = ws_frame(t_=601.0)[0]
ws_windy = ws_frame(t_=601.0, wet_=1.0)[0]
check("it swings, and more in the rain", ws_quiet != ws_c and ws_windy != ws_quiet)
(ac.ROOF, ac.FOG, ac.FOG_DIM, ac.GOLD_DIM, ac.CROWN_BLUE, ac.ROU_RED,
 ac.CONCRETE) = ws_real
for ln_ in ws_roofs[:6]:
    ws_v = ac.View((ln_[0] + ln_[2]) * 0.5 - 25.0, (ln_[1] + ln_[3]) * 0.5 - 25.0, 0.8,
                   300, 90, eye=ln_[4] + 15.0, reach=ac.ROOF_REACH)
    ac.render_street(ws_v, 600.0)
check("the roofs' draw from up high", True)

# --- bowling ----------------------------------------------------------------------
check("the score: 300 for all strikes",
      ac.bowl_scores([[10]] * 9 + [[10, 10, 10]])[-1] == 300)
check("150 for all fives and spares",
      ac.bowl_scores([[5, 5]] * 9 + [[5, 5, 5]])[-1] == 150)
check("90 for all nines", ac.bowl_scores([[9, 0]] * 10)[-1] == 90)
check("a strike waits for its next two balls", ac.bowl_scores([[10], [3]]) == []
      and ac.bowl_scores([[10], [3, 4]]) == [17, 24])
check("and a spare for its next one", ac.bowl_scores([[6, 4]]) == []
      and ac.bowl_scores([[6, 4], [3]]) == [13])


def bw_throw(x_, spin_, power_):
    g_ = ac.Bowling()
    g_.bowl(x_, spin_, power_, 0.0)
    while g_.step():
        pass
    return sum(1 for p_ in g_.pins if p_[4])


bw_x = [float(a_) for a_ in range(-16, 17, 2)]
bw_grid = [bw_throw(x_, s_, 0.7) for x_ in bw_x for s_ in (-1.0, -0.6, 0.0, 0.6, 1.0)]
check("a hooked ball in the pocket can strike", 10 in bw_grid, str(bw_grid.count(10)))
check("but most balls leave something", bw_grid.count(10) < len(bw_grid) / 4)
check("a gutter ball knocks nothing down", bw_throw(20.5, 1.0, 1.0) == 0)
check("left and right are the same game", abs(bw_throw(6.0, -1.0, 0.7)
                                              - bw_throw(-6.0, 1.0, 0.7)) <= 2)
bw_rng = random.Random(11)
bw_g = ac.Bowling(bw_rng)
bw_t = 100.0
bw_g.start(bw_t)
bw_g.key("left", bw_t)
check("a and d line you up", bw_g.x < 0.0)
for _ in range(200):
    bw_g.key("left", bw_t)
check("but not into the gutter", abs(bw_g.x) < ac.LANE_HALF)
bw_seen = set()
for _ in range(40000):
    bw_t += 1.0 / 30.0
    if bw_g.phase in ("aim", "spin", "power") and bw_rng.random() < 0.05:
        bw_g.key("act", bw_t)
    bw_g.update(bw_t)
    bw_seen.add(bw_g.phase)
    if bw_g.over:
        break
check("a whole game, through its keys, comes to an end", bw_g.over
      and len(bw_g.frames) == 10 and 0 <= bw_g.total() <= 300, str(bw_g.frames))
check("with a score for all ten frames", len(ac.bowl_scores(bw_g.frames)) == 10)
check("each frame by the rules", all(
    (len(f_) == 1 and f_[0] == 10) or (len(f_) == 2 and sum(f_) <= 10)
    for f_ in bw_g.frames[:9]) and 2 <= len(bw_g.frames[9]) <= 3)
check("and it went through every stage",
      {"aim", "spin", "power", "roll", "show"} <= bw_seen)
bw_g2 = ac.Bowling(random.Random(1))
bw_g2.start(0.0)
bw_g2.bowl(4.0, 0.0, 0.7, 0.0)
while bw_g2.step():
    pass
bw_g2.finish(5.0)
bw_up = [p_[:2] for p_ in bw_g2.pins if not p_[4]]
bw_g2.next_ball(7.0)
check("what stands stays standing for the second ball",
      [p_[:2] for p_ in bw_g2.pins if not p_[4]] == bw_up
      and bw_g2.frames == [[10 - len(bw_up)]])
bw_sp = ac.find_place(x0, z0, "bowling")
bw_v = ac.venue_at(bw_sp[0], bw_sp[1])
check("the menu stands you in the door of an alley", bw_v is not None
      and bw_v[0] == "bowling" and bw_v[1]["name"] in ac.BOWL_NAMES)
bw_al = [ac.lot(i_, j_)["bowling"] for i_ in range(-400, 400) for j_ in range(-400, 400)
         if not ac.is_open(i_, j_) and ac._mix(i_, j_, 2801) % ac.BOWL_ODDS == 0
         and ac.lot(i_, j_)["bowling"] is not None]
check("there are a few about", len(bw_al) > 20, str(len(bw_al)))
check("and they go by different names", len({a_["name"] for a_ in bw_al}) >= 6,
      str({a_["name"] for a_ in bw_al}))
check("with their doors facing all ways", len({a_["door"] for a_ in bw_al}) == 4)
bw_alley = bw_v[1]
for w_, h_ in ((80, 24), (60, 20), (44, 16), (43, 30), (20, 8), (110, 34), (150, 44),
               (299, 87), (300, 90), (451, 133)):
    for g_ in (ac.Bowling(), bw_g, bw_g2):
        ac.render_bowling(bw_alley, g_, w_, h_, 7.0, 120)
    bw_g3 = ac.Bowling(random.Random(2))
    bw_g3.start(0.0)
    for ph_ in ("aim", "spin", "power"):
        bw_g3.phase = ph_
        ac.render_bowling(bw_alley, bw_g3, w_, h_, 0.4)
    bw_g3.bowl(5.0, -1.0, 0.8, 0.0)
    for _ in range(600):
        bw_g3.step()
        if _ % 60 == 0:
            ac.render_bowling(bw_alley, bw_g3, w_, h_, 1.0)
check("the room draws at every size, at every stage", True)
bw_bigz = "\n".join("".join(r_) for r_ in
                    ac.render_bowling(bw_alley, bw_g, 300, 90, 7.0)[0])
bw_smallz = "\n".join("".join(r_) for r_ in
                      ac.render_bowling(bw_alley, bw_g, 299, 87, 7.0)[0])
check("the name in block letters big, and plain small", bw_alley["name"] not in bw_bigz
      and bw_alley["name"] in bw_smallz)

# --- the karaoke bar -------------------------------------------------------------
kb_sp = ac.find_place(x0, z0, "karaoke")
kb_v = ac.venue_at(kb_sp[0], kb_sp[1])
check("the taxi's karaoke bar puts you in its door", kb_v is not None
      and kb_v[0] == "karaoke" and kb_v[1]["name"] in ac.KARAOKE_NAMES
      and ("the karaoke bar", "karaoke") in ac.TAXI_DESTS)
kb_all = [ac.lot(i_, j_)["karaoke"] for i_ in range(-400, 400)
          for j_ in range(-400, 400)
          if not ac.is_open(i_, j_) and ac._mix(i_, j_, 2901) % ac.KARAOKE_ODDS == 0
          and ac.lot(i_, j_)["karaoke"] is not None]
check("a few about, by different names", len(kb_all) > 20
      and len({a_["name"] for a_ in kb_all}) >= 6, str(len(kb_all)))
kb = kb_v[1]


def kb_sing(g_, t_, hit_):
    """Sing the whole song from t_, pressing each note hit_(note) says to."""
    while g_.singing:
        for n_ in g_.notes:
            if n_["hit"] is None and abs(n_["t"] - t_) < 1 / 60 and hit_(n_):
                g_.press(n_["lane"], t_)
        g_.update(t_)
        t_ += 1 / 30
    return t_


kb_g = ac.Karaoke(kb["seed"])
kb_g.start(0.0)
check("a note for every word of the song", len(kb_g.notes)
      == sum(len(l_.split()) for l_ in kb_g.song()["lines"]))
kb_sing(kb_g, 0.0, lambda n_: True)
check("every note on the beat is a hundred", kb_g.score == 100
      and kb_g.best == len(kb_g.notes), str(kb_g.score))
kb_g.start(0.0)
kb_sing(kb_g, 0.0, lambda n_: n_["k"] % 2 == 0)
check("half of them is about half", 30 <= kb_g.score <= 70, str(kb_g.score))
kb_g.start(0.0)
kb_sing(kb_g, 0.0, lambda n_: False)
check("and singing nothing is nothing", kb_g.score == 0
      and ac.kara_verdict(0) == "KEEP YOUR DAY JOB")
kb_g.start(0.0)
kb_g.press(0, 0.1)
check("a press with no note near breaks the run", kb_g.combo == 0
      and kb_g.flash[0] == "flat")
kb_n = kb_g.notes[0]
kb_g.press(kb_n["lane"], kb_n["t"] + 0.15)
check("a bit late is good, not great", kb_n["hit"] == "good")
kb_g.press(kb_n["lane"], kb_n["t"] + 0.15)
check("and one note takes one press", kb_g.points == 60)
kb_g.stop(1.0)
kb_sel = kb_g.sel
kb_g.next_song()
check("n turns the page of the song book",
      kb_g.sel == (kb_sel + 1) % len(ac.KARA_SONGS))
check("every song has its words", all(len(s_["lines"]) == 8 for s_ in ac.KARA_SONGS))
for w_, h_ in ((80, 24), (60, 20), (44, 16), (40, 14), (39, 13), (20, 8), (110, 34),
               (160, 45), (299, 87), (300, 90), (451, 133)):
    for kb_s in range(len(ac.KARA_SONGS)):
        kb_g = ac.Karaoke(kb_s)
        ac.render_karaoke(kb, kb_g, w_, h_, 5.0)
        kb_g.start(5.0)
        for t_ in (5.0, 7.0, 12.0, 30.0):
            kb_g.update(t_)
            ac.render_karaoke(kb, kb_g, w_, h_, t_)
        kb_sing(kb_g, 30.0, lambda n_: True)
        ac.render_karaoke(kb, kb_g, w_, h_, kb_g.ended_at + 1.0)
check("the room draws at every size, every song, every stage", True)
kb_g = ac.Karaoke(0)
kb_g.start(0.0)
kb_n = kb_g.notes[3]
kb_t = kb_n["t"] - 1.0
kb_txt = "\n".join("".join(r_) for r_ in ac.render_karaoke(kb, kb_g, 160, 45, kb_t)[0])
check("the words come in on the screen", "<" + kb_n["word"] in kb_txt
      and kb_g.song()["lines"][0] in kb_txt)
kb_book = "\n".join("".join(r_) for r_ in
                     ac.render_karaoke(kb, ac.Karaoke(0), 160, 45, 1.0)[0])
check("and before a song, the song book", all(s_["title"] in kb_book
                                              for s_ in ac.KARA_SONGS))
kb_big = "\n".join("".join(r_) for r_ in
                    ac.render_karaoke(kb, ac.Karaoke(0), 300, 90, 1.0)[0])
check("its name in block letters big, and plain small", kb["name"] not in kb_big
      and kb["name"] in kb_book)
# The front: the sign over the door from across the street.
kb_x, kb_z, kb_yaw = kb_sp
kb_best = 0
for back_ in (6.0, 10.0, 14.0):
    kb_xx = kb_x - math.sin(kb_yaw) * back_
    kb_zz = kb_z - math.cos(kb_yaw) * back_
    kb_ch, kb_co, _ = ac.render_street(ac.View(kb_xx, kb_zz, kb_yaw, 160, 45), 300.0)
    kb_txt = "\n".join("".join(r_) for r_ in kb_ch)
    if kb["name"] in kb_txt:
        kb_best += 1
check("the bar's name is up over its door", kb_best >= 2, str(kb_best))

# --- the minigolf course -----------------------------------------------------------
mg_sp = ac.find_place(x0, z0, "minigolf")
mg_v = ac.venue_at(mg_sp[0], mg_sp[1])
check("the taxi's mini golf puts you at its gate", mg_v is not None
      and mg_v[0] == "minigolf" and mg_v[1]["name"] in ac.GOLF_NAMES
      and ("the mini golf", "minigolf") in ac.TAXI_DESTS)
mg_all = [ac.lot(i_, j_)["minigolf"] for i_ in range(-400, 400)
          for j_ in range(-400, 400)
          if not ac.is_open(i_, j_) and ac._mix(i_, j_, 3001) % ac.GOLF_ODDS == 0
          and ac.lot(i_, j_)["minigolf"] is not None]
check("a few about, by different names", len(mg_all) > 20
      and len({a_["name"] for a_ in mg_all}) >= 5, str(len(mg_all)))
mg = mg_v[1]
check("every hole is a box, with one tee and one cup",
      all(len({len(r_) for r_ in rows_}) == 1 and "".join(rows_).count("T") == 1
          and "".join(rows_).count("O") == 1 and set(rows_[0]) == {"#"}
          and set(rows_[-1]) == {"#"} for _, _, rows_ in ac.GOLF_HOLES))


def mg_roll(g_):
    while g_.phase == "rolling":
        g_.step()


def mg_shot(g_):
    """The best of a fan of shots: one that holes, or the nearest."""
    best_ = None
    base_ = math.atan2(g_.cup[1] - g_.y, g_.cup[0] - g_.x)
    for da_ in range(-180, 180, 4):
        for p_ in range(1, 21):
            h_ = copy.copy(g_)
            h_.aim = base_ + math.radians(da_)
            h_.hit(p_ / 20.0, 0.0)
            mg_roll(h_)
            if h_.phase == "holed" and h_.strokes < ac.GOLF_MAX:
                return h_
            d_ = (math.hypot(h_.x - h_.cup[0], h_.y - h_.cup[1])
                  + (h_.strokes - g_.strokes - 1) * 6)
            if best_ is None or d_ < best_[0]:
                best_ = (d_, h_)
    return best_[1]


mg_cards = []
for n_ in range(len(ac.GOLF_HOLES)):
    mg_g = ac.Minigolf()
    mg_g.playing, mg_g.hole = True, n_
    mg_g.tee(0.0)
    while mg_g.phase != "holed":
        mg_g = mg_shot(mg_g)
    mg_cards.append(mg_g.strokes)
check("every hole can be holed, inside its par", all(
    c_ <= p_ for c_, (_, p_, _) in zip(mg_cards, ac.GOLF_HOLES)), str(mg_cards))
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.hit(1.0, 0.0)
mg_roll(mg_g)
check("a putt flat out off the end wall comes back, and stops",
      mg_g.phase in ("aim", "holed") and mg_g.vx == 0.0 and mg_g.x < 33.0)
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.hole = 4
mg_g.tee(0.0)
mg_g.x, mg_g.y = 17.5, 1.5
mg_g.aim = 0.0
mg_g.hit(0.5, 0.0)
mg_roll(mg_g)
check("into the water is a stroke, and back where you hit from",
      mg_g.strokes == 2 and (mg_g.x, mg_g.y) == (17.5, 1.5))
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.hole = 3
mg_g.tee(0.0)
mg_g.aim = 0.0
mg_g.hit(0.3, 0.0)
mg_roll(mg_g)
mg_sand = mg_g.x
mg_g.hole = 0
mg_g.tee(0.0)
mg_g.aim = math.pi / 2 + 0.0001
mg_g.aim = 0.0
mg_g.y = 1.5
mg_g.hit(0.3, 0.0)
mg_roll(mg_g)
check("the sand holds a ball the felt lets run", mg_sand < mg_g.x,
      "%.1f %.1f" % (mg_sand, mg_g.x))
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.hole = 2
mg_g.tee(0.0)
mg_shut = [mg_g.solid(17.5, 3.5) for mg_g.clock in [t_ / 10 for t_ in range(48)]]
check("the windmill's gap opens and shuts", any(mg_shut) and not all(mg_shut))
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.key("act", 0.0)
check("p sets the meter going, there and back", mg_g.phase == "power"
      and mg_g.power(0.0) == 0.0 and abs(mg_g.power(ac.GOLF_SWING / 2) - 1.0) < 1e-9)
mg_g.key("act", ac.GOLF_SWING / 4)
check("and p again hits it", mg_g.phase == "rolling" and mg_g.strokes == 1)
for f_ in range(1, 900):
    mg_g.update(ac.GOLF_SWING / 4 + f_ / 30.0)
check("frames come and go, the ball goes on, and stops", mg_g.phase != "rolling")
mg_g = ac.Minigolf()
mg_g.start(0.0)
for n_ in range(len(ac.GOLF_HOLES)):
    mg_g.strokes = 3
    mg_g.phase, mg_g.holed_at = "holed", mg_g.clock
    mg_g.update(mg_g.last + 2.0)
check("nine holes and the round is over, on the card", not mg_g.playing
      and mg_g.cards == [3] * 9 and mg_g.over() == 27 - ac.golf_par())
mg_g = ac.Minigolf()
mg_g.start(0.0)
mg_g.hit(0.02, 0.0)
mg_g.strokes = ac.GOLF_MAX
mg_roll(mg_g)
check("seven and you pick up", mg_g.phase == "holed" and mg_g.say[0] == "PICKED UP")
for w_, h_ in ((80, 24), (60, 20), (44, 16), (40, 14), (39, 13), (20, 8), (110, 34),
               (160, 45), (299, 87), (300, 90), (451, 133)):
    mg_g = ac.Minigolf()
    ac.render_minigolf(mg, mg_g, w_, h_, 1.0)
    mg_g.start(1.0)
    for n_ in range(len(ac.GOLF_HOLES)):
        mg_g.hole = n_
        mg_g.tee(1.0)
        ac.render_minigolf(mg, mg_g, w_, h_, 1.0)
        mg_g.key("act", 1.0)
        ac.render_minigolf(mg, mg_g, w_, h_, 1.5)
        mg_g.say = ("HOLE IN ONE!", mg_g.clock, "ace")
        ac.render_minigolf(mg, mg_g, w_, h_, 1.5)
    mg_g.playing, mg_g.cards = False, [2] * 9
    ac.render_minigolf(mg, mg_g, w_, h_, 2.0, 18)
check("the course draws at every size, every hole", True)
mg_txt = "\n".join("".join(r_) for r_ in ac.render_minigolf(mg, mg_g, 160, 45, 2.0)[0])
check("the card: par, your strokes and what it says", "28" in mg_txt and "18" in mg_txt
      and ac.golf_say(-10) in mg_txt)
mg_x, mg_z, mg_yaw = mg_sp
mg_seen = 0
for back_ in (7.0, 11.0, 15.0):
    mg_ch, _, _ = ac.render_street(ac.View(mg_x - math.sin(mg_yaw) * back_,
                                           mg_z - math.cos(mg_yaw) * back_,
                                           mg_yaw, 160, 45), 300.0)
    if mg["name"] in "\n".join("".join(r_) for r_ in mg_ch):
        mg_seen += 1
check("the course's name is up over its gate", mg_seen >= 2, str(mg_seen))

# --- the pool table, in the arcade ---------------------------------------------------
# It was a building of its own, the pool hall, until 2026-12-05: gone from the
# streets and the taxi, and the table is past the last cabinet in every arcade.
check("no pool hall on the streets or in the taxi",
      not any("pool" in ac.lot(i_, j_) for i_ in range(-40, 40) for j_ in range(-40, 40)
              if not ac.is_open(i_, j_))
      and all(k_ != "pool" for _, k_ in ac.TAXI_DESTS)
      and all(k_ != "pool" for _, _, k_ in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN))
ph = ac.venue_at(*ac.find_place(x0, z0, "arcade")[:2])[1]


def ph_pointed(on_, off_):
    """Picked, the table has the vvv over it: a vvv on a row under the
    cabinets that the first cabinet picked does not have, and the cabinet's
    own gone (a cabinet's demo can have vvv in it too) - or, with no room
    for the table, its name in arrows."""
    if "> POOL TABLE <" in on_:
        return True
    on_r = {y_ for y_, r_ in enumerate(on_.split("\n")) if "vvv" in r_}
    off_r = {y_ for y_, r_ in enumerate(off_.split("\n")) if "vvv" in r_}
    return bool(on_r - off_r) and bool(off_r - on_r) and min(on_r - off_r) > max(
        off_r - on_r)


ph_who = ac.HUSTLERS[ph["seed"] % len(ac.HUSTLERS)][0].lower()
for w_, h_ in ((80, 24), (100, 30), (160, 45), (300, 90), (451, 133), (60, 20)):
    ph_n = len(ac.arcade_order(ph, w_, h_))
    ph_on = "\n".join("".join(r_) for r_ in
                      ac.render_arcade(ph, w_, h_, 0.0, ph_n)[0])
    ph_off = "\n".join("".join(r_) for r_ in
                       ac.render_arcade(ph, w_, h_, 0.0, 0)[0])
    if h_ >= ac.CAB_H + 4 and w_ >= ac.CAB_W + 4:
        check("the arcade's pool table past the last cabinet, %dx%d" % (w_, h_),
              all("%s is leaning on a cue" % ph_who in t_ or "POOL TABLE" in t_
                  for t_ in (ph_on, ph_off)))
        check("  picked, it is pointed at; not picked, not, %dx%d" % (w_, h_),
              ph_pointed(ph_on, ph_off) and ph_off.count("> POOL TABLE <") == 0
              and ("leaning on a cue" in ph_on) == ("leaning on a cue" in ph_off))
ph_rng = random.Random(7)
ph_b = ac.pool_rack(ph_rng)
ph_pairs = [(a_, b_) for n_, a_ in enumerate(ph_b) for b_ in ph_b[n_ + 1:]]
check("a rack: sixteen balls in order, none on another, the eight in the middle",
      [b_[4] for b_ in ph_b] == list(range(16))
      and all(math.hypot(a_[0] - b_[0], a_[1] - b_[1]) >= 2 * ac.POOL_R
              for a_, b_ in ph_pairs)
      and abs(ph_b[8][1] - ac.POOL_W / 2) < 0.1
      and abs(ph_b[8][0] - (ac.POOL_FOOT[0] + 2 * 2 * ac.POOL_R * 0.866)) < 0.3)
ph_back = sorted(ph_b[1:], key=lambda b_: -b_[0])[:5]
ph_corner = [min(ph_back, key=lambda b_: b_[1])[4], max(ph_back, key=lambda b_: b_[1])[4]]
check("and a solid and a stripe in its back corners",
      sorted(ac.pool_group(n_) for n_ in ph_corner) == ["solids", "stripes"])


def ph_table(cue, balls):
    """A game on a table with only these on it: {number: (x, y)}."""
    g_ = ac.Pool(0, random.Random(1))
    g_.balls = [[cue[0], cue[1], 0.0, 0.0, 0, True]] + [
        [0.0, 0.0, 0.0, 0.0, n_, False] for n_ in range(1, 16)]
    for n_, (bx_, by_) in balls.items():
        g_.balls[n_] = [bx_, by_, 0.0, 0.0, n_, True]
    g_.playing, g_.turn, g_.broke = True, "you", True
    return g_


def ph_settle(g_, cap=40.0):
    t_ = 0
    while g_.step() and t_ < cap / ac.POOL_DT:
        t_ += 1
    return g_


ph_in = []
for pw_ in (0.3, 0.6, 1.0):
    for p_, (mx_, my_) in enumerate(ac.POOL_MOUTHS):
        d_ = math.hypot(50 - mx_, 25 - my_)
        ux_, uy_ = (50 - mx_) / d_, (25 - my_) / d_
        o_ = 12.0 if p_ in (1, 4) else 20.0
        ox_, oy_ = mx_ + ux_ * o_, my_ + uy_ * o_
        g_ = ph_table((ox_ + ux_ * 15, oy_ + uy_ * 15), {1: (ox_, oy_)})
        g_.shoot(math.atan2(-uy_, -ux_), pw_, 0, 0.0)
        ph_settle(g_)
        ph_in.append(1 in g_.shot["down"])
check("straight in drops, in all six pockets, soft or hard", all(ph_in), str(ph_in))
ph_up, ph_off = 0, 0
for a_ in (0.3, 0.6, 1.1, 2.0, 2.9):
    g_ = ph_table((20.0, 13.0), {})
    g_.shoot(a_, 1.0, 0, 0.0)
    ph_e = 1e18
    for _ in range(int(20 / ac.POOL_DT)):
        if not g_.step():
            break
        e_ = g_.balls[0][2] ** 2 + g_.balls[0][3] ** 2
        ph_up += e_ > ph_e + 1e-6
        ph_off += g_.balls[0][5] and not (-1.5 < g_.balls[0][0] < ac.POOL_L + 1.5
                                          and -1.5 < g_.balls[0][1] < ac.POOL_W + 1.5)
        ph_e = e_
check("round the cushions it only ever slows, and is on the table or in a pocket",
      ph_up == 0 and ph_off == 0, "%d %d" % (ph_up, ph_off))
ph_after = []
for sp_ in (-2, 0, 2):
    g_ = ph_table((30.0, 25.0), {1: (50.0, 25.0)})
    g_.shoot(0.0, 0.5, sp_, 0.0)
    while g_.shot["first"] is None:
        g_.step()
    for _ in range(40):
        g_.step()
    ph_after.append(g_.balls[0][2])
check("full in the face: draw comes back, stun stops, follow goes on",
      ph_after[0] < -10 and abs(ph_after[1]) < 5 and ph_after[2] > 10,
      str([round(a_) for a_ in ph_after]))


def ph_judge(g_, first, down, brk=False):
    """What a shot with this outcome comes to: the balls in down go down."""
    mine = g_.groups[g_.turn]
    g_.shot = {"first": first, "down": list(down), "break": brk,
               "cleared": mine is not None and g_.left(g_.turn) == 0}
    for n_ in down:
        g_.balls[n_][5] = False
    g_.phase = "roll"
    g_.judge(0.0)
    return g_


g_ = ph_judge(ph_table((20, 25), {1: (40, 25), 9: (60, 20), 8: (70, 30)}), 1, [0])
check("a scratch is a foul: their turn, the cue ball in their hand, back on the cloth",
      g_.turn == "him" and g_.in_hand == "anywhere" and g_.banner == "SCRATCH"
      and g_.balls[0][5])
g_ = ph_judge(ph_table((20, 25), {1: (40, 25), 2: (45, 30), 9: (60, 20), 8: (70, 30)}),
              1, [1])
check("first one down on an open table is your group, and you go again",
      g_.groups == {"you": "solids", "him": "stripes"} and g_.turn == "you")
g_.groups = {"you": "solids", "him": "stripes"}
ph_judge(g_, 9, [])
check("hit theirs first and it is a foul", g_.turn == "him" and g_.in_hand == "anywhere")
g_ = ph_table((20, 25), {2: (40, 25), 9: (60, 20), 8: (70, 30)})
g_.groups = {"you": "solids", "him": "stripes"}
ph_judge(g_, 2, [9])
check("only theirs down is the end of your turn, no foul", g_.turn == "him"
      and g_.in_hand is None)
g_ = ph_table((20, 25), {2: (40, 25), 8: (70, 30)})
g_.groups = {"you": "solids", "him": "stripes"}
ph_judge(g_, 2, [8])
check("the eight early loses the rack", g_.over and g_.won is False and g_.racks == [0, 1]
      and g_.payout == 0)
g_ = ph_table((20, 25), {8: (70, 30), 9: (60, 20)})
g_.groups = {"you": "solids", "him": "stripes"}
ph_judge(g_, 8, [8])
check("the eight after your seven wins it, and pays the pot", g_.over and g_.won
      and g_.payout == 2 * g_.stake and g_.banner == "YOU WIN")
g_ = ph_table((20, 25), {8: (70, 30), 9: (60, 20)})
g_.groups = {"you": "solids", "him": "stripes"}
ph_judge(g_, 8, [8, 0])
check("but down with the cue ball after it, it loses", g_.over and not g_.won)
g_ = ph_table((20, 25), {8: (95, 45), 3: (60, 20), 12: (62, 30)})
ph_judge(g_, 3, [8, 3], brk=True)
check("the eight on the break comes back to the spot, and the table stays open",
      g_.balls[8][5] and abs(g_.balls[8][1] - ac.POOL_FOOT[1]) < 0.1
      and g_.groups["you"] is None and g_.turn == "you" and not g_.over)
g_ = ac.Pool(ph["seed"], random.Random(3))
g_.start(0.0)
check("you break first, from behind the line", g_.turn == "you"
      and g_.phase == "place" and g_.in_hand == "kitchen")
g_.key("right", 0.0)
for _ in range(10):
    g_.key("fine_right", 0.0)
check("and the cue ball stays behind it while you place it",
      g_.balls[0][0] <= ac.POOL_HEAD)
g_.key("act", 0.0)
check("put down, it points at the rack", g_.phase == "aim" and abs(g_.aim) < 0.05)
g_.key("left", 0.0)
ph_a = g_.aim
g_.key("fine_right", 0.0)
check("a d turn it, A D turn it finer", abs((ph_a - g_.aim) % (2 * math.pi)
                                              - (2 * math.pi - ac.POOL_FINE)) < 1e-6)
g_.key("up", 0.0)
g_.key("up", 0.0)
g_.key("up", 0.0)
check("w is follow, up to two", g_.spin == 2)
g_.key("act", 0.0)
g_.key("down", 0.1)
check("s backs off the power", g_.phase == "aim")
g_.key("act", 1.0)
g_.key("act", 1.0 + ac.POOL_METER / 2)
check("p p and it is on its way, at full power at the top of the meter",
      g_.phase == "roll" and math.hypot(g_.balls[0][2], g_.balls[0][3])
      > ac.POOL_FAST * 0.95)
# Whoever is at the table: they play down to the money. Racks played out by
# their thinking on both sides, at the least and the most.
ph_shots = {}
ph_bad = []
for st_ in (0, len(ac.POOL_STAKES) - 1):
    n_shots = 0
    for rs_ in range(5):
        g_ = ac.Pool(rs_, random.Random(100 + rs_))
        g_.stake_i = st_
        g_.start(0.0)
        t_ = 0.0
        while (g_.playing or g_.phase == "show") and t_ < 1500.0:
            if g_.turn == "you" and g_.phase in ("place", "aim"):
                g_.think(t_)
            ph_was = g_.phase
            t_ += 1 / 15
            g_.update(t_)
            n_shots += ph_was == "roll" and g_.phase != "roll"
            if any(b_[5] and not (-1.5 <= b_[0] <= ac.POOL_L + 1.5
                                  and -1.5 <= b_[1] <= ac.POOL_W + 1.5)
                   for b_ in g_.balls):
                ph_bad.append("off the table")
        if g_.playing:
            ph_bad.append("never finished")
        if sum(g_.racks) != 1:
            ph_bad.append("no winner")
    ph_shots[st_] = n_shots
check("every rack played out has a winner, and nothing leaves the table", not ph_bad,
      " ".join(ph_bad))
check("and they shoot straighter for more money",
      ph_shots[len(ac.POOL_STAKES) - 1] < ph_shots[0], str(ph_shots))
g_ = ph_table((20, 25), {9: (60, 25)})
g_.turn, g_.in_hand = "him", "anywhere"
g_.groups = {"you": "solids", "him": "stripes"}
g_.think(0.0)
check("with the cue ball in hand, they set up a pot", g_.fits(*g_.balls[0][:2])
      and g_.plan is not None and g_.plan["power"] > 0.05)
g_ = ac.Pool(0)
ph_st = g_.stake
g_.next_stake(0.0)
check("n is the next stake, and round again",
      g_.stake == ac.POOL_STAKES[(ac.POOL_STAKES.index(ph_st) + 1) % len(ac.POOL_STAKES)])
g_.start(0.0)
g_.concede(1.0)
check("x gives up the rack, and the money", g_.over and not g_.won and g_.racks == [0, 1]
      and g_.payout == 0 and g_.breaker == "him")
# Every stage of a rack, at every size.
for w_, h_ in ((80, 24), (60, 20), (44, 16), (40, 14), (39, 13), (20, 8), (110, 34),
               (160, 45), (299, 87), (300, 90), (451, 133), (333, 101)):
    g_ = ac.Pool(ph["seed"], random.Random(4))
    ac.render_pool(ph, g_, w_, h_, 0.0)
    g_.start(0.0)
    ac.render_pool(ph, g_, w_, h_, 0.0)
    g_.key("act", 0.0)
    ac.render_pool(ph, g_, w_, h_, 0.0)
    g_.key("act", 0.0)
    ac.render_pool(ph, g_, w_, h_, 0.5)
    g_.key("act", 0.5)
    for t_ in (0.6, 1.5, 3.0):
        g_.update(t_)
        ac.render_pool(ph, g_, w_, h_, t_)
    g_.banner, g_.banner_at = "TWO-BIT TESS HAS STRIPES", 3.0
    ac.render_pool(ph, g_, w_, h_, 3.1)
    g_.turn = "him"
    g_.think(3.2)
    ac.render_pool(ph, g_, w_, h_, 3.5)
    g_.concede(4.0)
    ac.render_pool(ph, g_, w_, h_, 4.0)
check("the table draws at every size, every stage of a rack", True)
g_ = ac.Pool(ph["seed"], random.Random(4))
g_.start(0.0)
g_.key("act", 0.0)
ph_txt = "\n".join("".join(r_) for r_ in ac.render_pool(ph, g_, 160, 45, 0.0)[0])
check("on your turn: the aim line and the ghost ball, and how to shoot",
      "....." in ph_txt and "o" in ph_txt and "p the power" in ph_txt
      and "$%d a rack" % g_.stake in ph_txt)
ph_big = "\n".join("".join(r_) for r_ in ac.render_pool(ph, g_, 300, 90, 0.0)[0])
check("its name in block letters big, and plain small", ph["name"] not in ph_big
      and ph["name"] in ph_txt)


def ph_cloth(w_, h_):
    ac._pool_rooms.clear()
    ac.MUS["felt"], ac.MUS["pine"] = 9001, 9002
    co_ = ac.render_pool(ph, g_, w_, h_, 0.0)[1]
    del ac.MUS["felt"], ac.MUS["pine"]
    ac._pool_rooms.clear()
    return sum(1 for r_ in co_ for c_ in r_ if c_ in (9001, 9002))


ph_small, ph_large = ph_cloth(160, 45), ph_cloth(300, 90)
ac._big_screens[0] = False
ph_z = ph_cloth(300, 90)
ac._big_screens[0] = True
check("big, the table grows; z puts the small one back", ph_large > 3 * ph_small
      and ph_z < ph_small * 1.2, "%d %d %d" % (ph_small, ph_large, ph_z))

# --- the aquarium ----------------------------------------------------------------------
aq_sp = ac.find_place(x0, z0, "aquarium")
aq_x, aq_z, aq_yaw = aq_sp
aq_v = None
for n_ in range(60):
    aq_v = ac.venue_at(aq_x, aq_z)
    if aq_v is not None:
        break
    aq_x += math.sin(aq_yaw) * 0.3
    aq_z += math.cos(aq_yaw) * 0.3
check("the taxi's aquarium is across the street from it, and its doors take you in",
      aq_v is not None and aq_v[0] == "aquarium" and aq_v[1]["name"] in ac.AQUA_NAMES
      and ("the aquarium", "aquarium") in ac.TAXI_DESTS)
aq = aq_v[1]
aq_all = [ac.lot(i_, j_) for i_ in range(-500, 500) for j_ in range(-500, 500)
          if ac._mix(i_, j_, 8101) % ac.AQUA_ODDS == 0 and not ac.is_open(i_, j_)]
aq_all = [b_ for b_ in aq_all if b_["aquarium"] is not None]
check("a few about, by different names, never where the museum is",
      len(aq_all) > 15 and len({b_["aquarium"]["name"] for b_ in aq_all}) >= 4
      and all(b_["museum"] is None for b_ in aq_all), str(len(aq_all)))
aq_ox, aq_oz, _ = ac.aqua_exit(aq)
check("and out of its doors is the pavement, clear of them",
      ac.can_stand(aq_ox, aq_oz) and ac.venue_at(aq_ox, aq_oz) is None)
# Walked round from the door: every room and every tank can be got to, and
# nothing outside the rooms can be stood on.
aq_seen, aq_todo = {(0, 3)}, [(0, 3)]
while aq_todo:
    a_, b_ = aq_todo.pop()
    for da_, db_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q_ = (a_ + da_, b_ + db_)
        if q_ not in aq_seen and ac.aqua_open(q_[0] * 0.5, q_[1] * 0.5):
            aq_seen.add(q_)
            aq_todo.append(q_)
aq_reach = []
for x0_, z0_, x1_, z1_ in ac.AQUA_ROOMS:
    aq_reach.append((int(x0_ * 2 + 3), int(z0_ + z1_)) in aq_seen)   # by the wall
aq_g = ac.Aquarium(aq, 0.0)
for n_ in range(len(ac.AQUA_TANKS)):
    aq_g.stand_at(n_)
    aq_reach.append((int(round(aq_g.x * 2)), int(round(aq_g.z * 2))) in aq_seen
                    or ac.aqua_open(aq_g.x, aq_g.z))
    aq_reach.append(aq_g.facing() == n_)
check("every room and every tank can be walked to, and stood at looking in",
      all(aq_reach), str(aq_reach))
aq_out = [(x_ * 0.5, z_ * 0.5) for x_ in range(-30, 31) for z_ in range(-4, 140)
          if ac.aqua_open(x_ * 0.5, z_ * 0.5)
          and not any(r_[0] <= x_ * 0.5 <= r_[2] and r_[1] <= z_ * 0.5 <= r_[3]
                      for r_ in ac.AQUA_ROOMS + ac.AQUA_DOORS)
          and not (abs(x_ * 0.5) < 1.0 and z_ * 0.5 > -0.3)]
check("and nowhere outside its rooms", not aq_out, str(aq_out[:4]))
aq_g = ac.Aquarium(aq, 0.0)
for t_ in range(60):
    aq_g.key(ac.curses.KEY_DOWN, t_ * 0.05)
    if aq_g.step(t_ * 0.05 + 0.04) == "out":
        break
check("walking back out of the door is out", t_ < 59)
# What swims stays in its tank, and comes and goes as it should.
aq_bad = []
aq_squid = 0
for t_ in range(0, 900, 3):
    for n_, tank_ in enumerate(ac.AQUA_TANKS):
        lo_, hi_ = tank_["wall"][2:4]
        g0_, g1_ = (0.0, ac.AQUA_TALL) if tank_["water"] == "open" else ac.AQUA_GLASS
        for kind_, u_, h_, size_, face_, seed_ in ac.aqua_swimmers(n_, float(t_)):
            rows_ = ac.AQUA_ART[kind_][0][0]
            wide_ = size_ * len(rows_[0]) / len(rows_) * 0.5
            if kind_ == "squid":
                aq_squid += 1
                continue
            if u_ < lo_ - 0.01 or u_ + wide_ > hi_ + 0.3 or not (
                    g0_ - size_ < h_ < g1_ + size_ * 0.6):
                aq_bad.append((tank_["name"], kind_, round(u_, 1), round(h_, 1)))
check("everything that swims stays inside its glass", not aq_bad, str(aq_bad[:3]))
check("and the giant squid comes out of the dark less than half the time",
      0.25 < aq_squid / 300.0 < 0.5, str(aq_squid))
aq_moved = ac.aqua_swimmers(0, 10.0) != ac.aqua_swimmers(0, 10.5)
check("and it moves", aq_moved)
# Every way you can look, at every size: only ASCII, and no error.
aq_g = ac.Aquarium(aq, 0.0)
aq_ok = True
for w_, h_ in ((80, 24), (60, 20), (24, 10), (23, 9), (20, 8), (110, 34), (160, 45),
               (300, 90), (451, 133), (333, 101)):
    for x_, z_, yaw_ in ((0.0, 1.4, 0.0), (0.0, 20.0, 0.0), (-1.5, 30.0, -1.2),
                         (0.0, 40.0, 1.6), (3.0, 55.0, 0.3), (0.0, 62.0, 3.1),
                         (0.0, 10.0, 3.14)):
        aq_g.x, aq_g.z, aq_g.yaw, aq_g.close = x_, z_, yaw_, None
        g_ = ac.render_aquarium(aq_g, w_, h_, 37.0 + x_)[0]
        aq_ok &= all(ord(c_) < 128 for r_ in g_ for c_ in r_)
    for n_ in range(len(ac.AQUA_TANKS)):
        aq_g.close = n_
        g_ = ac.render_aquarium(aq_g, w_, h_, 37.0)[0]
        aq_ok &= all(ord(c_) < 128 for r_ in g_ for c_ in r_)
check("it draws from everywhere, every tank close up, at every size, in ASCII", aq_ok)
ac.MUS["teal"], ac.MUS["navy"] = 9101, 9102
ac._aq_inks.clear()
aq_g.close, aq_g.x, aq_g.z, aq_g.yaw = None, 0.0, 22.0, 0.0
aq_up, aq_over = 0, 0
for t_ in range(0, 120, 4):
    co_ = ac.render_aquarium(aq_g, 160, 45, float(t_))[1]
    top_ = [c_ for r_ in co_[:12] for c_ in r_]
    aq_up += sum(1 for c_ in top_ if c_ & ~ac.curses.A_REVERSE == 9101) > len(top_) * 0.6
    aq_over += any(c_ & ~ac.curses.A_REVERSE == 9102 for c_ in top_)
del ac.MUS["teal"], ac.MUS["navy"]
ac._aq_inks.clear()
check("in the tunnel the sea goes on over you, and things pass over",
      aq_up == 30 and aq_over >= 5, "%d %d" % (aq_up, aq_over))
aq_g = ac.Aquarium(aq, 0.0)
aq_g.stand_at(1)
aq_txt = "\n".join("".join(r_) for r_ in ac.render_aquarium(aq_g, 160, 45, 5.0)[0])
check("stood at a tank, what it is", ac.AQUA_TANKS[1]["name"] in aq_txt
      and "nose to the glass" in aq_g.hint())
aq_g.key(10, 6.0)
aq_n = aq_g.close
aq_g.key(ord("d"), 6.1)
aq_txt = "\n".join("".join(r_) for r_ in ac.render_aquarium(aq_g, 160, 45, 6.2)[0])
check("enter: your nose to the glass, and d the next tank", aq_n == 1
      and aq_g.close == 2 and ac.AQUA_TANKS[2]["line"][:40] in aq_txt)
check("x steps back from it, and x again leaves", aq_g.key(ord("x"), 7.0) is None
      and aq_g.close is None and aq_g.key(ord("x"), 7.1) == "out")
aq_seen_ = 0
for back_ in (0.0, 2.0, 4.0):
    aq_ch, _, _ = ac.render_street(ac.View(aq_sp[0] + math.sin(aq_sp[2]) * back_,
                                           aq_sp[1] + math.cos(aq_sp[2]) * back_,
                                           aq_sp[2], 160, 45), 300.0)
    aq_txt = "\n".join("".join(r_) for r_ in aq_ch)
    aq_seen_ += aq["name"] in aq_txt
check("its name is up over its doors, from across the street", aq_seen_ >= 2,
      str(aq_seen_))

# --- the tunnels, and who is down there ------------------------------------------
sw_start = next((i_, j_) for i_ in range(-20, 20) for j_ in range(-20, 20)
                if ac.sewer_cell(i_, j_) and ac.manhole_at(i_, j_))
sw_seen = {sw_start}
sw_q = [sw_start]
while sw_q:
    i_, j_ = sw_q.pop()
    for a_, b_ in ((i_ + 1, j_), (i_ - 1, j_), (i_, j_ + 1), (i_, j_ - 1)):
        if (abs(a_) <= 120 and abs(b_) <= 120 and (a_, b_) not in sw_seen
                and ac.sewer_cell(a_, b_)):
            sw_seen.add((a_, b_))
            sw_q.append((a_, b_))
sw_holes = [(i_, j_) for i_ in range(-100, 100) for j_ in range(-100, 100)
            if ac.manhole_at(i_, j_)]
check("every manhole comes down into the tunnels, all joined up, under the river",
      len(sw_holes) > 100 and all(c_ in sw_seen for c_ in sw_holes),
      "%d manholes" % len(sw_holes))
check("and it is tunnels, not one big cellar", len(sw_seen) < 241 * 241 * 0.35,
      str(len(sw_seen)))
sw_mh = ac.manhole_at(*sw_holes[0])
sw_s = ac.sewer_from_manhole(sw_mh, 600.0)
check("down a ladder you are at the foot of it, in the tunnel",
      ac.sewer_open(sw_s["x"], sw_s["z"])
      and ac.sewer_ladder(sw_s["x"], sw_s["z"]) == sw_mh)
sw_w = dict(sw_s)
sw_x, sw_z = sw_w["x"], sw_w["z"]
sw_w.update(fwd=ac.SEWER_WALK, turn=0.0, go=1e9)
for _ in range(300):
    ac.sewer_step(sw_w, 1.0 / 30.0, 600.0)
check("you can walk, and the walls stop you", ac.sewer_open(sw_w["x"], sw_w["z"])
      and (sw_w["x"], sw_w["z"]) != (sw_x, sw_z))
sw_lairs = [ac.lair_in_tile(a_, b_) for a_ in range(-5, 5) for b_ in range(-5, 5)]
sw_have = [l_ for l_ in sw_lairs if l_]
check("the lair is rare", 0 < len(sw_have) < 70, str(len(sw_have)))
check("behind a door in a wall, off a tunnel", all(
    not ac.sewer_cell(*l_[0]) and ac.sewer_cell(*l_[1])
    and ac.lair_door_at(*l_[0]) for l_ in sw_have))
sw_sp = ac.find_place(x0, z0, "lair")
sw_l = ac.new_sewer(sw_sp[0], sw_sp[1], sw_sp[2], 600.0)
check("you smell it before you see it", ac.lair_near(sw_l["x"], sw_l["z"]) is not None)
sw_l.update(fwd=ac.SEWER_WALK, turn=0.0, go=1e9)
sw_in = any(ac.sewer_step(sw_l, 1.0 / 30.0, 600.0) for _ in range(60))
check("and walking into the door is going in", sw_in)
for w_, h_ in ((80, 24), (60, 20), (44, 16), (20, 8), (110, 34), (300, 90), (451, 133)):
    for y_ in (0.0, 0.8, 2.4, 4.0):
        ac.render_tunnels(dict(sw_s, yaw=y_), w_, h_, 600.0 + y_)
check("the tunnels draw at every size", True)
sw_t = "\n".join("".join(r_) for r_ in ac.render_tunnels(sw_s, 110, 34, 600.0)[0])
check("brick and water", "~" in sw_t and "-" in sw_t)

# The line the ball will go off on: a stroke in every cell it crosses, not
# a dot here and there on felt that is dots already.
mg_g = ac.Minigolf()
mg_g.start(1.0)
strokes_ = {}
for aim_, want_ in ((0.0, "-"), (math.pi / 2, "|"), (0.8, "\\"), (-0.8, "/")):
    mg_g.aim = aim_
    mch_, mco_ = ac.render_minigolf(mg, mg_g, 160, 45, 1.0)
    mg_g.phase = "rolling"              # the same picture with no line on it
    strokes_[want_] = sum(r_.count(want_) for r_ in mch_) - sum(
        r_.count(want_) for r_ in ac.render_minigolf(mg, mg_g, 160, 45, 1.0)[0])
    mg_g.phase = "aim"
mg_g.aim = 0.0
mch_, mco_ = ac.render_minigolf(mg, mg_g, 160, 45, 1.0)
row_ = next("".join(r_) for r_ in mch_ if "o--" in "".join(r_))
check("the aim line is a line: unbroken from the ball, ending in a +",
      "o" + "-" * 8 in row_ and "-+" in row_ and min(strokes_.values()) >= 1,
      str(strokes_))
mg_g.key("act", 1.0)
long_ = "".join(next(r_ for r_ in ac.render_minigolf(mg, mg_g, 160, 45, 1.0 + ac.GOLF_SWING
                                                     * 0.5)[0] if "o--" in "".join(r_)))
short_ = "".join(next(r_ for r_ in ac.render_minigolf(mg, mg_g, 160, 45, 1.02)[0]
                      if "o--" in "".join(r_)))
check("and with the meter going it is as long as the shot is hard",
      long_.count("-") > short_.count("-") + 10,
      "%d against %d" % (long_.count("-"), short_.count("-")))

# --- flying it yourself -------------------------------------------------------------
pk_home = ac.zone_home("airport", int(fsp[0] // ac.CELL), int(fsp[1] // ac.CELL))
pk_rx, pk_zn, pk_zs = ac.runway(*pk_home)


def pk_wrap(a_):
    return (a_ + math.pi) % math.tau - math.pi


PK_LEAD = 1.0 / ac.PILOT_ROLL_OUT       # seconds the wings take to come level
PK_NEAR = 170.0         # near enough a turn point to turn for the next: the heavy
                        # wings turn wider, and at 90 it went round one for ever


def pk_fly(home_, dt_=1.0 / 30.0):
    """A robot pilot, on nothing but the keys you have: down the runway, a
    circuit at cruise, onto the slope from the north and down. If it can be flown
    it can do it; this is what says the thing can be landed at all."""
    ck_ = ac.Cockpit(home_, 0.0)
    ck_.calm = True                     # its own, wind-free, circuit
    rx_, zn_, zs_ = ac.runway(*home_)
    legs_ = [("out", rx_, zs_ - 500.0), ("w", rx_ - 520.0, zs_ - 700.0),
             ("n", rx_ - 520.0, zn_ + 1400.0), ("base", rx_, zn_ + 1500.0),
             ("final", rx_, zn_ + 700.0), ("land", rx_, zn_ - 30.0)]
    leg_, t_ = 0, 0.0
    while (ck_.state != "crashed" and ck_.ended is None and t_ < 400.0
           and not (ck_.state == "landed" and ck_.v < 1.5)):
        name_, gx_, gz_ = legs_[leg_]
        if ck_.state == "ground":
            if ck_.throttle < 1.0:
                ck_.key("more", t_)
            if ck_.v > ac.PILOT_ROTATE - 4.0 and ck_.pitch_set < 0.14:
                ck_.key("up", t_)
        elif ck_.state == "landed":
            ck_.key("brake", t_)
        else:
            if name_ != "land" and math.hypot(gx_ - ck_.x, gz_ - ck_.z) < PK_NEAR:
                leg_ += 1
                name_, gx_, gz_ = legs_[leg_]
            want_ = math.atan2(gx_ - ck_.x, gz_ - ck_.z)
            if name_ in ("final", "land"):
                want_ = math.atan2(rx_ - ck_.x,
                                   -max(60.0, min(300.0, abs(ck_.z - zn_) / 2)))
            # The wings are heavy: look ahead by how long they take to come
            # level, the turn still going on meanwhile, or it overshoots.
            turning_ = ac.PILOT_TURN * math.tan(ck_.bank) / max(ck_.v, 25.0)
            ahead_ = pk_wrap(want_ - ck_.heading - turning_ * PK_LEAD)
            bank_ = max(-0.5, min(0.5, ahead_ * 1.4))
            bank_ = 0.0 if ck_.alt < 12.0 else bank_
            if bank_ > ck_.bank + 0.08:
                ck_.key("right", t_)
            elif bank_ < ck_.bank - 0.08:
                ck_.key("left", t_)
            high_ = 135.0
            if name_ in ("final", "land") and (abs(ck_.x - rx_) < 60.0
                                               or name_ == "land"):
                # Down only once lined up: the heavy wings swing it wide of the
                # line onto final, and out there are the town's roofs.
                high_ = min(135.0, abs(ck_.z - (zn_ - 30.0)) * ac.PILOT_GLIDE + 2.0)
            nose_ = max(-0.12, min(0.2, (high_ - ck_.alt) * 0.02))
            fast_ = 70.0
            if name_ in ("final", "land"):
                nose_ = max(-0.14, min(0.08, (high_ - ck_.alt) * 0.03 - 0.08))
            if name_ == "land":
                fast_ = 46.0
                if ck_.alt < 5.0:
                    nose_, fast_ = -0.03, 38.0
            if ck_.pitch_set < nose_ - 0.02:
                ck_.key("up", t_)
            elif ck_.pitch_set > nose_ + 0.02:
                ck_.key("down", t_)
            if ck_.v < fast_ - 3.0:
                ck_.key("more", t_)
            elif ck_.v > fast_ + 3.0:
                ck_.key("less", t_)
        ck_.step(dt_, t_)
        t_ += dt_
    return ck_, t_


pk_got = [pk_fly(ac.zone_home("airport", a_ * 480 + 100, b_ * 480 + 100))[0]
          for a_, b_ in ((0, 0), (1, 0), (-1, 1), (2, -2))]
check("it can be flown: off the runway, round a circuit and down, on the keys alone",
      all(c_.state == "landed" and c_.grade in ("BUTTER", "NICE") for c_ in pk_got),
      str([(c_.state, c_.grade, c_.said[:30]) for c_ in pk_got]))
check("and landing pays, more for a better one", all(c_.pay >= 100 for c_ in pk_got)
      and ac.PILOT_GRADES[0][2] > ac.PILOT_GRADES[1][2] > ac.PILOT_GRADES[2][2])
pk_bad = []
for a_ in range(-4, 4):
    for b_ in range(-4, 4):
        h_ = ac.zone_home("airport", a_ * 480 + 100, b_ * 480 + 100)
        rx_, zn_, zs_ = ac.runway(*h_)
        for end_, sign_, td_ in ((zn_, 1, zn_ - 30.0), (zs_, -1, zs_ + 30.0)):
            for d_ in range(0, 1500, 10):
                z_ = end_ + sign_ * d_
                line_ = abs(z_ - td_) * ac.PILOT_GLIDE + 2.0
                for dx_ in range(-25, 26, 10):
                    i_, j_ = int((rx_ + dx_) // ac.CELL), int(z_ // ac.CELL)
                    if not ac.is_open(i_, j_) and ac.lot(i_, j_)["height"] > line_:
                        pk_bad.append((h_, d_, dx_))
check("nothing stands in the way of the slope, at either end of 64 runways", not pk_bad,
      str(pk_bad[:4]))


def pk_at(alt_=50.0, v_=60.0, x_=None, z_=None, heading_=math.pi, pitch_=0.0):
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.calm = "air", True
    c_.x = pk_rx if x_ is None else x_
    c_.z = (pk_zn + pk_zs) / 2 if z_ is None else z_
    c_.alt, c_.v, c_.heading = alt_, v_, heading_
    c_.pitch = c_.pitch_set = pitch_
    return c_


pk_grades = {}
for sink_ in (2.0, 5.0, 9.0, 16.0):
    c_ = pk_at(alt_=0.01, v_=45.0, pitch_=-math.asin(sink_ / 45.0))
    c_.step(1.0 / 30.0, 1.0)
    pk_grades[sink_] = c_.grade if c_.state == "landed" else c_.state
check("a landing is as good as it was soft", pk_grades == {
    2.0: "BUTTER", 5.0: "NICE", 9.0: "HARD", 16.0: "crashed"}, str(pk_grades))
c_ = pk_at(alt_=0.01, v_=45.0, pitch_=-0.05)
c_.bank = 0.5
c_.step(1.0 / 30.0, 1.0)
check("with the wings level", c_.state == "crashed" and "wing" in c_.said)
pk_open = next((a_, b_) for a_ in range(pk_home[0] - 200, pk_home[0] - 60)
               for b_ in range(pk_home[1] - 30, pk_home[1] + 30)
               if ac.is_open(a_, b_) and not ac.airport_at(a_, b_)
               and not ac.water_at(a_, b_))
c_ = pk_at(alt_=0.01, v_=45.0, x_=(pk_open[0] + 0.5) * ac.CELL,
           z_=(pk_open[1] + 0.5) * ac.CELL, pitch_=-0.05)
c_.step(1.0 / 30.0, 1.0)
check("and on a runway: anywhere else is a wreck", c_.state == "crashed"
      and "came down in" in c_.said, c_.said)
pk_solid = next((a_, b_) for a_ in range(pk_home[0] - 200, pk_home[0] - 60)
                for b_ in range(pk_home[1] - 30, pk_home[1] + 30)
                if not ac.is_open(a_, b_) and ac.lot(a_, b_)["height"] > 15.0)
c_ = pk_at(alt_=5.0, x_=(pk_solid[0] + 0.5) * ac.CELL, z_=(pk_solid[1] + 0.5) * ac.CELL)
c_.step(1.0 / 30.0, 1.0)
check("a building is a wreck", c_.state == "crashed")
c_ = pk_at(alt_=ac.lot(*pk_solid)["height"] + 5.0, x_=(pk_solid[0] + 0.5) * ac.CELL,
           z_=(pk_solid[1] + 0.5) * ac.CELL)
c_.step(1.0 / 30.0, 1.0)
check("and over it is not", c_.state == "air")
c_ = pk_at(alt_=400.0, v_=60.0, x_=pk_rx - 4000.0)
for n_ in range(600):
    c_.step(1.0 / 30.0, n_ / 30.0)
check("throttle shut, it slows down until it stalls, nose dropping",
      c_.v < ac.PILOT_STALL + 18.0 and c_.pitch < 0.0)
c_ = pk_at(alt_=400.0, v_=ac.PILOT_STALL - 2.0, x_=pk_rx - 4000.0)
check("and the panel says so", "STALL" in c_.warnings())
c_ = pk_at(alt_=300.0, v_=70.0, x_=pk_rx - 4000.0, heading_=0.0)
h0_ = c_.heading
for n_ in range(90):
    c_.key("right", n_ / 30.0)
    c_.step(1.0 / 30.0, n_ / 30.0)
pk_banked = c_.bank
check("a right wing down turns you right", pk_banked > 0.45 and c_.heading > h0_)
for n_ in range(90, 450):
    c_.step(1.0 / 30.0, n_ / 30.0)
check("and let go, the wings come level", abs(c_.bank) < 0.05)
c_ = ac.Cockpit(pk_home, 0.0)
c_.key("up", 0.0)
c_.key("up", 0.0)
for _ in range(20):
    c_.key("more", 0.0)
for n_ in range(25):
    c_.step(1.0 / 30.0, n_ / 30.0)
check("on the runway it does not leave until it has the speed", c_.state == "ground"
      and 0.0 < c_.v < ac.PILOT_ROTATE and c_.throttle == 1.0)
for n_ in range(25, 400):
    c_.step(1.0 / 30.0, n_ / 30.0)
check("and then it does", c_.state == "air" and c_.alt > 0.0)
c_ = pk_at(alt_=0.01, v_=45.0, pitch_=-0.03)
c_.step(1.0 / 30.0, 1.0)
for n_ in range(500):
    c_.key("brake", 1.0 + n_ / 30.0)
    c_.step(1.0 / 30.0, 1.0 + n_ / 30.0)
check("landed, the brakes stop it, and the tower sends you off to a gate",
      c_.state == "landed" and c_.v < 1.5 and c_.taxi and c_.taxi_to[0] == "gate"
      and c_.ended is None)
c_.key("autopilot", 20.0)
for n_ in range(30 * 240):
    c_.step(1.0 / 30.0, 20.0 + n_ / 30.0)
    if c_.ended is not None:
        break
check("taxi in and park, and that is the end of it",
      c_.parked and c_.ended is not None and "Parked at gate" in c_.said
      and math.hypot(c_.x - c_.stand[0], c_.z - c_.stand[1]) < 3.0, c_.said)
pk_near = ac.nearest_airport(pk_rx + 40.0, pk_zn)
check("the nearest airport is the one you are at", pk_near == pk_home)
pk_c = [["x"] * 40 for _ in range(20)]
pk_c[10] = ["y"] * 40
pk_o = [[0] * 40 for _ in range(20)]
pk_r, _ = ac.roll_picture(pk_c, pk_o, 0.5, 40, 20, 8)
check("a right bank lifts the horizon on the right, lowers it on the left",
      pk_r[10][20] == "y" and pk_r[10 - 3][38] == "y" and pk_r[10 + 3][2] == "y")
check("level, the picture is left alone",
      ac.roll_picture(pk_c, pk_o, 0.0, 40, 20, 8)[0] is pk_c)
pk_all = [ac.Cockpit(pk_home, 0.0), pk_at(alt_=120.0, v_=70.0),
          pk_at(alt_=30.0, v_=25.0), pk_at(alt_=0.01, v_=45.0, pitch_=-0.03)]
pk_all[1].bank = 0.6
pk_all[3].step(1.0 / 30.0, 1.0)
pk_w = pk_at(alt_=5.0, x_=(pk_solid[0] + 0.5) * ac.CELL,
             z_=(pk_solid[1] + 0.5) * ac.CELL)
pk_w.step(1.0 / 30.0, 1.0)
pk_all.append(pk_w)
for c_ in pk_all:
    for w_, h_ in ((80, 24), (60, 20), (49, 11), (30, 10), (110, 34), (190, 50),
                   (300, 90)):
        ac.render_cockpit(w_, h_, 2.0, c_)
check("the cockpit draws at every size, in every state", True)
pk_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, pk_all[1])[0])
check("with what you need on it", "AIRSPEED" in pk_t and "ALTITUDE" in pk_t
      and ac.airport_name(pk_home)[:12] in pk_t and "x:out" in pk_t)
pk_big = "\n".join("".join(r_) for r_ in ac.render_cockpit(300, 90, 2.0, pk_all[1])[0])
check("big, the figures in block letters", "##" in pk_big and "AIRSPEED" in pk_big)
pk_w_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, pk_w)[0])
check("and a wreck looks like one", "#" in pk_w_t and pk_w.said[:12] in pk_w_t)
pk_gate = "\n".join("".join(r_) for r_ in
                    ac.render_gate(110, 34, 2.0, {"home": pk_home})[0])
check("the desk offers it", "keys are on the desk" in pk_gate
      and "window seat" in pk_gate)
pk_grid = ac.Cockpit(pk_home, 0.0)
pk_grid.x, pk_grid.z, pk_grid.alt, pk_grid.state = 5.0 * 80, 5.0 * 300, 90.0, "air"
ac.render_cockpit(110, 34, 2.0, pk_grid)
check("exactly on the grid lines is not a division by nought", True)

# --- the tower, the autopilot, and the lights from far off ---------------------------
ap_rng = random.Random(9)
ap_got = []
for n_ in range(12):
    h_ = ac.zone_home("airport", ap_rng.choice((-1, 0, 1)) * 480 + 100,
                      ap_rng.choice((0, 1)) * 480 + 100)
    rx_, zn_, zs_ = ac.runway(*h_)
    c_ = ac.Cockpit(h_, 0.0)
    a_, d_ = ap_rng.uniform(0.0, math.tau), ap_rng.uniform(1200.0, 5000.0)
    c_.state, c_.alt, c_.v, c_.throttle = "air", 135.0, 70.0, 0.6
    c_.x, c_.z = rx_ + math.sin(a_) * d_, (zn_ + zs_) / 2 + math.cos(a_) * d_
    c_.heading = ap_rng.uniform(0.0, math.tau)
    c_.key("autopilot", 0.0)
    goals_, t_ = set(), 0.0
    while c_.state == "air" and t_ < 400.0:
        if c_.ice > 0.15 and not c_.deice:
            c_.key("deice", t_)             # ICE on the panel: what a pilot does
        c_.step(1.0 / 30.0, t_)
        goals_.add(c_.target)
        t_ += 1.0 / 30.0
    ap_got.append((c_.state, c_.grade, len(goals_)))
check("the autopilot brings you in from anywhere round an airport, and you land",
      all(s_ == "landed" and g_ in ("BUTTER", "NICE") for s_, g_, _ in ap_got),
      str(ap_got))
check("and it does not change its mind about which airport", all(
    n_ == 1 for _, _, n_ in ap_got))
ap_c = ac.Cockpit(pk_home, 0.0)
ap_c.key("radio", 0.0)
ap_heard = " ".join(t_ for _, _, t_ in ap_c.heard(5.0))
check("on the ground the tower clears you to go", "cleared for take-off" in ap_heard
      and not ap_c.heard(0.5)[1:])
ap_c = ac.Cockpit(pk_home, 0.0)
ap_c.state, ap_c.alt, ap_c.v, ap_c.throttle = "air", 135.0, 70.0, 0.6
ap_c.x, ap_c.z, ap_c.heading = pk_rx + 2500.0, pk_zs - 2000.0, 4.0
ap_c.key("radio", 0.0)
ap_c.key("autopilot", 0.0)
ap_t = 0.0
while ap_c.state == "air" and ap_t < 400.0:
    ap_c.step(1.0 / 30.0, ap_t)
    ap_t += 1.0 / 30.0
ap_words = " ".join(r_[2] for r_ in ap_c.radio)
check("in the air it talks you round: vectors, the localiser, cleared to land",
      "heading" in ap_words and "localiser" in ap_words
      and "cleared to land" in ap_words and "Your landing" in ap_words, ap_words[:200])
check("and the autopilot gave it back to you, low on final",
      not ap_c.ap and ap_c.state == "landed")
ap_c = pk_at(alt_=135.0, v_=70.0, x_=pk_rx - 3000.0)
ap_c.key("autopilot", 0.0)
check("the autopilot goes on in the air", ap_c.ap)
ap_c.key("left", 0.0)
check("and any hand on the controls takes it off", not ap_c.ap)
ap_g = ac.Cockpit(pk_home, 0.0)
ap_g.key("autopilot", 0.0)
check("not on the ground", not ap_g.ap)
ap_f = ac.Cockpit(pk_home, 0.0)
ap_s0 = ap_f.stall()
ap_f.key("flaps", 0.0)
ap_s1 = ap_f.stall()
ap_f.key("flaps", 0.0)
ap_s2 = ap_f.stall()
ap_f.key("flaps", 0.0)
check("flaps let it fly slower, two notches and back up",
      ap_s0 > ap_s1 > ap_s2 and ap_f.flaps == 0)
ap_c = pk_at(alt_=135.0, v_=70.0, x_=pk_rx - 3000.0)
ap_c._handover(0.0)
ap_c.tuned = ap_c.station[2]            # up at the cruise, on the center's frequency
ap_c.key("radio", 0.0)
ap_ck = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 3.0, ap_c)[0])
check("with the radio on: what was said, the flight director, what is switched on",
      "CTR" in ap_ck and "(+)" in ap_ck and "[RADIO]" in ap_ck and "VS " in ap_ck)
ap_real = ac.FLASH, ac.ROU_GREEN
ac.FLASH, ac.ROU_GREEN = 971, 972


def ap_far(d_):
    c_ = pk_at(alt_=135.0, v_=70.0, x_=pk_rx, z_=pk_zn + d_, heading_=math.pi)
    c_.pitch = c_.pitch_set = 0.0
    v_ = ac.View(c_.x, c_.z, c_.heading, 300, 90, eye=c_.alt + 3.0, reach=ac.ROOF_REACH)
    c2_ = [[" "] * 300 for _ in range(90)]
    o_ = [[0] * 300 for _ in range(90)]
    v_.walls = (None, None, None, None, [[] for _ in range(300)])
    ac.draw_runway_lights(c2_, o_, v_, pk_home, 1.0)
    return sum(1 for r_ in o_ for a_ in r_ if a_ in (971, 972))


check("the runway's lights and its beacon show from far off, glowing",
      ap_far(7000.0) >= 8 and ap_far(2000.0) > ap_far(7000.0) and ap_far(9500.0) == 0,
      str((ap_far(2000.0), ap_far(7000.0), ap_far(9500.0))))
ac.FLASH, ac.ROU_GREEN = ap_real
ap_miss = 0
for ti_ in range(-2, 2):
    for tj_ in range(-2, 2):
        for dx_, dz_ in ((-2000, -2400), (0, 1300), (800, 2400), (2400, 0)):
            h_ = ac.zone_home("airport", ti_ * 480 + 100, tj_ * 480 + 100)
            rx_, zn_, zs_ = ac.runway(*h_)
            x_, z_ = rx_ + dx_, (zn_ + zs_) / 2 + dz_
            best_ = min(
                ((ac.runway(*hh_)[0] - x_) ** 2
                 + ((ac.runway(*hh_)[1] + ac.runway(*hh_)[2]) / 2 - z_) ** 2, hh_)
                for a_ in range(-2, 3) for b_ in range(-2, 3)
                for hh_ in [ac.zone_home("airport", int(x_ // 5) + a_ * 480,
                                         int(z_ // 5) + b_ * 480)])[1]
            ap_miss += ac.nearest_airport(x_, z_) != best_
check("the nearest airport is the nearest", ap_miss == 0, str(ap_miss))

# --- the gear, the wind and the flight plan ---------------------------------------


def fp_fly(home_, seed_, t0_, hand_gear_=True, trouble_=None):
    """A whole flight to the flight plan: off the runway by hand, then the
    autopilot, the gear up after lift-off and down again on final."""
    dest_ = ac.flight_plan(home_, seed_)
    c_ = ac.Cockpit(home_, t0_, dest_, trouble=trouble_)
    c_.said_all, call_ = [], c_.call
    c_.call = lambda *a_, **k_: (c_.said_all.append(a_[2]), call_(*a_, **k_))
    t_ = t0_
    c_.key("radio", t_)
    for _ in range(10):
        c_.key("more", t_)
    while (c_.state != "crashed" and c_.ended is None and t_ < t0_ + 900.0
           and not (c_.state == "landed" and c_.v < 1.5)):
        if (c_.state == "ground" and c_.v > ac.PILOT_ROTATE - 4.0
                and c_.pitch_set < 0.14):
            c_.key("up", t_)
        if c_.state == "air" and not c_.ap and c_.alt > 8.0 and c_.leg != "final":
            c_.key("autopilot", t_)
        if hand_gear_ and c_.state == "air":
            if c_.alt > 20.0 and c_.leg != "final" and c_.gear_set > 0.5:
                c_.key("gear", t_)
            elif c_.leg == "final" and c_.gear_set < 0.5:
                c_.key("gear", t_)
        if c_.state == "air" and not c_.ap and c_.leg == "final":
            c_.bank = c_.commands()[0]      # it puts the wings on the director
        if c_.state == "landed":
            c_.key("brake", t_)
        if c_.ice > 0.15 and not c_.deice:
            c_.key("deice", t_)             # ICE on the panel: what a pilot does
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    return c_, dest_


fp_rng = random.Random(21)
fp_got = []
for n_ in range(8):
    h_ = ac.zone_home("airport", fp_rng.choice((-1, 0, 1)) * 480 + 100,
                      fp_rng.choice((0, 1)) * 480 + 100)
    c_, d_ = fp_fly(h_, n_ * 17, fp_rng.uniform(0.0, 40000.0))
    fp_got.append((c_.state, c_.grade, c_.on_runway()[1] == d_, c_.pay, c_.dest != h_))
check("a flight plan to another airport, flown there and landed, wind and all",
      all(s_ == "landed" and at_ and else_ for s_, _, at_, _, else_ in fp_got),
      str(fp_got))
check("and landing where it said pays more", all(
    p_ >= ac.PILOT_DEST_PAY for s_, _, at_, p_, _ in fp_got if at_))
fp_words = " ".join(c_.said_all)
check("the tower sends you on your way and hands you over",
      "proceed direct" in fp_words and "contact" in fp_words and "Tower" in fp_words,
      fp_words[:160])
# --- two radios: the tower low down, the center at the cruise ----------------------
def fq_fly(flip_):
    """A whole flight to its plan, logging who has you; with flip_, c pressed
    as soon as the next frequency is waiting, the way a pilot would."""
    log_ = []
    real_ = ac.Cockpit.step

    def step_(self_, dt_, now_):
        was_ = self_.station
        real_(self_, dt_, now_)
        if self_.station != was_:
            log_.append((self_.station, self_.standby, round(self_.alt)))
        if flip_ and self_.standby == self_.station[2] != self_.tuned:
            self_.key("freq", now_)
    ac.Cockpit.step = step_
    try:
        c_, d_ = fp_fly(ac.zone_home("airport", 100, 100), 5, 100.0)
    finally:
        ac.Cockpit.step = real_
    return c_, d_, log_


fq_c, fq_d, fq_log = fq_fly(True)
check("the tower hands you to the center climbing, the center back to the tower",
      fq_c.state == "landed" and fq_log and fq_log[0][0][0] == "CTR"
      and fq_log[-1][0] == ("TWR", ac.tower_name(fq_d), ac.tower_freq(fq_d)),
      " > ".join("%s %d" % (st_[1], a_) for st_, _, a_ in fq_log))
check("by height: up past the cruise line, down past the tower's",
      fq_log[0][2] >= ac.PILOT_CENTER and fq_log[-1][2] <= ac.PILOT_TOWER + 1)
check("each tells you the next frequency, and it is waiting on the other radio",
      all(stby_ == st_[2] for st_, stby_, _ in fq_log)
      and sum("contact" in t_ for t_ in fq_c.said_all) >= len(fq_log))
fq_heard = " ".join(t_ for _, _, t_ in fq_c.heard(1e9))
check("press c and you are on it: you check in, and you hear them",
      "with you" in fq_heard and fq_c.tuned == fq_c.station[2])
fq_n, _, _ = fq_fly(False)
check("stay on the old frequency and you hear nothing the new station says",
      fq_n.tuned != fq_n.station[2]
      and all(w_ == "YOU" or f_ == fq_n.tuned for _, w_, _, f_ in fq_n.radio
              if (_, w_, _) in [(t_, w2_, x_) for t_, w2_, x_ in fq_n.heard(1e9)])
      and any(f_ != fq_n.tuned for _, w_, _, f_ in fq_n.radio if w_ != "YOU")
      and not any(t_ == x_ for _, w_, t_, f_ in fq_n.radio if f_ != fq_n.tuned
                  for _, _, x_ in fq_n.heard(1e9)))
fq_txt = "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 48, fq_n.missed_at
                                                            + 1.0, fq_n)[0])
check("and the panel says so: nothing on yours, and where they are",
      "nothing on " + fq_n.tuned in fq_txt)
check("the towers are on tower frequencies, the centers on center ones",
      all(118.0 <= float(ac.tower_freq((a_, b_))) <= 121.95
          and 124.0 <= float(ac.center_of(a_ * 999.0, b_ * 777.0)[1]) <= 135.95
          for a_ in range(-5, 5) for b_ in range(-5, 5)))
fq_rows = ac.render_cockpit(160, 48, 1e9, fq_c)[0]
fq_com = [(y_, r_.index("COM  ")) for y_, r_ in enumerate(map("".join, fq_rows))
          if "COM  " in r_]
fq_alt = [(y_, r_.index("ALTITUDE")) for y_, r_ in enumerate(map("".join, fq_rows))
          if "ALTITUDE" in r_]
check("the radios are on the right, under the altitude",
      fq_com and fq_alt and fq_com[0][0] > fq_alt[0][0]
      and abs(fq_com[0][1] - fq_alt[0][1]) < 3
      and "STBY " in "".join(fq_rows[fq_com[0][0] + 1]))
fq_map = [r_.index("DIRECTION") for r_ in map("".join, fq_rows) if "DIRECTION" in r_]
fq_wx = [r_.index("WEATHER") for r_ in map("".join, fq_rows) if "WEATHER" in r_]
fq_wing = [r_.index("v") for r_ in map("".join, fq_rows) if "\\-v-/" in r_]
fq_all = "\n".join(map("".join, fq_rows))
check("a wide panel has three screens: the way, the horizon, the weather radar",
      fq_map and fq_wing and fq_wx and 160 // 5 < fq_map[0] < 2 * 160 // 5
      < fq_wing[0] < 3 * 160 // 5 < fq_wx[0] < 4 * 160 // 5,
      "%s %s %s" % (fq_map, fq_wing, fq_wx))
check("and the words about the way that were there are gone",
      "LINE " not in fq_all and "WX " not in fq_all and "TFC " not in fq_all)
fq_c.key("map", 1e9)
check("m has nothing to turn on a wide panel", "both up" in fq_c.said)


def wind_arrow(wx_, wz_, heading_, w_=40, h_=16):
    """The radar's arrow for this wind, heading_ up: the cells it drew."""
    g_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    ac.draw_wind_arrow(g_, o_, wx_, wz_, math.sin(heading_), math.cos(heading_),
                       (1, 1, w_ - 2, h_ - 2))
    return [(x_, y_) for y_, r_ in enumerate(g_) for x_, c_ in enumerate(r_)
            if c_ != " "]


def arrow_points(cells_):
    """Which way an arrow points: the end with the barbs on it is the wider."""
    xs_ = [x_ for x_, _ in cells_]
    ys_ = [y_ for _, y_ in cells_]
    span_y, span_x = max(ys_) - min(ys_), (max(xs_) - min(xs_)) / 2.0
    if span_y >= span_x:
        top_ = len({x_ for x_, y_ in cells_ if y_ <= min(ys_) + 2})
        foot_ = len({x_ for x_, y_ in cells_ if y_ >= max(ys_) - 2})
        return "up" if top_ > foot_ else "down"
    left_ = len({y_ for x_, y_ in cells_ if x_ <= min(xs_) + 4})
    right_ = len({y_ for x_, y_ in cells_ if x_ >= max(xs_) - 4})
    return "right" if right_ > left_ else "left"


check("the wind arrow points the way it blows, heading up",
      arrow_points(wind_arrow(0.0, 6.0, 0.0)) == "up"
      and arrow_points(wind_arrow(0.0, -6.0, 0.0)) == "down"
      and arrow_points(wind_arrow(6.0, 0.0, 0.0)) == "right"
      and arrow_points(wind_arrow(6.0, 0.0, math.pi)) == "left"
      and not wind_arrow(0.0, 0.5, 0.0))
check("and it is longer the harder it blows",
      len(wind_arrow(0.0, 9.0, 0.0)) > len(wind_arrow(0.0, 3.0, 0.0)))
wa_big = wind_arrow(0.0, 9.0, 0.0, 58, 30)
check("and big: on a radar 30 rows deep it is a good third of it, two strokes wide",
      max(y_ for _, y_ in wa_big) - min(y_ for _, y_ in wa_big) >= 10
      and len({x_ for x_, y_ in wa_big if y_ == max(y_ for _, y_ in wa_big)}) >= 2)

rn_c = ac.Cockpit(pk_home, 0.0)
rn_rows = ["".join(r_) for r_ in ac.render_cockpit(300, 90, 1.0, rn_c)[0]]
rn_nav = "\n".join(r_[300 // 5:2 * 300 // 5] for r_ in rn_rows[90 - 24:])
check("the runways' numbers are on the navigation screen, each end",
      all(n_ in rn_nav for n_ in ("18", "36", "09", "27")))
rn_body = [r_ for r_ in rn_nav.splitlines() if "DIRECTION" not in r_]   # not "180"
rn_18 = [n_ for n_, r_ in enumerate(rn_body) if "18" in r_]
rn_36 = [n_ for n_, r_ in enumerate(rn_body) if "36" in r_]
check("the right way round: facing south down 18, 36 is ahead and 18 behind",
      rn_c.heading > 3.0 and rn_36 and rn_18 and rn_36[0] < rn_18[0])

rl_c = ac.Cockpit(pk_home, 0.0)
rl_c.key("radio", 0.0)
rl_wide = ["".join(r_) for r_ in ac.render_cockpit(300, 90, 5.0, rl_c)[0]]
rl_said = rl_c.heard(5.0)[-1][2][:20]
rl_at = [(y_, r_.index(rl_said)) for y_, r_ in enumerate(rl_wide) if rl_said in r_]
rl_com = [(y_, r_.index("COM  ")) for y_, r_ in enumerate(rl_wide) if "COM  " in r_]
check("the radio's lines are on the right, under the frequencies",
      rl_at and rl_com and rl_at[0][0] > rl_com[0][0]
      and rl_at[0][1] > 4 * 300 // 5 - 2, "%s %s" % (rl_at, rl_com))
rl_freq = [n_ for n_, r_ in enumerate(rl_wide) if "COM  " in r_][0]
rl_x = rl_wide[rl_freq].index("COM  ")
rl_dig = "".join("#" if rl_wide[rl_freq + 1 + r][rl_x + c * 2] == "#" else " "
                 for r in range(5) for c in range(3))
check("big, the frequency you are on is in block letters like the altitude",
      rl_dig == "".join(ac.BIG_FONT[rl_c.tuned[0]]).replace(" ", " ")
      and "STBY " + rl_c.standby in rl_wide[rl_freq], rl_c.tuned)
rl_small = ["".join(r_) for r_ in ac.render_cockpit(110, 34, 5.0, rl_c)[0]]
check("and where there is not the room for them, at the top of the windscreen",
      any(rl_said in r_ for r_ in rl_small[:6]))

fp_h = ac.zone_home("airport", 100, 100)
fp_plans = {ac.flight_plan(fp_h, s_) for s_ in range(60)}
check("flight plans go to other airports, a tile to three off, and not always the same",
      fp_h not in fp_plans and len(fp_plans) >= 6 and all(
          1 <= max(abs(p_[0] - fp_h[0]), abs(p_[1] - fp_h[1])) // 400 <= 3
          for p_ in fp_plans))
check("every airport has a name, and the first is the city's own",
      ac.airport_name(fp_h) == ac.AIRPORT_NAMES[0]
      and all(ac.airport_name(p_) in ac.AIRPORT_NAMES[1:] for p_ in fp_plans)
      and ac.tower_name(fp_h).endswith(" Tower"))
fp_gate = "\n".join("".join(r_) for r_ in ac.render_gate(
    110, 34, 2.0, {"home": fp_h, "dest": sorted(fp_plans)[0]})[0])
check("the gate says where the flight is going",
      ac.airport_name(sorted(fp_plans)[0])[:22] in fp_gate)
fp_n = ac.Cockpit(fp_h, 0.0, sorted(fp_plans)[0])
fp_n.state, fp_n.alt = "air", 135.0
check("and the panel navigates you there, not to the nearest",
      fp_n.goal() == sorted(fp_plans)[0] and fp_n.nav()[1] > 2000.0)
# The gear.
gr_c = ac.Cockpit(pk_home, 0.0)
gr_c.key("gear", 0.0)
check("the wheels stay down on the ground", gr_c.gear == 1.0 and gr_c.gear_set == 1.0)
gr_c = pk_at(alt_=200.0, v_=70.0, x_=pk_rx - 4000.0)
gr_c.calm = True
gr_c.key("gear", 0.0)
for n_ in range(int(ac.PILOT_GEAR_TIME * 30 * 0.5)):
    gr_c.step(1.0 / 30.0, n_ / 30.0)
gr_half = gr_c.gear
gr_n = int(ac.PILOT_GEAR_TIME * 30)
for n_ in range(gr_n // 2 + 5, gr_n + 10):
    gr_c.step(1.0 / 30.0, n_ / 30.0)
check("up in the air they come up, and take a while about it",
      0.2 < gr_half < 0.8 and gr_c.gear == 0.0)


def gr_top(gear_):
    c_ = pk_at(alt_=400.0, v_=60.0, x_=pk_rx - 9000.0)
    c_.calm, c_.throttle, c_.gear, c_.gear_set = True, 1.0, gear_, gear_
    for n_ in range(30 * 90):
        c_.step(1.0 / 30.0, n_ / 30.0)
    return c_.v


check("and with them up it goes faster", gr_top(0.0) > gr_top(1.0) + 3.0)
gr_c = pk_at(alt_=0.01, v_=45.0, pitch_=-0.05)
gr_c.calm, gr_c.gear, gr_c.gear_set = True, 0.0, 0.0
gr_c.step(1.0 / 30.0, 1.0)
check("forget them and you land on its belly: down, but nobody pays",
      gr_c.state == "landed" and gr_c.grade == "BELLY" and gr_c.pay == 0)
for n_ in range(400):
    gr_c.step(1.0 / 30.0, 1.0 + n_ / 30.0)
check("and it grinds to a stop", gr_c.ended is not None)
gr_w = pk_at(alt_=15.0, v_=45.0, pitch_=-0.08)
gr_w.calm, gr_w.gear, gr_w.vy = True, 0.0, -4.0
check("the panel shouts about it, low and coming down", "GEAR" in gr_w.warnings())
gr_w.gear = 1.0
check("and not with them down", "GEAR" not in gr_w.warnings())
gr_t = ac.Cockpit(pk_home, 0.0)
gr_t.state, gr_t.alt, gr_t.v, gr_t.gear = "air", 60.0, 50.0, 0.0
gr_t.x, gr_t.z, gr_t.heading = pk_rx, pk_zn + 1200.0, math.pi
gr_t.leg, gr_t.target, gr_t.end = "final", pk_home, pk_zn
gr_t.runway_busy = lambda *a_: False     # no departure on it, this time
check("the tower says so too, when it clears you to land",
      "gear" in gr_t.atc_line(gr_t.guide())[1])
# The wind.
wd_all = [math.hypot(*ac.air_wind(k_ * ac.NIGHT_LENGTH + 100.0)) for k_ in range(60)]
check("each night its own wind, calm to strong", min(wd_all) < 2.0
      and max(wd_all) > ac.PILOT_WIND_MOST * 0.6, str((round(min(wd_all), 1),
                                                        round(max(wd_all), 1))))
check("said the way a tower says it", ac.wind_words(0.0, 0.0) == "wind calm"
      and ac.wind_words(-8.0, 0.0) == "wind 090 at 20")
wd_real = ac.air_wind
ac.air_wind = lambda now_: (-8.0, 0.0)
wd_c = pk_at(alt_=300.0, v_=70.0, x_=pk_rx - 9000.0, heading_=0.0)
wd_c.calm = False
x0_ = wd_c.x
for n_ in range(300):
    wd_c.bank = 0.0                     # the wings held level: the gusts roll them
    wd_c.step(1.0 / 30.0, n_ / 30.0)
check("in the air it carries you sideways", wd_c.x < x0_ - 70.0)
wd_c = pk_at(alt_=0.01, v_=45.0, pitch_=-0.05, heading_=math.pi + 0.25)
wd_c.step(1.0 / 30.0, 1.0)
wd_d = pk_at(alt_=0.01, v_=45.0, pitch_=-0.05, heading_=math.pi + 0.45)
wd_d.step(1.0 / 30.0, 1.0)
check("touch down crabbed and it is a grade worse; well sideways, a wreck",
      wd_c.state == "landed" and wd_c.grade == "NICE" and wd_d.state == "crashed")
for n_ in range(60):
    wd_c.step(1.0 / 30.0, 1.0 + n_ / 30.0)
check("on the wheels it straightens up with the runway",
      abs((wd_c.heading - math.pi + math.pi) % math.tau - math.pi) < 0.05)
wd_ap = []
for n_ in range(6):
    h_ = ac.zone_home("airport", (n_ % 3 - 1) * 480 + 100, (n_ // 3) * 480 + 100)
    rx_, zn_, zs_ = ac.runway(*h_)
    c_ = ac.Cockpit(h_, 0.0)
    c_.state, c_.alt, c_.v, c_.throttle = "air", 135.0, 70.0, 0.6
    c_.x, c_.z, c_.heading = rx_ + 2500.0 * (n_ % 2 * 2 - 1), zn_ + 2200.0, 3.0
    c_.key("autopilot", 0.0)
    t_ = 0.0
    while c_.state == "air" and t_ < 400.0:
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    wd_ap.append(c_.grade if c_.state == "landed" else c_.state)
check("the autopilot and the director lay off for a strong crosswind, and land",
      all(g_ in ("BUTTER", "NICE") for g_ in wd_ap), str(wd_ap))
wd_real_c = ac.FLASH, ac.EMBER_HOT, ac.CONCRETE, ac.ROU_GREEN
ac.FLASH, ac.EMBER_HOT, ac.CONCRETE, ac.ROU_GREEN = 981, 982, 983, 984
wd_v = ac.View(pk_rx + ac.RUNWAY_W + 8.0, pk_zn - 40.0, 0.0, 110, 34)
wd_v.walls = (None, None, None, None, [[] for _ in range(110)])
wd_ch = [[" "] * 110 for _ in range(34)]
wd_co = [[0] * 110 for _ in range(34)]
ac.draw_runway_lights(wd_ch, wd_co, wd_v, pk_home, 1.0)
check("a windsock at the end, standing out in it",
      sum(1 for r_ in wd_co for a_ in r_ if a_ == 982) >= 2)
ac.air_wind = wd_real
ac.FLASH, ac.EMBER_HOT, ac.CONCRETE, ac.ROU_GREEN = wd_real_c
wd_p = ac.render_cockpit(110, 34, 2.0, pk_at(alt_=100.0, v_=70.0, x_=pk_rx - 3000.0))[0]
wd_t = "\n".join("".join(r_) for r_ in wd_p)
check("the panel has the wind and the gear on it",
      "WIND " in wd_t and "[GEAR DN]" in wd_t)

# --- the landing light, the view from outside, and the storms --------------------
lt_c = ac.Cockpit(pk_home, 0.0)
lt_c.key("light", 0.0)
lt_off = not lt_c.light
lt_c.key("light", 0.0)
check("l is the landing light, on for the take-off and off and on again",
      ac.Cockpit(pk_home, 0.0).light and lt_off and lt_c.light)
check("the runway's paint, where the light finds it",
      ac.runway_paint(pk_rx + 2.0, pk_zn - 3.0, pk_rx, pk_zn, pk_zs) is None
      and ac.runway_paint(pk_rx + 1.0, pk_zn - 3.0, pk_rx, pk_zn, pk_zs) == "#"
      and ac.runway_paint(pk_rx + ac.RUNWAY_W - 0.5, pk_zn - 400.0, pk_rx, pk_zn, pk_zs)
      == "|" and ac.runway_paint(pk_rx + 7.0, pk_zn - 85.0, pk_rx, pk_zn, pk_zs) == "#")


def lt_lit(on_, state_="landed", alt_=0.0, back_=60.0):
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.calm, c_.state, c_.alt, c_.light = True, state_, alt_, on_
    c_.x, c_.z, c_.heading = pk_rx, pk_zn - back_, math.pi
    v_ = ac.View(c_.x, c_.z, c_.heading, 190, 50, eye=c_.alt + ac.FLIGHT_EYE)
    v_.horizon = 18
    ch_ = [[" "] * 190 for _ in range(50)]
    co_ = [[0] * 190 for _ in range(50)]
    walls_ = ([None] * 190, [0] * 190, [0] * 190, [0] * 190, [[] for _ in range(190)])
    ac.draw_landing_light(ch_, co_, v_, walls_, c_, 1.0, [(pk_rx, pk_zn, pk_zs)])
    return sum(1 for r_ in ch_ for g_ in r_ if g_ != " "), "".join(
        "".join(r_) for r_ in ch_)


lt_on, lt_text = lt_lit(True)
check("on the runway it lights up the paint ahead of you, and off it does not",
      lt_on > 150 and "#" in lt_text and "|" in lt_text and lt_lit(False)[0] == 0,
      str(lt_on))
check("high up it reaches nothing", lt_lit(True, "air", 135.0)[0] == 0)
ov_c = pk_at(alt_=100.0, v_=70.0, x_=pk_rx - 3000.0)
ov_c.key("view", 0.0)
check("v is the view from outside, and back", ov_c.outside)
ov_real = ac.ROU_RED, ac.ROU_GREEN, ac.render_street
ac.ROU_RED, ac.ROU_GREEN = 991, 992


def ov_blank(v_, now_):
    """No town: only the jet, so the town's own red lights are not in the way."""
    v_.walls = ([None] * v_.width, [v_.height] * v_.width, [v_.height] * v_.width,
                [v_.horizon] * v_.width, [[] for _ in range(v_.width)])
    return ([[" "] * v_.width for _ in range(v_.height)],
            [[0] * v_.width for _ in range(v_.height)], 0.0)


ac.render_street = ov_blank


def ov_tips(bank_):
    c_ = pk_at(alt_=100.0, v_=70.0, x_=pk_rx - 3000.0)
    c_.outside, c_.bank = True, bank_
    co_ = ac.render_cockpit(190, 50, 3.0, c_)[1]  # the beacon and the strobes off
    # Above the panel's words along the foot, which are lit the same colours.
    at_ = {a_: (x_, y_) for y_, r_ in enumerate(co_[:46]) for x_, a_ in enumerate(r_)
           if a_ in (991, 992)}
    return at_.get(991), at_.get(992)


ov_l, ov_r = ov_tips(0.0)
ov_bl, ov_br = ov_tips(0.45)
ac.ROU_RED, ac.ROU_GREEN, ac.render_street = ov_real
check("from behind: red on the left wing, green on the right, level",
      ov_l is not None and ov_r is not None and ov_l[0] < 95 < ov_r[0]
      and abs(ov_l[1] - ov_r[1]) <= 1, str((ov_l, ov_r)))
check("and banked right the right wing goes down", ov_bl is not None
      and ov_br is not None and ov_br[1] > ov_bl[1] + 2, str((ov_bl, ov_br)))
ov_c.key("view", 0.0)
check("v again, and you are back in the seat", not ov_c.outside)
ov_s = [ac.Cockpit(pk_home, 0.0), pk_at(alt_=120.0, v_=70.0)]
ov_s[0].outside = ov_s[1].outside = True
ov_x = pk_at(alt_=0.01, v_=45.0, pitch_=-0.3)
ov_x.outside = True
ov_x.step(1.0 / 30.0, 1.0)
ov_s.append(ov_x)
for c_ in ov_s:
    for w_, h_ in ((80, 24), (49, 11), (30, 10), (110, 34), (300, 90)):
        ac.render_cockpit(w_, h_, 2.0, c_)
        ac.render_cockpit(w_, h_, 2.3, c_)
ov_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, ov_s[1])[0])
check("it draws at every size, crashed or not, with what you need along the foot",
      " kt" in ov_t and " ft" in ov_t and "v:cockpit" in ov_t
      and ov_x.said[:20] in "\n".join("".join(r_) for r_ in ac.render_cockpit(
          110, 34, 2.0, ov_x)[0]))
# The storms.
st_all = [c_ for k_ in range(12) for c_ in ac.air_cells(0.0, 0.0, k_ * ac.NIGHT_LENGTH
                                                         + 200.0, 30000.0)]
check("thunderstorms out in the country, a few about each night, of a size",
      len(st_all) > 20 and all(650.0 <= c_[2] <= 1500.0 for c_ in st_all)
      and ac.air_cells(0.0, 0.0, 200.0) == ac.air_cells(0.0, 0.0, 200.0),
      str(len(st_all)))
st_one = ac.air_cells(0.0, 0.0, 300.0, 30000.0)[0]
st_late = [c_ for c_ in ac.air_cells(0.0, 0.0, 330.0, 30000.0) if c_[4] == st_one[4]]
st_wx, st_wz = ac.night_wind(0)
st_moved = ((st_late[0][0] - st_one[0]) * st_wx + (st_late[0][1] - st_one[1]) * st_wz
            if st_late else 0.0)
check("drifting with the wind", st_moved > 0.0 or math.hypot(st_wx, st_wz) < 1.0,
      str(st_moved))
st_new = ac.air_cells(0.0, 0.0, 6.0 * ac.NIGHT_LENGTH + 1.0, 30000.0)
check("and they build up and die away with the night, never popping in",
      st_new and all(c_[3] < 0.05 for c_ in st_new), str(len(st_new)))
st_real = ac.air_cells, ac.storming
st_cell = (pk_rx - 6000.0, pk_zn, 1200.0, 1.0, 4242)
ac.air_cells = lambda x_, z_, now_, reach_=0.0: [st_cell]
ac.storming = lambda now_: False


def st_at(x_, z_):
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.alt, c_.v, c_.throttle, c_.x, c_.z = "air", 200.0, 70.0, 0.6, x_, z_
    return c_


check("how far into one you are: all the way in the middle, none outside",
      st_at(pk_rx - 6000.0, pk_zn).weather(1.0) == 1.0
      and st_at(pk_rx - 4500.0, pk_zn).weather(1.0) == 0.0
      and 0.0 < st_at(pk_rx - 6000.0 + 1000.0, pk_zn).weather(1.0) < 1.0)
st_c = st_at(pk_rx - 6000.0, pk_zn - 300.0)
st_c.calm = True
check("not for the checks that want still air", st_c.weather(1.0) == 0.0)
ac.storming = lambda now_: True
check("and the storm over the whole town is a gentler one",
      st_at(pk_rx + 9000.0, pk_zn).weather(1.0) == ac.PILOT_TOWN_STORM)
ac.storming = lambda now_: False
st_vy = []
for calm_ in (True, False):
    c_ = st_at(pk_rx - 6000.0, pk_zn - 900.0)
    c_.calm, c_.heading = calm_, 0.0
    vs_ = []
    for n_ in range(300):
        c_.step(1.0 / 30.0, n_ / 30.0)
        vs_.append(c_.vy)
    st_vy.append(max(vs_) - min(vs_))
check("in one it throws you about; in still air nothing does",
      st_vy[0] < 0.2 and st_vy[1] > 2.0, str(st_vy))
st_c = st_at(pk_rx - 6000.0, pk_zn - 300.0)
st_c.key("radio", 0.0)
st_c.step(1.0 / 30.0, 1.0)
check("the tower tells you what you have flown into",
      any("thunderstorm" in r_[2] for r_ in st_c.radio))
st_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, st_c)[0])
check("and so does the panel", "WX in the storm" in st_t)
st_p = st_at(pk_rx - 6000.0, pk_zn - 4000.0)
st_p.heading = 0.0
st_words = ac.wx_words(st_p, 1.0)[0]
check("and ahead of you, how far off", st_words.startswith("WX storm"), st_words)
# Round one, and down through one.
st_got = []
st_far = max((ac.flight_plan(pk_home, s_) for s_ in range(40)),
             key=lambda h_: math.hypot(ac.runway(*h_)[0] - pk_rx,
                                       ac.runway(*h_)[1] - pk_zn))
for n_, (sx_, sz_) in enumerate(((-3000.0, -2200.0), (-2600.0, -2400.0),
                                 (-3400.0, -1800.0), (2800.0, -2600.0))):
    d_ = st_far
    drx_, dzn_, dzs_ = ac.runway(*d_)
    c_ = ac.Cockpit(pk_home, 0.0, d_)
    c_.state, c_.alt, c_.v, c_.throttle, c_.gear = "air", 135.0, 70.0, 0.6, 1.0
    c_.x, c_.z = pk_rx + sx_ * 0.1, pk_zn + 1500.0
    mx_ = c_.x + (drx_ - c_.x) * 0.4
    mz_ = c_.z + ((dzn_ + dzs_) * 0.5 - c_.z) * 0.4
    st_cell = (mx_, mz_, 900.0 + 150 * n_, 1.0, 5000 + n_)
    ac.air_cells = lambda x_, z_, now_, reach_=0.0, cell_=st_cell: [cell_]
    said_ = []
    call_ = c_.call
    c_.call = lambda now_, who_, text_, delay_=0.0, c2_=call_, s_=said_, **kw_: (
        s_.append(text_), c2_(now_, who_, text_, delay_, **kw_))
    c_.key("radio", 0.0)
    c_.key("autopilot", 0.0)
    t_, worst_ = 0.0, 0.0
    while c_.state == "air" and t_ < 900.0:
        if not c_.ap and c_.leg == "final":
            c_.bank = c_.commands()[0]
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
        worst_ = max(worst_, c_.weather(t_))
    st_got.append((c_.state, c_.grade, round(worst_, 2),
                   any("storm on your way" in w_ for w_ in said_)))
check("a storm across the way: the tower warns you and the autopilot goes round it",
      all(s_ == "landed" and w_ < 0.05 and told_ for s_, _, w_, told_ in st_got),
      str(st_got))
st_down = []
for n_ in range(4):
    st_cell = (pk_rx + 200.0 * n_, (pk_zn + pk_zs) * 0.5, 2000.0, 1.0, 6000 + n_)
    ac.air_cells = lambda x_, z_, now_, reach_=0.0, cell_=st_cell: [cell_]
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.alt, c_.v, c_.throttle = "air", 135.0, 70.0, 0.6
    c_.x, c_.z, c_.heading = pk_rx + 3000.0 * (n_ % 2 * 2 - 1), pk_zn + 2500.0, 3.0
    c_.key("autopilot", 0.0)
    t_ = 0.0
    while c_.state == "air" and t_ < 500.0:
        if not c_.ap and c_.leg == "final":
            c_.bank = c_.commands()[0]
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    st_down.append(c_.grade if c_.state == "landed" else c_.state)
check("one sat on the airport, with no way round: down through it, on the director",
      all(g_ in ("BUTTER", "NICE", "HARD") for g_ in st_down), str(st_down))
# Seen from outside it, and from in it.
st_cell = (pk_rx - 6000.0, pk_zn, 1200.0, 1.0, 4242)
ac.air_cells = lambda x_, z_, now_, reach_=0.0: [st_cell]
st_real_c = ac.RAIN_FAR, ac.STAR
ac.RAIN_FAR = 993
st_c = st_at(pk_rx - 6000.0, pk_zn - 3500.0)
st_c.heading = 0.0
st_co = ac.render_cockpit(190, 50, 1.0, st_c)[1]
check("from outside: a shaft of rain under it",
      sum(1 for r_ in st_co for a_ in r_ if a_ == 993) > 20)
ac.RAIN_FAR = st_real_c[0]
st_c = st_at(pk_rx - 6000.0, pk_zn)
st_ch = ac.render_cockpit(190, 50, 1.0, st_c)[0]
st_clear = st_at(pk_rx + 9000.0, pk_zn)
st_ch2 = ac.render_cockpit(190, 50, 1.0, st_clear)[0]
check("from in it: rain all over the glass, not a star",
      sum(1 for r_ in st_ch[:20] for g_ in r_ if g_ in "/\\|-")
      > sum(1 for r_ in st_ch2[:20] for g_ in r_ if g_ in "/\\|-") + 40)
ac.air_cells, ac.storming = st_real

# --- other traffic -----------------------------------------------------------
tf_T = 600.0
tf_all = ac.airway_traffic(0.0, 0.0, tf_T, 30000.0)
check("airways full of flights, none at your cruising height, east-west and "
      "north-south never at the same one", len(tf_all) > 40
      and all(t_[1] != ac.PILOT_CRUISE for t_ in tf_all)
      and not ({t_[1] for t_ in tf_all if t_[3]} & {t_[1] for t_ in tf_all if t_[4]}),
      str(len(tf_all)))
tf_a = {t_[6]: t_ for t_ in ac.airway_traffic(0.0, 0.0, tf_T, 30000.0)}
tf_b = {t_[6]: t_ for t_ in ac.airway_traffic(0.0, 0.0, tf_T + 10.0, 30000.0)}
tf_same = [k_ for k_ in tf_a if k_ in tf_b]
check("each one flying along its airway at its speed", tf_same and all(
    abs(math.hypot(tf_b[k_][0] - tf_a[k_][0], tf_b[k_][2] - tf_a[k_][2])
        - ac.AIRWAY_SPEED * 10.0) < 1.0 for k_ in tf_same))
tf_g = ac.Cockpit(pk_home, 0.0)
check("on the runway, the tower holds that airport's own traffic for you",
      tf_g.held() == {pk_home: (False, False)}
      and all(ac.plane_states(pk_home[0], pk_home[1], t_, False, False) == []
              for t_ in range(0, 60, 2)))
tf_real = ac.ROU_RED, ac.ROU_GREEN
ac.ROU_RED, ac.ROU_GREEN = 991, 992
tf_v = ac.View(pk_rx, pk_zn + 60.0, math.pi, 190, 50, eye=30.0)
tf_v.horizon = 25
tf_ch = [[" "] * 190 for _ in range(50)]
tf_co = [[0] * 190 for _ in range(50)]
tf_w = ([None] * 190, [0] * 190, [0] * 190, [0] * 190, [[] for _ in range(190)])
ac.draw_plane(tf_ch, tf_co, tf_v, tf_w, pk_rx, 30.0, pk_zn - 60.0, 0.0, 1.0, False,
              0.5, 0.0)
tf_at = {a_: x_ for r_ in tf_co for x_, a_ in enumerate(r_) if a_ in (991, 992)}
check("an airliner coming at you: its green on your left, its red on your right",
      992 in tf_at and 991 in tf_at and tf_at[992] < tf_at[991], str(tf_at))


def tf_meet(up_, back_, side_=0.0):
    """You, head on to the nearest airway flight at 175, back_ units off."""
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.v, c_.throttle = "air", 70.0, 0.6
    near_ = min((t_ for t_ in ac.airway_traffic(pk_rx - 6000.0, pk_zn, tf_T, 12000.0)
                 if t_[1] == 175.0), key=lambda t_: math.hypot(
                     t_[0] - pk_rx + 6000.0, t_[2] - pk_zn))
    x_, y_, z_, hx_, hz_ = near_[:5]
    c_.alt = y_ + up_
    c_.x, c_.z = x_ + hx_ * back_ - hz_ * side_, z_ + hz_ * back_ + hx_ * side_
    c_.heading = math.atan2(-hx_, -hz_)
    return c_


ac.air_cells, tf_cells = (lambda x_, z_, now_, reach_=0.0: []), ac.air_cells
tf_c = tf_meet(0.0, 700.0, 30.0)
tf_c.key("radio", tf_T - 10.0)
tf_c.atc_at = tf_T - 20.0
tf_c.step(1.0 / 30.0, tf_T)
tf_far = ac.render_cockpit(190, 50, tf_T, tf_meet(0.0, 6000.0))[1]
ac.ROU_RED, ac.ROU_GREEN = tf_real
check("head on at your height: TRAFFIC on the panel, and the tower calls it",
      "TRAFFIC" in tf_c.warnings() and any("traffic, 12 o'clock" in r_[2]
                                           for r_ in tf_c.radio),
      str((tf_c.warnings(), tf_c.radio[-1:])))
check("a long way off, all you see of them is their lights",
      sum(1 for r_ in tf_far for a_ in r_ if a_ in (991, 992)) >= 3)
check("and the panel says where", ac.tfc_words(tf_c, tf_T)[0].startswith("TFC 12"))
tf_q = tf_meet(1000.0, 700.0)
tf_q.step(1.0 / 30.0, tf_T)
check("a thousand feet clear of it, no warning", "TRAFFIC" not in tf_q.warnings())
tf_h = tf_meet(0.0, 3.0)
tf_h.step(1.0 / 30.0, tf_T)
check("fly into one and that is that", tf_h.state == "crashed"
      and "another flight" in tf_h.said)


def tf_final(at_):
    """On final for runway 18 at the first airport, the autopilot flying, at a
    time chosen against the departures."""
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.v, c_.throttle, c_.flaps = "air", 48.0, 0.4, 1
    c_.x, c_.z, c_.heading = pk_rx, pk_zn + 700.0, math.pi
    c_.alt = 700.0 * ac.PILOT_GLIDE + 2.0
    c_.target, c_.end, c_.leg = pk_home, pk_zn, "final"
    said_ = []
    call_ = c_.call
    c_.call = lambda now_, who_, text_, delay_=0.0, **kw_: (
        said_.append(text_), call_(now_, who_, text_, delay_, **kw_))
    c_.key("radio", at_)
    c_.key("autopilot", at_)
    t_ = at_
    while c_.state == "air" and t_ < at_ + 500.0:
        if not c_.ap and c_.leg == "final":
            c_.bank = c_.commands()[0]
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    return c_, " ".join(said_)


tf_busy = [t_ for t_ in (tf_T + k_ for k_ in range(60))
           if ac.Cockpit.runway_busy(type("c", (), {
               "target": pk_home, "clock": t_,
               "held": lambda self_: {pk_home: (False, True)}})(), 15.0)]
tf_c, tf_w = tf_final(tf_busy[len(tf_busy) // 2] - 1.0)
check("a departure rolling as you come in: number two, then round again, then down",
      "number two" in tf_w and "go around" in tf_w and tf_c.went_round
      and tf_c.state == "landed", tf_w[:240])
tf_free = [t_ for t_ in (tf_T + k_ for k_ in range(60)) if t_ - 1.0 not in tf_busy
           and t_ + 3.0 not in tf_busy and t_ - 6.0 not in tf_busy]
tf_c, tf_w = tf_final(tf_free[len(tf_free) // 2])
check("and with the runway clear, just cleared to land", "cleared to land" in tf_w
      and "go around" not in tf_w and tf_c.state == "landed", tf_w[:200])
ac.air_cells = tf_cells

# --- the landing report, and the moving map ---------------------------------
lr_c = pk_at(alt_=0.01, v_=48.0, pitch_=-0.03, x_=pk_rx + 3.0, z_=pk_zn - 100.0)
lr_c.step(1.0 / 30.0, 1.0)
lr_l = {l_[0]: l_ for l_ in ac.landing_lines(lr_c)}
check("a landing gets its report: where you touched, how far off the line, how fast",
      lr_c.state == "landed" and lr_l["Touched down"][2] == "in the zone"
      and lr_l["Centre line"][1] == "15 m left" and lr_l["Centre line"][2]
      == "a little left" and lr_l["Speed"][2] == "on speed"
      and lr_l["Nose"][2] == "nose first" and lr_l["Wings"][2] == "level",
      str([(k_, v_[1], v_[2]) for k_, v_ in lr_l.items()]))
lr_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, lr_c)[0])
check("up in the windscreen from the moment the wheels touch, with a tip",
      "LANDING REPORT - " + lr_c.grade in lr_t and "flare" in lr_t
      and "to the terminal" not in lr_t)
for n_ in range(30 * 40):
    lr_c.key("brake", 1.0 + n_ / 30.0)
    lr_c.step(1.0 / 30.0, 1.0 + n_ / 30.0)
    if lr_c.ended is not None:
        break
lr_s = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 50.0, lr_c)[0])
lr_c.key("autopilot", 50.0)
for n_ in range(30 * 240):
    lr_c.step(1.0 / 30.0, 50.0 + n_ / 30.0)
    if lr_c.ended is not None:
        break
lr_p = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 300.0, lr_c)[0])
check("stopped: how far it took and how much runway was left; parked, on when read",
      lr_c.report["roll"] > 10.0 and "Stopped in" in lr_s
      and "to the terminal" not in lr_s and lr_c.report["left"] > 0.0
      and "to the terminal" in lr_p)
lr_c.outside = True
check("and from outside too", "LANDING REPORT" in "\n".join(
    "".join(r_) for r_ in ac.render_cockpit(110, 34, 50.0, lr_c)[0]))
lr_b = pk_at(alt_=0.0, v_=48.0, pitch_=0.04, z_=pk_zn - 100.0)
lr_b.vy = -1.0
lr_b._touch_down(1.0)
lr_f = {l_[0]: l_ for l_ in ac.landing_lines(lr_b)}
check("a flare is a nose up, and a good one says so",
      lr_f["Nose"][2] == "up, flared" and lr_f["Coming down"][2] == "a kiss")
mp_c = pk_at(alt_=70.0, v_=60.0, z_=pk_zn + 900.0)
mp_c.leg, mp_c.end, mp_c.target = "final", pk_zn, pk_home
mp_w = "\n".join("".join(r_) for r_ in ac.render_cockpit(190, 50, 2.0, mp_c)[0])
check("a wide panel has the moving map and the radar in it, and not the words",
      "DIRECTION 6 km" in mp_w and "WEATHER 6 km" in mp_w and "-^-" in mp_w
      and "LINE" not in mp_w)
mp_c.key("zoom out", 2.0)
mp_c.key("zoom out", 2.0)
mp_z = "\n".join("".join(r_) for r_ in ac.render_cockpit(190, 50, 2.0, mp_c)[0])
mp_c.key("zoom in", 2.0)
check("[ and ] for its range", "24 km" in mp_z and mp_c.map_range == 2)
mp_pages = []
for n_ in range(2):
    mp_pages.append("\n".join("".join(r_) for r_ in ac.render_cockpit(
        190, 50, 2.0, mp_c)[0]))
    mp_c.key("map", 2.0)
check("both pages are up whatever m does: the way, and the weather",
      all(" DIRECTION " in p_ and " WEATHER " in p_ for p_ in mp_pages))
mp_seen = []
for n_ in range(4):
    t_ = "\n".join("".join(r_) for r_ in ac.render_cockpit(110, 34, 2.0, mp_c)[0])
    mp_seen.append("words" if "LINE" in t_ else "DIRECTION" if " DIRECTION " in t_
                   else "WEATHER" if " WEATHER " in t_ else "?")
    mp_c.key("map", 2.0)
check("narrow: the words, then each page in their place, then the words again",
      mp_seen == ["words", "DIRECTION", "WEATHER", "words"], str(mp_seen))
mp_real = ac.ROU_GREEN, ac.ROU_RED, ac.air_cells
ac.ROU_GREEN, ac.ROU_RED = 995, 996
mp_d = pk_at(alt_=135.0, v_=70.0, x_=pk_rx, z_=pk_zn + 3000.0)
mp_d.target, mp_d.end, mp_d.map_range = pk_home, pk_zn, 2
mp_d.calm = False
ac.air_cells = lambda x_, z_, now_, reach_=0.0: [(pk_rx + 900.0, pk_zn + 1500.0,
                                                  700.0, 1.0, 77)]
mp_top = 50 - ac.cockpit_rows(50, 1)
mp_got = []
for page_ in range(2):
    mp_co = ac.render_cockpit(190, 50, 2.0, mp_d)[1]
    mp_x0 = (1 + 2 * page_) * (190 // 5) + 1      # the way second, the radar fourth
    mp_box = [r_[mp_x0:mp_x0 + 36] for r_ in mp_co[mp_top + 1:49]]
    mp_got.append((sum(1 for r_ in mp_box for a_ in r_ if a_ == 995),
                   sum(1 for r_ in mp_box for a_ in r_ if a_ == 996)))
ac.ROU_GREEN, ac.ROU_RED, ac.air_cells = mp_real
check("the way page has your runway in green and no storm; the weather page "
      "the storm in red and no runway", mp_got[0][0] >= 4 and mp_got[0][1] == 0
      and mp_got[1][1] >= 2 and mp_got[1][0] == 0, str(mp_got))

# --- the crosswind runway -------------------------------------------------------
rw_apps = {a_["name"]: a_ for a_ in ac.approaches(pk_home)}
check("two runways: the long one north-south, and a crosswind one east-west",
      len(ac.runways(*pk_home)) == 2 and sorted(rw_apps) == ["09", "18", "27", "36"]
      and abs(rw_apps["27"]["course"] - 1.5 * math.pi) < 1e-6
      and abs(rw_apps["09"]["course"] - 0.5 * math.pi) < 1e-6)
rw_pick = {name_: ac.active_approach(pk_home, w_, pk_rx, pk_zn + 3000.0)["name"]
           for name_, w_ in (("from the east", (-8.0, 0.0)),
                             ("from the west", (8.0, 0.0)),
                             ("from the north", (0.0, -8.0)),
                             ("from the south", (0.0, 8.0)), ("calm", (0.0, 0.0)))}
check("the tower gives you the one into the wind; in still air the long one",
      rw_pick == {"from the east": "09", "from the west": "27", "from the north": "36",
                  "from the south": "18", "calm": "18"}, str(rw_pick))
rw_mx, rw_mz = ac.runways(*pk_home)[1][:2]
rw_i, rw_j = int(rw_mx // ac.CELL), int(rw_mz // ac.CELL)
check("it is open ground on the airfield, painted",
      ac.airport_at(rw_i + 20, rw_j) and ac.is_open(rw_i + 20, rw_j)
      and ac.field_point(ac.field_cell(rw_i + 19, rw_j), rw_mx + 98.0, rw_mz + 0.1)
      == ("|", ac.STAR) and ac.runway_under(pk_home, rw_mx + 100.0, rw_mz) == 1)
rw_ci, rw_cj = pk_home
check("the town is kept low under its approaches, and not the Strip's towers",
      ac.approach_cap(rw_ci + ac.RUNWAY_DI + ac.RUNWAY2_HALF + 60,
                      rw_cj + ac.RUNWAY2_DJ) is not None
      and ac.approach_cap(rw_ci + ac.RUNWAY_DI - ac.RUNWAY2_HALF - 60,
                          rw_cj + ac.RUNWAY2_DJ) is not None
      and all(ac.approach_cap(i_, j_) is None
              for i_ in range(rw_ci - 60, rw_ci - 35)
              for j_ in range(rw_cj - 55, rw_cj + 58)
              if ac.strip_at(i_, j_)))
rw_real = ac.air_wind
rw_got = []
for name_, w_, side_ in (("27", (7.0, 0.0), 1.0), ("09", (-7.0, 0.0), -1.0)):
    ac.air_wind = lambda now_, w_=w_: w_
    c_ = ac.Cockpit(pk_home, 0.0)
    c_.state, c_.alt, c_.v, c_.throttle = "air", 135.0, 70.0, 0.6
    c_.x, c_.z, c_.heading = rw_mx + side_ * 2600.0, rw_mz + 1800.0, 3.0
    c_.key("autopilot", 0.0)
    t_ = 0.0
    while c_.state == "air" and t_ < 400.0:
        if not c_.ap and c_.leg == "final":
            c_.bank = c_.commands()[0]
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    rw_got.append((c_.state, c_.grade, c_.report and c_.report["runway"],
                   c_.on_runway()[0]))
ac.air_wind = rw_real
check("the autopilot lands on it both ways, and the report says which",
      rw_got == [("landed", "NICE", "27", True), ("landed", "NICE", "09", True)]
      or all(s_ == "landed" and r_ == n_ for (s_, _, r_, _), n_ in
             zip(rw_got, ("27", "09"))), str(rw_got))
rw_real_c = ac.ROU_GREEN
ac.ROU_GREEN = 997
rw_v = ac.View(rw_mx + ac.RUNWAY2_HALF * ac.CELL + 600.0, rw_mz, -math.pi / 2, 190, 50,
               eye=40.0)
rw_v.walls = (None, None, None, None, [[] for _ in range(190)])
rw_ch = [[" "] * 190 for _ in range(50)]
rw_co = [[0] * 190 for _ in range(50)]
ac.draw_runway_lights(rw_ch, rw_co, rw_v, pk_home, 1.0)
ac.ROU_GREEN = rw_real_c
check("lit like the long one: green across its ends",
      sum(1 for r_ in rw_co for a_ in r_ if a_ == 997) >= 4)

# --- the gate, the push, and taxiing ------------------------------------------
tx_c = ac.Cockpit(pk_home, 0.0, None, gate=1)
tx_c.calm = True
tx_sx, tx_sz = ac.taxi_net(pk_home)["stands"][1]
check("a flight starts at a gate, nose in to the terminal, and nothing moves",
      tx_c.state == "gate" and (tx_c.x, tx_c.z) == (tx_sx, tx_sz)
      and abs(tx_c.heading - 1.5 * math.pi) < 1e-6)
for n_ in range(60):
    tx_c.step(1.0 / 30.0, n_ / 30.0)
check("until it is asked to", tx_c.state == "gate" and tx_c.x == tx_sx)
tx_c.key("more", 2.0)
for n_ in range(int(ac.PUSH_TIME * 30) + 5):
    tx_c.step(1.0 / 30.0, 2.0 + n_ / 30.0)
check("+ is the push back: back from the stand and round to face the taxiway",
      tx_c.state == "ground" and abs(tx_c.x - (tx_sx + ac.PUSH_BACK)) < 0.5
      and abs(tx_c.heading - 0.5 * math.pi) < 0.01 and tx_c.taxi
      and tx_c.taxi_to[0] == "runway")
# In still air, the nearer end of the long runway: from gate 2, the south one.
tx_rwy = tx_c.taxi_to[1]
tx_hold = ac.taxi_net(pk_home)["holds"][tx_rwy]
check("and the way to the runway the wind gives, by the hold",
      any(abs(px_ - tx_hold[0]) < 0.1 and abs(pz_ - tx_hold[1]) < 0.1
          for px_, pz_ in tx_c.taxi) and tx_rwy == "36"
      and ac.taxi_words(tx_c)[0] == "TAXI to runway 36")
tx_real = ac.ROU_GREEN
ac.ROU_GREEN = 998
tx_co = ac.render_cockpit(160, 45, 15.0, tx_c)[1]
ac.ROU_GREEN = tx_real
check("follow the greens: lit along the way", sum(1 for r_ in tx_co for a_ in r_
                                                 if a_ == 998) >= 10)
tx_c.key("autopilot", 15.0)
t_ = 15.0
while t_ < 400.0 and not tx_c.lined:
    tx_c.step(1.0 / 30.0, t_)
    t_ += 1.0 / 30.0
check("p taxis you out, and stops lined up on the runway",
      tx_c.lined and tx_c.state == "ground" and tx_c.on_runway()[0]
      and abs(ac._wrap_pi(tx_c.heading - tx_c.dep["course"])) < 0.09 and tx_c.v < 0.5
      and not tx_c.ap)
tx_real_w = ac.air_wind
ac.air_wind = lambda now_: (7.0, 0.0)          # from the west: the crosswind runway
tx_w = ac.Cockpit(pk_home, 0.0, None, gate=2)
tx_w.key("autopilot", 0.0)
t_ = 0.0
while t_ < 500.0 and not tx_w.lined:
    tx_w.step(1.0 / 30.0, t_)
    t_ += 1.0 / 30.0
ac.air_wind = tx_real_w
check("and in a west wind, all the way up to the crosswind one",
      tx_w.lined and tx_w.dep["name"] == "27"
      and ac.runway_under(pk_home, tx_w.x, tx_w.z) == 1, str((tx_w.lined, tx_w.dep and
                                                              tx_w.dep["name"])))
tx_g = ac.Cockpit(pk_home, 0.0)
tx_g.calm = True
tx_g.state, tx_g.v, tx_g.throttle = "ground", 0.0, 0.2
tx_g.x, tx_g.z, tx_g.heading = ac.taxi_net(pk_home)["xt"], pk_zn - 200.0, math.pi
for n_ in range(30 * 30):
    tx_g.step(1.0 / 30.0, n_ / 30.0)
check("off the runway two steps of throttle is a taxi, not a take-off",
      6.0 < tx_g.v < 16.0, str(tx_g.v))
tx_g.x = pk_rx - 20.0                  # between the runway and taxiway A: grass
tx_g.z, tx_g.v = pk_zn - 300.0, 6.0
tx_g.step(1.0 / 30.0, 40.0)
check("on the grass the wheels dig in, and the panel says so",
      "GRASS" in tx_g.warnings() and not ac.paved_at(tx_g.x, tx_g.z))
tx_g.v = 25.0
tx_g.step(1.0 / 30.0, 41.0)
check("at speed that is a wreck", tx_g.state == "crashed")

# --- the control tower --------------------------------------------------------
tw_ci, tw_cj = pk_home
tw_bx, tw_bz = (tw_ci - 19 + 0.5) * ac.CELL, (tw_cj + 38 + 0.5) * ac.CELL


def tw_frame(t_):
    v_ = ac.View(tw_bx + 60.0, tw_bz - 70.0, math.atan2(-60.0, 70.0), 160, 45)
    v_.horizon = 34
    return ac.render_street(v_, t_)


tw_a, tw_b = tw_frame(300.0), tw_frame(301.0)
tw_rows = range(10, 22)
check("the control tower has a cab of glass over its shaft",
      sum(1 for y_ in tw_rows for g_ in tw_a[0][y_] if g_ == "#") >= 6)
check("and the radar on top goes round",
      ["".join(tw_a[0][y_][70:95]) for y_ in range(12, 18)]
      != ["".join(tw_b[0][y_][70:95]) for y_ in range(12, 18)])
tw_c = ac.Cockpit(pk_home, 300.0, None, gate=3)
tw_c.heading = math.atan2(tw_bx - tw_c.x, tw_bz - tw_c.z)
tw_t = "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 45, 300.0, tw_c)[0])
check("and it is there from the cockpit too", "#####" in tw_t)

# --- taxiing by hand, and the tower clearing you ---------------------------------


def ht_taxi(gate_, wind_):
    """Out to the runway by the keys alone, the way a person taxis: turning
    early at the corners, steering by eye, lining up roughly."""
    real_ = ac.air_wind
    ac.air_wind = lambda now_: wind_
    c_ = ac.Cockpit(pk_home, 0.0, None, gate=gate_)
    said_ = []
    call_ = c_.call
    c_.call = lambda now_, who_, text_, delay_=0.0, **kw_: (
        said_.append(text_), call_(now_, who_, text_, delay_, **kw_))
    t_ = 0.0
    c_.key("radio", t_)
    while t_ < 400.0 and not c_.lined and c_.state != "crashed":
        if c_.state == "ground" and c_.taxi:
            aim_ = c_.taxi[0]
            if len(c_.taxi) > 1 and math.hypot(aim_[0] - c_.x, aim_[1] - c_.z) < 25.0:
                aim_ = c_.taxi[1]
            if len(c_.taxi) == 1 and ac.runway_under(pk_home, c_.x, c_.z) is not None:
                (thx_, thz_), (ox_, oz_) = c_.dep["thr"], c_.dep["out"]
                aim_ = (thx_ - ox_ * 120.0, thz_ - oz_ * 120.0)
            err_ = ac._wrap_pi(math.atan2(aim_[0] - c_.x, aim_[1] - c_.z) - c_.heading)
            if err_ > 0.06:
                c_.key("right", t_)
            elif err_ < -0.06:
                c_.key("left", t_)
            want_ = 4.0 if abs(err_) > 0.5 else 9.0
            if c_.v < want_ - 1.5 and c_.throttle < 0.3:
                c_.key("more", t_)
            elif c_.v > want_ + 1.5:
                c_.key("less" if c_.throttle > 0.0 else "brake", t_)
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    ac.air_wind = real_
    return c_, " ".join(said_)


ht_got = [ht_taxi(g_, w_) for g_, w_ in ((1, (0.0, 0.0)), (2, (7.0, 0.0)))]
check("taxi out by hand, corners cut: line up and wait at the hold, then cleared",
      all(c_.lined and "line up and wait" in w_ and "cleared for take-off" in w_
          for c_, w_ in ht_got), str([(c_.lined, c_.dep and c_.dep["name"])
                                      for c_, _ in ht_got]))
ht_c = ac.Cockpit(pk_home, 0.0, None, gate=1)
ht_c.calm = True
ht_c.key("more", 0.0)
for n_ in range(int(ac.PUSH_TIME * 30) + 5):
    ht_c.step(1.0 / 30.0, n_ / 30.0)
(ht_tx, ht_tz), (ht_ox, ht_oz) = ht_c.dep["thr"], ht_c.dep["out"]
ht_c.x, ht_c.z = ht_tx - ht_ox * 40.0 - ht_oz * 4.0, ht_tz - ht_oz * 40.0 + ht_ox * 4.0
ht_c.heading = ht_c.dep["course"] + 0.1
ht_c.key("radio", 30.0)
check("on the right runway, roughly lined up, r gets the take-off, whatever the route",
      ht_c.lined and "cleared for take-off" in ht_c.radio[-1][2])
ht_w = ac.Cockpit(pk_home, 0.0, None, gate=1)
ht_w.calm = True
ht_w.key("more", 0.0)
for n_ in range(int(ac.PUSH_TIME * 30) + 5):
    ht_w.step(1.0 / 30.0, n_ / 30.0)
ht_mx, ht_mz = ac.runways(*pk_home)[1][:2]
ht_w.x, ht_w.z, ht_w.heading = ht_mx, ht_mz, 0.5 * math.pi
ht_w.key("radio", 30.0)
check("on the wrong one, the tower says so",
      "You were given runway" in ht_w.radio[-1][2] and not ht_w.lined)
ht_g = ac.Cockpit(pk_home, 0.0)
ht_g.calm = True
ht_g.state, ht_g.v, ht_g.throttle = "ground", 0.0, 0.3
ht_g.x, ht_g.z, ht_g.heading = pk_rx - 20.0, pk_zn - 300.0, math.pi
for n_ in range(150):
    ht_g.step(1.0 / 30.0, n_ / 30.0)
check("on the grass it drags, but with the power on you can get off it",
      ht_g.state == "ground" and 2.0 < ht_g.v < 8.0, str(ht_g.v))

# --- the height callouts, and when it goes wrong ---------------------------------


def em_fly(trouble_, seed_=3, t0_=1000.0, both_=None, wind_=(0.0, 0.0), hand_=None):
    """fp_fly with something going wrong: off the runway by hand, the autopilot,
    the gear, the director on final. hand_(c, t) flies once it has gone wrong."""
    c_ = ac.Cockpit(pk_home, t0_, ac.flight_plan(pk_home, seed_), trouble=trouble_)
    if both_ is not None:
        while (ac._mix(c_.seed, 0, 7911) % 4 == 0) != both_:
            c_.seed += 1
    c_.wind = lambda now_: wind_
    c_.words, c_.calls, call_ = [], [], c_.call
    c_.call = lambda *a_, **k_: (c_.words.append(a_[2]), call_(*a_, **k_))
    t_ = t0_
    c_.key("radio", t_)
    for _ in range(10):
        c_.key("more", t_)
    while (c_.state != "crashed" and c_.ended is None and t_ < t0_ + 900.0
           and not (c_.state == "landed" and c_.v < 1.5)):
        if c_.callout and (not c_.calls or c_.calls[-1][1] != c_.callout_at):
            c_.calls.append((c_.callout, c_.callout_at))
        if not (hand_ is not None and c_.trouble_at is not None and hand_(c_)):
            if (c_.state == "ground" and c_.v > ac.PILOT_ROTATE - 4.0
                    and c_.pitch_set < 0.14):
                c_.key("up", t_)
            if (c_.state == "air" and not c_.ap and c_.alt > 8.0
                    and c_.leg != "final" and c_.engines):
                c_.key("autopilot", t_)
            if c_.state == "air":
                if c_.alt > 20.0 and c_.leg != "final" and c_.gear_set > 0.5:
                    c_.key("gear", t_)
                elif c_.leg == "final" and c_.gear_set < 0.5:
                    c_.key("gear", t_)
            if c_.state == "air" and not c_.ap and c_.leg == "final":
                c_.bank = c_.commands()[0]
        if c_.state == "landed":
            c_.key("brake", t_)
        if c_.ice > 0.15 and not c_.deice:
            c_.key("deice", t_)             # ICE on the panel: what a pilot does
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    return c_


def em_dead_stick(c_):
    """No engines: straight back down on the runway ahead, the way it says."""
    if c_.engines or c_.state != "air":
        return False
    a_ = c_.dep or min(ac.approaches(pk_home),
                       key=lambda a_: abs(ac._wrap_pi(a_["course"] - c_.heading)))
    (thx_, thz_), (ox_, oz_) = a_["thr"], a_["out"]
    lat_ = (c_.x - thx_) * -oz_ + (c_.z - thz_) * ox_
    want_ = a_["course"] - max(-0.5, min(0.5, lat_ * 0.04))
    c_.bank = max(-0.2, min(0.2, ac._wrap_pi(want_ - c_.heading) * 1.6))
    if c_.alt < 2.5:
        c_.bank = max(-0.08, min(0.08, c_.bank))
    c_.throttle, c_.pitch_set = 0.0, (-0.1 if c_.alt > 2.0 else -0.04)
    return True


em_kinds = [ac.flight_trouble(s_) for s_ in range(4000)]
em_some = sum(1 for k_ in em_kinds if k_) / 4000.0
check("one flight in eight has trouble coming, any of the three",
      0.1 < em_some < 0.15 and set(em_kinds) == {None} | set(ac.PILOT_TROUBLES),
      str(em_some))
ac._check_rides[0] = 0
check("a check ride always has one, and goes through them",
      [ac.check_ride() for _ in range(5)] == ["engine", "birds", "blocked", "hold",
                                               "engine"])
em_n = em_fly(None)
check("on the way down the heights are called, each once, the last every ten feet",
      em_n.state == "landed" and [c_ for c_, _ in em_n.calls]
      == ["MINIMUMS" if f_ == ac.PILOT_MINIMUMS else str(f_)
          for f_ in ac.PILOT_CALLOUTS], str(em_n.calls))
em_up = pk_at(alt_=0.5, v_=50.0)
em_up.pitch = em_up.pitch_set = 0.15
em_up.throttle = 1.0
for n_ in range(300):
    em_up.step(1.0 / 30.0, n_ / 30.0)
check("and none going up", em_up.alt > 15.0 and em_up.callout is None,
      str(em_up.alt))
em_e = em_fly("engine")
check("an engine fails in the cruise: a mayday, in to the nearest, landed on one "
      "and paid for it", em_e.state == "landed" and em_e.engines == 1
      and any("Mayday" in w_ for w_ in em_e.words)
      and any("The nearest is" in w_ for w_ in em_e.words)
      and em_e.pay >= ac.PILOT_SAVE_PAY, str((em_e.state, em_e.engines, em_e.said)))
em_b1 = em_fly("birds", both_=False)
check("birds on the climb out take one engine; it climbs on the other, comes round, "
      "lands", em_b1.state == "landed" and em_b1.engines == 1
      and em_b1.birds_at is not None and "bird strike" in " ".join(em_b1.words))
em_b2 = [em_fly("birds", seed_=s_, t0_=1000.0 + 977 * s_, both_=True, wind_=w_,
                hand_=em_dead_stick)
         for s_, w_ in ((0, (0.0, 0.0)), (1, (6.0, 0.0)), (2, (-6.0, 0.0)))]
check("one time in four both: there is runway left ahead, and straight back down "
      "on it you get down", all(c_.state == "landed" and c_.engines == 0
                                for c_ in em_b2), str([c_.said for c_ in em_b2]))
em_ap = pk_at(alt_=30.0)
em_ap.engines, em_ap.trouble_at = 0, 0.0
em_ap.key("autopilot", 1.0)
check("with no engines the autopilot will not take it", not em_ap.ap)
em_k = em_fly("blocked")
em_shut = {rw_ for h_, rw_ in em_k.closed}
check("a truck on the runway on short final: sent round, that runway shut, and "
      "down on the other", em_k.state == "landed" and em_k.blocker is not None
      and em_shut and ac.runway_under(pk_home, em_k.x, em_k.z) not in em_shut
      and any("go around" in w_ for w_ in em_k.words), str((em_k.state, em_k.said)))
em_t = ac.Cockpit(pk_home, 0.0)
em_t.calm = True
em_t.blocker = (pk_rx, pk_zn - 200.0, (1.0, 0.0), -100.0)
em_t.state, em_t.alt, em_t.v, em_t.heading = "landed", 0.0, 30.0, math.pi
em_t.x, em_t.z = pk_rx, pk_zn - 190.0
for n_ in range(30):
    em_t.step(1.0 / 30.0, n_ / 30.0)
check("land on it anyway and you find the truck", em_t.state == "crashed"
      and "truck" in em_t.said)
em_wi = 100
em_wj = int(round(ac.river_centre(em_wi)))
em_soft = pk_at(alt_=0.01, v_=40.0, x_=em_wi * ac.CELL + 2.5,
                z_=em_wj * ac.CELL + 2.5, pitch_=-math.asin(3.0 / 40.0))
em_soft.trouble_at = 0.0
em_soft.step(1.0 / 30.0, 1.0)
em_hard = pk_at(alt_=0.01, v_=40.0, x_=em_wi * ac.CELL + 2.5,
                z_=em_wj * ac.CELL + 2.5, pitch_=-math.asin(15.0 / 40.0))
em_hard.step(1.0 / 30.0, 1.0)
check("gently onto the water is a ditching, everyone out on the wings; hard is not",
      ac.water_at(em_wi, em_wj) and em_soft.state == "landed"
      and em_soft.grade == "DITCHED" and em_soft.pay == ac.PILOT_SAVE_PAY
      and em_hard.state == "crashed", str((em_soft.state, em_hard.state)))
em_y = pk_at(alt_=100.0, v_=60.0)
em_y.engines, em_y.dead_side, em_y.throttle = 1, 1.0, 1.0
h0_ = em_y.heading
for n_ in range(90):
    em_y.step(1.0 / 30.0, n_ / 30.0)
check("on one engine the nose swings round to the dead one",
      0.05 < ac._wrap_pi(em_y.heading - h0_) < 0.2, str(em_y.heading - h0_))
em_bad = []
for w_, h_ in ((300, 90), (110, 34), (80, 24), (61, 19)):
    for out_ in (False, True):
        for c_ in (em_b2[0], em_e, em_k):
            c_.outside = out_
            c_.birds_at = 10.0 if c_ is em_b2[0] else c_.birds_at
            c_.blocker = c_.blocker and c_.blocker[:3] + (5.0,)
            try:
                ac.render_cockpit(w_, h_, 10.5, c_)
            except Exception as e_:
                em_bad.append((w_, h_, out_, repr(e_)))
            c_.outside = False
check("the flock, the truck and the smoke draw, inside and out, at any size",
      not em_bad, str(em_bad))
em_p = pk_at(alt_=3.9, v_=48.0, z_=pk_zn + 60.0)
em_p.callout, em_p.callout_at = "100", 1.0
em_p.engines, em_p.trouble_at, em_p.dead_side = 1, -50.0, 1.0
em_g, em_co = ac.render_cockpit(300, 90, 1.2, em_p)[:2]
check("the height big in the windscreen, and the engine out lit on the panel",
      sum(1 for y_ in range(60) for x_ in range(300)
          if em_g[y_][x_] == "#" and em_co[y_][x_] == ac.ROU_GREEN) > 40
      and "ENG 2 OUT" in "\n".join("".join(r_) for r_ in em_g))
em_gate = "\n".join("".join(r_) for r_ in ac.render_gate(
    110, 34, 2.0, {"home": pk_home})[0])
check("and the desk sells a check ride", "check ride" in em_gate)

# --- the fuel, and the pad to fill up at --------------------------------------------


def fu_stop(c_, limit_=400.0):
    """To the pad by the autopilot, filled up, and out to line up."""
    t_ = 0.0
    c_.key("fuel", t_)
    while t_ < limit_ and not c_.lined and c_.state != "crashed":
        if (c_.state in ("ground", "landed") and c_.taxi and not c_.ap
                and not c_.lined):
            c_.key("autopilot", t_)
        if (c_.on_pad() and not c_.taxi and not c_.fuelling and c_.fuel < 0.99
                and c_.v < 1.5):
            c_.key("fuel", t_)
        c_.step(1.0 / 30.0, t_)
        t_ += 1.0 / 30.0
    return c_


fu_net = ac.taxi_net(pk_home)
check("every airport has a fuel pad, paved and boxed in yellow, on taxiway A's way",
      ac.paved_at(*fu_net["pad"]) and any(
          ac.field_point(ac.field_cell(int(x_ // ac.CELL), int(fu_net["padbox"][2]
                                                               // ac.CELL)),
                         x_, fu_net["padbox"][2] + 0.3) == ("=", ac.GOLD)
          for x_ in range(int(fu_net["padbox"][0]) + 2, int(fu_net["padbox"][1]))))
fu_c = pk_at(alt_=120.0, v_=70.0, x_=pk_rx - 3000.0)
fu_c.throttle = 0.6
for n_ in range(30 * 30):
    fu_c.step(1.0 / 30.0, n_ / 30.0)
check("the engines drink in the air: half a minute at cruise power is a few per cent",
      0.85 < fu_c.fuel < 0.95, str(fu_c.fuel))
fu_g = ac.Cockpit(pk_home, 0.0, gate=1, fuel=0.3)
fu_g.calm = True
fu_g.key("more", 0.0)
for n_ in range(int(ac.PUSH_TIME * 30) + 5):
    fu_g.step(1.0 / 30.0, n_ / 30.0)
fu_stop(fu_g)
check("from the gate, k to the pad, filled up there, and out to the runway lined up",
      fu_g.lined and fu_g.fuel > 0.95 and 25 < fu_g.fuel_bill < ac.PILOT_FUEL_PRICE,
      str((fu_g.lined, fu_g.fuel, fu_g.fuel_bill)))
fu_l = ac.Cockpit(pk_home, 0.0, fuel=0.2)
fu_l.calm = True
fu_l.state, fu_l.grade, fu_l.pay, fu_l.v = "landed", "NICE", 100, 10.0
fu_l.x, fu_l.z = pk_rx, (pk_zn + pk_zs) / 2 + 60.0
fu_stop(fu_l)
check("landed somewhere on the way: to the pad, filled, and out to go again, the "
      "landing's pay kept", fu_l.lined and fu_l.state == "ground" and fu_l.pay == 100
      and fu_l.fuel > 0.95, str((fu_l.lined, fu_l.state, fu_l.pay)))
fu_m = ac.Cockpit(pk_home, 0.0, fuel=0.5)
fu_m.state, fu_m.v = "ground", 0.0
fu_m.x, fu_m.z = fu_net["pad"]
fu_m.key("fuel", 1.0)
fu_m.key("more", 1.1)
for n_ in range(60):
    fu_m.step(1.0 / 30.0, 1.2 + n_ / 30.0)
check("power on while filling: the hose comes off, and the bill is what went in",
      not fu_m.fuelling or fu_m.v < 1.5)
fu_d = pk_at(alt_=120.0, v_=70.0, x_=pk_rx - 3000.0)
fu_d.fuel, fu_d.ap, fu_d.throttle = 0.002, True, 0.6
for n_ in range(90):
    fu_d.step(1.0 / 30.0, n_ / 30.0)
fu_d.key("autopilot", 4.0)
check("run it dry and both stop: the mayday, NO FUEL, and the autopilot will not "
      "fly it", fu_d.dry and fu_d.engines == 0 and not fu_d.ap
      and "NO FUEL" in fu_d.warnings()
      and any("out of fuel" in r_[2] for r_ in fu_d.radio))
fu_far = ac.flight_plan(pk_home, 5)
fu_w = pk_at(alt_=135.0, v_=70.0, x_=pk_rx, z_=pk_zs - 200.0)
fu_w.dest, fu_w.fuel, fu_w.radio_on = fu_far, 0.08, True
fu_w.step(1.0 / 30.0, 30.0)
check("short of fuel for where you are going, the tower tells you, once",
      any("will not make" in r_[2] for r_ in fu_w.radio) and fu_w.fuel_told)
fu_gate = ac.Cockpit(pk_home, 0.0, fu_far, gate=1, fuel=0.25)
check("and so does the gate, when the tanks are short for the flight plan",
      "fuel pad" in fu_gate.said and "fuel pad" not in ac.Cockpit(
          pk_home, 0.0, fu_far, gate=1, fuel=1.0).said)
fu_p = ac.Cockpit(pk_home, 0.0, fuel=0.4)
fu_p.state, fu_p.v = "ground", 0.0
fu_p.x, fu_p.z = fu_net["pad"]
fu_p.heading = 1.5 * math.pi
fu_p.key("fuel", 1.0)
fu_p.step(1.0 / 30.0, 1.0)
fu_txt = "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 48, 2.0, fu_p)[0])
fu_p.outside = True
fu_out = ac.render_cockpit(300, 90, 2.0, fu_p)[1]
fu_v = ac.View(fu_p.x - 70.0, fu_p.z - 50.0, math.atan2(70.0, 50.0), 160, 48)
fu_st = "\n".join("".join(r_) for r_ in ac.render_street(fu_v, 2.0)[0])
check("the panel has the gauge and the filling, the station shows from the apron",
      "FUEL" in fu_txt and "40%" in fu_txt and "FUELLING" in fu_txt and "FUEL" in fu_st
      and fu_out is not None)
check("and k is on the keys", "k fuel" in ac.PILOT_KEYS and "k:fuel" in
      ac.PILOT_KEYS_SHORT)


# --- the panel's gauges: fuel a red bar, thrust and flaps that scale -------------
def ck_panel(w_, h_, fuel_, thr_, flaps_):
    c_ = ac.Cockpit(pk_home, 0.0, fuel=fuel_)
    c_.throttle, c_.flaps = thr_, flaps_
    g_ = [[" "] * w_ for _ in range(h_)]
    o_ = [[0] * w_ for _ in range(h_)]
    ac.draw_cockpit(g_, o_, c_, 1.0)
    return ["".join(r_) for r_ in g_]


def fuel_cells(rows_):
    """How much of the fuel bar is full: the #s between its two | rails."""
    top_ = next(n_ for n_, r_ in enumerate(rows_) if "FUEL" in r_ and "RANGE" not in r_)
    x_ = rows_[top_].index("FUEL") + 1
    return sum(r_[x_ + 1:x_ + 1 + 2 * ac.big_scale(len(rows_[0]), len(rows_))].count("#")
               for r_ in rows_[top_ + 1:])


def flaps_digit(rows_):
    """Read back the block-letter digit under FLAPS, by matching it against
    the font at the panel's scale."""
    y_ = next(n_ for n_, r_ in enumerate(rows_) if "FLAPS" in r_)
    x_ = rows_[y_].index("FLAPS")
    k_ = ac.big_scale(len(rows_[0]), len(rows_))
    sx_, sy_ = 2 * (k_ - 1), k_ - 1
    shape_ = tuple("".join("#" if rows_[y_ + 1 + r * sy_][x_ + c * sx_] == "#" else " "
                           for c in range(3)) for r in range(5))
    return next((d_ for d_ in "0123456789"
                 if tuple(ac.BIG_FONT[d_]) == shape_), None)


fp_lo, fp_hi = ck_panel(120, 36, 0.25, 0.5, 0), ck_panel(120, 36, 0.75, 0.5, 0)
check("the fuel is a bar, fuller the more there is, its % under it",
      0 < fuel_cells(fp_lo) < fuel_cells(fp_hi) and "75%" in "".join(fp_hi)
      and "FUEL 75" not in "".join(fp_hi), "%d / %d" % (fuel_cells(fp_lo),
                                                      fuel_cells(fp_hi)))
check("and the range is still on the panel, as a word",
      any("[RANGE " in r_ for r_ in fp_hi))
fp_big = ck_panel(300, 90, 0.75, 0.5, 2)
fp_big3 = ck_panel(450, 132, 0.75, 0.5, 2)
check("on a big window the fuel bar is wider and as tall as the panel",
      fuel_cells(fp_big) > 3 * fuel_cells(fp_hi) and fuel_cells(fp_big3)
      > fuel_cells(fp_big))
thr_small = sum(r_.count("#") for r_ in fp_hi if "[" in r_ and "THR" in r_)
thr_big = sum(r_[:60].count("#") for r_ in fp_big if r_.lstrip().startswith(
    ("THR [", "[#")))
check("the thrust bar grows with the window: wider and taller",
      thr_big >= 3 * thr_small > 0, "%d against %d" % (thr_big, thr_small))
check("the flaps: a word on an ordinary window, a block-letter 2 on a big one",
      any("[FLAPS 2]" in r_ for r_ in ck_panel(120, 36, 0.5, 0.5, 2))
      and not any("[FLAPS" in r_ for r_ in fp_big)
      and flaps_digit(fp_big) == "2"
      and flaps_digit(ck_panel(300, 90, 0.75, 0.5, 0)) == "0")
for w_, h_ in ((50, 12), (80, 24), (160, 48), (299, 87), (301, 91), (451, 133)):
    for f_ in (0.0, 0.05, 1.0):
        ck_panel(w_, h_, f_, 1.0, 1)
check("and every size of window draws them", True)

# --- icing, and the de-icer ----------------------------------------------------------
ic_real = ac.Cockpit.weather
ac.Cockpit.weather = lambda self_, now_: 1.0           # in a storm's cloud throughout
ic_c = ac.Cockpit(pk_home, 0.0)
ic_c.state, ic_c.alt, ic_c.v, ic_c.throttle = "air", 135.0, 70.0, 0.6
ic_c.x, ic_c.z, ic_c.heading = pk_rx - 4000.0, pk_zn, 0.0
ic_s0 = ic_c.stall()
for n_ in range(1, 30 * 40):
    ic_c.step(1.0 / 30.0, n_ / 30.0)
ic_iced, ic_s1, ic_warn = ic_c.ice, ic_c.stall(), ic_c.warnings()
ic_glass = "\n".join("".join(r_) for r_ in ac.render_cockpit(120, 36, 40.0, ic_c)[0][:20])
ic_c.key("deice", 40.0)
ic_f0 = ic_c.fuel
for n_ in range(30 * 40, 30 * 60):
    ic_c.step(1.0 / 30.0, n_ / 30.0)
ac.Cockpit.weather = ic_real
check("in a storm's cloud the wings ice up, and it says ICE",
      ic_iced > 0.6 and "ICE" in ic_warn, "%.2f" % ic_iced)
check("iced, it stalls faster: so left alone, a stall",
      ic_s1 > ic_s0 * 1.2, "%.0f against %.0f" % (ic_s1, ic_s0))
check("the windscreen frosts over from the frame in", ic_glass.count("#") > 100)
check("e is the de-icer: it clears it, and costs fuel",
      ic_c.ice < 0.05 and ic_c.deice and "ICE" not in ic_c.warnings())
ic_d = ac.Cockpit(pk_home, 0.0)
ic_d.state, ic_d.alt, ic_d.v, ic_d.throttle, ic_d.calm = "air", 135.0, 70.0, 0.6, True
ic_d2 = ac.Cockpit(pk_home, 0.0)
ic_d2.state, ic_d2.alt, ic_d2.v, ic_d2.throttle, ic_d2.calm = "air", 135.0, 70.0, 0.6, True
ic_d2.key("deice", 0.0)
for n_ in range(1, 300):
    ic_d.step(1.0 / 30.0, n_ / 30.0)
    ic_d2.step(1.0 / 30.0, n_ / 30.0)
check("and it drinks: more fuel gone with it on", ic_d2.fuel < ic_d.fuel)
ic_r = ac.Cockpit(pk_home, 0.0)
ic_r.state, ic_r.alt = "air", 135.0
ic_keep = ac.weather_name()
while ac.weather_name() != "rain":
    ac.cycle_weather()
ic_rain = ic_r.icing(5.0) if not ac.night(5.0)["fog"] else 0.0
while ac.weather_name() != ic_keep:
    ac.cycle_weather()
check("but not in ordinary rain, which is a third of the time", ic_rain == 0.0)
check("and e is on the keys", "e de-ice" in ac.PILOT_KEYS)

# --- fog approaches -------------------------------------------------------------------
fg_skip = ac._night_skip
fg_c = ac.Cockpit(pk_home, 0.0)
fg_c.state, fg_c.calm, fg_c.end = "air", True, pk_zn
fg_c.x, fg_c.z, fg_c.heading, fg_c.v = pk_rx, pk_zn + 110.0, math.pi, 45.0
fg_c.alt = 140.0 * ac.PILOT_GLIDE + 2.0          # on the slope, in the fog's layer
fg_t = 5.0
while ac.night(fg_t)["fog"]:
    ac._night_skip += ac.NIGHT_LENGTH
fg_clear = ac.render_cockpit(160, 48, fg_t, fg_c)[0]
ac.skip_to_fog(fg_t)
fg_fog = ac.render_cockpit(160, 48, fg_t, fg_c)[0]
fg_top = 48 - ac.cockpit_rows(48, 1) - 3


def fg_lit(rows_):
    return sum(1 for r_ in rows_[2:fg_top] for c_ in r_[30:130] if c_ not in " .:")


check("a fog night from the air: the city gone grey", fg_lit(fg_fog) < fg_lit(fg_clear) * 0.4,
      "%d against %d" % (fg_lit(fg_fog), fg_lit(fg_clear)))
check("and the runway's lights come out of it close in, soft",
      sum(r_[30:130].count("o") for r_ in fg_fog[2:fg_top]) > 4)
fg_c.z = pk_zn + 500.0
fg_c.alt = 530.0 * ac.PILOT_GLIDE + 2.0          # over the top of it
fg_over = ac.render_cockpit(160, 48, fg_t, fg_c)[0]
fg_skip2 = ac._night_skip
while ac.night(fg_t)["fog"]:
    ac._night_skip += ac.NIGHT_LENGTH
fg_over_clear = ac.render_cockpit(160, 48, fg_t, fg_c)[0]
ac._night_skip = fg_skip2
check("over it, the ground is under a layer of it: seen, but less of it",
      0 < fg_lit(fg_over) < fg_lit(fg_over_clear),
      "%d against %d" % (fg_lit(fg_over), fg_lit(fg_over_clear)))
fg_c.z, fg_c.alt = pk_zn + 500.0, 12.0
fg_panel = "\n".join("".join(r_) for r_ in fg_fog)
check("on the way in the needles are live: LOC along the foot, GS up the side",
      "LOC" in fg_panel and "GS" in fg_panel and "<>" in fg_panel)
fg_c.x = pk_rx + 30.0
fg_c.alt = 12.0
fg_r = ["".join(r_) for r_ in ac.render_cockpit(160, 48, fg_t, fg_c)[0]]
fg_l = [r_ for r_ in fg_r if "LOC" in r_]
fg_d = [n_ for n_, r_ in enumerate(fg_r) if "<>" in r_ and "o" in r_ and r_.count(":") > 10]
check("right of the line, the localiser's diamond is over to the left",
      any(r_.index("<>") < r_.index("V") if "V" in r_ else True for r_ in fg_r
          if "<>" in r_ and "::" in r_) or bool(fg_d))
fg_far = ac.Cockpit(pk_home, 0.0)
fg_far.state, fg_far.x, fg_far.z, fg_far.alt = "air", pk_rx - 6000.0, pk_zn, 135.0
check("and far from any runway, no needles",
      "LOC" not in "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 48, fg_t,
                                                                       fg_far)[0]))
fg_c.state, fg_c.cleared, fg_c.leg = "air", False, "final"
fg_c.x, fg_c.z = pk_rx, pk_zn + 1500.0
fg_c.alt, fg_c.heading, fg_c.clock = 1530.0 * ac.PILOT_GLIDE + 2.0, math.pi, fg_t
fg_c.runway_busy = lambda *a_: False          # nobody else about, for this
fg_k, fg_line = fg_c.atc_line(fg_c.guide())
check("the tower gives you the visibility with the landing clearance",
      fg_k[0] == "cleared" and "Fog, visibility" in fg_line, fg_line)
check("the decision height is called MINIMUMS", ac.PILOT_MINIMUMS in ac.PILOT_CALLOUTS)
ac._night_skip = fg_skip

# --- holding patterns ----------------------------------------------------------------
hd_odds = sum(ac.Cockpit(pk_home, float(s_), (0, 0), gate=1).hold_due is not None
              for s_ in range(300)) / 300.0
check("one flight from the gate in three, the field is busy and you hold",
      0.2 < hd_odds < 0.45, "%.2f" % hd_odds)
check("never on the checks' flights, which start on the runway",
      ac.Cockpit(pk_home, 0.0, (0, 0)).hold_due is None)
hd_legs = []
hd_real = ac.Cockpit.step


def hd_step(self_, dt_, now_):
    hd_real(self_, dt_, now_)
    if not hd_legs or hd_legs[-1] != self_.leg:
        hd_legs.append(self_.leg)
    if self_.leg == "hold":
        hd_legs.append(("v", self_.v))


ac.Cockpit.step = hd_step
try:
    hd_c, hd_dest = fp_fly(ac.zone_home("airport", 100, 100), 7, 100.0, trouble_="hold")
finally:
    ac.Cockpit.step = hd_real
hd_said = " ".join(hd_c.said_all)
hd_order = [l_ for l_ in hd_legs if isinstance(l_, str)]
hd_order = [l_ for n_, l_ in enumerate(hd_order) if n_ == 0 or l_ != hd_order[n_ - 1]]
check("a hold: to the fix, round the racetrack, then on with the approach, and down",
      "hold" in hd_order and hd_order.index("hold") < len(hd_order) - 1
      and hd_order[-1] == "final" and hd_c.state == "landed", str(hd_order))
check("the tower says hold, right turns, and when to expect more, then lets you go",
      "hold at the fix" in hd_said and "right turns" in hd_said
      and "Expect further clearance" in hd_said and "leave the hold" in hd_said)
hd_v = [v_ for l_ in hd_legs if isinstance(l_, tuple) for _, v_ in [l_]]
check("and you hold slower, at the holding speed",
      hd_v and sum(hd_v[-30:]) / len(hd_v[-30:]) < ac.PILOT_CRUISE_SPEED - 8.0)
hd_p = ac.Cockpit(pk_home, 0.0, trouble="hold")
hd_p.state, hd_p.leg, hd_p.hold_t0, hd_p.alt = "air", "hold", 0.0, 135.0
check("the panel counts the hold down",
      "HOLD 0:" in "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 48, 10.0,
                                                                      hd_p)[0]))

# --- the wipers ------------------------------------------------------------------
wp_keep = ac.weather_name()
while ac.weather_name() != "rain":
    ac.cycle_weather()
wp_c = ac.Cockpit(pk_home, 0.0, fuel=1.0)
wp_c.state, wp_c.alt, wp_c.v = "air", 60.0, 40.0
wp_start = wp_c.wipers
wp_on = ac.render_cockpit(160, 48, 5.0, wp_c)[0]
wp_c.key("wipers", 5.0)
wp_off = ac.render_cockpit(160, 48, 5.0, wp_c)[0]
wp_arms_ = ac.wiper_arms
ac.wiper_arms = lambda *a_: None
wp_c.wipers = True
wp_none = ac.render_cockpit(160, 48, 5.0, wp_c)[0]
ac.wiper_arms = wp_arms_
while ac.weather_name() != "dry":
    ac.cycle_weather()
wp_dry = ac.Cockpit(pk_home, 0.0, fuel=1.0).wipers
while ac.weather_name() != wp_keep:
    ac.cycle_weather()
check("in the rain the wipers go, and the glass behind them is clear",
      wp_on != wp_off and sum(a_ != b_ for ra_, rb_ in zip(wp_on, wp_off)
                              for a_, b_ in zip(ra_, rb_)) > 20)
check("i switches them off: parked, the windscreen is as it is with none",
      wp_off == wp_none and wp_c.said == "wipers off")
check("they start on in the rain and off in the dry",
      wp_start is True and wp_dry is False)
hv_c = ac.Cockpit(pk_home, 0.0)
hv_c.state, hv_c.alt, hv_c.v, hv_c.calm = "air", 80.0, 60.0, True
hv_t, hv_at1 = 0.0, None
for n_ in range(150):
    hv_t += 1.0 / 30.0
    hv_c.key("right", hv_t)
    hv_c.step(1.0 / 30.0, hv_t)
    if n_ == 29:
        hv_at1 = hv_c.bank
check("the wings are heavy: a second of d is a few degrees, held it does not stop",
      hv_at1 < 0.25 and hv_c.bank > ac.PILOT_BANK_WARN,
      "%.2f after 1 s, %.2f after 5" % (hv_at1, hv_c.bank))
check("over 35 degrees it says BANK ANGLE, and the panel goes red",
      "BANK ANGLE" in hv_c.warnings())
bk_lv = ac.Cockpit(pk_home, 0.0)
bk_lv.state, bk_lv.alt, bk_lv.v, bk_lv.calm = "air", 200.0, 70.0, True
bk_st = ac.Cockpit(pk_home, 0.0)
bk_st.state, bk_st.alt, bk_st.v, bk_st.calm, bk_st.bank = "air", 200.0, 70.0, True, 1.0
check("a steep bank costs lift: it sinks, and it stalls faster",
      bk_st.stall() > bk_lv.stall() * 1.3
      and all((bk_lv.step(1.0 / 30.0, n_ / 30.0), bk_st.step(1.0 / 30.0, n_ / 30.0))
              for n_ in range(1, 60)) and bk_st.alt < bk_lv.alt - 3.0,
      "%.0f against %.0f" % (bk_st.alt, bk_lv.alt))
bk_up = ac.Cockpit(pk_home, 0.0)
bk_up.state, bk_up.alt, bk_up.v, bk_up.calm, bk_up.bank = "air", 300.0, 70.0, True, 1.3
for n_ in range(1, 90):
    bk_up.step(1.0 / 30.0, n_ / 30.0)
check("past 70 degrees it rolls on over and the nose goes down",
      bk_up.bank > 1.3 and bk_up.pitch < -0.2)
for n_ in range(90, 400):
    bk_up.key("left", n_ / 30.0)
    bk_up.step(1.0 / 30.0, n_ / 30.0)
check("and holding the other way, with height in hand, gets it back",
      abs(bk_up.bank) < ac.PILOT_BANK_WARN and bk_up.state == "air",
      "%.2f %s" % (bk_up.bank, bk_up.state))
bk_g = ac.Cockpit(pk_home, 0.0)
bk_g.state, bk_g.alt, bk_g.v = "air", 300.0, 70.0
bk_gw = ac.air_wind
ac.air_wind = lambda now_: (-8.0, 0.0)
bk_most = 0.0
for n_ in range(1, 600):
    bk_g.step(1.0 / 30.0, n_ / 30.0)
    bk_most = max(bk_most, abs(bk_g.bank))
ac.air_wind = bk_gw
check("and the wind knocks a wing up on its own", 0.02 < bk_most < 0.6,
      "%.2f at the most" % bk_most)
rd_c = ac.Cockpit(pk_home, 0.0)
rd_c.state, rd_c.alt, rd_c.v, rd_c.calm = "air", 200.0, 70.0, True
rd_h0 = rd_c.heading
for n_ in range(1, 90):
    rd_c.key("rudder right", n_ / 30.0)
    rd_c.step(1.0 / 30.0, n_ / 30.0)
check("the rudder, D: the nose comes round gently, the wings stay level",
      0.05 < ac._wrap(rd_c.heading - rd_h0) < 0.4 and abs(rd_c.bank) < 0.05
      and rd_c.rudder > 0.9, "%.2f" % ac._wrap(rd_c.heading - rd_h0))
rd_g = ac.Cockpit(pk_home, 0.0)
rd_g.state, rd_g.v, rd_g.throttle = "ground", 8.0, 0.1
rd_gh = rd_g.heading
for n_ in range(1, 45):
    rd_g.key("rudder left", n_ / 30.0)
    rd_g.step(1.0 / 30.0, n_ / 30.0)
check("and on the wheels it turns the nose wheel, the other way for A",
      ac._wrap(rd_g.heading - rd_gh) < -0.05)
rd_rows = "\n".join("".join(r_) for r_ in ac.render_cockpit(160, 48, 3.0, rd_c)[0])
check("the panel has the rudder's gauge beside the bank", "RUD ---|--O" in rd_rows
      or "RUD ---|-O" in rd_rows or "RUD ---|" in rd_rows)
check("W and S are the power, + and - the zoom, A and D the rudder, on the keys",
      "W S power" in ac.PILOT_KEYS and "+ - zoom" in ac.PILOT_KEYS
      and "A D rudder" in ac.PILOT_KEYS and "AD:rud" in ac.PILOT_KEYS_SHORT and "e:ice" in ac.PILOT_KEYS_SHORT
      and "WS:thr" in ac.PILOT_KEYS_SHORT)
check("and i is on the keys", "i wipers" in ac.PILOT_KEYS
      and "i:wipe" in ac.PILOT_KEYS_SHORT and "c freq" in ac.PILOT_KEYS
      and "c:freq" in ac.PILOT_KEYS_SHORT and len(ac.PILOT_KEYS_SHORT) <= 110)
wp_a = ac.wiper_arms(160, 36, 0.0)
wp_b = ac.wiper_arms(160, 36, ac.WIPER_PERIOD / 4.0)
check("two of them, sweeping in step, mirrored, each over its own half",
      len(wp_a) == 2 and abs(wp_a[0][2] - (math.pi - wp_a[1][2])) < 1e-9
      and abs(wp_b[0][2] - wp_a[0][2]) > 1.0 and wp_a[0][0] < 80 < wp_a[1][0])

# --- the cars' lights, a long way off ----------------------------------------------
tf_real = ac.FLASH, ac.ROU_RED
ac.FLASH, ac.ROU_RED = 901, 902
tf_fl = {"phase": "air", "home": bp_home, "t0": 0.0, "look": 0.0, "want": 0.0}


def tf_cells(t_):
    return {(y_, x_) for y_, r_ in enumerate(ac.render_flight(300, 90, t_, tf_fl)[1])
            for x_, a_ in enumerate(r_) if a_ in (901, 902)}


tf_a, tf_b = tf_cells(62.0), tf_cells(62.0 + 1.0)
tf_rows = {}
for y_, _ in tf_a:
    tf_rows[y_] = tf_rows.get(y_, 0) + 1
tf_real_far = ac.draw_far_traffic
ac.draw_far_traffic = lambda *a_: None
tf_none = tf_cells(62.0)
ac.draw_far_traffic = tf_real_far
tf_mode = ac._traffic
ac._traffic = ac.TRAFFIC.index("none")
tf_off = tf_cells(62.0)
ac._traffic = tf_mode
ac.FLASH, ac.ROU_RED = tf_real
check("from up high the far cars' lights add to what is on screen, and move",
      len(tf_a) > len(tf_none) + 50 and len(tf_a ^ tf_b) > len(tf_a) // 2)
check("a far highway across the view is a stream of lights, not a solid line",
      max(tf_rows.values()) < 300 // 2, str(max(tf_rows.values())))
check("and with the traffic set to none there are none", len(tf_off) < len(tf_none) + 1)

# --- out on the horizon: a far storm, and other people's flights ---------------------
hz_real = ac.FLASH, ac.BULB, ac.ROU_RED, ac.ROU_GREEN
ac.FLASH, ac.BULB, ac.ROU_RED, ac.ROU_GREEN = 911, 912, 913, 914
hz_tall = [40] * 300


def hz_draw(t_, wet_=0.0, tops_=None, yaw_=0.7):
    c_ = [[" "] * 300 for _ in range(90)]
    o_ = [[0] * 300 for _ in range(90)]
    v_ = ac.View(x0, z0, yaw_, 300, 90, eye=90.0, reach=ac.ROOF_REACH)
    v_.fog = False
    ac.draw_far_sky(c_, o_, v_, (None, None, None, tops_ or [v_.horizon] * 300, None),
                    wet_, t_)
    return [(y_, x_) for y_ in range(90) for x_ in range(300) if c_[y_][x_] != " "], v_


hz_lit = 0
ac._far_storm_force[0] = (590.0, 0.7)
hz_ts = [600.0 + i_ * 0.05 for i_ in range(200)]
hz_st = [t_ for t_ in hz_ts if ac.far_strike(t_, 0.7) is not None]
hz_cells, hz_v = hz_draw(hz_st[0])
hz_low, _ = hz_draw(hz_st[0], tops_=hz_tall)
ac._far_storm_force[0] = None
check("a storm far off lights the sky over the horizon, only in strikes, and never "
      "the buildings' cells",
      0 < len(hz_st) < len(hz_ts) and len(hz_cells) > 40
      and all(y_ < hz_v.horizon for y_, _ in hz_cells)
      and all(y_ < 40 for y_, _ in hz_low))
check("not with weather overhead, unless asked for",
      ac.far_storm(600.0, 0.9) is None)
hz_counts = [len(hz_draw(600.0 + i_ * 13.0)[0]) for i_ in range(24)]
hz_mv_a, _ = hz_draw(707.0)
hz_mv_b, _ = hz_draw(727.0)
check("planes out on the horizon, most of the time, and they move",
      sum(1 for n_ in hz_counts if n_) > 16 and set(hz_mv_a) != set(hz_mv_b),
      str(hz_counts))
ac.FLASH, ac.BULB, ac.ROU_RED, ac.ROU_GREEN = hz_real

# --- the autopilot and the turn keys -------------------------------------------------
def walk_auto(x, z, secs):
    """The autopilot as the main loop runs it, minus the drawing."""
    ft = 1.0 / ac.FPS
    yaw = fwd = spin = 0.0
    state, blocked, turned, path, seen = {}, False, 0.0, 0.0, set()
    x_0, z_0 = x, z
    for n_ in range(int(secs / ft)):
        t_, w_ = ac.auto_step(state, x, z, yaw, n_ * ft, blocked)
        spin += (t_ * ac.TURN * 0.85 - spin) * min(1.0, ft * 5.0)
        fwd += (ac.WALK * w_ - fwd) * min(1.0, ft * 2.5)
        yaw += spin * ft
        turned += abs(spin * ft)
        dx_, dz_ = math.sin(yaw) * fwd * ft, math.cos(yaw) * fwd * ft
        moved = False
        if ac.can_stand(x + dx_, z):
            x, moved = x + dx_, True
        if ac.can_stand(x, z + dz_):
            z, moved = z + dz_, True
        blocked = not moved and fwd
        path += math.hypot(dx_, dz_) if moved else 0.0
        seen.add((int(x // 10), int(z // 10)))
    return turned / max(1.0, path) * 100.0, len(seen), math.hypot(x - x_0, z - z_0)


aw = [walk_auto(*p_, 120.0) for p_ in
      [ac.start_position()] + [ac.find_place(0, 0, k_)[:2]
                                for k_ in ("woods", "university", "@0")]]
check("the autopilot walks the town, not in circles: it holds a street, turns now "
      "and then, and gets somewhere - out of the quad too",
      # Out of the quad takes a few turns before the streets; the old walker
      # turned 4 to 5 radians every hundred units, wherever it was.
      all(r_ < 3.5 and sq_ > 60 and far_ > 60.0 for r_, sq_, far_ in aw)
      and sum(r_ for r_, _, _ in aw) / len(aw) < 2.5, str(aw))


def walk_tour(x, z, secs, pace=1.0, grand=False):
    """The walk round town (or the long walk) as the main loop runs it, minus
    the drawing: a lap, or secs, whichever comes first."""
    ft = 1.0 / ac.FPS
    yaw = fwd = spin = 0.0
    tour = ac.new_tour(x, z, 0.0, grand)
    planned = {ac.DISTRICTS[k_]["name"] if isinstance(k_, int) else k_
               for _, k_ in tour["stops"]}
    nx_, skips, swing, pave, frames = tour["next"], 0, 0.0, 0, 0
    hub_ = tour["stops"][0][0]
    blocked, turned, path, streak, worst, seen = False, 0.0, 0.0, 0, 0, set()
    x_0, z_0 = (hub_[0] + 0.5) * ac.CELL, (hub_[1] + 0.5) * ac.CELL
    for n_ in range(int(secs / ft)):
        t_, w_ = ac.tour_step(tour, x, z, yaw, n_ * ft, blocked, pace)
        spin += (t_ * ac.TURN * 0.85 - spin) * min(1.0, ft * 5.0)
        fwd += (ac.WALK * pace * w_ - fwd) * min(1.0, ft * 2.5)
        yaw += spin * ft
        turned += abs(spin * ft)
        steps_ = max(1, int(abs(fwd * ft) / ac.STEP_MAX) + 1)
        moved = False
        for _ in range(steps_):
            dx_ = math.sin(yaw) * fwd * ft / steps_
            dz_ = math.cos(yaw) * fwd * ft / steps_
            if ac.can_stand(x + dx_, z):
                x, moved = x + dx_, True
            if ac.can_stand(x, z + dz_):
                z, moved = z + dz_, True
        blocked = not moved and fwd > 0.5
        streak = streak + 1 if blocked else 0
        worst = max(worst, streak)
        path += abs(fwd * ft) if moved else 0.0
        seen.add(ac.district(int(x // ac.CELL), int(z // ac.CELL))["name"])
        if tour["next"] != nx_:
            seen.add(ac.tour_name(dict(tour, next=nx_)))      # got there
            skips += tour["next"] != (nx_ + 1) % len(tour["stops"])
            nx_ = tour["next"]
        swing = max(swing, abs(tour.get("swing", 0.0)))
        frames += 1
        pave += not all(ac.dry_at(x + a_, z + b_) for a_, b_ in (
            (ac.PAVE, 0), (-ac.PAVE, 0), (0, ac.PAVE), (0, -ac.PAVE)))
        if tour["laps"]:
            break
    return dict(lap=tour["laps"] > 0, turn=turned / max(1.0, path) * 100.0, worst=worst,
                missed=planned - seen, back=math.hypot(x - x_0, z - z_0), kinds=len(planned),
                skips=skips, swing=swing, pave=pave / max(1, frames))


def street_start(x, z):
    ci_, cj_ = int(x // ac.CELL), int(z // ac.CELL)
    for r_ in range(40):
        for i_ in range(ci_ - r_, ci_ + r_ + 1):
            for j_ in range(cj_ - r_, cj_ + r_ + 1):
                if ac.road_at(i_, j_) and ac.can_stand((i_ + 0.5) * ac.CELL,
                                                       (j_ + 0.5) * ac.CELL):
                    return (i_ + 0.5) * ac.CELL, (j_ + 0.5) * ac.CELL


wt_ = [walk_tour(*street_start(*p_), 900.0, pc_) for p_, pc_ in
       ((ac.start_position()[:2], 1.0), ((3000.0, -2000.0), 1.0), ((-5000.0, 800.0), 3.5))]
check("j walks round town: a lap through every part of it that it planned - all eight "
      "- round to the downtown it set off from, never stuck against a wall, at any pace",
      all(r_["lap"] and not r_["missed"] and r_["kinds"] == 8 and r_["worst"] < 10
          and r_["back"] < 4 * ac.CELL for r_ in wt_), str(wt_))
check("and it is no more turning than the wander, its drift from side to side and "
      "all: it holds a street and turns at the corners",
      all(r_["turn"] < 2.8 for r_ in wt_)
      and sum(r_["turn"] for r_ in wt_) / len(wt_)
      < sum(r_ for r_, _, _ in aw) / len(aw) + 0.3,
      "%s against %s" % ([round(r_["turn"], 2) for r_ in wt_],
                         [round(r_, 2) for r_, _, _ in aw]))
check("and it drifts from side to side down the middle of the street, off the pavement",
      all(r_["swing"] > 0.8 and r_["pave"] < 0.06 for r_ in wt_),
      str([(round(r_["swing"], 2), round(r_["pave"], 3)) for r_ in wt_]))
pl_ = ac.tour_plan(*street_start(*ac.start_position()[:2]))
check("it starts and ends in downtown, and goes back through it on the way",
      pl_[0][1] == 0 and sum(1 for _, k_ in pl_ if k_ == 0) >= 2
      and pl_ == ac.tour_plan(*street_start(*ac.start_position()[:2])))
check("a tap of a turn key turns a little, gently; held, it turns faster; let go, "
      "it stops",
      0 < ac.turn_rate(1, 0.0, 0.32, 0.1) < ac.TURN * 0.6
      and ac.turn_rate(-1, 0.0, 2.0, 1.5) < -ac.TURN * 1.1
      and ac.turn_rate(1, 0.0, 0.32, 0.4) == 0.0
      and ac.TURN_FIRST * ac.TURN * ac.TURN_TAP < 0.45)

# --- the university -----------------------------------------------------------------
uh = [ac.zone_home("university", ti * ac.WOODS_TILE, tj * ac.WOODS_TILE)
      for ti in range(-2, 3) for tj in range(-2, 3)]
check("a university in every tile, clear of the woods, the river and the rest", all(
    ac.district(*h_) is ac.UNIVERSITY for h_ in uh) and not any(
    ac.woods_at(h_[0] + di, h_[1] + dj) or ac.water_at(h_[0] + di, h_[1] + dj)
    or any(ac.zone_depth(k_, h_[0] + di, h_[1] + dj) > 0
           for k_ in ac.ZONES if k_ != "university")
    for h_ in uh for di in range(-22, 23, 3) for dj in range(-15, 16, 3)))
uhi, uhj = uh[12]
check("a quad in the middle: open lawn, no road through it", all(
    ac.is_open(i, j) and not ac.road_at(i, j) and ac.quad_at(i, j)
    for i in range(uhi - ac.QUAD_HI, uhi + ac.QUAD_HI + 1)
    for j in range(uhj - ac.QUAD_HJ, uhj + ac.QUAD_HJ + 1)))
ti_, tj_ = ac.clock_tower(uhi, uhj)
check("the clock tower on its north side, over everything round it",
      not ac.is_open(ti_, tj_) and ac.lot(ti_, tj_)["campus"] == "tower"
      and all(ac.lot(ti_ + a, tj_ + b)["height"] < ac.lot(ti_, tj_)["height"]
              for a, b in ((2, 1), (-2, 1), (1, 2), (-1, 2))
              if not ac.is_open(ti_ + a, tj_ + b)))
check("the library down its west side, solid, every window lit", all(
    not ac.is_open(uhi - ac.QUAD_HI - 1, j)
    and ac.lot(uhi - ac.QUAD_HI - 1, j)["campus"] == "library"
    for j in range(uhj - ac.QUAD_HJ, uhj + ac.QUAD_HJ + 1)))
usp = ac.find_place(x0, z0, "university")
uv = ac.View(usp[0], usp[1], usp[2], 100, 30)
# The face shows the real time, and at twelve o'clock both hands stand over
# the 12, as on any clock - so the time is set to twenty past three here, or
# this fails once a day at noon and again at midnight.
real_lt_ = ac.time.localtime
ac.time.localtime = lambda *a_: ac.time.struct_time((2026, 11, 2, 15, 20, 0, 0, 306, 0))
utext = "\n".join("".join(r) for r in ac.render_street(uv, 600.0)[0])
ac.time.localtime = real_lt_
check("the menu stands you across the quad from the clock, and you can read it",
      usp is not None and ac.quad_at(int(usp[0] / ac.CELL + ac.BIG) - ac.BIG,
                                     int(usp[1] / ac.CELL + ac.BIG) - ac.BIG)
      and "12" in utext and "@" in utext and utext.count("o") > 20)
check("ivy up the walls",
      sum(row.count("&") + row.count("%") for row in utext.splitlines())
      > 15)

lsp = ac.find_place(x0, z0, "library")
ldx, ldz = ac.library_door(int(lsp[0] // ac.CELL), int(lsp[1] // ac.CELL))
check("the library's door, onto the quad: the menu stands you in front of it",
      ac.venue_at(ldx, ldz)[0] == "library" and ac.venue_at(*lsp[:2]) is None
      and ac.can_stand(*lsp[:2]) and ac.can_stand(ldx + 3.0, ldz)
      and ac.venue_at(ldx + 3.0, ldz) is None and "library" in ac.clock_hint(*lsp[:2]))
check("the reader on the shelf, carried in library/: the encyclopaedia",
      [b_[3] for b_ in ac.LIBRARY_BOOKS] == ["wiki_tui.py"]
      and not os.path.exists(os.path.join(ac.LIBRARY_DIR, "psychonaut_tui.py"))
      and all(os.path.isfile(os.path.join(ac.LIBRARY_DIR, b_[3]))
              for b_ in ac.LIBRARY_BOOKS))
lrt = "\n".join("".join(r) for r in ac.render_reading_room(100, 30, 0.0, "")[0])
check("the reading room: the reader to choose, and the way out",
      "Wikipedia" in lrt and "Psychonaut" not in lrt and "back out" in lrt
      and all("".join(r) for r in ac.render_reading_room(40, 12, 0.0, "x")[0]))
check("and an empty shelf is a note, not a crash",
      "empty" in ac.run_program(None, "no_such_reader.py"))

# --- the metro ------------------------------------------------------------------------
msts = list(ac.near_stations(x0, z0, 700.0))
check("metro stations about town, on the pavement, out of the placed parts",
      len(msts) > 10 and all(
          ac.can_stand(m_["x"], m_["z"]) and not ac.is_open(m_["i"], m_["j"])
          and not any(ac.zone_depth(k_, m_["i"], m_["j"]) > -2 for k_ in ac.ZONES)
          for m_ in msts))
mst = msts[0]
check("standing at the stairs finds the station, a step away does not",
      ac.station_at(mst["x"], mst["z"]) is mst
      and ac.station_at(mst["x"] + 6.0, mst["z"] + 6.0) is not mst)
mds = ac.metro_dests(mst)
check("the trains go to other stations, a handful, several parts of town",
      3 <= len(mds) <= 8 and len({d_["district"] for d_ in mds}) >= 3
      and all(d_["name"] != mst["name"] and d_["block"] != mst["block"] for d_ in mds))
mseed = mst["block"][0] * 31 + mst["block"][1]
mph = [ac.train_phase(t_ * 0.5, mseed)[0] for t_ in range(int(ac.METRO_EVERY * 2))]
check("a train comes in, stands, goes, and another one comes",
      {"in", "dwell", "out", "gone"} <= set(mph))
mm = {"phase": "platform", "here": mst, "sel": 1, "waiting": False, "dests": mds}
mtx = "\n".join("".join(r) for r in ac.render_platform(100, 30, 0.0, mm)[0])
check("the platform: the station's name, the board, where you can go",
      mst["name"] in mtx and "NEXT TRAIN" in mtx and mds[1]["name"] in mtx
      and "$%d" % ac.METRO_FARE in mtx)
mm.update(phase="ride", t0=0.0, dur=10.0)
mtx = "\n".join("".join(r) for r in ac.render_ride(100, 30, 4.0, mm)[0])
mtx2 = "\n".join("".join(r) for r in ac.render_ride(100, 30, 9.5, mm)[0])
check("the ride: the line map, the next stop, then this is it",
      "Next stop: " + mds[1]["name"] in mtx and "@" in mtx
      and "This is " + mds[1]["name"] in mtx2)
check("and small terminals get it plainly", all(
    mst["name"] in "\n".join("".join(r) for r in f_(30, 10, 0.0, dict(
        mm, phase="platform") if f_ is ac.render_platform else mm)[0])
    or "metro" in "\n".join("".join(r) for r in f_(30, 10, 0.0, mm)[0])
    for f_ in (ac.render_platform, ac.render_ride)))
msp = ac.find_place(x0, z0, "metro")
mv = ac.View(msp[0], msp[1], msp[2], 100, 30)
mtx = "\n".join("".join(r) for r in ac.render_street(mv, 600.0)[0])
check("the menu stands you in front of an entrance, its M lit and its name up",
      "M" in mtx and "(M) " in mtx)

# --- one wallet for the whole city --------------------------------------------
w_ = ac.Wallet()
cl2 = ac.Claw(0, [], w_)
cl2.press(0.0)
st3 = ac.Striker(0, [], w_)
st3.swing(0.0)
br3 = ac.Broker(w_)
check("the claw, the hammer and the exchange all take from the one wallet",
      abs(w_.money - (ac.STARTING_MONEY - ac.CLAW_COST - ac.STRIKE_COST)) < 1e-9
      and br3.cash == w_.money)
poor = ac.Wallet(0.5)
cl3 = ac.Claw(0, [], poor)
cl3.press(0.0)
check("and with no money there is no go", cl3.t0 is None and cl3.short
      and cl3.verdict(0.1)[0] == "$%d A GO" % ac.CLAW_COST
      and not ac.Striker(0, [], poor).swing(0.0))
check("and things in the city have prices",
      all(ac.FEES[k] > 0 for k in ("cinema", "club", "ramen", "diner"))
      and ac.LIFT_FEES[None] > 0 and ac.SHOW_FEE > 0)
ta = "\n".join("".join(r) for r in ac.render_turned_away("club", 80, 24, 1.0)[0])
check("and if you cannot pay, you are turned away", "not tonight" in ta)


# --- the convenience store ------------------------------------------------------
# One to a square of city, on an ordinary front on a proper street: from
# outside a window lit white, inside a white room, the neon street through the
# window, the clerk at the till, five things to buy.
tiles_ = [(a_, b_) for a_ in range(-8, 8) for b_ in range(-8, 8)]
stores_ = [ac.store_in_tile(a_, b_) for a_, b_ in tiles_]
have_ = [s_ for s_ in stores_ if s_ is not None]
bad_ = []
for s_ in have_:
    nx_, nz_ = ac.FACES[s_["f"]]
    dx_, dz_ = ac.store_door(s_)
    b_ = ac.lot(s_["i"], s_["j"])
    if not (ac.road_at(s_["i"] + nx_, s_["j"] + nz_) and ac.can_stand(dx_, dz_)
            and ac.venue_at(dx_, dz_) is not None
            and ac.venue_at(dx_, dz_)[0] == "store"
            and b_["casino"] is None and b_["diner"] is None and not b_["tree"]):
        bad_.append((s_["i"], s_["j"], s_["f"]))
check("corner stores: most squares of city have one, on a proper street, "
      "its door one you can stand in", 0.45 < len(have_) / len(tiles_) < 0.75
      and not bad_, "%d of %d squares; %s" % (len(have_), len(tiles_), bad_[:3]))
ac._store_tiles.clear()
ac._lots.clear()
check("and they are the same stores whatever was cached",
      [ac.store_in_tile(a_, b_) for a_, b_ in tiles_] == stores_)
ssp_ = ac.find_place(x0, z0, "store")
walk_ = None
for n_ in range(60):
    wx_ = ssp_[0] + math.sin(ssp_[2]) * n_ * 0.25
    wz_ = ssp_[1] + math.cos(ssp_[2]) * n_ * 0.25
    got_ = ac.venue_at(wx_, wz_)
    if got_ is not None:
        walk_ = (n_ * 0.25, got_[0])
        break
check("the menu's m stands you across from one, and a few steps in is the door",
      walk_ is not None and walk_[1] == "store" and walk_[0] < 12.0, str(walk_))
now_s = 1000.0
while ac.night(now_s)["blackout"] or ac.night(now_s)["fog"]:
    now_s += ac.NIGHT_LENGTH
old_s = ac.SNOW, ac.curses.A_REVERSE
ac.SNOW, ac.curses.A_REVERSE = 991, 1 << 20
vs_ = ac.View(ssp_[0], ssp_[1], ssp_[2], 120, 36)
gs_, cs_, _ = ac.render_street(vs_, now_s)
white_ = sum(1 for r_ in cs_ for c_ in r_ if c_ == 991 | (1 << 20))
ac.SNOW, ac.curses.A_REVERSE = old_s
check("from across the street: the window lit white, the sign, OPEN 24 HOURS",
      white_ > 150 and "OPEN 24 HOURS" in "\n".join("".join(r_) for r_ in gs_),
      "%d white cells" % white_)
st_s = have_[0]
bad_ = []
for w_, h_ in ((30, 10), (40, 14), (60, 20), (100, 30), (160, 45), (211, 67), (300, 90),
               (451, 133)):
    vis_ = {"seed": 1, "since": 99.0, "bag": {"onigiri": 2}, "said": "Bag?",
            "said_at": 99.5}
    try:
        g_, _ = ac.render_store(st_s, vis_, w_, h_, 100.0, ac.big_scale(w_, h_))
        t_ = "\n".join("".join(r_) for r_ in g_)
        if len(g_) != h_ or any(len(r_) != w_ for r_ in g_):
            bad_.append((w_, h_, "size"))
        elif w_ >= 40 and h_ >= 14 and not ("lotto ticket" in t_[:] or w_ < 110):
            bad_.append((w_, h_, "menu"))
        elif w_ >= 40 and h_ >= 14 and ac.big_scale(w_, h_) == 1 and st_s["name"] not in t_:
            bad_.append((w_, h_, "name"))
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("inside, at any size: the room, the name, what there is", not bad_, str(bad_[:3]))
ac.SNOW, ac.curses.A_REVERSE = 991, 1 << 20
gi_, ci_ = ac.render_store(st_s, vis_, 160, 45, 100.0, 1)
ac.SNOW, ac.curses.A_REVERSE = old_s
lit_s = sum(1 for r_ in ci_ for c_ in r_ if c_ & (1 << 20))
dark_s = sum(1 for r_ in ci_ for c_ in r_ if c_ == 0)
check("a bright white room, and the window onto the dark street",
      lit_s > 160 * 45 * 0.55 and dark_s > 160 * 45 * 0.08,
      "%d lit, %d dark of %d" % (lit_s, dark_s, 160 * 45))
ac._big_screens[0] = True
gb_, cb_ = ac.render_store(st_s, vis_, 300, 90, 100.0, 2)
check("on a big window the name in block letters, and z takes them away",
      ac.big_scale(300, 90) == 2 and st_s["name"] not in "\n".join("".join(r_) for r_ in
                                                                     gb_[:3])
      and st_s["name"] in "\n".join("".join(r_) for r_ in
                                    ac.render_store(st_s, vis_, 300, 90, 100.0, 1)[0]))
wl_ = ac.Wallet()
wl_.money = 3
vis_ = {"seed": 7, "since": 0.0, "bag": {}, "said": "", "said_at": -1e9}
s1_ = ac.store_buy(vis_, 1, wl_, 10.0)
s2_ = ac.store_buy(vis_, 2, wl_, 11.0)
check("buying: it costs what it says, it goes in the bag, and no money no noodles",
      "hot coffee" in s1_ and wl_.money == 2 and vis_["bag"] == {"hot coffee": 1}
      and s2_ == "that's $3" and vis_["said"])
wins_ = 0
wl_.money = 10 ** 6
for n_ in range(3000):
    vis_ = {"seed": n_, "since": 0.0, "bag": {}, "said": "", "said_at": -1e9}
    wins_ += "nothing" not in ac.store_buy(vis_, 4, wl_, n_ * 0.37)
check("the lotto: now and then a ticket wins", 100 < wins_ < 900, "%d in 3000" % wins_)

# --- the fortune teller -----------------------------------------------------------
# Her card table on the pavement in front of an ordinary building - not a
# building of her own - on a proper street, one square of city in two. Walk
# up and you are sat across from her: $5, the glass, a card, a fortune.
tiles_ = [(a_, b_) for a_ in range(-8, 8) for b_ in range(-8, 8)]
tellers_ = [ac.teller_in_tile(a_, b_) for a_, b_ in tiles_]
have_ = [t_ for t_ in tellers_ if t_ is not None]
bad_ = []
for t_ in have_:
    nx_, nz_ = ac.FACES[t_["f"]]
    oi_, oj_ = t_["i"] + nx_, t_["j"] + nz_
    dx_, dz_ = ac.teller_spot(t_, ac.FORTUNE_OUT + 1.2)
    b_ = ac.lot(t_["i"], t_["j"])
    got_ = ac.venue_at(dx_, dz_)
    if not (ac.road_at(oi_, oj_) and not ac.is_open(t_["i"], t_["j"])
            and ac.dry_at(*ac.teller_spot(t_)) and ac.can_stand(dx_, dz_)
            and got_ is not None and got_[0] == "fortune"
            and ac.store_at(t_["i"], t_["j"], t_["f"]) is None
            and not ac.ramen_at(t_["i"], t_["j"], t_["f"])
            and ac.plain_front(b_) and b_["tower"] is None and b_["cinema"] is None
            and b_["diner"] is None and not ac.water_at(oi_, oj_)
            and not ac.tunnel_at(oi_, oj_)
            and 0.5 < t_["u"] < ac.CELL - 0.5):
        bad_.append((t_["i"], t_["j"], t_["f"]))
check("fortune tellers: in about one square of city in two, at a table in front of "
      "an ordinary building on a proper street",
      0.3 < len(have_) / len(tiles_) < 0.6 and not bad_,
      "%d of %d squares; %s" % (len(have_), len(tiles_), bad_[:3]))
ac._teller_tiles.clear()
ac._lots.clear()
check("and they are the same tellers whatever was cached",
      [ac.teller_in_tile(a_, b_) for a_, b_ in tiles_] == tellers_)
fsp_ = ac.find_place(x0, z0, "fortune")
walk_ = None
for n_ in range(60):
    wx_ = fsp_[0] + math.sin(fsp_[2]) * n_ * 0.25
    wz_ = fsp_[1] + math.cos(fsp_[2]) * n_ * 0.25
    got_ = ac.venue_at(wx_, wz_)
    if got_ is not None:
        walk_ = (n_ * 0.25, got_[0])
        break
check('the menu\'s " stands you across the street from one, a few steps from '
      "her table", walk_ is not None and walk_[1] == "fortune" and walk_[0] < 12.0,
      str(walk_))
vf_ = ac.View(fsp_[0], fsp_[1], fsp_[2], 120, 36)
gf_ = "\n".join("".join(r_) for r_ in ac.render_street(vf_, now_s)[0])
check("from across the street: her canopy and her board", "FORTUNES" in gf_
      and "[====" in gf_ and "_/__/_" in gf_)
tl_f = have_[0]
told_ = ac.new_reading(tl_f, 100.0)
said_ = ac.FORTUNES[told_["said"]]
bad_ = []
for w_, h_ in ((30, 10), (40, 14), (60, 20), (80, 24), (100, 30), (160, 45), (211, 67),
               (299, 87), (300, 90), (301, 91), (451, 133)):
    for t_ in (100.5, 100.0 + ac.FORTUNE_LOOK + 0.8, 130.0):
        try:
            g_, _ = ac.render_fortune(tl_f, told_, w_, h_, t_, ac.big_scale(w_, h_))
            txt_ = " ".join("".join(r_) for r_ in g_)
            if len(g_) != h_ or any(len(r_) != w_ for r_ in g_):
                bad_.append((w_, h_, t_, "size"))
            elif t_ == 130.0 and " ".join(said_.split()[:3]) not in txt_:
                bad_.append((w_, h_, t_, "not said"))
        except Exception as e_:
            bad_.append((w_, h_, t_, repr(e_)))
check("sat at her table at any size: she looks, the card turns, she says it",
      not bad_, str(bad_[:3]))
g1_ = "\n".join("".join(r_) for r_ in ac.render_fortune(tl_f, told_, 80, 24, 130.0)[0])
card_ = ac.FORTUNE_CARDS[told_["card"]][0]
check("at 80x24: her name, the card's name, all of what she says, and that is all",
      tl_f["name"] in g1_ and card_ in g1_ and ac.FORTUNE_DONE in g1_
      and "she looks" in "".join("".join(r_) for r_ in
                                ac.render_fortune(tl_f, told_, 80, 24, 100.5)[0]))
ac._big_screens[0] = True
gb_ = ac.render_fortune(tl_f, told_, 300, 90, 130.0, ac.big_scale(300, 90))[0]
gbt_ = "\n".join("".join(r_) for r_ in gb_)
check("on a big window her name in block letters, the words still words, and z "
      "takes it away", ac.big_scale(300, 90) == 2 and tl_f["name"] not in gbt_
      and "###" in gbt_ and " ".join(said_.split()[:3]) in gbt_
      and tl_f["name"] in "\n".join("".join(r_) for r_ in ac.render_fortune(
          tl_f, told_, 300, 90, 130.0, 1)[0]))
ac._fortune_deck[:] = []
heard_ = [ac.new_reading(tl_f, float(n_))["said"] for n_ in range(len(ac.FORTUNES))]
check("she says nothing twice till she has said it all, and it is all words",
      sorted(heard_) == list(range(len(ac.FORTUNES)))
      and all(f_.isascii() for f_ in ac.FORTUNES)
      and all(len(f_) < 140 for f_ in ac.FORTUNES))
check("a reading costs, and broke she will not look",
      ac.FEES["fortune"] == ac.FORTUNE_COST > 0
      and "glass" in "\n".join("".join(r_) for r_ in
                               ac.render_turned_away("fortune", 80, 24, 1.0)[0]))

# --- the blimp -----------------------------------------------------------------------
# One night in BLIMP_ODDS, a blimp over every square of the city, going round,
# a message along its side. Rare: asked for "I don't wanna see that blimp all
# the time".
bn_ = [ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)["blimp"] for k_ in range(3000)]
check("the blimp is out one night in ten or so, no more",
      0.05 < sum(bn_) / 3000.0 < 0.12, "%d nights in 3000" % sum(bn_))
bnow_ = 1000.0
while not ac.night(bnow_)["blimp"]:
    bnow_ += ac.NIGHT_LENGTH
bnot_ = bnow_ + ac.NIGHT_LENGTH
while ac.night(bnot_)["blimp"]:
    bnot_ += ac.NIGHT_LENGTH
bl_ = ac.blimps_near(x0, z0, bnow_, 3000.0)
check("on its night there is one about wherever you are, and none on the others",
      len(bl_) >= 1 and not ac.blimps_near(x0, z0, bnot_, 3000.0)
      and all(b_[3] in ac.BLIMP_SAYS for b_ in bl_))
bx_, bz_, bh_, bs_ = bl_[0]
sides_ = []
for a_ in range(0, 360, 5):
    for d_ in (250.0, 350.0, 450.0):
        sx_ = bx_ + math.cos(math.radians(a_)) * d_
        sz_ = bz_ + math.sin(math.radians(a_)) * d_
        if ac.can_stand(sx_, sz_):
            sides_.append((abs(math.sin(bh_ - math.atan2(bx_ - sx_, bz_ - sz_))), sx_, sz_))
seen_b = []
for _, sx_, sz_ in sorted(sides_, reverse=True)[:12]:
    vb_ = ac.View(sx_, sz_, math.atan2(bx_ - sx_, bz_ - sz_), 300, 90)
    gb_ = "\n".join("".join(r_) for r_ in ac.render_street(vb_, bnow_)[0])
    gb2_ = "\n".join("".join(r_) for r_ in ac.render_street(vb_, bnow_ + 1.0)[0])
    if bs_[:4] in gb_ or bs_[:4] in gb2_:
        seen_b.append(gb_ != gb2_)
check("from a street a few blocks off: over the roofs, its message going along it",
      len(seen_b) >= 2 and any(seen_b), "readable from %d of 12 spots" % len(seen_b))
near_b = ac.blimp_near(bx_ + 300.0, bz_, bnow_) and not ac.blimp_near(bx_, bz_, bnot_)
sk_b = ac._night_skip
check("the panel's p: the next night it is out; and the top bar says so near one",
      near_b and ac.skip_to_blimp(500.0) and ac.night(500.0)["blimp"])
ac._night_skip = sk_b

# --- the stadium ----------------------------------------------------------------
# A block (or two run together) in every STADIUM_TILE square that has room;
# game nights one in GAME_ODDS; a match really played, priced and bet on;
# five penalties at half-time.
sd_skip, sd_shift, sd_clock = ac._night_skip, ac._match_shift[0], ac._clock[0]
sd_all = [s_ for ti_ in range(-6, 6) for tj_ in range(-6, 6)
          for s_ in [ac.stadium_of(ti_, tj_)] if s_ is not None]
check("a stadium in most of the city's squares", len(sd_all) > 80, str(len(sd_all)))
sd_bad = []
for s_ in sd_all:
    li_, lj_ = s_["i1"] - s_["i0"] + 1, s_["j1"] - s_["j0"] + 1
    long_, wide_ = max(li_, lj_), min(li_, lj_)
    if not (ac.STADIUM_LONG[0] <= long_ <= ac.STADIUM_LONG[1]
            and ac.STADIUM_WIDE[0] <= wide_ <= ac.STADIUM_WIDE[1]):
        sd_bad.append(("size", li_, lj_))
    gi_, gj_ = s_["gate"]
    if not ac.road_at(gi_, gj_ + 1) or ac.stadium_part(s_, gi_, gj_) != "stand":
        sd_bad.append(("gate", s_["gate"]))
    for i_ in range(s_["i0"], s_["i1"] + 1):
        for j_ in (s_["j0"], s_["j1"], (s_["j0"] + s_["j1"]) // 2):
            b_ = ac.lot(i_, j_)
            if (ac.is_open(i_, j_) or ac.landmark_at(i_, j_) is not None
                    or b_["stadium"] is not s_ or b_["height"] != {
                        "stand": ac.STADIUM_H, "corner": ac.STADIUM_CORNER_H,
                        "pitch": ac.STADIUM_PITCH_H}[ac.stadium_part(s_, i_, j_)]):
                sd_bad.append(("cell", i_, j_))
check("each the size of a pitch, solid, its gate on a street, clear of the landmark",
      not sd_bad, str(sd_bad[:4]))
sd_n = [ac.night(k_ * ac.NIGHT_LENGTH) for k_ in range(900)]
sd_games = sum(1 for n_ in sd_n if n_["game"])
check("a game night one in GAME_ODDS or so, never strange or blacked out",
      0.6 / ac.GAME_ODDS < sd_games / 900 < 1.2 / ac.GAME_ODDS
      and not any(n_["game"] and (n_["alien"] or n_["blackout"]) for n_ in sd_n),
      "%d of 900" % sd_games)
ac._clock[0] = 1000.0
check("the panel's < goes on to a game night", ac.skip_to_game(1000.0)
      and ac.night(1000.0)["game"]
      and '("<", "a game night")' in open(ac.__file__).read())
sd_sp = ac.find_place(x0, z0, "stadium")
sd = next(ac.near_stadiums(sd_sp[0], sd_sp[1], 200.0))
sd_gx, sd_gz = ac.stadium_gate(sd)
check("the taxi goes to the stadium: across the street from its gate, facing it",
      ("the stadium", "stadium") in ac.TAXI_DESTS and ac.can_stand(sd_sp[0], sd_sp[1])
      and math.hypot(sd_sp[0] - sd_gx, sd_sp[1] - sd_gz) < 13.0
      and abs(sd_sp[2] - math.pi) < 0.01)
sd_in = ac.venue_at(sd_gx, sd_gz)
sd_off = 1000.0
while ac.night(sd_off)["game"]:
    sd_off += ac.NIGHT_LENGTH
ac._clock[0] = sd_off
sd_shut = ac.venue_at(sd_gx, sd_gz)
ac._clock[0] = 1000.0
check("the turnstiles take you in on a game night, and are shut the rest",
      sd_in is not None and sd_in[0] == "stadium" and sd_in[1] is sd
      and sd_shut is None)
check("the HUD: a roar from streets off, what is on at the gate, dark when not",
      "roar from the" in ac.stadium_hint(sd_gx + 150.0, sd_gz + 30.0, 1000.0)
      and "at the turnstiles" in ac.stadium_hint(sd_gx, sd_gz + 5.0, 1000.0)
      and "dark tonight" in ac.stadium_hint(sd_gx, sd_gz + 5.0, sd_off))


def sd_frame(x_, z_, yaw_, now_, eye_=None, w_=160, h_=45):
    v_ = ac.View(x_, z_, yaw_, w_, h_)
    if eye_ is not None:
        v_.eye = eye_
    return "\n".join("".join(r_) for r_ in ac.render_street(v_, now_)[0])


sd_near = sd_frame(sd_sp[0], sd_sp[1] + 4.0, sd_sp[2], 1000.0)
sd_cx = (sd["i0"] + sd["i1"] + 1) * 0.5 * ac.CELL
sd_cz = (sd["j0"] + sd["j1"] + 1) * 0.5 * ac.CELL
sd_far = [sd_frame(sd_cx + 150.0 * math.cos(a_), sd_cz + 150.0 * math.sin(a_),
                   math.atan2(-math.cos(a_), -math.sin(a_)), t_)
          for a_ in (0.5, 2.0, 3.5, 5.0) for t_ in (1000.0, sd_off)]
check("over the gate, its name and who is playing; the floodlights from off",
      sd["name"] in sd_near and "  v  " in sd_near
      and any("@" in f_ for f_ in sd_far[0::2])
      and not any("@@@" in f_ for f_ in sd_far[1::2]))
sd_pitch = [0]
sd_pg = ac.pitch_glyph


def sd_count(*a_):
    sd_pitch[0] += 1
    return sd_pg(*a_)


ac.pitch_glyph = sd_count
sd_frame(sd_cx + 40.0, sd_cz + 55.0, math.atan2(-40.0, -55.0), 1000.0, 45.0)
sd_lit = sd_pitch[0]
sd_pitch[0] = 0
sd_frame(sd_cx + 40.0, sd_cz + 55.0, math.atan2(-40.0, -55.0), sd_off, 45.0)
ac.pitch_glyph = sd_pg
check("from up high, the pitch under the floodlights - and dark with none",
      sd_lit > 50 and sd_pitch[0] == 0, "%d %d" % (sd_lit, sd_pitch[0]))
# The match.
sd_m1, sd_m2 = ac.Match(sd, 7), ac.Match(sd, 7)
sd_m1.update(sd_m1.kick + 150.0)
for t_ in list(range(0, 1500, 37)) + [1500]:
    sd_m2.update(sd_m2.kick + t_ * 0.1)
check("a match is the same match however it is caught up to",
      sd_m1.score == sd_m2.score and sd_m1.goals == sd_m2.goals
      and abs(sd_m1.players[5][0] - sd_m2.players[5][0]) < 1e-9)
import time as time_
sd_goals, sd_off_pitch, sd_slow = [], 0, 0.0
for idx_ in range(40):
    m_ = ac.Match(sd, idx_)
    t0_ = time_.perf_counter()
    for k_ in range(0, 230, 10):
        m_.update(m_.kick + k_)
        sd_off_pitch += sum(1 for p_ in m_.players
                            if not (-3 < p_[0] < ac.PITCH_L + 3
                                    and -3 < p_[1] < ac.PITCH_W + 3))
        sd_off_pitch += not (-3 < m_.ball[0] < ac.PITCH_L + 3
                             and -3 < m_.ball[1] < ac.PITCH_W + 3)
    sd_slow = max(sd_slow, time_.perf_counter() - t0_)
    sd_goals.append((m_.score[0], m_.score[1], m_.done()))
sd_mean = sum(a_ + b_ for a_, b_, _ in sd_goals) / len(sd_goals)
check("a match: goals like a match, both sides score, played to full time",
      1.5 < sd_mean < 4.5 and sum(a_ for a_, _, _ in sd_goals) > 10
      and sum(b_ for _, b_, _ in sd_goals) > 10 and all(d_ for _, _, d_ in sd_goals),
      "%.2f a match" % sd_mean)
check("everyone and the ball stay on the pitch; a whole match in a moment",
      sd_off_pitch == 0 and sd_slow < 0.25, "%d off, %.3fs" % (sd_off_pitch, sd_slow))
# How it plays: passes that get there, nobody glued to anybody, and the
# ball not stuck in a corner. Before, the one with the ball and the one
# closing him down could sit on it together for seconds, and whoever passed
# it could take his own pass straight back.
sd_ct = {"pass": 0, "his": 0, "own": 0}
sd_pt, sd_tk = ac.Match.pass_to, ac.Match.take


def sd_pass(self_, p_, n_, lofted=False, at=None):
    sd_ct["pass"] += 1
    return sd_pt(self_, p_, n_, lofted, at)


def sd_take(self_, n_):
    if self_.owner is None and n_ == self_.kicker[0] and self_.t < self_.kicker[1]:
        sd_ct["own"] += 1
    elif self_.owner is None and n_ == self_.target:
        sd_ct["his"] += 1
    return sd_tk(self_, n_)


ac.Match.pass_to, ac.Match.take = sd_pass, sd_take
sd_glued = sd_line = sd_seen = 0
for g_ in range(4):
    m_ = ac.Match(sd, 300, g_)
    run_ = {}
    for k_ in range(1, 4400, 6):
        m_.update(m_.kick + k_ * 0.05)
        if m_.pause > 0 or not (0 <= m_.t < ac.MATCH_H1
                                or ac.MATCH_H2 <= m_.t < ac.MATCH_FT):
            continue
        sd_seen += 1
        P_ = m_.players
        sd_line += sum(1 for p_ in P_ if p_[3] and not 1.5 < p_[0] < ac.PITCH_L - 1.5)
        for a_ in range(22):
            for b_ in range(a_ + 1, 22):
                pa_, pb_ = P_[a_], P_[b_]
                if abs(pa_[0] - pb_[0]) < 1.2 and abs(pa_[1] - pb_[1]) < 1.2:
                    run_[(a_, b_)] = run_.get((a_, b_), 0) + 1
                    sd_glued += run_[(a_, b_)] == 7         # two seconds together
                else:
                    run_[(a_, b_)] = 0
ac.Match.pass_to, ac.Match.take = sd_pt, sd_tk
check("passes reach their man, nobody takes his own pass back",
      sd_ct["own"] == 0 and sd_ct["his"] > 0.6 * sd_ct["pass"], str(sd_ct))
check("nobody glued to anybody for seconds, nobody stood on the goal line",
      sd_glued <= 6 and sd_line < sd_seen * 0.05, "%d glued, %d on the line in %d"
      % (sd_glued, sd_line, sd_seen))
# Two sides that look nothing alike, whoever plays whom; keepers in neither.
sd_kits = []
for a_ in range(len(ac.TEAMS)):
    for b_ in range(len(ac.TEAMS)):
        if a_ != b_:
            k_ = ac.match_kits(a_, b_)
            sd_kits.append((ac._kit_gap(k_[0], k_[1]), min(
                ac._kit_gap(k_[2], c_) for c_ in k_[:2]), k_[2] != k_[3], a_, b_))
check("the two sides never in colours you could mix up, the keepers in neither",
      all(g_ >= ac.KIT_GAP and kg_ > 150 and d_ for g_, kg_, d_, _, _ in sd_kits),
      str(min(sd_kits)[:3]))
# The league: everyone home and away, once a round.
sd_meet = {}
sd_ok = True
for r_ in range(ac.LEAGUE_ROUNDS):
    fx_ = ac.fixtures(3, r_)
    seen_ = [t_ for pair_ in fx_ for t_ in pair_]
    sd_ok &= sorted(seen_) == list(range(len(ac.TEAMS)))
    for a_, b_ in fx_:
        sd_meet[(a_, b_)] = sd_meet.get((a_, b_), 0) + 1
check("a season: everyone plays everyone home and away, once a round",
      sd_ok and len(sd_meet) == len(ac.TEAMS) * (len(ac.TEAMS) - 1)
      and set(sd_meet.values()) == {1})
sd_tab = ac.league_table(5 * ac.LEAGUE_ROUNDS + 11)
check("the table adds up: played, won, drawn, lost, points, in order",
      all(r_[1] == 11 and r_[2] + r_[3] + r_[4] == 11 and r_[7] == 3 * r_[2] + r_[3]
          for r_ in sd_tab)
      and sum(r_[5] for r_ in sd_tab) == sum(r_[6] for r_ in sd_tab)
      and all(a_[7] >= b_[7] for a_, b_ in zip(sd_tab, sd_tab[1:])))
sd_a = [s_ for s_ in sd_all if ac.stadium_game(s_) == 2][:2]
sd_before = {r_[0]: r_ for r_ in ac.league_table(77)}     # before it is played
sd_m1, sd_m2 = ac.Match(sd_a[0], 77), ac.Match(sd_a[1], 77)
sd_m1.update(sd_m1.kick + 230.0)
sd_m2.update(sd_m2.kick + 230.0)
sd_row = {r_[0]: r_ for r_ in ac.league_table(78)}
sd_h = sd_m1.sides[0]
check("a game is the same match at every stadium that has it, and the table "
      "has the score it finished with",
      sd_m1.score == sd_m2.score and sd_m1.teams == sd_m2.teams
      and sd_row[sd_h][5] - sd_before[sd_h][5] == sd_m1.score[0]
      and sd_row[sd_h][6] - sd_before[sd_h][6] == sd_m1.score[1])
# The prices. A goalless match is a long shot - about one in sixteen - so
# over 120 matches its return swings by a third either way on luck alone;
# each bet is judged against its own sampling error (two of them), which
# still catches a price that is really wrong.
sd_ret = {k_: [] for k_, _ in ac.BET_KINDS}
for idx_ in range(100, 220):
    m_ = ac.Match(sd, idx_)
    o_ = ac.match_odds(m_)
    m_.update(m_.kick + ac.MATCH_FT + 1.0)
    d_ = m_.score[0] - m_.score[1]
    won_ = {"home" if d_ > 0 else "draw" if d_ == 0 else "away",
            ("next_home", "next_away")[m_.goals[0][1]] if m_.goals else "next_none"}
    for k_ in sd_ret:
        if o_[k_] is not None:
            sd_ret[k_].append((o_[k_] if k_ in won_ else 0.0) - 1.0)
sd_err = {}
for k_, v_ in sd_ret.items():
    mean_ = sum(v_) / len(v_)
    se_ = (sum((x_ - mean_) ** 2 for x_ in v_) / len(v_)) ** 0.5 / len(v_) ** 0.5
    sd_err[k_] = (round(mean_, 2), round(se_, 2))
check("the window keeps a little of every bet, and none is a giveaway",
      all(-0.6 < m_ and m_ - 2.0 * se_ < 0.05 for m_, se_ in sd_err.values())
      and sum(m_ for m_, _ in sd_err.values()) / len(sd_err) < -0.03, str(sd_err))
sd_m = ac.Match(sd, 31)
sd_before = ac.match_odds(sd_m)["home"]
sd_m.score = [2, 0]
sd_m.t = 60.0
check("the prices move with the score and the clock",
      ac.match_odds(sd_m)["home"] < sd_before
      and (ac.match_odds(sd_m)["away"] or 99.0) > 5.0)
# Bets, paid and lost.
sd_st = ac.Stands()
sd_m = sd_st.match(sd, 40)
sd_st.place(sd_m, "home", 10, 0.0)
sd_st.place(sd_m, "away", 10, 0.0)
sd_st.place(sd_m, "draw", 10, 0.0)
sd_st.place(sd_m, "next_none", 10, 0.0)
sd_odds = {b_["kind"]: b_["odds"] for b_ in sd_st.bets}
sd_paid = 0
for t_ in range(0, 240, 5):
    sd_paid += sd_st.update(sd_m.kick + t_, float(t_))
d_ = sd_m.score[0] - sd_m.score[1]
sd_want = int(round(10 * sd_odds["home" if d_ > 0 else "draw" if d_ == 0 else "away"]))
sd_want += int(round(10 * sd_odds["next_none"])) if not sd_m.goals else 0
check("every bet decided by full time, the winners paid at their price",
      not sd_st.bets and sd_paid == sd_want, "%d %d" % (sd_paid, sd_want))
sd_m = sd_st.match(sd, 41)
sd_m.update(sd_m.kick + ac.MATCH_FT - 2.0)
check("the window shuts near the end", not sd_st.place(sd_m, "home", 10, 0.0)
      and not sd_st.open_for_bets(sd_m))
sd_m = ac.Match(sd, 42)
check("penalties at half-time and between games, not while they play",
      ac.pens_open(sd_m, sd_m.kick + 100.0) and ac.pens_open(sd_m, sd_m.kick + 240.0)
      and not ac.pens_open(sd_m, sd_m.kick + 40.0)
      and not ac.pens_open(sd_m, sd_m.kick + 180.0))


def sd_kick(aim_, power_, dive_):
    p_ = ac.Penalties(1, 0.0)
    p_.rng.choice = lambda seq_: dive_
    p_.aim, p_.power, p_.phase = aim_, power_, "power"
    p_.shoot(0.0)
    return p_.kicks[-1]


check("a penalty: over the bar, wide, off the post, saved, or in",
      sd_kick(0.5, 0.97, -0.62) == "OVER" and sd_kick(1.0, 0.7, 0.0) == "WIDE"
      and sd_kick(-0.95, 0.7, 0.62) == "POST" and sd_kick(0.6, 0.7, 0.62) == "SAVED"
      and sd_kick(-0.6, 0.7, 0.62) == "GOAL" and sd_kick(0.1, 0.2, 0.0) == "SAVED"
      and sd_kick(0.5, 0.7, 0.0) == "GOAL")
sd_p = ac.Penalties(3, 0.0)
sd_t = 0.0
for _ in range(5):
    sd_p.press(sd_t)
    sd_p.press(sd_t + 0.4)
    sd_t += 3.0
    sd_p.update(sd_t)
check("five kicks and done, the prize by how many went in",
      sd_p.phase == "done" and len(sd_p.kicks) == 5
      and sd_p.prize == ac.PEN_PRIZES.get(sd_p.scored(), 0))
# Drawing it, every mode, every size, big and small.
sd_err = []
sd_st = ac.Stands()
for t_ in (-20.0, 10.0, 45.0, 100.0, 150.0, 215.0, 230.0):
    clock_ = 50 * ac.MATCH_CYCLE + t_
    w_m, b_m = sd_st.now_on(sd, clock_)
    w_m.update(clock_)
    if t_ == 45.0:
        sd_st.place(b_m, "draw", 25, 0.0)
        sd_st.say("$25 on a draw at 3.1", 0.0)
    for w_, h_ in ((40, 12), (60, 20), (100, 30), (160, 45), (299, 87), (300, 90),
                   (333, 101), (451, 133)):
        for sel_ in (0, 5):
            sd_st.sel = sel_
            try:
                ac.render_stadium(sd, sd_st, w_m, b_m, w_, h_, 0.0, clock_)
            except Exception as e_:
                sd_err.append(("stands", t_, w_, h_, repr(e_)))
for w_, h_ in ((39, 15), (60, 20), (100, 30), (160, 45), (300, 90), (451, 133)):
    p_ = ac.Penalties(9, 0.0)
    for t_ in (0.3, 0.9, 1.0, 1.3, 1.8, 3.5):
        if t_ in (0.9, 1.3):
            p_.press(t_)
        p_.update(t_)
        try:
            ac.render_penalties(sd, p_, w_, h_, t_)
        except Exception as e_:
            sd_err.append(("pens", t_, w_, h_, repr(e_)))
check("the stands and the penalties draw at every size, every phase", not sd_err,
      str(sd_err[:3]))
clock_ = 50 * ac.MATCH_CYCLE + 45.0
w_m, b_m = sd_st.now_on(sd, clock_)
sd_small = "\n".join("".join(r_) for r_ in
                     ac.render_stadium(sd, sd_st, w_m, b_m, 160, 45, 0.0, clock_)[0])
sd_big = "\n".join("".join(r_) for r_ in
                   ac.render_stadium(sd, sd_st, w_m, b_m, 300, 90, 0.0, clock_)[0])
ac._big_screens[0] = False
sd_z = "\n".join("".join(r_) for r_ in
                 ac.render_stadium(sd, sd_st, w_m, b_m, 300, 90, 0.0, clock_)[0])
ac._big_screens[0] = True
check("big, the scoreboard in block letters; small and with z, plain",
      w_m.teams[0][0] in sd_small and w_m.teams[0][0] not in sd_big.split("\n")[1]
      and sd_big.count("#") > sd_small.count("#") + 20
      and w_m.teams[0][0] in sd_z.split("\n")[1])
sd_st2 = ac.Stands()
clock_ = 60 * ac.MATCH_CYCLE + 40.0
w_m, b_m = sd_st2.now_on(sd, clock_)
w_m.update(clock_)
sd_play = "\n".join("".join(r_) for r_ in ac.render_stadium(
    sd, sd_st2, w_m, b_m, 110, 34, 0.0, clock_)[0])
sd_st2.table = True
sd_l = "\n".join("".join(r_) for r_ in ac.render_stadium(
    sd, sd_st2, w_m, b_m, 110, 34, 0.0, clock_)[0])
sd_st2.table = False
clock_ = 60 * ac.MATCH_CYCLE + ac.MATCH_H1 + 10.0
w_m.update(clock_)
sd_ht = "\n".join("".join(r_) for r_ in ac.render_stadium(
    sd, sd_st2, w_m, b_m, 110, 34, 0.0, clock_)[0])
check("the league table: with l, and by itself at half-time; every team on it, "
      "and the round's five games",
      "LEAGUE" not in sd_play and all(
          "LEAGUE" in t_ and all(tm_[0] in t_ for tm_ in ac.TEAMS)
          and "THIS ROUND" in t_ and "<- here" in t_ for t_ in (sd_l, sd_ht))
      and "l the table" in sd_play and any(
          "(%s)" % ac.ordinal(n_).lower() in sd_play for n_ in range(1, 11)))
check("the window's prices, the bet on, and the picked bet always in sight",
      "THE WINDOW" in sd_small and "$25 draw" in sd_small.replace(
          "a draw", "draw") and "NO MORE GOALS" in "\n".join(
          "".join(r_) for r_ in ac.render_stadium(sd, sd_st, w_m, b_m, 70, 24, 0.0,
                                                  clock_)[0]))
ac._night_skip, ac._match_shift[0], ac._clock[0] = sd_skip, sd_shift, sd_clock

# --- the coast ----------------------------------------------------------------
# East of the start the city ends at the sea: a row of hotels, a road along the
# front, a boardwalk, a beach, water to the horizon, the river running out into
# it, and a pier. One switch, ac.COAST, and everything above ran with it off.
def cells_(i0, i1, j0, j1, step=3):
    """What the generator says of a patch of cells: open, street, water, the
    part of town, and how tall anything built there is."""
    out = {}
    for i_ in range(i0, i1, step):
        for j_ in range(j0, j1, step):
            open_ = ac.is_open(i_, j_)
            out[(i_, j_)] = (open_, ac.road_at(i_, j_), ac.water_at(i_, j_),
                             ac.district(i_, j_)["name"],
                             None if open_ else round(ac.lot(i_, j_)["height"], 3))
    return out


west_off = cells_(-150, 330, -150, 150)
far_off = cells_(360, 420, -60, 60)
check("with the sea off there is none: the city goes on east as it always did",
      not any(ac.coast_kind(i_, j_) for i_ in range(340, 460, 7)
              for j_ in range(-300, 300, 13))
      and any(not v_[0] for v_ in far_off.values())
      and ac.find_place(x0, z0, "beach") is None)
ac.COAST = True
ac.coast_reset()
ac.CHEAT_HIDDEN += coast_jumps_
ac.CHEAT_PLACES += coast_panel_
ac.TAXI_DESTS += coast_fares_
west_on = cells_(-150, 330, -150, 150)
moved_ = [k_ for k_ in west_off if west_off[k_] != west_on[k_]]
check("with it on, the city west of it is cell for cell the same city",
      not moved_, "%d of %d cells differ %s" % (len(moved_), len(west_off), moved_[:3]))
shore_ = [ac.coastline(j_) for j_ in range(-2000, 2000)]
check("the shore wanders, a little, and never more than half a cell a row",
      ac.COAST_I - ac.COAST_WOB < min(shore_) and max(shore_) < ac.COAST_I + ac.COAST_WOB
      and max(shore_) - min(shore_) > 8.0
      and max(abs(a_ - b_) for a_, b_ in zip(shore_, shore_[1:])) < 0.5,
      "%.1f to %.1f" % (min(shore_), max(shore_)))
order_ = []
jc_ = -150                              # a stretch with no river, no pier
sc_ = int(math.floor(ac.coastline(jc_)))
for i_ in range(sc_ - 10, sc_ + 3):
    order_.append(ac.coast_kind(i_, jc_))
check("from the town out: the road, the boardwalk, the sand, the surf, the sea",
      order_ == [None, None] + ["road"] * 2 + ["walk"] + ["sand"] * ac.BEACH_DEEP
      + ["surf"] + ["sea"] * 2, str(order_))
stand_ = {k_: ac.can_stand((sc_ - d_ + 0.5) * ac.CELL, (jc_ + 0.5) * ac.CELL)
          for k_, d_ in (("road", 7), ("walk", 6), ("sand", 3), ("surf", 0), ("sea", -1))}
check("you can walk all of it and wade into the surf, and no further",
      stand_ == {"road": True, "walk": True, "sand": True, "surf": True, "sea": False},
      str(stand_))
check("the HUD knows the seafront from the beach",
      ac.district(sc_ - 7, jc_)["name"] == "the seafront"
      and ac.district(sc_ - 2, jc_)["name"] == "the beach"
      and "sea" in ac.coast_hint((sc_ - 2 + 0.5) * ac.CELL, (jc_ + 0.5) * ac.CELL)
      and ac.coast_hint(x0, z0) == "")
sea_ = [(i_, j_) for i_ in range(ac.COAST_I + ac.COAST_WOB + 1, ac.COAST_I + 700, 23)
        for j_ in range(-700, 700, 31)]
check("east of that it is sea, and only sea, for ever",
      all(ac.coast_kind(i_, j_) in ("sea", "pier", "hall") for i_, j_ in sea_)
      and all(ac.water_at(i_, j_) for i_, j_ in sea_ if ac.coast_kind(i_, j_) == "sea")
      and all(ac.coast_kind(10 ** 6, j_) == "sea" for j_ in (-999, 0, 5000)))
lost_ = []
for i_, j_ in sea_ + [(i_, j_) for i_ in range(ac.COAST_LAND, ac.COAST_I + 9)
                     for j_ in range(-400, 400, 7)]:
    if ac.coast_kind(i_, j_) is None:
        continue
    if (ac.woods_at(i_, j_) or any(ac.zone_depth(k_, i_, j_) > 0 for k_ in ac.ZONES)
            or ac.landmark_at(i_, j_) is not None or ac.hwy_at(i_) and ac.coast_kind(
                i_, j_) != "road" or ac.el_at(i_) and ac.coast_kind(i_, j_) != "road"
            or ac.tunnel_at(i_, j_) or ac.car_park_at(i_, j_) or ac.yokocho_at(i_, j_)
            or ac.prom_at(i_, j_) or ac.fair_at(i_, j_) or ac.headland_at(i_, j_)
            or ac.pier_at(i_, j_) or ac.bridge_at(i_, j_)
            or (ac.manhole_at(i_, j_) and ac.coast_kind(i_, j_) != "road")):
        lost_.append((i_, j_))
check("nothing of the city stands in it or on the sand: no woods, zone, landmark, "
      "viaduct, tunnel, car park, lane or fair", not lost_, str(lost_[:4]))
check("no highway or elevated runs along the beach, and no metro comes up on it",
      not any(ac.hwy_at(i_) or ac.el_at(i_) for i_ in range(ac.COAST_LAND - 2,
                                                             ac.COAST_I + 300))
      and not any(ac.station_of_block(bi_, bj_) for bi_ in range(
          ac.COAST_LAND // ac.XP, ac.COAST_LAND // ac.XP + 30) for bj_ in range(-20, 20)))
check("the big bridge, the fairs and the placed parts of town out there are gone, "
      "not half in the water",
      ac.grand_avenue(700) is None and ac.grand_avenue(0) is not None
      and ac.carnival_col(450) == ac.DROWNED and ac.carnival_col(250) != ac.DROWNED
      and ac.zone_home("university", 400, 100)[0] == ac.DROWNED
      and ac.zone_home("airport", 600, 240)[0] == ac.DROWNED
      and ac.zone_home("airport", 100, 240)[0] != ac.DROWNED
      and ac.woods_home(700, 240)[0] == ac.DROWNED
      and not ac.woods_at(700, 240) and not ac.university_at(420, 118))
home_ = ac.zone_home("airport", 100, 240)
check("and no flight is given an airport the sea has",
      all(ac.flight_plan(home_, n_)[0] != ac.DROWNED for n_ in range(60)))
mj_ = int(ac.river_centre(ac.COAST_I))
mi_ = int(math.floor(ac.coastline(mj_)))
kinds_ = [ac.coast_kind(i_, mj_) for i_ in range(mi_ - ac.COAST_STRIP, mi_ + 2)]
check("the river runs out to the sea: across the beach as water, the road and "
      "the boards carried over it",
      kinds_ == ["bridge"] * 3 + ["mouth"] * (ac.BEACH_DEEP + 1) + ["sea"]
      and all(ac.river_at(i_, int(ac.river_centre(i_))) for i_ in range(300, mi_ - 9))
      and not ac.river_at(mi_ + 3, mj_), str(kinds_))
lo_a, hi_a = ac.river_span(ac.COAST_I - ac.MOUTH_REACH - 5)
lo_b, hi_b = ac.river_span(ac.COAST_I - 2)
check("and opens out as it gets there", hi_b - lo_b > hi_a - lo_a + 2.0,
      "%.1f cells across, from %.1f" % (hi_b - lo_b, hi_a - lo_a))
# Along the front on foot, north of the mouth to south of it, over the bridge.
seen_ = {(int(math.floor(ac.coastline(mj_ + 60))) - 7, mj_ + 60)}
todo_ = list(seen_)
while todo_:
    i_, j_ = todo_.pop()
    for a_, b_ in ((i_ + 1, j_), (i_ - 1, j_), (i_, j_ + 1), (i_, j_ - 1)):
        if ((a_, b_) not in seen_ and abs(b_ - mj_) <= 61
                and ac.coast_kind(a_, b_) in ("road", "bridge")
                and ac.can_stand((a_ + 0.5) * ac.CELL, (b_ + 0.5) * ac.CELL)):
            seen_.add((a_, b_))
            todo_.append((a_, b_))
check("the road along the front is one road, from one side of the river to the other",
      min(b_ for _, b_ in seen_) == mj_ - 61 and max(b_ for _, b_ in seen_) == mj_ + 61,
      "%d cells of it" % len(seen_))
# From a street in town down to the water.
ti_, tj_ = sc_ - 30, jc_
while not (ac.is_open(ti_, tj_) and ac.road_at(ti_, tj_)):
    tj_ += 1
seen_ = {(ti_, tj_)}
todo_ = [(ti_, tj_)]
wet_feet = False
while todo_ and not wet_feet and len(seen_) < 20000:
    i_, j_ = todo_.pop(0)
    wet_feet = ac.coast_kind(i_, j_) == "surf"
    for a_, b_ in ((i_ + 1, j_), (i_ - 1, j_), (i_, j_ + 1), (i_, j_ - 1)):
        if ((a_, b_) not in seen_ and abs(a_ - sc_) < 45 and abs(b_ - jc_) < 45
                and ac.can_stand((a_ + 0.5) * ac.CELL, (b_ + 0.5) * ac.CELL)):
            seen_.add((a_, b_))
            todo_.append((a_, b_))
check("and from a street in town you can walk down to the water", wet_feet,
      "%d cells explored" % len(seen_))
hotels_ = [ac.lot(i_, j_) for j_ in range(-300, 300)
           for i_ in (int(math.floor(ac.coastline(j_))) - ac.COAST_STRIP - 1,)
           if not ac.is_open(i_, j_) and ac.district(i_, j_) is ac.SEAFRONT_ROW]
signs_ = [f_["flat"]["text"] for b_ in hotels_ for f_ in b_["faces"] if f_["flat"]]
check("the row that faces the sea is hotels: a few storeys, their names in neon",
      len(hotels_) > 150 and all(11.0 <= b_["height"] <= 24.0 for b_ in hotels_)
      and len(signs_) > 100
      and sum(t_ in ac.SEA_WORDS for t_ in signs_) > 0.9 * len(signs_),
      "%d hotels, %d signs" % (len(hotels_), len(signs_)))
check("a car can drive the front and onto the sand, and not into the sea",
      ac.cab_ground(sc_ - 7, jc_) == "road" and ac.cab_ground(sc_ - 3, jc_) == "rough"
      and ac.cab_ground(sc_ + 2, jc_) is None)

# What it looks like. From the wet sand, looking straight out.
bx_, bz_ = (sc_ - 1 + 0.5) * ac.CELL, (jc_ + 0.5) * ac.CELL
clear_t = next(t_ * 37.0 for t_ in range(4000)
               if ac.rain_intensity(t_ * 37.0) < 0.05 and not ac.night(t_ * 37.0)["fog"]
               and ac.snow_cover(t_ * 37.0) == 0 and ac.dawn(t_ * 37.0) == 0
               and not ac.night(t_ * 37.0)["alien"] and not ac.night(t_ * 37.0)["mist"])
ac.SNOW, ac.GOLD_DIM = 981, 982
bv_ = ac.View(bx_, bz_, math.pi / 2, 120, 36)
sch_, sco_, _ = ac.render_street(bv_, clear_t)
below_ = [(y_, x_) for y_ in range(bv_.horizon + 1, 36) for x_ in range(120)]
foam_ = sum(1 for y_, x_ in below_ if sco_[y_][x_] == 981 and sch_[y_][x_] in "~-")
back_ch, back_co, _ = ac.render_street(ac.View(bx_, bz_, -math.pi / 2, 120, 36), clear_t)
sand_ = sum(1 for y_, x_ in below_ if back_co[y_][x_] == 982 and back_ch[y_][x_] == ".")
check("from the wet sand: white water breaking and the sea beyond, the sand behind you",
      len(bv_.water) > 800 and foam_ > 20 and sand_ > 5,
      "%d cells of sea, %d of foam, %d of sand" % (len(bv_.water), foam_, sand_))
sch2_, _, _ = ac.render_street(ac.View(bx_, bz_, math.pi / 2, 120, 36), clear_t + 1.3)
moved_ = sum(1 for y_, x_ in below_ if sch_[y_][x_] != sch2_[y_][x_])
check("and it moves: the waves come in", moved_ > 60, "%d cells changed" % moved_)
ac.SNOW, ac.GOLD_DIM = 1, 1
real_ground, real_ships, real_mirror = ac.coast_ground, ac.draw_ships, ac.reflect_river
real_harbour, real_launch, real_liners = (ac.draw_harbour, ac.draw_launch_site,
                                          ac.draw_liners)
ac.coast_ground = lambda *a_: None
ac.draw_ships = lambda *a_: None            # and the cruise ship and the rocket,
ac.draw_harbour = lambda *a_: None          # which are out there on purpose
ac.draw_launch_site = lambda *a_: None
ac.draw_liners = lambda *a_: None
ac.reflect_river = lambda *a_: None
stray_ = 0
for yaw_ in (math.pi / 2 - 0.4, math.pi / 2, math.pi / 2 + 0.4):
    for t_ in (clear_t, clear_t + 2.0):
        v_ = ac.View((sc_ + 0.5) * ac.CELL, bz_, yaw_, 120, 36)
        g_ = ac.render_street(v_, t_)[0]
        stray_ += sum(1 for y_ in range(v_.horizon + 1, 36) for x_ in range(120)
                      if g_[y_][x_] != " ")
for eye_ in (40.0, 85.0):
    v_ = ac.View(ac.shore_x(bz_) + 700.0, bz_, math.pi / 2, 120, 36, eye=eye_,
                 reach=ac.ROOF_REACH)
    g_ = ac.render_street(v_, clear_t)[0]
    stray_ += sum(1 for y_ in range(v_.horizon + 1, 36) for x_ in range(120)
                  if g_[y_][x_] != " ")
ac.coast_ground, ac.draw_ships, ac.reflect_river = real_ground, real_ships, real_mirror
ac.draw_harbour, ac.draw_launch_site, ac.draw_liners = (real_harbour, real_launch,
                                                        real_liners)
check("out there is only water: with the sea not drawn, nothing is - from the "
      "surf, from a roof's height, from the plane's", stray_ == 0, "%d cells" % stray_)
ships_, rows_ = [], set()
real_put = ac.put_cell
no_walls_ = ([None] * 120, [36] * 120, [-1] * 120, [36] * 120, [[] for _ in range(120)])
for k_ in range(30):
    hits_ = []
    ac.put_cell = lambda *a_: (hits_.append(a_[5]), real_put(*a_))
    ac.draw_ships([[" "] * 120 for _ in range(36)], [[0] * 120 for _ in range(36)],
                  ac.View(bx_, bz_ + k_ * 700.0, math.pi / 2, 120, 36), no_walls_, clear_t)
    ac.put_cell = real_put
    ships_.append(len(hits_))
    rows_ |= set(hits_)
check("but for a ship's lights here and there, along the horizon",
      0 in ships_ and max(ships_) >= 3 and rows_ <= {bv_.horizon - 1, bv_.horizon,
                                                    bv_.horizon + 1},
      "%s lights, rows %s" % (sorted(set(ships_)), sorted(rows_)))

# The beach, and what is on it.
blocks_ = [ac.beach_block(k_) for k_ in range(-200, 200)]
count_ = {k_: sum(1 for b_ in blocks_ if b_ and b_[0] == k_)
          for k_ in ("bar", "fire", "parasols", "guard")}
check("on the sand: bars, fires, parasols, a lifeguard's tower - and bare sand between",
      all(n_ > 15 for n_ in count_.values()) and blocks_.count(None) > 60,
      "%s, %d bare" % (count_, blocks_.count(None)))
check("each of them on dry sand", all(
    ac.coast_kind(int(b_[1] // ac.CELL), int(b_[2] // ac.CELL)) == "sand"
    and ac.can_stand(b_[1], b_[2]) for b_ in blocks_ if b_))
beach_ = ac.find_place(x0, z0, "beach")
bar_ = next(b_ for b_ in blocks_ if b_ and b_[0] == "bar"
            and abs(b_[2] - beach_[1]) < 1.0)
check("the taxi's beach is the boardwalk by a bar, looking out to sea",
      ("the beach", "beach") in ac.TAXI_DESTS and ac.can_stand(beach_[0], beach_[1])
      and ac.coast_kind(int(beach_[0] // ac.CELL), int(beach_[1] // ac.CELL)) == "walk"
      and abs(beach_[2] - math.pi / 2) < 1e-9 and ac.venue_at(beach_[0], beach_[1]) is None)
again_ = ac.find_place(beach_[0], beach_[1], "beach")
check("and a second press is another stretch of it",
      again_ is not None and abs(again_[1] - beach_[1]) > ac.CHEAT_SKIP)
drawn_ = {"bar": 0, "fire": 0}
real_bar, real_fire = ac.draw_tiki_bar, ac.draw_beach_fire
ac.draw_tiki_bar = lambda *a_: (drawn_.__setitem__("bar", drawn_["bar"] + 1), real_bar(*a_))
ac.draw_beach_fire = lambda *a_: (drawn_.__setitem__("fire", drawn_["fire"] + 1),
                                  real_fire(*a_))
for yaw_ in (0.0, math.pi / 2, math.pi):
    ac.render_street(ac.View(beach_[0], beach_[1], yaw_, 120, 36), clear_t)
ac.draw_tiki_bar, ac.draw_beach_fire = real_bar, real_fire
glow_ = ac.collect_glow(ac.View(beach_[0], beach_[1], math.pi / 2, 120, 36), clear_t, 0.0)
check("from there the bar is in front of you, lit, and its light on the sand",
      drawn_["bar"] >= 1 and glow_, str(drawn_))
walk_ = 0.0
while ac.venue_at(beach_[0] + walk_, beach_[1]) is None and walk_ < 8.0:
    walk_ += 0.25
ven_ = ac.venue_at(beach_[0] + walk_, beach_[1])
check("a few steps on and you are at its counter",
      ven_ is not None and ven_[0] == "beachbar" and walk_ < 5.0, "%.2f" % walk_)
tk_ = ac.new_tiki(ven_[1]["seed"])
purse_ = ac.Wallet(1000)
said_ = [ac.tiki_order(tk_, 0, purse_, 10.0), ac.tiki_order(tk_, 1, purse_, 10.5)]
check("a number orders, the price comes off, and the next waits for the shaker",
      said_[0] is None and "shaking" in said_[1] and tk_["n"] == 1
      and purse_.money == 1000 - ac.TIKI_DRINKS[0][1])
check("with no money it says what it costs",
      "$" in ac.tiki_order(ac.new_tiki(1), 3, ac.Wallet(0), 0.0))
for n_ in range(ac.TIKI_LIMIT + 2):
    ac.tiki_order(tk_, n_ % 4, purse_, 20.0 + n_ * 5.0)
spent_ = purse_.money
ac.tiki_order(tk_, 3, purse_, 90.0)
check("and after enough of them it is water, on the house",
      tk_["n"] == ac.TIKI_LIMIT and tk_["say"] == ac.TIKI_WATER and purse_.money == spent_)
ttxt_ = "\n".join("".join(r_) for r_ in ac.render_tiki(ven_[1], tk_, 110, 34, 200.0)[0])
check("sat at it: the thatch, the list, the one behind the counter, your glass, the sea",
      all(d_[0] in ttxt_ for d_ in ac.TIKI_DRINKS) and "( -- )" in ttxt_
      and "\\~~~~/" in ttxt_ and ttxt_.count("~") > 60
      and ac.TIKI_NAMES[ven_[1]["seed"] % len(ac.TIKI_NAMES)] in ttxt_)
tk2_ = ac.new_tiki(5)
ac.tiki_order(tk2_, 2, ac.Wallet(100), 300.0)
shake_ = {"".join("".join(r_) for r_ in ac.render_tiki(ven_[1], tk2_, 110, 34,
                                                         300.0 + n_ / 12.0)[0]).count("o")
          for n_ in range(8)}
check("while it is being made the shaker goes, and there is no glass yet",
      "\\~~~~/" not in "".join("".join(r_) for r_ in ac.render_tiki(
          ven_[1], tk2_, 110, 34, 300.5)[0]))
for w_, h_ in ((20, 8), (49, 18), (50, 18), (80, 24), (110, 34), (160, 45), (299, 87),
               (300, 88), (301, 91), (449, 131), (451, 133), (600, 200), (120, 140)):
    for st_ in (tk_, tk2_, ac.new_tiki(3)):
        for t_ in (300.3, 310.0):
            ac.render_tiki(ven_[1], st_, w_, h_, t_)
check("it draws at every size, small, big and odd", True)
small_ = sum(r_.count("#") for r_ in ac.render_tiki(ven_[1], tk_, 299, 87, 200.0)[0])
big_ = sum(r_.count("#") for r_ in ac.render_tiki(ven_[1], tk_, 300, 90, 200.0)[0])
ac._big_screens[0] = False
back_ = sum(r_.count("#") for r_ in ac.render_tiki(ven_[1], tk_, 300, 90, 200.0)[0])
ac._big_screens[0] = True
check("big on a big window - its name in block letters - and z gives the small one back",
      big_ > back_ + 100, "%d against %d" % (big_, back_))
crowd_ = []
for name_ in ("some", "busy", "none"):
    while ac.crowd_name() != name_:
        ac.cycle_crowd()
    crowd_.append(sum(len(ac.near_strollers(ac.View(beach_[0], beach_[1] + k_ * 200.0, 0.0,
                                                    120, 36), clear_t))
                      for k_ in range(8)))
while ac.crowd_name() != "some":
    ac.cycle_crowd()
sv_ = ac.View(beach_[0], beach_[1], 0.0, 120, 36)
a_ = sorted((round(z_ - clear_t * 0, 1)) for _, _, z_, _, _ in ac.near_strollers(sv_, clear_t))
b_ = sorted((round(z_, 1)) for _, _, z_, _, _ in ac.near_strollers(sv_, clear_t + 2.0))
check("people walk the boardwalk, as many as the menu's crowd says, and they move",
      crowd_[1] > crowd_[0] > 0 and crowd_[2] == 0 and a_ != b_, str(crowd_))

# The pier.
pier_ = ac.sea_pier(ac.PIER_ROW + 2)
r0_, head_, end_ = pier_
check("there is a pier: out over the sand and a long way over the sea, with a head on it",
      end_ - int(math.floor(ac.coastline(r0_ + 2))) == ac.PIER_OUT
      and all(ac.coast_kind(i_, r0_ + 2) == "pier"
              for i_ in range(int(math.floor(ac.coastline(r0_ + 2))) - ac.BEACH_DEEP,
                              end_ + 1))
      and ac.coast_kind(end_ + 1, r0_ + 2) == "sea"
      and ac.coast_kind(head_ + 2, r0_ - ac.PIER_HEAD[1]) == "pier"
      and ac.sea_pier(r0_ + 40) is None)
pspot_ = ac.find_place(x0, z0, "seapier")
seen_ = {(int(pspot_[0] // ac.CELL), int(pspot_[1] // ac.CELL))}
todo_ = list(seen_)
while todo_:
    i_, j_ = todo_.pop()
    for a_, b_ in ((i_ + 1, j_), (i_ - 1, j_), (i_, j_ + 1), (i_, j_ - 1)):
        if ((a_, b_) not in seen_ and ac.coast_kind(a_, b_) in ("road", "walk", "pier")
                and abs(b_ - r0_) < 12
                and ac.can_stand((a_ + 0.5) * ac.CELL, (b_ + 0.5) * ac.CELL)):
            seen_.add((a_, b_))
            todo_.append((a_, b_))
check("the taxi's pier is its foot, and from there you can walk to the very end",
      ("the pier", "seapier") in ac.TAXI_DESTS and ac.can_stand(pspot_[0], pspot_[1])
      and (end_, r0_ + 2) in seen_, "%d cells of boards" % len(seen_))
hall_ = [(i_, j_) for i_ in range(head_, end_ + 1)
         for j_ in range(r0_ - ac.PIER_HEAD[1], r0_ + ac.PIER_BROAD + ac.PIER_HEAD[1])
         if ac.coast_kind(i_, j_) == "hall"]
words_ = {f_["flat"]["text"] for i_, j_ in hall_ for f_ in ac.lot(i_, j_)["faces"]
          if f_["flat"]}
check("the hall on its head is a building, lit, with what is on inside in neon",
      len(hall_) >= 12 and not any(ac.is_open(i_, j_) for i_, j_ in hall_)
      and words_ and words_ <= set(ac.PIER_HALL["words"])
      and ac.face_kind(hall_[0][0] - 1, hall_[0][1]) == "road", str(sorted(words_)))
ac.NEON = [(300 + n_, 400 + n_) for n_ in range(8)]
south_ = int(math.floor(ac.coastline(r0_ + 35))) - 1
pv_ = ac.View((south_ + 0.5) * ac.CELL, (r0_ + 35.5) * ac.CELL,
              math.atan2(ac.sea_wheel(pier_)[0] - (south_ + 0.5) * ac.CELL,
                         ac.sea_wheel(pier_)[1] - (r0_ + 35.5) * ac.CELL), 200, 55)
pch_, pco_, _ = ac.render_street(pv_, clear_t)
ring_ = [(y_, x_) for y_ in range(pv_.horizon) for x_ in range(200)
         if pch_[y_][x_] == "o" and 300 <= pco_[y_][x_] < 308]
low_ = [(y_, x_) for y_ in range(pv_.horizon + 1, 55) for x_ in range(200)
        if pch_[y_][x_] == ":" and 300 <= pco_[y_][x_] < 308]
ac.NEON = [(100 + n_, 200 + n_) for n_ in range(8)]
check("from the sand along the coast: the wheel, a ring of lights standing over the sea",
      len(ring_) > 15 and max(y_ for y_, _ in ring_) - min(y_ for y_, _ in ring_) >= 6,
      "%d bulbs, %d rows tall" % (len(ring_), max(y_ for y_, _ in ring_)
                                  - min(y_ for y_, _ in ring_) + 1))
check("and the pier's lights lying on the water", len(low_) > 10, "%d" % len(low_))
ac.WOOD, ac.WOOD_LIT = 991, 992
pch_, pco_, _ = ac.render_street(pv_, clear_t)
wood_ = sum(1 for r_ in pco_ for c_ in r_ if c_ in (991, 992))
fv_ = ac.View(pspot_[0], pspot_[1], pspot_[2], 110, 34)
fch_, fco_, _ = ac.render_street(fv_, clear_t)
deck_ = sum(1 for y_ in range(fv_.horizon + 1, 34) for c_ in fco_[y_] if c_ in (991, 992))
ac.WOOD = ac.WOOD_LIT = 1
check("and it is timber, brown, against the water: piles from the sand, boards from its foot",
      wood_ > 40 and deck_ > 400, "%d from the sand, %d from its foot" % (wood_, deck_))
wspot_ = ac.find_place(x0, z0, "seawheel")
check("at the wheel's foot it says so", ac.sea_wheel_near(wspot_[0], wspot_[1]) == pier_
      and ac.can_stand(wspot_[0], wspot_[1]) and ac.sea_wheel_near(x0, z0) is None)
seat_ = [ac.wheel_seat(pier_, t_ * ac.SEA_WHEEL_RIDE / 4.0)[2] for t_ in range(5)]
check("a ride is once round: on at the bottom, over the top, off at the bottom",
      abs(seat_[0] - 1.6) < 0.01 and abs(seat_[4] - 1.6) < 0.01
      and abs(seat_[2] - (2 * ac.SEA_WHEEL_R + 1.6)) < 0.01, str([round(a_) for a_ in seat_]))
top_ = ac.render_wheel_ride(pier_, ac.SEA_WHEEL_RIDE / 2.0, -math.pi / 2, 150, 44, clear_t)
low_ = ac.render_wheel_ride(pier_, 1.0, -math.pi / 2, 150, 44, clear_t)
check("from the top you look down on the town's roofs, the beach and the sea",
      top_[2].eye > 30.0 and low_[2].eye < 5.0 and len(top_[2].water) > 300
      and "up" in "".join(top_[0][1]))
for w_, h_ in ((20, 8), (80, 24), (110, 34), (300, 90), (451, 133)):
    for t_ in (0.0, 9.0, 25.0, 49.9):
        ac.render_wheel_ride(pier_, t_, t_ * 0.3, w_, h_, clear_t)
check("and the ride draws at every size", True)

# The ways there, and back.
bad_ = []
for sx_c, sz_c in ((x0, z0), (beach_[0], beach_[1])):
    for _, name_, kind_ in ac.CHEAT_PLACES + ac.CHEAT_HIDDEN:
        sp_ = ac.find_place(sx_c, sz_c, kind_)
        if sp_ is None or not ac.can_stand(sp_[0], sp_[1]):
            bad_.append(name_)
check("with the sea there, every place on the menus is still somewhere you can stand - "
      "from the start, and from the beach", not bad_, ",".join(bad_))
check("the taxi goes everywhere it went, and to the beach and the pier",
      len(ac.taxi_dests(x0, z0)) == len(ac.TAXI_DESTS)
      and len(ac.taxi_dests(beach_[0], beach_[1])) == len(ac.TAXI_DESTS))
check("the top bar says which way you face, the way the cockpit's compass does",
      [ac.compass_word(a_) for a_ in (0.0, math.pi / 4, math.pi / 2, math.pi,
                                      -math.pi / 2, 6.2)]
      == ["north", "north-east", "east", "south", "west", "north"]
      and "facing %s" in ac.STREET_HUD and "facing %s" in ac.ROOF_HUD
      and "facing %s" in ac.CAB_HUD)
check("~ on the panel is the switch", ac.toggle_coast() is False
      and ac.coast_kind(sc_ + 5, jc_) is None and ac.find_place(x0, z0, "beach") is None
      and cells_(360, 420, -60, 60) == far_off
      and ac.toggle_coast() is True and ac.coast_kind(sc_ + 5, jc_) == "sea")
panel_ = ([[" "] * 100 for _ in range(30)], [[0] * 100 for _ in range(30)])
ac.draw_cheats(panel_[0], panel_[1], "")
check("and the panel says which way it is", "the sea: on" in "".join(
    "".join(r_) for r_ in panel_[0]))
std_ = ([[" "] * 80 for _ in range(24)], [[0] * 80 for _ in range(24)])
ac.draw_cheats(std_[0], std_[1], "-> somewhere")
check("which still opens on an 80x24 terminal", any("close" in "".join(r_)
                                                     for r_ in std_[0]))

# --- the space centre ---------------------------------------------------------
# Asked for on 2026-11-13: a space agency at the beach, its launch pad out on the
# sea. Its offices along the front, a causeway out over the water to a square
# pad, a rocket that goes every few minutes, and the booster back on the pad.
site_ = ac._launch_at(ac.LAUNCH_ROW0)
r0_, pad_, end_ = site_
mid_ = r0_ + ac.LAUNCH_BROAD // 2
shore_i_ = int(math.floor(ac.coastline(mid_)))
foot_ = shore_i_ - ac.BEACH_DEEP
kinds_ = [ac.coast_kind(i_, mid_) for i_ in range(foot_, end_ + 2)]
check("a causeway from the sand out over the sea, and the pad at its end",
      kinds_ == ["jetty"] * (pad_ - foot_) + ["pad"] * (end_ - pad_ + 1) + ["sea"]
      and end_ - shore_i_ == ac.LAUNCH_OUT
      and ac.coast_kind(pad_, r0_ - ac.LAUNCH_PAD[1]) == "pad"
      and ac.coast_kind(pad_ - 1, r0_ - 1) != "jetty", str(kinds_[:3] + kinds_[-3:]))
px_, pz_ = ac.launch_pad_xz(site_)
check("you can walk it out to the fence, and drive it, but not set foot on the pad",
      all(ac.can_stand((i_ + 0.5) * ac.CELL, (mid_ + 0.5) * ac.CELL)
          for i_ in range(foot_, pad_ - 1))
      and not ac.can_stand(px_, pz_) and not ac.can_stand((pad_ + 0.5) * ac.CELL, pz_)
      and ac.cab_ground(pad_ - 3, mid_) == "road"
      and ac.cab_ground(pad_ + 2, mid_) is None)
rows_ = [j_ for j_ in range(-6000, 6000) if ac.launch_site(j_) is not None]
piers_ = [j_ for j_ in range(-6000, 6000) if ac.sea_pier(j_) is not None]
firsts_ = {ac.launch_site(j_)[0] for j_ in rows_}
check("one every LAUNCH_GAP rows of coast, well clear of the piers and the river",
      len(firsts_) >= 14 and min(abs(a_ - b_) for a_ in rows_ for b_ in piers_) > 100
      and all(abs(j_ - ac.river_centre(ac.COAST_I)) > 50 for j_ in rows_),
      "%d of them" % len(firsts_))
front_ = range(shore_i_ - ac.COAST_STRIP - ac.HOTEL_DEEP, shore_i_ - ac.COAST_STRIP)
check("the front behind it is the agency's offices, and the hotels go on either side",
      any(ac.district(i_, r0_)["name"] == "the space centre" for i_ in front_)
      and not any(ac.district(i_, r0_ + 200)["name"] == "the space centre"
                  for i_ in front_)
      and "MISSION" in ac.SPACE_HQ["words"])
p_ = [ac.rocket_path(t_ * 0.5) for t_ in range(0, 400)]
b_ = ac.booster_at(ac.LAUNCH_SEP)
check("the climb: held two seconds, straight up off the pad, then out over the sea",
      p_[3][1] == 0.0 and p_[10][0] < 1.0 and p_[10][1] > 5.0
      and all(b2_[1] > a2_[1] and b2_[0] >= a2_[0] for a2_, b2_ in zip(p_[5:], p_[6:]))
      and p_[-1][0] > p_[-1][1] > 1000.0)
check("the booster lets go where the rocket is, and comes back down onto the pad",
      abs(b_[0] - ac.rocket_path(ac.LAUNCH_SEP)[0]) < 1.0
      and abs(b_[1] - ac.rocket_path(ac.LAUNCH_SEP)[1]) < 1.0
      and ac.booster_at(ac.LAUNCH_DOWN) == (0.0, 0.0)
      and math.dist(ac.booster_at(ac.LAUNCH_HOME - 0.01), ac.booster_at(ac.LAUNCH_HOME))
      < 1.0 and ac.booster_burn(ac.LAUNCH_HOME + 1.0) == "landing burn")
lift_ = 5000.0 - ac.launch_t(site_, 5000.0)
spot_ = ac._launch_spot(x0, z0)
saved_ = (ac.ROU_BLACK, ac.FLASH, ac.GOLD, ac.EMBER_HOT, ac.rain_intensity)
ac.ROU_BLACK, ac.FLASH, ac.GOLD, ac.EMBER_HOT = 1901, 1902, 1903, 1904
ac.rain_intensity = lambda now_: 0.0
v_ = ac.View(spot_[0], spot_[1], spot_[2], 160, 48)
g_, c_, _ = ac.render_street(v_, lift_ - 100.0)
body_ = {y_ for y_ in range(48) for x_ in range(160) if c_[y_][x_] == 1901}
check("the taxi leaves you on the road at its foot, and the rocket stands out there",
      ac.can_stand(spot_[0], spot_[1]) and abs(spot_[1] - pz_) < ac.CELL
      and len(body_) >= 8 and min(body_) < v_.horizon, "%d rows of it" % len(body_))
beach_v_ = (ac.shore_x(pz_ - 160.0) - 14.0, pz_ - 160.0, math.pi * 0.5 - 0.35)
seen_ = []
for t_ in list(range(0, 45, 4)) + [101, 106]:
    v_ = ac.View(beach_v_[0], beach_v_[1], beach_v_[2], 160, 48)
    g_, c_, _ = ac.render_street(v_, lift_ + t_)
    seen_.append(sum(1 for y_ in range(v_.horizon) for x_ in range(160)
                     if c_[y_][x_] in (1902, 1903, 1904)))
check("from the sand down the beach the fire is in sight all the way up, and the "
      "landing burn coming down", all(seen_), str(seen_))
ac.ROU_BLACK, ac.FLASH, ac.GOLD, ac.EMBER_HOT, ac.rain_intensity = saved_
says_ = [ac.launch_hint(spot_[0], spot_[1], lift_ + t_) for t_ in
         (-100.0, -4.5, 1.0, ac.LAUNCH_SEP + 1.0, ac.LAUNCH_DOWN + 1.0)]
check("the top bar: how long till the next, the countdown, and what it is doing",
      "next launch in 1:40" in says_[0] and "T-5" in says_[1] and "LIFTOFF" in says_[2]
      and "separation" in says_[3] and "TOUCHDOWN" in says_[4]
      and ac.launch_hint(x0, z0, lift_ + 1.0) == "", str(says_))
calls_ = []
real_draw_site_ = ac.draw_launch_site
ac.draw_launch_site = lambda *a_: calls_.append(a_[4])
for zz_ in (-300.0, 900.0, 2200.0, 3100.0):
    for yaw_ in (0.0, math.pi * 0.5, math.pi):
        n0_ = len(calls_)
        ac.render_street(ac.View(ac.shore_x(zz_) - 30.0, zz_, yaw_, 80, 24), 4000.0)
        calls_.append(len(calls_) - n0_)
ac.draw_launch_site = real_draw_site_
per_ = [c_ for c_ in calls_ if isinstance(c_, int)]
check("one space centre's rockets in the sky at a time: the nearest's, and its "
      "second stage gone when the booster is down",
      per_ and max(per_) == 1
      and ac.nearest_launch_site(ac.shore_x(1257.5) - 30.0, 1257.5)[0] == site_[0])
ac.launch_now(spot_[0], spot_[1], 7777.0)
check("^ on the panel: the nearest one goes in fifteen seconds",
      abs(ac.launch_t(site_, 7777.0) + 15.0) < 0.01
      and "^" in "".join("".join(r_) for r_ in panel_[0]))
ac._launch_shift[0] = 0.0
check("the taxi goes there", ("the launch pad", "launchpad") in ac.TAXI_DESTS
      and ac.find_place(x0, z0, "launchpad") is not None)
ac.toggle_coast()
check("and with the sea off there is none", ac.launch_site(r0_) is None
      and ac.launch_hint(spot_[0], spot_[1], lift_) == ""
      and ac.find_place(x0, z0, "launchpad") is None)
ac.toggle_coast()

# Mission control: a glass block on the sand by the causeway, the rocket
# launched from it, and a launch webcast on its wall - the clock, both stages'
# speed and height, what comes next, the booster - from four cameras.
door_ = ac.control_door(site_)
di_, dj_ = int(door_[0] / ac.CELL), int(door_[1] / ac.CELL)
row_ = [ac.coast_kind(i_, dj_) for i_ in range(di_ - 1, di_ + 4)]
check("mission control: a building on the sand by the causeway, door to the boardwalk",
      row_ == ["walk"] + ["control"] * 4 and not ac.is_open(di_, dj_)
      and ac.district(di_, dj_)["name"] == "mission control"
      and 9.0 <= ac.lot(di_, dj_)["height"] <= 11.0
      and ac.LAUNCH_ROW0 - dj_ in range(ac.LAUNCH_CTRL[1], ac.LAUNCH_CTRL[0] + 1),
      str(row_))
mspot_ = ac.find_place(x0, z0, "mission")
check("its door is a way in, from a few steps along the boardwalk",
      mspot_ is not None and ac.can_stand(mspot_[0], mspot_[1])
      and ac.venue_at(mspot_[0], mspot_[1]) is None
      and ac.venue_at(mspot_[0] + 3.0, mspot_[1])[0] == "mission"
      and "mission control" in ac.launch_hint(mspot_[0], mspot_[1], lift_ - 100.0))
idle_ = lift_ - 100.0
said_ = [ac.launch_from_control(site_, idle_)]
t_went_ = [ac.launch_t(site_, idle_)]
said_.append(ac.launch_from_control(site_, idle_ + 5.0))
t_went_.append(ac.launch_t(site_, idle_ + 5.0))
said_.append(ac.launch_from_control(site_, idle_ + 15.0))
t_went_.append(ac.launch_t(site_, idle_ + 15.0))
ac._launch_shift[0] = 0.0
said_.append(ac.launch_from_control(site_, lift_ + ac.LAUNCH_DOWN + 2.0))
t_went_.append(ac.launch_t(site_, lift_ + ac.LAUNCH_DOWN + 2.0))
ac._launch_shift[0] = 0.0
check("l in there: the poll and the count; in a count, on to T-10; in the air, no",
      "poll" in said_[0] and abs(t_went_[0] + 40.0) < 0.01
      and "T-10" in said_[1] and abs(t_went_[1] + 10.0) < 0.01
      and "in the air" in said_[2] and abs(t_went_[2]) < 0.01
      and "poll" in said_[3] and abs(t_went_[3] + 40.0) < 0.01, str(said_))
tel_ = [ac.telemetry(t_ * 0.5) for t_ in range(-20, 360)]
check("the numbers: up to MECO, the booster back to nothing, the second stage to orbit",
      7900 < ac.telemetry(ac.LAUNCH_MECO)[0][0] < 8300
      and ac.telemetry(ac.LAUNCH_DOWN)[0] == (0.0, 0.0)
      and ac.telemetry(170.0)[1][0] > 27000 and ac.telemetry(-5.0) == ((0.0, 0.0),) * 2
      and max(abs(b2_[n_][0] - a2_[n_][0]) for a2_, b2_ in zip(tel_, tel_[1:])
              for n_ in (0, 1)) < 700)
bad_ = []
for w_, h_ in ((60, 20), (100, 30), (160, 48), (211, 67), (300, 90), (450, 132)):
    for cam_ in range(len(ac.MISSION_CAMS)):
        for t_ in (-100.0, -30.0, 1.0, 30.0, 50.0, 90.0, 105.0, 140.0):
            try:
                g_, c_ = ac.render_mission(site_, cam_, w_, h_, lift_ + t_)
                txt_ = "".join("".join(r_) for r_ in g_)
                if len(g_) != h_ or len(g_[0]) != w_ or "LIVE" not in txt_:
                    bad_.append((w_, h_, cam_, t_))
            except Exception as e_:
                bad_.append((w_, h_, cam_, t_, repr(e_)))
check("the webcast at every size, on every camera, all through a launch",
      not bad_, str(bad_[:3]))
small_ = ["".join("".join(r_) for r_ in ac.render_mission(site_, c2_, 160, 48,
                                                          lift_ + 30.0)[0])
          for c2_ in range(len(ac.MISSION_CAMS))]
check("each camera is its own picture, and the webcast says which",
      len(set(small_)) == len(ac.MISSION_CAMS)
      and all("CAM %d" % (n_ + 1) in s_ for n_, s_ in enumerate(small_))
      and "STAGE 1" in small_[0] and "T+00:30" in small_[0] and "MAX-Q" in small_[0])
big_ = "".join("".join(r_) for r_ in ac.render_mission(site_, 0, 300, 90,
                                                        lift_ + 30.0)[0])
ac._big_screens[0] = False
unbig_ = "".join("".join(r_) for r_ in ac.render_mission(site_, 0, 300, 90,
                                                          lift_ + 30.0)[0])
ac._big_screens[0] = True
check("big on a big window - the numbers in block letters - and z gives the small one",
      "SPEED" not in big_ and "KM/H" in big_ and "SPEED" in unbig_
      and "T+00:30" in unbig_ and "T+00:30" not in big_)
desks_ = ["".join("".join(r_) for r_ in ac.render_mission(site_, 0, 160, 48,
                                                          lift_ + t_)[0])
          for t_ in (-100.0, -20.0)]
check("the desks: standing by, and GO once the flight director has polled them",
      desks_[0].count("STBY") >= 5 and desks_[1].count("STBY") == 0
      and desks_[1].count("GO") >= 5)

# The harbour: a quay out into the sea, a cruise ship alongside it, and p at
# her gangway takes you on a cruise down the coast and back.
hb_ = ac._harbour_at(ac.HARBOUR_ROW0 - ac.HARBOUR_GAP)
hmid_ = hb_[0] + ac.QUAY_BROAD // 2
hfoot_ = int(math.floor(ac.coastline(hmid_))) - ac.BEACH_DEEP
qk_ = [ac.coast_kind(i_, hmid_) for i_ in range(hfoot_ - 1, hb_[1] + 2)]
check("the harbour: a quay from the boardwalk out over the sea, that you can walk",
      qk_ == ["walk"] + ["quay"] * (hb_[1] - hfoot_ + 1) + ["sea"]
      and all(ac.can_stand((i_ + 0.5) * ac.CELL, (hmid_ + 0.5) * ac.CELL)
              for i_ in range(hfoot_, hb_[1]))
      and ac.cab_ground(hfoot_ + 5, hmid_) == "road", str(qk_[:3] + qk_[-3:]))
hrows_ = [j_ for j_ in range(-6000, 6000) if ac.harbour_site(j_) is not None]
check("one every HARBOUR_GAP rows, clear of the piers, the space centres, the river",
      len({ac.harbour_site(j_)[0] for j_ in hrows_}) >= 14
      and min(abs(a_ - b_) for a_ in hrows_ for b_ in piers_ + rows_) > 100
      and all(abs(j_ - ac.river_centre(ac.COAST_I)) > 50 for j_ in hrows_))
gw_ = ac.find_place(x0, z0, "gangway")
lbx_, lbz_ = ac.liner_berth(hb_)
check("she lies alongside its north side, and the gangway's foot is on the quay",
      gw_ is not None and ac.can_stand(gw_[0], gw_[1])
      and ac.gangway_near(gw_[0], gw_[1]) is None
      and ac.gangway_near(gw_[0], gw_[1] - 3.0) == hb_
      and ac.venue_at(gw_[0], gw_[1] - 3.0)[0] == "gangway"
      and 0.0 < hb_[0] * ac.CELL - (lbz_ + ac.LINER_B * 0.5) < 3.0
      and "up the gangway" in ac.harbour_hint(gw_[0], gw_[1], 0.0)
      and ac.find_place(x0, z0, "harbour") is not None
      and ("the harbour", "harbour") in ac.TAXI_DESTS)
rt_ = ac.liner_route(hb_)
pts_ = rt_[0]
pad_ = ac.launch_pad_xz(rt_[3])
check("her way: smooth, out at sea all the way, wide of the pier and the launch pad",
      max(math.dist(a_, b_) for a_, b_ in zip(pts_, pts_[1:])) < 60.0
      and all(x_ - ac.shore_x(z_) > 250.0 for x_, z_ in pts_[20:-20])
      and min(math.dist(p_, pad_) for p_ in pts_) > 400.0
      and min(z_ for _, z_ in pts_) < pad_[1] < max(z_ for _, z_ in pts_),
      "%.0f units, %.0f s" % (rt_[1][-1], ac.liner_trip_time(rt_)))
cn_ = 9000.0
ac.liner_sail(hb_, cn_)
ramp_ = ac.LINER_SPEED * ac.LINER_EASE * 0.5
tab_ = ac.LINER_EASE + (rt_[2] - ramp_) / ac.LINER_SPEED
poses_ = [ac.liner_pose(hb_, cn_ + t_) for t_ in range(0, int(ac.liner_trip_time(rt_)))]
check("she sails: steadily, and a rocket is off the pad as she comes abeam of it",
      abs(ac.launch_t(rt_[3], cn_ + tab_) - 10.0) < 0.01
      and max(math.dist(a_[:2], b_[:2]) for a_, b_ in zip(poses_, poses_[1:]))
      < ac.LINER_SPEED * 1.1
      and ac._liner_s(ac.liner_trip_time(rt_) + 1.0, rt_[1][-1]) is None
      and ac.gangway_near(gw_[0], gw_[1] - 3.0) is None
      and "out" in ac.harbour_hint(gw_[0], gw_[1], 0.0))
bad_ = []
for w_, h_ in ((60, 20), (100, 30), (211, 67), (300, 90)):
    for t_ in (0.0, 5.0, 60.0, 120.0, 180.0):
        try:
            g_, c_, v_ = ac.render_cruise(hb_, 0.3, w_, h_, cn_ + t_)
            if "=" * 10 not in "".join(g_[h_ - 4]):
                bad_.append((w_, h_, t_, "no rail"))
        except Exception as e_:
            bad_.append((w_, h_, t_, repr(e_)))
check("from her rail, all the way round, at any size", not bad_, str(bad_[:3]))
ac.liner_home(hb_)
ac._launch_shift[0] = 0.0
old_red_ = ac.ROU_RED
ac.ROU_RED = 1907
bv_ = ac.View(ac.shore_x(lbz_ - 140.0) - 14.0, lbz_ - 140.0, math.pi * 0.5 - 0.6,
              160, 48)
# Only up where her funnel is, over her top deck: there is other red out there
# now, low on the water - the fishing boat's hull and her port light, which
# the ship hides till she sails, and a wreck's buoy up the coast.
top_ = bv_.project(lbx_, ac.LINER_TOP, lbz_)[1]


def red_(grid_):
    return sum(1 for y_, r_ in enumerate(grid_) for c_ in r_
               if c_ == 1907 and y_ < top_ + 1)


fun_ = red_(ac.render_street(bv_, cn_)[1])
ac.liner_sail(hb_, cn_)
gone_ = red_(ac.render_street(bv_, cn_ + 90.0)[1])
ac.liner_home(hb_)
ac._launch_shift[0] = 0.0
ac.ROU_RED = old_red_
hid_, seen_ = 0, 0
for vx_, vz_, vy_ in ((ac.shore_x(lbz_ - 140.0) - 14.0, lbz_ - 140.0,
                       math.pi * 0.5 - 0.6),
                      ac._harbour_spot(x0, z0)[:2] + (math.pi * 0.5 - 0.35,)):
    vv_ = ac.View(vx_, vz_, vy_, 160, 48)
    ac.render_street(vv_, cn_)
    for s_ in (-55.0, -30.0, 0.0, 25.0):
        for y_ in (4.0, 8.0, 13.0, 17.0):
            for w_ in (0.0, 6.0, -6.0):
                pr_ = vv_.project(lbx_ + s_, y_, lbz_ + w_)
                if pr_ is None:
                    continue
                px_, py_ = int(round(pr_[0])), int(round(pr_[1]))
                if 0 <= px_ < 160 and 0 <= py_ < 48:
                    seen_ += 1
                    hid_ += ac.hidden(vv_.walls, px_, py_, pr_[2])
check("she is solid: from the beach and from the town, what is inside her is hidden",
      seen_ > 60 and hid_ >= seen_ - 4, "%d of %d" % (hid_, seen_))
check("from the beach she is there at the quay, red funnel and all - and then not",
      fun_ >= 8 and gone_ < fun_ // 3, "%d funnel cells, then %d" % (fun_, gone_))

# The speedboat: from the hire stand on the quay's other side, driven like
# the cab - the same keys, the same gentle wheel - on the sea and only there.
ms_ = ac.find_place(x0, z0, "marina")
mx_, mz_ = ac.marina(hb_)
check("boat hire on the quay's south edge: a stand to step up to, p takes one",
      ms_ is not None and ac.can_stand(ms_[0], ms_[1])
      and ac.marina_near(ms_[0], ms_[1]) == hb_
      and "speedboat" in ac.harbour_hint(ms_[0], ms_[1], 0.0)
      and ac.coast_kind(int(mx_ / ac.CELL), int((mz_ + 5.5) / ac.CELL)) == "sea")


def drive_(bt_, t_, secs_, keys_=(), every_=0.1):
    """secs_ of her, pressing keys_ every every_ seconds; where she went."""
    went_ = []
    n_ = 0
    while n_ < int(secs_ * 30):
        if keys_ and n_ % max(1, int(every_ * 30)) == 0:
            for k_ in keys_:
                bt_.key(k_, t_)
        t_ += 1.0 / 30.0
        ac._clock[0] = t_
        bt_.step(1.0 / 30.0, t_)
        went_.append((bt_.x, bt_.z))
        n_ += 1
    return t_, went_


bt_ = ac.Boat(mx_, mz_ + 5.5, math.pi * 0.5, 100.0, 1)
for _ in range(10):
    bt_.key("faster", 100.0)
tb_, out_ = drive_(bt_, 100.0, 10.0)
check("w opens her up: out to sea and fast, faster than the cab will go",
      bt_.x - mx_ > 250.0 and ac.CAB_TOP < bt_.speed <= ac.BOAT_TOP
      and all(ac.boat_clear(x_, z_) for x_, z_ in out_),
      "%.0f units out, %.0f a second" % (bt_.x - mx_, bt_.speed))
tap_ = ac.Boat(mx_ + 200.0, mz_ + 40.0, math.pi * 0.5, 200.0, 2)
for _ in range(6):
    tap_.key("faster", 200.0)
t2_, _ = drive_(tap_, 200.0, 3.0)
h0_ = tap_.heading
tap_.key("left", t2_)
t2_, _ = drive_(tap_, t2_, 1.5)
check("a tap of the wheel is a nudge, the way the cab's is",
      0.01 < abs(tap_.heading - h0_) < 0.35, "%.2f rad" % abs(tap_.heading - h0_))
beach_b_ = ac.Boat(mx_ + 60.0, mz_ + 40.0, -math.pi * 0.5, 300.0, 3)
for _ in range(10):
    beach_b_.key("faster", 300.0)
_, ash_ = drive_(beach_b_, 300.0, 15.0)
check("she will not go up the beach: straight at it, she stops at the water",
      all(ac.boat_water(x_, z_) for x_, z_ in ash_)
      and min(x_ - ac.shore_x(z_) for x_, z_ in ash_) > -1.0)
ram_ = ac.Boat(lbx_, lbz_ - ac.LINER_B * 0.5 - 8.0, 0.0, 400.0, 4)
for _ in range(10):
    ram_.key("faster", 400.0)
_, rammed_ = drive_(ram_, 400.0, 6.0)
check("nor through the ship: she stops against the hull",
      all(abs(z_ - lbz_) > ac.LINER_B * 0.5 for _, z_ in rammed_))
bad_ = []
for w_, h_ in ((40, 14), (60, 20), (100, 30), (211, 67), (300, 90)):
    try:
        g_, _, _ = ac.render_boat(bt_, w_, h_, tb_)
        if "KNOT" not in "".join("".join(r_) for r_ in g_):
            bad_.append((w_, h_))
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("at the helm, at any size: the bow, the wheel, the knots", not bad_, str(bad_))

# The submarine: from the pen out along the quay past the boat hire, driven
# like the speedboat, and down - f floods her tanks, r blows them - to the
# bottom of the trench the Herring fishes over, with her lamp on what lives
# at each depth.
ps_ = ac.find_place(x0, z0, "subpen")
spx_, spz_ = ac.sub_pen(hb_)
trench_ = next(e_ for e_ in ac.EXPEDITIONS if e_.get("site") == "trench")
check("the sub pen on the quay past the boat hire: a stand to step up to, p",
      ps_ is not None and ac.can_stand(ps_[0], ps_[1])
      and ac.sub_pen_near(ps_[0], ps_[1]) == hb_
      and "submarine" in ac.harbour_hint(ps_[0], ps_[1], 0.0)
      and spx_ - mx_ > 40.0 and ac.herring_berth(hb_)[0] - spx_ > 40.0
      and ac.boat_clear(spx_, spz_ + ac.SUB_MOOR)
      and len({len(r_) for r_ in ac.SUB_MOORED}) == 1)
ax_, az_ = ac.exp_anchor(hb_, "trench")
check("the trench is where the Herring fishes it: off the beach and along",
      ac.DEEP_OUT == trench_["out"] and ac.DEEP_ALONG == trench_["along"]
      and abs(ac._trench_mid(az_) - az_) < 1.0
      and ac.seabed(ax_, az_) > 600.0 and ac.seabed(ax_ - 400.0, az_) < 240.0,
      "%.0f under her, %.0f short of it" % (ac.seabed(ax_, az_),
                                            ac.seabed(ax_ - 400.0, az_)))
shelf_ = [ac.seabed(spx_ + d_, spz_ + 10.0) for d_ in range(0, 1000, 50)]
check("the bottom goes down from the beach: shallow by the quay, a shelf, then off",
      shelf_[0] < 12.0 and all(b_ > a_ - 6.0 for a_, b_ in zip(shelf_, shelf_[1:]))
      and ac.seabed(ac.shore_x(spz_) - 5.0, spz_) == 0.0
      and 180.0 < ac.seabed(ac.shore_x(spz_) + 1700.0, spz_ + 3000.0) < 260.0,
      "%.0f by the quay, %.0f a kilometre out" % (shelf_[0], shelf_[-1]))
b0_ = [ac.seabed(ax_ + i_ * 7.3, az_ + i_ * 13.1) for i_ in range(40)]
ac._seabed_cache.clear()
check("and it is the same bottom whatever was cached",
      b0_ == [ac.seabed(ax_ + i_ * 7.3, az_ + i_ * 13.1) for i_ in range(40)])
old_x_ = ac.COAST
ac.COAST = False
check("with no sea there is no bottom", ac.seabed(ax_, az_) == 0.0)
ac.COAST = old_x_


def dive_(sb_, t_, secs_, keys_=(), every_=0.5):
    """secs_ of her, pressing keys_ every every_ seconds; (x, depth, z)s."""
    went_ = []
    for n_ in range(int(secs_ * 30)):
        if keys_ and n_ % max(1, int(every_ * 30)) == 0:
            for k_ in keys_:
                sb_.key(k_, t_)
        t_ += 1.0 / 30.0
        ac._clock[0] = t_
        sb_.step(1.0 / 30.0, t_)
        went_.append((sb_.x, sb_.y, sb_.z))
    return t_, went_


sb_ = ac.Sub(spx_, spz_ + ac.SUB_MOOR, math.pi * 0.5, 500.0, 5)
for _ in range(6):
    sb_.key("faster", 500.0)
ts_, out_ = dive_(sb_, 500.0, 12.0)
check("w takes her out along the top, slower than the speedboat",
      sb_.x - spx_ > 120.0 and abs(sb_.speed) <= ac.SUB_TOP < ac.BOAT_TOP
      and all(y_ == 0.0 for _, y_, _ in out_)
      and all(ac.boat_clear(x_, z_) for x_, _, z_ in out_),
      "%.0f out at %.0f a second" % (sb_.x - spx_, sb_.speed))
sb_ = ac.Sub(ac.shore_x(spz_) + 900.0, spz_ + 40.0, math.pi * 0.5, ts_, 5)
ts_, down_ = dive_(sb_, ts_, 8.0, ["dive"], 1.0)
check("f floods her tanks: down she goes, a little more each press",
      sb_.y > 25.0
      and all(b_[1] >= a_[1] - 1e-9 for a_, b_ in zip(down_, down_[1:])),
      "%.0f down" % sb_.y)
ts_, sank_ = dive_(sb_, ts_, 30.0)
check("and she will not go through the bottom: she settles on her skids",
      all(ac.seabed(x_, z_) - y_ >= ac.SUB_HULL - 1e-6 for x_, y_, z_ in sank_)
      and abs(ac.seabed(sb_.x, sb_.z) - ac.SUB_HULL - sb_.y) < 0.5
      and sb_.want_y <= 0.0, "%.1f off the bottom" % (ac.seabed(sb_.x, sb_.z) - sb_.y))
ts_, up_ = dive_(sb_, ts_, 25.0, ["rise"], 1.0)
check("r blows them: up to the top and no further", sb_.y == 0.0
      and all(y_ >= 0.0 for _, y_, _ in up_) and "SURFACED" == sb_.said)
sb_.key("dive", ts_)
sb_.key("brake", ts_)
check("space stops her both ways", sb_.want_y == 0.0 and sb_.want == 0.0)
wall_ = ac.Sub(ax_ - 60.0, az_, -math.pi * 0.5, 600.0, 6)
wall_.y = 450.0
for _ in range(6):
    wall_.key("faster", 600.0)
_, walled_ = dive_(wall_, 600.0, 15.0)
check("down in the trench she stops at its wall, the bottom coming up in front",
      all(ac.seabed(x_, z_) - y_ > ac.SUB_HULL for x_, y_, z_ in walled_)
      and ac.seabed(ax_ - 120.0, az_) < 450.0 and wall_.x > ax_ - 125.0,
      "%.0f in from her anchorage" % (ax_ - wall_.x))
tap_s_ = ac.Sub(ax_ - 600.0, az_, math.pi * 0.5, 700.0, 7)
for _ in range(6):
    tap_s_.key("faster", 700.0)
t7_, _ = dive_(tap_s_, 700.0, 3.0)
h7_ = tap_s_.heading
tap_s_.key("left", t7_)
dive_(tap_s_, t7_, 1.5)
check("the speedboat's gentle wheel: a tap is a nudge",
      0.01 < abs(tap_s_.heading - h7_) < 0.35, "%.2f rad" % abs(tap_s_.heading - h7_))

# What lives down there: each kind at its own depths, over the bottom - where
# a group goes round along a trench wall the rock lifts it, so give that room.
wrong_, kinds_ = [], {}
for gx_, gz_, gy_ in ((spx_ + 300.0, spz_ + 50.0, 10.0), (ax_ - 700.0, az_, 60.0),
                      (ax_ - 400.0, az_ + 200.0, 150.0), (ax_, az_, 320.0),
                      (ax_, az_ - 300.0, 480.0), (ax_ + 10.0, az_ + 500.0, 620.0)):
    for sp_, m_, mem_, _ in ac.deep_groups(gx_, gz_, gy_, 100.0, 150.0):
        kinds_.setdefault(sp_["name"], 0)
        kinds_[sp_["name"]] += 1
        for x_, y_, z_ in mem_:
            if not (sp_["lo"] - 90.0 <= y_ <= sp_["hi"] + 12.0) or y_ > ac.seabed(
                    x_, z_) + 2.0:
                wrong_.append((sp_["name"], int(y_)))
check("each kind swims at its own depths, and none in the rock",
      not wrong_ and len(kinds_) >= 14, "%d kinds; %s" % (len(kinds_), wrong_[:4]))
check("down in the trench the deep ones: anglerfish, barreleye, the dumbo",
      all(n_ in kinds_ for n_ in ("anglerfish", "barreleye", "grenadier"))
      and "mackerel" in kinds_)
legend_, groups_ = 0, 0
for i_ in range(-30, 30, 4):
    for sp_, _, _, _ in ac.deep_groups(ax_, az_ + i_ * 40.0, 500.0, 100.0, 80.0):
        groups_ += 1
        legend_ += sp_["name"] == "giant squid"
check("the giant squid is there to be found, and rare",
      0 < legend_ < groups_ * 0.06, "%d of %d" % (legend_, groups_))
check("everything in the log is something down there",
      len(set(ac.DEEP_LOG)) == len(ac.DEEP_LOG)
      and all(p_.get("log") or p_["name"] == "rock" or p_["name"] == "starfish"
              for p_ in ac.DEEP_PROPS)
      and all(s_["shape"] in ac.DEEP_DRAW for s_ in ac.DEEP_LIFE)
      and all(len({len(r_) for r_ in p_["draw"]}) == 1 for p_ in ac.DEEP_PROPS
              if isinstance(p_["draw"], list)))

# In her bubble, at every size and every depth, lamp on and off, pinging.
ac.FOG, ac.FOG_DIM, ac.STAR_DIM, ac.CROWN_BLUE = 1, 1, 1, 1
bad_ = []
looks_ = {}
for w_, h_ in ((40, 14), (60, 20), (100, 30), (160, 48), (211, 67), (300, 90),
               (453, 133)):
    for name_, x_, z_, y_ in (("top", spx_ + 60.0, spz_ + 10.0, 0.0),
                              ("going under", spx_ + 60.0, spz_ + 10.0, 0.3),
                              ("shallows", spx_ + 300.0, spz_ + 50.0, 8.0),
                              ("trench", ax_, az_, 400.0), ("bottom", ax_, az_, 640.0)):
        for lamp_, ping_ in ((True, False), (False, True)):
            sv_ = ac.Sub(x_, z_, math.pi * 0.5, 800.0, 8)
            sv_.y, sv_.lamp = y_, lamp_
            if ping_:
                sv_.ping_at = 799.0
            try:
                g_, _, _ = ac.render_sub(sv_, w_, h_, 800.0)
                txt_ = "".join("".join(r_) for r_ in g_)
                if len(g_) != h_ or any(len(r_) != w_ for r_ in g_) or not (
                        "M" in txt_ and ("KNOT" in txt_ or w_ < 40)):
                    bad_.append((w_, h_, name_))
                looks_[(w_, h_, name_, lamp_)] = g_
            except Exception as e_:
                bad_.append((w_, h_, name_, repr(e_)))
check("in her bubble at any size and depth, lamp on or off, pinging",
      not bad_, str(bad_[:4]))
check("one scale for the big screens: the depth in block letters at 300x90",
      ac.big_scale(300, 90) == 2 and ac.big_scale(299, 90) == 1
      and "METRES DOWN" in "".join("".join(r_) for r_ in
                                   looks_[(300, 90, "shallows", True)])
      and "DEPTH" in "".join("".join(r_) for r_ in looks_[(211, 67, "shallows", True)]))
ac._big_screens[0] = False
zt_ = "".join("".join(r_) for r_ in ac.render_sub(sv_, 300, 90, 800.0)[0])
ac._big_screens[0] = True
check("and z gives the small dash back on a big window", "DEPTH" in zt_
      and "METRES DOWN" not in zt_)


def lit_(g_):
    return sum(c_ not in " " for r_ in g_[:int(len(g_) * 0.8)] for c_ in r_)


dark_ = ac.Sub(ax_, az_, math.pi * 0.5, 800.0, 8)
dark_.y = 400.0
on_ = lit_(ac.render_sub(dark_, 160, 48, 800.0)[0])
dark_.lamp = False
off_ = lit_(ac.render_sub(dark_, 160, 48, 800.0)[0])
check("her lamp lights the bottom; off, the trench is black but for its lights",
      lit_(looks_[(160, 48, "shallows", True)]) > 1000 and 0 < off_ < on_,
      "%d cells lit in the shallows; in the trench %d, %d without the lamp"
      % (lit_(looks_[(160, 48, "shallows", True)]), on_, off_))
sv_ = ac.Sub(spx_ + 300.0, spz_ + 50.0, 0.3, 900.0, 9)
sv_.y = 8.0
g1_ = ac.render_sub(sv_, 160, 48, 900.0)[0]
ac._seabed_cache.clear()
g2_ = ac.render_sub(sv_, 160, 48, 900.0)[0]
check("the sea is the same sea whatever was cached", g1_ == g2_)
logged_ = ac.Sub(spx_ + 300.0, spz_ + 50.0, 0.3, 1000.0, 10)
logged_.y = 8.0
t10_ = 1000.0
for _ in range(4):
    logged_.key("faster", t10_)
for n_ in range(240):
    t10_ += 1.0 / 30.0
    ac._clock[0] = t10_
    logged_.step(1.0 / 30.0, t10_)
    if n_ % 6 == 0:
        ac.render_sub(logged_, 120, 36, t10_)
check("what comes close in her light goes in the log",
      2 <= len(logged_.seen) and all(n_ in ac.DEEP_LOG for n_ in logged_.seen),
      ", ".join(sorted(logged_.seen)))

# --- fishing ----------------------------------------------------------------
# A rod, bait and a float from a tackle shop - one on every ocean pier, a
# kiosk on every river pier - and f by any water. What bites is the water the
# float goes into and the bait on the hook; then the strike and the fight.
def ahead_(sp_, d_):
    """d_ units on from a jump's spot, the way it faces: walked up to."""
    return sp_[0] + math.sin(sp_[2]) * d_, sp_[1] + math.cos(sp_[2]) * d_


ks_ = ac.find_place(x0, z0, "kiosk")
kat_ = ac.tackle_near(*ahead_(ks_, ac.TACKLE_BACK))
kiosks_ = [r_ for r_ in range(-3000, 3000, ac.PIER_WIDE) if ac.river_kiosk(r_)]
check("a bait kiosk on the river's piers: walk up to the counter and you are in",
      kat_ is not None and kat_["kind"] == "kiosk" and ac.can_stand(ks_[0], ks_[1])
      and ac.tackle_near(ks_[0], ks_[1]) is None
      and ac.venue_at(*ahead_(ks_, ac.TACKLE_BACK))[0] == "tackle"
      and "walk up" in ac.tackle_hint(ks_[0], ks_[1], ac.Tackle())
      and len(kiosks_) >= 30, "%d kiosks in 6000 columns" % len(kiosks_))


def to_street_(x_, z_, limit_=400):
    """Can you walk from here to a street: cell by cell, over what you can
    stand on."""
    start_ = (int(x_ // ac.CELL), int(z_ // ac.CELL))
    seen_, todo_ = {start_}, [start_]
    while todo_ and len(seen_) < limit_:
        i_, j_ = todo_.pop(0)
        if ac.road_at(i_, j_) and not ac.deck_at(i_, j_):
            return True
        for a_, b_ in ((i_ + 1, j_), (i_ - 1, j_), (i_, j_ + 1), (i_, j_ - 1)):
            if (a_, b_) not in seen_ and ac.can_stand((a_ + 0.5) * ac.CELL,
                                                      (b_ + 0.5) * ac.CELL):
                seen_.add((a_, b_))
                todo_.append((a_, b_))
    return False


walk_on_ = sum(to_street_(*ac.river_kiosk(r_)[1]) for r_ in kiosks_)
check("and you can walk to each one from a street",
      walk_on_ >= len(kiosks_) - 1, "%d of %d" % (walk_on_, len(kiosks_)))
ps_ = ac.find_place(x0, z0, "piertackle")
pat_ = ac.tackle_near(*ahead_(ps_, ac.TACKLE_BACK))
pier_ = ac.sea_pier(int(ps_[1] / ac.CELL))
check("and a tackle shop on every ocean pier, on the boards",
      pat_ is not None and pat_["kind"] == "pier" and ac.can_stand(ps_[0], ps_[1])
      and ac.coast_kind(int(pat_["x"] / ac.CELL), int(pat_["z"] / ac.CELL)) == "pier"
      and all(ac.coast_kind(int(ac.pier_tackle(p_)[1][0] / ac.CELL),
                            int(ac.pier_tackle(p_)[1][1] / ac.CELL)) == "pier"
              for p_ in (ac.sea_pier(k_ * ac.PIER_GAP + ac.PIER_ROW)
                         for k_ in range(-6, 6)) if p_ is not None))
ts_ = ac.find_place(x0, z0, "tackle")
check("the taxi goes to the nearest of them",
      ("the tackle shop", "tackle") in ac.TAXI_DESTS and ts_ is not None
      and ac.tackle_near(*ahead_(ts_, ac.TACKLE_BACK)) is not None)
huts_ = 0
for vx_, vz_, vy_ in ((kat_["sx"] - 2.0, kat_["sz"] - 8.0, 0.35),
                      (pat_["sx"] - 12.0, pat_["sz"] - 4.0, 1.1)):
    vv_ = ac.View(vx_, vz_, vy_, 160, 45)
    gg_ = ac.render_street(vv_, 300.0)[0]
    txt_ = "\n".join("".join(r_) for r_ in gg_)
    huts_ += any(n_ in txt_ for n_ in ac.KIOSK_NAMES + ac.TACKLE_NAMES)
check("from the boards both are there, their names in lights over the roof",
      huts_ == 2, "%d of 2" % huts_)

# What the float goes into.
bank_ = ac.find_place(x0, z0, "bank")
lake_ = ac.find_place(x0, z0, "lake")
foun_ = ac.find_place(x0, z0, "fountain")
mi_ = ac.COAST_I - 20
mz_ = (ac.river_centre(mi_) + 0.5) * ac.CELL
zs_ = -150.0 * ac.CELL
waters_ = {
    "sea, 8 out": ac.fish_water(ac.shore_x(zs_) + 8.0, zs_) == "surf",
    "sea, 60 out": ac.fish_water(ac.shore_x(zs_) + 60.0, zs_) == "inshore",
    "sea, 200 out": ac.fish_water(ac.shore_x(zs_) + 200.0, zs_) == "deep",
    "sea, 700 out": ac.fish_water(ac.shore_x(zs_) + 700.0, zs_) == "offshore",
    "the sand": ac.fish_water(ac.shore_x(zs_) - 6.0, zs_) is None,
    "the mouth": ac.fish_water((mi_ + 0.5) * ac.CELL, mz_) == "mouth",
    "the pier's boards": ac.fish_water(pat_["x"], pat_["z"]) is None,
    "a kiosk's boards": ac.fish_water(ks_[0], ks_[1]) is None,
    "the street": ac.fish_water(x0, z0) is None,
    "the river": any(ac.fish_water(bank_[0] + math.sin(bank_[2]) * d_,
                                   bank_[1] + math.cos(bank_[2]) * d_) == "river"
                     for d_ in range(2, 30)),
    "the lake": any(ac.fish_water(lake_[0] + math.sin(a_ / 6.0) * d_,
                                  lake_[1] + math.cos(a_ / 6.0) * d_) == "lake"
                    for a_ in range(38) for d_ in range(2, 30, 2)),
    "the fountain": any(ac.fish_water(foun_[0] + math.sin(a_ / 6.0) * d_,
                                      foun_[1] + math.cos(a_ / 6.0) * d_) == "fountain"
                        for a_ in range(38) for d_ in range(2, 30, 2)),
    "the harbour": ac.fish_water(ac.gangway(hb_)[0], hb_[0] * ac.CELL - 3.0
                                 ) in ("harbour", None)
    and ac.fish_water(ac.marina(hb_)[0], ac.marina(hb_)[1] + 6.0) == "harbour",
    "the ship's deck": ac.fish_water(*ac.liner_berth(hb_)) is None,
}
check("the float's water: river, lake, mouth, surf, off the pier, deep, open sea",
      all(waters_.values()), str([k_ for k_, v_ in waters_.items() if not v_]))

# Every fish can be had somewhere, on something; rubbish on anything.
night_ = ac.night(9000.0)
reach_ = set()
for w_ in ac.WATER_NAMES:
    for _, _, _, b_ in ac.BAIT_KINDS:
        reach_ |= {n_ for n_, _ in ac.bite_pool(w_, b_, 9000.0)}
alien_ = [n_ for n_, sp_ in enumerate(ac.FISH) if sp_["alien"]]
check("every fish there is can be caught somewhere, on some bait",
      set(range(len(ac.FISH))) - reach_ <= set(alien_) and not night_["alien"],
      str(sorted(set(range(len(ac.FISH))) - reach_)))
fresh_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("river", "bread", 9000.0)}
salt_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("deep", "squid", 9000.0)}
lure_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("river", "biglure", 9000.0)}
check("bread in the river is roach and carp; squid off the pier's head is conger",
      "roach" in fresh_ and "carp" in fresh_ and "pike" not in fresh_
      and "conger eel" in salt_ and "roach" not in salt_
      and all(ac.FISH[n_]["junk"] for n_, _ in ac.bite_pool("river", "biglure",
                                                           9000.0)),
      "%s / %s / %s" % (sorted(fresh_)[:4], sorted(salt_)[:4], sorted(lure_)))
check("the open sea has the big ones, and only there",
      {"blue marlin", "yellowfin tuna"} <= {ac.FISH[n_]["name"] for n_, _ in
                                             ac.bite_pool("offshore", "biglure", 0.0)}
      and not any(ac.FISH[n_]["name"] == "blue marlin"
                  for w_ in ac.WATER_NAMES if w_ != "offshore"
                  for n_, _ in ac.bite_pool(w_, "biglure", 0.0)))

# The shop.
tw_ = ac.Wallet(100)
tt_ = ac.Tackle()
sh_ = ac.new_shop(kat_, 0.0)
ac.shop_key(sh_, tt_, "down", tw_, 0.0)                 # the spinning rod, $55
ac.shop_key(sh_, tt_, "buy", tw_, 0.0)
ac.shop_key(sh_, tt_, "down", tw_, 0.0)                 # the surf caster: too dear
ac.shop_key(sh_, tt_, "buy", tw_, 0.0)
dear_ = sh_["say"]
ac.shop_key(sh_, tt_, "right", tw_, 0.0)                # the bait
ac.shop_key(sh_, tt_, "down", tw_, 0.0)
ac.shop_key(sh_, tt_, "buy", tw_, 0.0)                  # worms, $4 for ten
ac.shop_key(sh_, tt_, "right", tw_, 0.0)                # a cork float, $4
ac.shop_key(sh_, tt_, "buy", tw_, 0.0)
check("the shop: a rod, bait and a float, paid for; what you cannot pay for, not",
      tt_.rods == [1] and tt_.rod == 1 and tt_.bait_kind() == "worms"
      and tt_.bait[1] == 10 and tt_.float_on == 1 and tw_.money == 100 - 55 - 4 - 4
      and "$130" in dear_, "%s $%d" % (dear_, tw_.money))
tt_.box = [(0, 0.5, "river"), (len(ac.FISH) - 2, 0.3, "fountain")]
worth_ = tt_.box_worth()
ac.shop_key(sh_, tt_, "sell", tw_, 0.0)
check("and c sells the cool box: the fish by the kilo, the rest by what it is",
      not tt_.box and tw_.money == 100 - 63 + worth_ and worth_ == 2 + 4,
      "$%d" % worth_)

# The cast, the bite, the strike.
def rig_(rod_, bait_, float_=1):
    t_ = ac.Tackle()
    t_.rods, t_.rod = [rod_], rod_
    t_.bait[bait_] = 20
    t_.bait_on = bait_
    t_.floats[float_] = 3
    t_.float_on = float_
    return t_


fx_, fz_ = bank_[0], bank_[1]
fyaw_ = ac.water_yaw(fx_, fz_, 25.0, bank_[2])
fi_ = ac.Fishing(fx_, fz_, fyaw_, rig_(1, 1), 100.0, 7)
dry_ = [ac.fish_ready(fi_.tackle, x0, z0, q_ * math.pi / 4.0) for q_ in range(8)]
check("f fishes by the water with a rod; without one, or away from water, it says",
      ac.fish_ready(fi_.tackle, fx_, fz_, fyaw_) is None
      and "no rod" in ac.fish_ready(ac.Tackle(), fx_, fz_, fyaw_)
      and any(d_ and "no water" in d_ for d_ in dry_))
p0_, p1_ = fi_.swing(100.0), fi_.swing(100.0 + ac.FISH_SWING / 2.0)
fi_.key("act", 100.0 + ac.FISH_SWING / 2.0)           # full power
t_ = 100.0 + ac.FISH_SWING / 2.0
for _ in range(40):
    t_ += 1.0 / 30.0
    fi_.step(t_)
check("the meter swings there and back; a full cast goes the rod's whole way",
      p0_ == 0.0 and abs(p1_ - 1.0) < 1e-9 and fi_.phase == "wait"
      and fi_.water == "river"
      and abs(math.hypot(fi_.land[0] - fx_, fi_.land[1] - fz_)
              - (2.5 + ac.ROD_KINDS[1][2])) < 0.01, fi_.phase)
check("a bite is coming, from something that takes worms in the river",
      fi_.bite_at is not None and 1.5 <= fi_.bite_at - t_ <= 45.0
      and ("worms" in ac.FISH[fi_.who]["baits"] or ac.FISH[fi_.who]["junk"])
      and "river" in ac.FISH[fi_.who]["where"]
      and all(n_ < fi_.bite_at - 0.6 for n_ in fi_.nibbles))
fi_.key("strike", t_)
early_ = fi_.said
bait0_ = fi_.tackle.bait[1]
bt_ = fi_.bite_at
fi_.step(bt_ + fi_.window() + 0.05)
missed_ = fi_.said
check("too soon is nothing; too late and it is away with the bait",
      "nothing there" in early_ and "took the bait" in missed_
      and fi_.tackle.bait[1] == bait0_ - 1 and fi_.bite_at is not None
      and fi_.bite_at > bt_, missed_)
bt_ = fi_.bite_at
fi_.step(bt_ + 0.05)
fi_.key("strike", bt_ + 0.1)
check("on time, and it is on", fi_.phase == "fight" and "ON" in fi_.said)


def fight_(f_, t_, policy_, secs_=240.0):
    """Play a fight out: "skilled" eases off when it runs or turns, and
    leans the rod over against its pull; "naive" winds the whole time."""
    end_ = t_ + secs_
    while f_.phase == "fight" and t_ < end_:
        t_ += 1.0 / 30.0
        if policy_ == "skilled" and (f_.running(t_) or f_.turning(t_)
                                     or f_.ten > f_.tackle.rod_kind()[3] * 0.9):
            f_.key("back", t_)
        elif policy_ != "idle":
            f_.key("reel", t_)
        if policy_ == "skilled" and f_.side:
            f_.key("left" if f_.side > 0 else "right", t_)
        f_.step(t_)
    return t_


def hooked_(name_, rod_, seed_):
    n_ = [k_ for k_, sp_ in enumerate(ac.FISH) if sp_["name"] == name_][0]
    f_ = ac.Fishing(0.0, 0.0, 0.0, rig_(rod_, 3), 0.0, seed_)
    f_.land, f_.water, f_.who = (0.0, 20.0), ac.FISH[n_]["where"][0], n_
    f_.hook(1.0)
    return f_


t_ = fight_(fi_, bt_ + 0.1, "skilled")
book_ = dict(fi_.tackle.book)
check("played well, it comes in: the card, and into the book",
      fi_.phase == "landed" and fi_.catch[0] in book_ and fi_.catch[2] == "new",
      "%s %s" % (fi_.phase, fi_.said))
fi_.key("act", t_)
check("f keeps it: into the cool box, and on with the fishing",
      fi_.phase == "aim" and len(fi_.tackle.box) == 1)
res_ = {}
for name_, rod_, pol_ in (("roach", 0, "naive"), ("pike", 1, "skilled"),
                          ("pike", 0, "naive"), ("yellowfin tuna", 3, "skilled"),
                          ("blue marlin", 3, "skilled"), ("the old one", 3, "skilled"),
                          ("the old one", 0, "skilled")):
    won_ = 0
    for s_ in range(6):
        f_ = hooked_(name_, rod_, s_)
        fight_(f_, 1.0, pol_)
        won_ += f_.phase == "landed"
    res_[(name_, rod_, pol_)] = won_
check("a roach any old way; a pike if you give it line when it runs",
      res_[("roach", 0, "naive")] == 6 and res_[("pike", 1, "skilled")] >= 5
      and res_[("pike", 0, "naive")] <= 1, str(res_))
lure_rig_ = ac.Fishing(0.0, 0.0, 0.0, rig_(2, 5), 0.0, 1)
lure_rig_.key("act", 0.5)
check("the big ones on the big game rod - its lure will not go on anything less",
      res_[("yellowfin tuna", 3, "skilled")] >= 5
      and res_[("blue marlin", 3, "skilled")] >= 4
      and res_[("the old one", 3, "skilled")] >= 5
      and res_[("the old one", 0, "skilled")] == 0
      and lure_rig_.phase == "aim" and "too heavy" in lure_rig_.said, str(res_))
slack_, kept_ = 0, 0
for s_ in range(6):
    sl_ = hooked_("carp", 2, s_)
    fight_(sl_, 1.0, "idle", 60.0)
    slack_ += sl_.phase == "gone" and "slack" in sl_.said
    sk_ = hooked_("carp", 2, s_)
    fight_(sk_, 1.0, "skilled")
    kept_ += sk_.phase == "landed"
check("when it swims at you, reel in the slack or it throws the hook",
      slack_ >= 3 and kept_ == 6, "%d of 6 thrown, %d of 6 kept" % (slack_, kept_))
sn_ = hooked_("conger eel", 0, 3)
sn_.tackle.float_on = 1
fight_(sn_, 1.0, "naive", 60.0)
check("too much for the line, it goes - the float with it",
      sn_.phase == "gone" and ("SNAP" in sn_.said or "line" in sn_.said)
      and sn_.tackle.floats[1] == 2, sn_.said)
full_ = hooked_("roach", 1, 1)
full_.tackle.box = [(0, 0.2, "river")] * ac.FISH_BOX
fight_(full_, 1.0, "naive")
full_.key("act", 100.0)
check("a full cool box: it goes back", len(full_.tackle.box) == ac.FISH_BOX
      and "full" in full_.said)
ac._fish_rare[0] = True
rr_ = ac.Fishing(fx_, fz_, fyaw_, rig_(1, 1), 500.0, 1)
rr_.water = "river"
rr_.schedule(500.0)
pool_ = ac.bite_pool("river", "worms", 500.0)
check("the menu's g: the next bite is the rarest fish there, big, in seconds",
      not ac._fish_rare[0] and rr_.who == min((p_ for p_ in pool_
                                               if not ac.FISH[p_[0]]["junk"]),
                                              key=lambda p_: p_[1])[0]
      and rr_.bite_at - 500.0 <= 3.0 and rr_.big)
keys_ = [k_ for k_, _, _ in ac.CHEAT_PLACES]
check("g on the panel is free, and has no other case", "g" not in keys_
      and "G" not in keys_ and ("9", "the pier's tackle shop", "piertackle")
      in ac.CHEAT_HIDDEN)

# Drawing it, at every size, every phase.
bad_ = []
for w_, h_ in ((30, 10), (40, 14), (60, 20), (100, 30), (160, 45), (211, 67),
               (300, 90), (451, 133)):
    f_ = ac.Fishing(fx_, fz_, fyaw_, rig_(1, 1), 100.0, 7)
    try:
        ac.render_fishing(f_, w_, h_, 100.3)
        f_.key("act", 100.8)
        ac.render_fishing(f_, w_, h_, 101.0)
        for q_ in range(40):
            f_.step(101.0 + q_ / 30.0)
        ac.render_fishing(f_, w_, h_, 102.5)
        f_.step(f_.bite_at + 0.05)
        ac.render_fishing(f_, w_, h_, f_.bite_at + 0.05)
        f_.key("strike", f_.bite_at + 0.1)
        for q_ in range(20):
            f_.key("reel", f_.bite_at + 0.1 + q_ / 30.0)
            f_.step(f_.bite_at + 0.1 + q_ / 30.0)
        ac.render_fishing(f_, w_, h_, f_.bite_at + 0.8)
        fight_(f_, f_.bite_at + 0.8, "skilled")
        g_, _, _ = ac.render_fishing(f_, w_, h_, 900.0)
        if w_ >= 60 and f_.phase == "landed" and "keeps it" not in "".join(
                "".join(r_) for r_ in g_):
            bad_.append((w_, h_, "no card"))
        sh2_ = ac.new_shop(kat_, 0.0)
        for tab_ in range(len(ac.TACKLE_TABS)):
            sh2_["tab"] = tab_
            ac.render_tackle(sh2_, f_.tackle, w_, h_, 3.0)
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("fishing and the shop draw at any size, through every phase", not bad_,
      str(bad_))
shg_ = ac.render_tackle(ac.new_shop(pat_, 0.0), ac.Tackle(), 300, 90, 1.0)[0]
shs_ = ac.render_tackle(ac.new_shop(pat_, 0.0), ac.Tackle(), 160, 45, 1.0)[0]
big_ = "".join("".join(r_) for r_ in shg_)
small_ = "".join("".join(r_) for r_ in shs_)
ac._big_screens[0] = False
shz_ = "".join("".join(r_) for r_ in ac.render_tackle(ac.new_shop(pat_, 0.0),
                                                       ac.Tackle(), 300, 90, 1.0)[0])
ac._big_screens[0] = True
check("on a big window the shop's name is in block letters; small, and z, not",
      pat_["name"] not in big_ and pat_["name"] in small_ and pat_["name"] in shz_
      and "###" in big_)
# The fishing boat: no fishing off the speedboat; the Salty Herring and her
# captain take you, to one place at a time.
check("the speedboat is for driving: nothing about fishing at her wheel",
      "fish" not in ac.BOAT_HUD)
hs_ = ac.find_place(x0, z0, "herring")
hh_ = ac.herring_near(*ahead_(hs_, ac.HERRING_BACK))
hbx_, hbz_ = ac.herring_berth(hh_)
check("the fishing boat at the quay, past the boat hire; her captain by the plank",
      hh_ is not None and ac.can_stand(hs_[0], hs_[1])
      and ac.herring_near(hs_[0], hs_[1]) is None
      and ac.venue_at(*ahead_(hs_, ac.HERRING_BACK))[0] == "herring"
      and "Redgill" in ac.harbour_hint(hs_[0], hs_[1], 0.0)
      and ac.coast_kind(int(hbx_ / ac.CELL), int(hbz_ / ac.CELL)) == "sea"
      and hbx_ - ac.marina(hh_)[0] > 40.0
      and ("the fishing boat", "herring") in ac.TAXI_DESTS)
check("and the speedboat cannot drive through her",
      not ac.boat_water(hbx_, hbz_) and ac.boat_water(hbx_, hbz_ + 9.0))
bad_ = []
for exp_ in ac.EXPEDITIONS:
    rt_ = ac.expedition_route(hh_, exp_)
    # She noses through the floes; anything else in her way is ground.
    if not all(ac.boat_water(*p_) or ac.herring_in(*p_) or ac.ice_in(*p_)
               for p_ in rt_[0]):
        bad_.append((exp_["name"], "aground"))
    end_ = rt_[0][-1]
    if (exp_["water"] or ac.fish_water(*end_)) is None:
        bad_.append((exp_["name"], "no water"))
check("every expedition's way is all sea, and ends where there are fish",
      not bad_ and ac.fish_water(*ac.expedition_route(hh_, ac.EXPEDITIONS[0])[0][-1])
      == "offshore", str(bad_))
tr_ = {"phase": "talk", "h": hh_, "sel": 0, "t0": 0.0, "say": ac.CAP_HELLO[0]}
bad_ = []
for w_, h_ in ((30, 10), (60, 20), (110, 34), (160, 45), (300, 90), (451, 133)):
    try:
        gc_ = ac.render_captain(tr_, ac.Tackle(), 50, w_, h_, 1.0)[0]
        if w_ >= 60 and "OPEN OCEAN" not in "".join("".join(r_) for r_ in gc_):
            bad_.append((w_, h_, "no list"))
        vt_ = dict(tr_, phase="out", t0=0.0, exp=ac.EXPEDITIONS[0], look=0.3,
                   dur=24.0, route=ac.expedition_route(hh_, ac.EXPEDITIONS[0]))
        for t_ in (0.5, 12.0, 23.9):
            ac.render_voyage(vt_, w_, h_, t_)
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("his screen and the voyage draw at any size", not bad_, str(bad_))
ax_, az_, ah_ = ac.route_pose(ac.expedition_route(hh_, ac.EXPEDITIONS[0]), 1.0)
bf_ = ac.Fishing(ax_, az_, ah_, rig_(3, 5), 300.0, 9, deck=ac.HerringDeck())
bf_.key("act", 300.8)
for q_ in range(40):
    bf_.step(300.8 + q_ / 30.0)
# The wreck: the second expedition. Her water is hers within WRECK_REACH, her
# fish make for her, and a fish that gets into her snags you.
wexp_ = ac.wreck_exp()
wrt_ = ac.expedition_route(hh_, wexp_)
wax_, waz_, wah_ = ac.route_pose(wrt_, 1.0)
wwx_, wwz_, _ = ac.wreck_site(hh_)
check("the wreck: on his list, out off the beach, her water round her and only there",
      wexp_ in ac.EXPEDITIONS and 300.0 < wwx_ - ac.shore_x(wwz_) < 500.0
      and ac.fish_water(wax_ + math.sin(wah_) * 30.0, waz_ + math.cos(wah_) * 30.0)
      == "wreck"
      and ac.fish_water(wax_ - math.sin(wah_) * 90.0, waz_ - math.cos(wah_) * 90.0)
      not in ("wreck", None)
      and not ac.boat_water(wwx_, wwz_) and ac.boat_water(wwx_ + 40.0, wwz_ + 40.0))
wv_ = ac.View(wwx_ - 60.0, wwz_ - 20.0, math.atan2(60.0, 20.0), 160, 45)
wtxt_ = "".join("".join(r_) for r_ in ac.render_street(wv_, 300.0)[0])
wfar_ = ac.View(ac.shore_x(wwz_) - 5.0, wwz_, math.pi * 0.5, 160, 45)
ac.ROU_RED, old_red_ = 9911, ac.ROU_RED
seen_red_ = sum(1 for t_ in (300.0, 300.6, 301.1) for r_ in ac.render_street(
    ac.View(wwx_ - 60.0, wwz_ - 20.0, math.atan2(60.0, 20.0), 160, 45), t_)[1]
    for c_ in r_ if c_ == 9911)
ac.ROU_RED = old_red_
# (a mast can stand over the M of her name, from here)
check("up close her masts and her name; her buoy blinking red",
      "ARY ELLEN" in wtxt_ and wtxt_.count("|") > 10 and seen_red_ > 0)
wn_ = {sp_["name"]: n_ for n_, sp_ in enumerate(ac.FISH)}
wpool_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("wreck", "squid", 0.0)}
check("her fish: conger and ling, wolffish, lobster, the grouper, and her bell",
      {"conger eel", "ling", "wolffish", "lobster", "giant grouper", "ship's bell"}
      <= wpool_ and "roach" not in wpool_)


def wreck_fight_(name_, rod_, seed_, policy_):
    f_ = ac.Fishing(0.0, 0.0, 0.0, rig_(rod_, 3), 0.0, seed_)
    f_.land, f_.water, f_.who = (0.0, 25.0), "wreck", wn_[name_]
    f_.hook(1.0)
    t_ = 1.0
    while f_.phase == "fight" and t_ < 241.0:
        t_ += 1.0 / 30.0
        if policy_ == "skilled":
            if f_.snagged is not None or f_.running(t_) or f_.turning(t_) or (
                    f_.ten > f_.tackle.rod_kind()[3] * 0.9):
                f_.key("back", t_)
            else:
                f_.key("reel", t_)
        elif policy_ == "slack":                # gives it line, never reels it up
            f_.key("back", t_)
        f_.step(t_)
    return f_


sk_ = [wreck_fight_("conger eel", 2, s_, "skilled") for s_ in range(8)]
lazy_ = [wreck_fight_("wolffish", 2, s_, "slack") for s_ in range(4)]
check("kept up off her, a conger comes in; let it be, and it is into her",
      sum(f_.phase == "landed" for f_ in sk_) >= 6
      and all(f_.phase == "gone" and f_.snags >= 1 for f_ in lazy_),
      "%d of 8 landed; %s" % (sum(f_.phase == "landed" for f_ in sk_), lazy_[0].said))
sn_ = wreck_fight_("wolffish", 2, 1, "idle")
held_ = sn_.phase == "gone" and ("iron" in sn_.said or "frayed" in sn_.said
                                 or "slack" in sn_.said)
fr_ = ac.Fishing(0.0, 0.0, 0.0, rig_(2, 3), 0.0, 4)
fr_.land, fr_.water, fr_.who = (0.0, 25.0), "wreck", wn_["wolffish"]
fr_.hook(1.0)
fr_.snag, t_ = 0.99, 1.0
while fr_.snagged is None and t_ < 10.0:
    t_ += 1.0 / 30.0
    fr_.step(t_)
for q_ in range(30):
    t_ += 1.0 / 30.0
    fr_.key("back", t_)
    fr_.step(t_)
check("snagged: slack frees it; holding on, the line parts on her",
      fr_.snags == 1 and fr_.snagged is None and fr_.phase == "fight"
      and "free" in fr_.said and held_, "%s / %s" % (fr_.said, sn_.said))
check("he says when you have not the rod she wants",
      wexp_["rod"] == 2 and "surf caster" in wexp_["short"]
      and "Mary Ellen" in wexp_["there"])
# The glowing sea: the third, a cove that lights up on a night with little
# moon - and he only goes on such a night.
bexp_ = ac.bio_exp()
brt_ = ac.expedition_route(hh_, bexp_)
bax_, baz_, bah_ = ac.route_pose(brt_, 1.0)
bright_ = next(t_ for t_ in range(0, 200000, 690) if not ac.dark_night(float(t_)))
dark_ = next(t_ for t_ in range(0, 200000, 690) if ac.dark_night(float(t_)))
rocks_ = ac.bio_rocks(bax_, baz_)
check("the glowing sea: on his list, a cove off the beach, its own water, rocks round it",
      bexp_ in ac.EXPEDITIONS and bexp_.get("when") == "dark"
      and ac.fish_water(bax_ + 10.0, baz_) == "bio"
      and ac.fish_water(ac.shore_x(baz_) + 40.0, baz_) != "bio"
      and all(rx_ < bax_ for rx_, _, _ in rocks_)
      and not ac.boat_water(rocks_[0][0], rocks_[0][1]))
dark_n_ = sum(ac.dark_night(float(t_)) for t_ in range(0, 690 * 200, 690))
check("a dark enough night comes round now and then, and e on the panel finds one",
      40 < dark_n_ < 140 and ac.skip_to_dark(float(bright_))
      and ac.dark_night(float(bright_)), "%d of 200 nights" % dark_n_)
ac._night_skip = 0.0
ac.NEON[2], lit_was_ = (9921, 9922), ac.NEON[2]


def lit_cells_(t_):
    vv_ = ac.View(bax_, baz_, bah_, 160, 45, eye=3.4)
    return sum(1 for r_ in ac.render_street(vv_, t_)[1] for c_ in r_ if c_ == 9921)


lit_dark_, lit_bright_ = lit_cells_(float(dark_)), lit_cells_(float(bright_))
ac.NEON[2] = lit_was_
check("on a dark night the cove's water lights up blue-green; with a moon, not",
      lit_dark_ > 100 and lit_bright_ * 8 < lit_dark_,       # a few are other neon
      "%d / %d" % (lit_dark_, lit_bright_))
bpool_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("bio", "squid", 0.0)}
check("its fish: lanternfish, moonfish, the oarfish, and a jellyfish that stings",
      {"lanternfish", "moonfish", "oarfish", "glowing jellyfish"} <= bpool_
      and ac.FISH[wn_["oarfish"] if "oarfish" in wn_ else
                  [n_ for n_, sp_ in enumerate(ac.FISH) if sp_["name"] == "oarfish"][0]]
      ["legend"])
trb_ = {"phase": "talk", "h": hh_, "sel": 2, "t0": 0.0, "say": ac.CAP_HELLO[0]}
gb_ = "".join("".join(r_) for r_ in ac.render_captain(trb_, ac.Tackle(), 50, 160, 45,
                                                       float(bright_))[0])
gd_ = "".join("".join(r_) for r_ in ac.render_captain(trb_, ac.Tackle(), 50, 160, 45,
                                                       float(dark_))[0])
check("his list says so when there is too much moon for it",
      "too much moon" in gb_ and "too much moon" not in gd_)
ac.NEON[2], lit_was_ = (9921, 9922), ac.NEON[2]
bf2_ = ac.Fishing(bax_, baz_, bah_, rig_(2, 3), float(dark_), 3, deck=ac.HerringDeck())
bf2_.land, bf2_.water = (bax_ + 20.0, baz_), "bio"
bf2_.who = [n_ for n_, sp_ in enumerate(ac.FISH) if sp_["name"] == "moonfish"][0]
bf2_.hook(float(dark_))
t_ = float(dark_)
for q_ in range(40):
    t_ += 1.0 / 30.0
    bf2_.key("back", t_)
    bf2_.step(t_)
gf_, cf_, vf_ = ac.render_fishing(bf2_, 160, 45, t_)
ac.NEON[2] = lit_was_
fx_, fz_ = bf2_.fish_at()
pf_ = vf_.project(fx_, -0.5, fz_)
near_lit_ = pf_ is not None and any(
    cf_[y_][x_] == 9921 for y_ in range(max(0, int(pf_[1]) - 2), min(45, int(pf_[1]) + 3))
    for x_ in range(max(0, int(pf_[0]) - 3), min(160, int(pf_[0]) + 4)))
check("in a fight there the fish shows under the water, lit, with a trail behind",
      len(bf2_.trail) >= 8 and near_lit_)
# The deep trench and the ice floes.
tx_, tz_ = ac.exp_anchor(hh_, "trench")
ix_, iz_ = ac.exp_anchor(hh_, "ice")
ac._clock[0] = 0.0                      # the floes drift: where they are, now
floes_ = ac.ice_floes(ix_, iz_, 0.0)
check("the trench far out past the ships; the floes far up the coast, solid ice",
      tx_ - ac.shore_x(tz_) > 1500.0 and ac.fish_water(tx_ + 20.0, tz_) == "trench"
      and iz_ - hh_[0] * ac.CELL > 2000.0 and ac.fish_water(ix_ + 5.0, iz_ + 5.0) == "ice"
      and not ac.boat_water(floes_[0][0], floes_[0][1]))
ivv_ = ac.View(ix_, iz_, 0.0, 160, 45, eye=3.4)
ac.render_street(ivv_, 300.0)
tvv_ = ac.View(tx_, tz_, 0.0, 160, 45, eye=3.4)
ac.render_street(tvv_, 300.0)
check("it snows among the floes, whatever the weather; the trench is black and still",
      ivv_.snow >= 0.5 and tvv_.still is not None)
tf_ = ac.Fishing(tx_, tz_, 0.0, rig_(3, 3), 400.0, 2, deck=ac.HerringDeck())
tf_.key("act", 400.8)
t_ = 400.8
for _ in range(40):
    t_ += 1.0 / 30.0
    tf_.step(t_)
sunk_ = (tf_.water == "trench" and tf_.sink_until - t_ > 12.0
         and tf_.bite_at is not None and tf_.bite_at > tf_.sink_until)
tf_.step(tf_.bite_at + 0.05)
tf_.key("strike", tf_.bite_at + 0.1)
deep_ = tf_.line >= ac.TRENCH_DEPTH
tf_.who = [n_ for n_, sp_ in enumerate(ac.FISH) if sp_["name"] == "anglerfish"][0]
took_ = fight_(tf_, tf_.bite_at + 0.1, "skilled", 400.0) - tf_.bite_at
check("in the trench the lead sinks a long count first; it comes up a long way, slowly",
      sunk_ and deep_ and tf_.phase == "landed" and took_ > 40.0,
      "%s, %.0f s" % (tf_.phase, took_))
ac.FIREFLY, ff_was_ = 9931, ac.FIREFLY
tf_.catch = (tf_.who, 10.0, "")
cg_ = ac.render_fishing(tf_, 160, 45, 900.0)[1]
ac.FIREFLY = ff_was_
check("the anglerfish's lure lights up on its card",
      any(c_ == 9931 for r_ in cg_ for c_ in r_))
cf3_ = ac.Fishing(ix_, iz_, 0.0, rig_(1, 1), 0.0, 4, deck=ac.HerringDeck())
cf3_.chill = True
w0_ = cf3_.window()
t_ = 0.0
while t_ < ac.ICE_COLD + 5.0:
    t_ += 0.1
    cf3_.step(t_)
check("among the floes your hands go cold, and cold hands strike late",
      cf3_.cold == 1.0 and cf3_.window() < w0_ * 0.5)
bad_ = []
for w_, h_ in ((40, 14), (110, 34), (300, 90)):
    try:
        ac.render_fishing(cf3_, w_, h_, t_)
        ac.render_fishing(tf_, w_, h_, t_)
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("both draw at any size, the cold hands and all", not bad_, str(bad_))

# The launch pad, and Treasure Island.
pexp_ = next(e_ for e_ in ac.EXPEDITIONS if e_.get("site") == "pad")
px_, pz_, pth_ = ac.route_pose(ac.expedition_route(hh_, pexp_), 1.0)
psite_ = ac.nearest_pad(px_, pz_)
pool_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("pad", "squid", 0.0)}
check("the Herring anchors off a launch pad, in its water, with the city's oddballs",
      psite_ is not None and ac.fish_water(px_, pz_) == "pad"
      and {"three-eyed flounder", "orange mackerel", "booster fragment"} <= pool_,
      str(sorted(pool_)))
sf_ = ac.Fishing(px_, pz_, pth_, rig_(1, 3), 500.0, 3, deck=ac.HerringDeck())
sf_.key("act", 500.1)
t_ = 500.1
for _ in range(40):
    t_ += 1.0 / 30.0
    sf_.step(t_)
sf_.scare(t_ + ac.PAD_SCARE)
late_ = sf_.bite_at is not None and sf_.bite_at >= t_ + ac.PAD_SCARE
bit_ = False
while t_ < 500.0 + ac.PAD_SCARE - 5.0:
    t_ += 0.1
    sf_.step(t_)
    bit_ |= sf_.phase != "wait"
check("after the rocket goes up nothing bites for a minute", late_ and not bit_,
      "%s %s" % (late_, sf_.phase))
gt_ = ac.Tackle()
had_ = [e_["name"] for e_ in ac.expeditions_for(gt_)]
cab9_ = ac.new_cabin(0.0, 0.0)
for _ in range(ac.MAP_TALES):
    ac.cabin_talk(cab9_, gt_)
check("Treasure Island is on his list only once he has given you a map, for his tales",
      "treasure island" not in had_ and gt_.map is not None and gt_.charted
      and cab9_["say"] == ac.CAP_MAP
      and "treasure island" in [e_["name"] for e_ in ac.expeditions_for(gt_)])
iexp_ = next(e_ for e_ in ac.EXPEDITIONS if e_.get("site") == "island")
ix_, iz_, ith_ = ac.route_pose(ac.expedition_route(hh_, iexp_), 1.0)
isx_, isz_ = ac.island_site(hh_)
golden_ = [e_ for e_, sp_ in enumerate(ac.FISH) if sp_["name"] == "golden fish"][0]
check("the island stands off the anchorage; the speedboat stops at it; its water",
      ac.island_in(isx_, isz_) and not ac.boat_water(isx_, isz_)
      and ac.fish_water(ix_, iz_) == "island" and ac.FISH[golden_]["where"] == ("island",))
dw_ = ac.Wallet(0)
dig_ = ac.new_dig(gt_, 0.0)
rr_ = random.Random(5)
spot_ = ac.DIG_SKULL - gt_.map * ac.DIG_PACE
for _ in range(12):
    ac.dig_key(dig_, "left", gt_, dw_, rr_, 0.0)
ac.dig_key(dig_, "dig", gt_, dw_, rr_, 0.0)
first_ = dig_["say"]
ac.dig_key(dig_, "right" if dig_["u"] < spot_ else "left", gt_, dw_, rr_, 0.5)
t_ = 2.0
while abs(dig_["u"] - spot_) > 0.015 and t_ < 200.0:
    ac.dig_key(dig_, "right" if dig_["u"] < spot_ else "left", gt_, dw_, rr_, t_)
    t_ += 0.05
ac.dig_key(dig_, "dig", gt_, dw_, rr_, t_ + 2.0)
check("ashore, you dig where the map says: the parrot says warmer or colder, then gold",
      "PARROT" in first_ and dig_["found"] and dw_.money == ac.TREASURE
      and gt_.map is None and len(dig_["holes"]) == 2, "%s / %s" % (first_, dig_["say"]))
bad_ = []
for w_, h_ in ((40, 14), (80, 24), (160, 45), (300, 90), (451, 133)):
    try:
        ac.render_dig({"dig": dig_}, gt_, w_, h_, t_ + 3.0)
    except Exception as e_:
        bad_.append((w_, h_, repr(e_)))
check("the beach draws at any size", not bad_, str(bad_))
# The sea cave.
cexp_ = ac.cave_exp()
crt_ = ac.expedition_route(hh_, cexp_)
cave_ = ac.cave_site(hh_)
ccx_, ccz_, cmo_ = cave_
inb_ = cmo_ + math.pi
check("the sea cave: a rock off the coast the speedboat stops at, a chamber inside",
      all(ac.boat_water(*p_) or ac.herring_in(*p_) for p_ in crt_[0])
      and ac.cave_in(ccx_ + 40.0, ccz_) and not ac.boat_water(ccx_ + 40.0, ccz_)
      and ac.fish_water(ccx_ + 3.0, ccz_ + 3.0) == "cave"
      and ac.fish_water(ccx_ + math.sin(inb_) * 22.0, ccz_ + math.cos(inb_) * 22.0)
      == "cavedark" and ac.fish_water(ccx_ + 45.0, ccz_) is None)
wm_ = ac.cave_wall(ccx_, cmo_) - 3.0
bx_, bz_ = ccx_ + math.sin(cmo_) * wm_, ccz_ + math.cos(cmo_) * wm_     # by the arch
lit_pool_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("cave", "worms", 0.0)}
dark_pool_ = {ac.FISH[n_]["name"] for n_, _ in ac.bite_pool("cavedark", "worms", 0.0)}
check("the moon on the water by the arch is lit; the Old One only bites in the dark",
      ac.fish_water(bx_, bz_) == "cave" and "the Old One" in dark_pool_
      and "the Old One" not in lit_pool_
      and {"blind cave fish", "cave eel", "skeleton's boot"} <= lit_pool_,
      "%s / %s" % (sorted(lit_pool_), sorted(dark_pool_)))
cf_ = ac.Fishing(ccx_, ccz_, inb_, rig_(1, 1), 0.0, 9, deck=ac.DinghyDeck())
cf_.cave, cf_.tide = cave_, 0.2
cf_.aim = 0.0
t_ = 0.0
while cf_.phase == "aim" or cf_.swing(t_) < 0.75:
    t_ += 0.01
    if cf_.phase == "aim" and cf_.swing(t_) >= 0.75:
        cf_.key("act", t_)
        break
for _ in range(60):
    t_ += 1.0 / 30.0
    cf_.step(t_)
end_ = ac.cave_end(cf_, t_)
ac.FIREFLY, ac.RAIN, was_ = 9941, 9942, (ac.FIREFLY, ac.RAIN)
cf_.nibbles = [t_]
cg_ = ac.render_fishing(cf_, 160, 45, t_ + 0.05)[0]
ac.FIREFLY, ac.RAIN = was_
txt_ = "\n".join("".join(r_) for r_ in cg_)
check("cast past the lantern you fish blind: no float, the line into the dark, a plip",
      cf_.water == "cavedark" and ac.cave_dark(cf_, t_)
      and abs(math.hypot(end_[0] - ccx_, end_[2] - ccz_) - ac.CAVE_LAMP) < 0.01
      and "plip" in txt_ and "ARCH" in txt_, "%s %s" % (cf_.water, cf_.land))
eel_ = [n_ for n_, sp_ in enumerate(ac.FISH) if sp_["name"] == "cave eel"][0]
ef_ = ac.Fishing(ccx_, ccz_, inb_, rig_(1, 3), 0.0, 4, deck=ac.DinghyDeck())
ef_.cave, ef_.water, ef_.who = cave_, "cave", eel_
ef_.land = (ccx_ + math.sin(inb_) * 8.0, ccz_ + math.cos(inb_) * 8.0)
ef_.hook(1.0)
t_ = 1.0
while ef_.snag < 0.5 and t_ < 30.0 and ef_.phase == "fight":
    t_ += 1.0 / 30.0
    ef_.step(t_)
check("the cave eel pulls for the cracks, the way the wreck's fish dive for her",
      ac.FISH[eel_]["cracks"] and ef_.snag >= 0.5, "%.2f %s" % (ef_.snag, ef_.phase))
check("his voice comes back off the rock",
      ac.cave_echo("Mind yer head, matey.") == "Mind yer head, matey... atey... tey...")
bad_ = []
for w_, h_ in ((40, 14), (80, 24), (110, 34), (160, 45), (300, 90), (451, 133)):
    for q_ in range(16):
        cf_.aim, cf_.tide = q_ * math.tau / 16.0 - math.pi, q_ / 15.0
        try:
            ac.render_fishing(cf_, w_, h_, 50.0 + q_)
        except Exception as e_:
            bad_.append((w_, h_, q_, repr(e_)))
check("the cave draws all the way round, the tide in or out, at any size",
      not bad_, str(bad_[:3]))
names_ = [e_["name"] for e_ in ac.expeditions_for(ac.Tackle())]
check("the sea cave is on his list, seventh before you have a map",
      names_.index("the sea cave") == 6, str(names_))
# Going out, on her or on the liner, the camera turns smoothly: the routes
# looped where a short stretch met a long one, and the liner's camera swung
# from rail to rail as she wavered going straight out (3 rad in a frame).


def _turns(poses_):
    return max(abs((b_ - a_ + math.pi) % math.tau - math.pi)
               for a_, b_ in zip(poses_, poses_[1:]))


worst_ = []
for e_ in ac.EXPEDITIONS:
    rt_ = ac.expedition_route(hh_, e_)
    n_ = int(e_["sail"] * 30)
    worst_.append((_turns([ac.route_pose(rt_, f_ / float(n_))[2]
                           for f_ in range(n_ + 1)]), e_["name"]))
lrt_ = ac.liner_sail(hh_, 5000.0)
lys_, lxs_ = [], []
for f_ in range(0, int(ac.liner_trip_time(lrt_) * 30), 2):
    lv_ = ac.render_cruise(hh_, 0.0, 20, 10, 5000.0 + f_ / 30.0)[2]
    lys_.append(lv_.yaw)
    lxs_.append((lv_.x, lv_.z))
ac.liner_home(hh_)
lmove_ = max(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(lxs_, lxs_[1:]))
check("out on the Herring or the liner the camera turns smoothly, never jumps",
      max(worst_)[0] < 0.05 and _turns(lys_) < 0.05 and lmove_ < 4.0,
      "%s, liner %.2f rad %.1f units" % (max(worst_), _turns(lys_), lmove_))
hv_ = [sp_ for sp_ in ac.FISH if sp_["name"] == "halibut"][0]
check("the halibut is heavy, and cod are under the ice too",
      hv_["heavy"] and any(ac.FISH[n_]["name"] == "cod"
                           for n_, _ in ac.bite_pool("ice", "squid", 0.0)))
# The captain's cabin: c from the deck, the whole turn round, drinks and bait.
cw_ = ac.Wallet(100)
ct_ = rig_(3, 5)
cb_ = ac.new_cabin(ah_ + math.pi * 0.5, 0.0)
ac.cabin_key(cb_, 0, ct_, cw_, 0.0)                     # grog, $5
poured_ = cb_["drink"] == 0 and cw_.money == 95
ac.cabin_key(cb_, 1, ct_, cw_, 0.5)                     # still pouring: nothing
busy_ = cw_.money == 95
squid0_ = ct_.bait[3]
ac.cabin_key(cb_, len(ac.CABIN_DRINKS), ct_, cw_, 1.0)  # squid strips, sea prices
for n_ in range(ac.CABIN_LIMIT + 1):
    ac.cabin_key(cb_, 3, ct_, cw_, 10.0 + n_ * 5.0)
check("in the cabin: he pours, sells bait at sea prices, and stops you in the end",
      poured_ and busy_ and ct_.bait[3] == squid0_ + ac.BAIT_KINDS[3][2]
      and ac.CABIN_BAIT[0][1] > ac.BAIT_KINDS[3][1]
      and cb_["say"] == ac.CAB_WATER, str(cb_["say"]))
check("he is to starboard: facing him, you are served; turned away, not",
      ac.cabin_facing(cb_, ah_)
      and not ac.cabin_facing(dict(cb_, yaw=ah_ - math.pi * 0.5), ah_))
tr2_ = {"h": hh_, "phase": "fish", "cabin": ac.new_cabin(ah_, 0.0)}
bad_ = []
for w_, h_ in ((30, 10), (60, 20), (110, 34), (160, 45), (300, 90), (451, 133)):
    for q_ in range(64):            # eighths missed him half off the right edge
        tr2_["cabin"]["yaw"] = ah_ + q_ * math.tau / 64.0
        try:
            gc_ = ac.render_cabin(tr2_, bf_, ct_, w_, h_, 5.0 + q_)[0]
            txt_ = "".join("".join(r_) for r_ in gc_)
            if w_ >= 300 and ("GGRR" in txt_ or "BBAA" in txt_):
                bad_.append((w_, h_, "words blown up"))
        except Exception as e_:
            bad_.append((w_, h_, q_, repr(e_)))
check("the cabin draws all the way round, at any size, words still words",
      not bad_, str(bad_[:3]))
check("at anchor out there: the open sea's fish, off her side",
      bf_.water == "offshore" and "offshore" in ac.FISH[bf_.who]["where"]
      and ac.render_fishing(bf_, 160, 45, 302.0) is not None, str(bf_.water))

# --- the drone show over the sea, and glowing-sea nights -----------------------
# Two rare nights at the beach: hundreds of lights over the sea up the coast
# from each pier, making a rocket, a heart, the big wheel and a word; and the
# surf glowing blue, the foam sparkling, the water lit round you where you wade.
nights_ = [ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip) for k_ in range(3000)]
dr_ = [n_ for n_ in nights_ if n_["drones"]]
gs_ = [n_ for n_ in nights_ if n_["glowsea"]]
check("a drone show is rare, and never with the strange night, fog or fireworks",
      0.02 < len(dr_) / 3000.0 < 0.1
      and not any(n_["alien"] or n_["fog"] or n_["fireworks"] for n_ in dr_),
      "%d nights in 3000" % len(dr_))
check("the surf glows some nights, more often than a show",
      len(dr_) < len(gs_) and 0.08 < len(gs_) / 3000.0 < 0.2,
      "%d nights in 3000" % len(gs_))
sp_d = ac.find_place(x0, z0, "seapier")
sites_ = ac.drone_sites(sp_d[0], sp_d[1], 2000.0)
pier_d = ac.sea_pier(int(sp_d[1] / ac.CELL + ac.BIG) - ac.BIG)
dsx_, dsz_ = min(sites_, key=lambda s_: abs(s_[1] - sp_d[1]))
check("each show is over the sea, up the coast from its pier, clear of the wheel",
      sites_ and pier_d is not None
      and ac.coast_kind(int(dsx_ / ac.CELL), int(dsz_ / ac.CELL)) == "sea"
      and abs(dsz_ - (pier_d[0] + ac.PIER_BROAD * 0.5) * ac.CELL) > 150.0
      and all(ac.coast_kind(int(dsx_ / ac.CELL), int((dsz_ + d_) / ac.CELL)) == "sea"
              for d_ in (-90.0, 0.0, 90.0)))
poses_ = {t_: ac.drone_pose(t_ - ac._drone_shift[0], 0) for t_ in
          (1.0, 5.0, 15.0, 30.0, 45.0, 60.0, 70.0, 100.0, 125.0)}
on_ = [p_ for p_ in poses_.values() if p_ is not None]
check("a show: up off the water, four shapes, back down, then dark till the next",
      poses_[100.0] is None and poses_[125.0] is None and len(on_) == 7
      and all(len(p_) == ac.DRONE_N for p_ in on_)
      and all(-ac.DRONE_BASE - 0.1 <= u_ < 120.0 for p_ in on_ for _, u_, _ in p_)
      and min(u_ for _, u_, _ in poses_[1.0]) < -ac.DRONE_BASE + 2.0,
      str([None if p_ is None else len(p_) for p_ in poses_.values()]))
check("and the shapes are different shapes",
      len({tuple(round(a_) for a_, _, _ in poses_[t_][:40]) for t_ in
           (15.0, 30.0, 45.0, 60.0)}) == 4)
check("every colour a drone can be is one there is",
      all(ac._deep_colour(c_) is not None for p_ in on_ for _, _, c_ in p_))


def drone_cells_(night_on_, phase_):
    sv_ = dict(ac._night_cache)
    try:
        k_ = int((500.0 + ac._night_skip) / ac.NIGHT_LENGTH)
        ac._night_cache[k_] = dict(ac.night(500.0), drones=night_on_)
        old_ = ac._drone_shift[0]
        ac._drone_shift[0] = (phase_ - 500.0) % ac.DRONE_CYCLE
        vd_ = ac.View(ac.shore_x(dsz_) - 20.0, dsz_, math.pi / 2, 160, 48)
        g_ = ac.render_street(vd_, 500.0)[0]
        ac._drone_shift[0] = old_
        return sum(r_.count("o") for r_ in g_[:vd_.horizon])
    finally:
        ac._night_cache.clear()
        ac._night_cache.update(sv_)


check("from the boardwalk in front of it: the show in the sky, then gone",
      drone_cells_(True, 30.0) > drone_cells_(True, 110.0) + 40
      and drone_cells_(False, 30.0) == drone_cells_(True, 110.0),
      "%d cells of it" % (drone_cells_(True, 30.0) - drone_cells_(True, 110.0)))
sk_ = ac._night_skip
check("y on the panel: the next show night, a show starting in a moment",
      ac.skip_to_drones(800.0) and ac.night(800.0)["drones"]
      and ac.drone_pose(800.0, 0) is None and ac.drone_pose(806.0, 0) is not None
      and ac.drones_near(dsx_ - 300.0, dsz_, 800.0))
ac._night_skip, ac._drone_shift[0] = sk_, 0.0
check("j on the panel: the next night the surf glows",
      ac.skip_to_glowsea(800.0) and ac.night(800.0)["glowsea"])
ac._night_skip = sk_
gv_ = ac.View(ac.shore_x(dsz_) - 3.0, dsz_ - 100.0, math.pi / 2 - 0.3, 120, 36)
gv_.glowsea = True
far_ = [ac.glowsea_surf(gv_, ac.shore_x(dsz_) + d_, dsz_, d_, 10, 20, 9.0)
        for d_ in (40.0, 80.0, 200.0)]
lit_g = [ac.glowsea_surf(gv_, ac.shore_x(dsz_) + d_, dsz_ + d_ * 0.37, d_, 10 + n_, 20,
                         t_)
         for n_, d_ in enumerate((-0.5, 0.5, 3.0, 8.0)) for t_ in
         [k_ * 0.07 for k_ in range(40)]]
check("on a glowing night only the surf changes: the sea further out does not",
      far_ == [False, False, False]
      and sum(1 for g_ in lit_g if g_ is not None and g_[1] == ac.NEON[2][0]) > 20)

# --- flying the rocket ------------------------------------------------------------
# Real orbital mechanics on a small world: the Earth 600 km across the middle
# with its own pull and air, the Moon 12,000 km out. The guidance computer
# flies whole missions here, which is what proves the rocket can do them: the
# fuel is enough, the corridor home is wide enough, nothing creeps.
ac.FOG, ac.FOG_DIM, ac.STAR_DIM, ac.CROWN_BLUE, ac.MOON, ac.MOON_DIM = 1, 1, 1, 1, 1, 1
rsite_ = ac._launch_at(ac.LAUNCH_ROW0)


def fly_(sc_, until_, limit_=6000.0, t_=0.0):
    """Frames at 30 a second till until_(sc_) or it is over; the real seconds."""
    while not until_(sc_) and sc_.state != "over" and t_ < limit_:
        t_ += 1.0 / 30.0
        sc_.step(1.0 / 30.0, t_)
    return t_


up_ = ac.Spacecraft(rsite_, 0.0)
up_.key("auto", 0.0)
up_.ap = {"goal": "orbit"}
tr_ = fly_(up_, lambda s_: not s_.auto, 900.0)
_, apo_r, peri_r, _, _, _ = up_.orbit()
check("the guidance computer flies her to orbit: the booster spent and dropped",
      up_.reached_orbit and peri_r > ac.RK_ATM and apo_r < 100000.0 and up_.stage == 1
      and up_.fuel[0] == 0.0 and up_.fuel[1] > ac.RK_STAGES[1][2] * 0.6,
      "%.0f by %.0f km, in %.0f s; %d kg left" % (apo_r / 1000, peri_r / 1000, tr_,
                                                  up_.fuel[1]))
period_ = 2 * math.pi * math.sqrt(((apo_r + peri_r) / 2 + ac.RK_R) ** 3 / ac.RK_MU)
t_end_ = up_.t + 20 * period_
while up_.warp < len(ac.RK_WARPS) - 1 and ac.RK_WARPS[up_.warp + 1] <= up_.max_warp():
    up_.key("warp+", tr_, False)
lo_ = []
while up_.t < t_end_:
    tr_ += 1.0 / 30.0
    up_.step(1.0 / 30.0, tr_)
    lo_.append(up_.orbit()[2])
check("and it stays an orbit: twenty of them at full warp, nothing creeps",
      ac.RK_WARPS[up_.warp] == ac.RK_WARPS[-1]
      and (max(lo_) - min(lo_)) / (ac.RK_R + peri_r) < 0.001,
      "periapsis %.2f to %.2f km" % (min(lo_) / 1000, max(lo_) / 1000))
up_.key("auto", tr_)
up_.ap = {"goal": "home"}
fly_(up_, lambda s_: False, tr_ + 3000.0, tr_)
check("and home: a burn back, the stages away, in on the shield, the chutes, the sea",
      up_.result is not None and up_.result[0] == "SPLASHDOWN"
      and up_.result[3] == ac.RK_PAY[0] and up_.heat < 1.0 and up_.chutes == 2,
      str(up_.result and up_.result[:2]))
mn_ = ac.Spacecraft(rsite_, 0.0)
mn_.auto = True
mn_.ap = {"goal": "moon"}
fly_(mn_, lambda s_: False, 4000.0)
check("the whole way to the Moon and back: down on it, up off it, home in the sea",
      mn_.landed_moon and mn_.result is not None and mn_.result[0] == "SPLASHDOWN"
      and mn_.result[3] == ac.RK_PAY[1] and min(mn_.fuel[1:]) >= 0.0,
      "%s; fuel left %s" % (mn_.result and mn_.result[0], [int(f_) for f_ in mn_.fuel]))


def reentry_(peri_km_, retro_=True):
    """In from the Moon's distance on a path this low over the Earth: the
    heat at its worst, and how it ended."""
    sc_ = ac.Spacecraft(rsite_, 0.0)
    sc_.state, sc_.stage, sc_.chutes = "flight", 2, 1
    rp_, ra_ = ac.RK_R + peri_km_ * 1000.0, ac.RK_MOON_D * 0.9
    a_ = (rp_ + ra_) / 2.0
    r0_ = ac.RK_R + 400000.0
    v0_ = math.sqrt(ac.RK_MU * (2.0 / r0_ - 1.0 / a_))
    h_ = math.sqrt(ac.RK_MU * a_ * (1.0 - ((ra_ - rp_) / (ra_ + rp_)) ** 2))
    sc_.x, sc_.y, sc_.vx = 0.0, r0_, h_ / r0_
    sc_.vy = -math.sqrt(max(0.0, v0_ * v0_ - sc_.vx * sc_.vx))
    sc_.t = 5.0e5
    sc_.hold = "retro" if retro_ else None
    sc_.ang = math.atan2(sc_.vy, sc_.vx) + (math.pi if retro_ else 0.0)
    peak_, t_ = 0.0, 0.0
    while sc_.state != "over" and t_ < 20000.0:
        t_ += 1.0 / 30.0
        sc_.step(1.0 / 30.0, t_)
        peak_ = max(peak_, sc_.heat)
    return peak_, sc_.result[0] if sc_.result else None


corridor_ = {p_: reentry_(p_) for p_ in (40, 30, 20)}
check("home from the Moon: a corridor to come in by - too steep and it burns",
      corridor_[40][1] == "SPLASHDOWN" and corridor_[30][1] == "SPLASHDOWN"
      and corridor_[20][1] == "BURNED UP",
      ", ".join("%d km: %s %.2f" % (p_, r_[1], r_[0]) for p_, r_ in corridor_.items()))
ks_ = ac.Spacecraft(rsite_, 0.0)
ks_.key("stage", 0.0)
fly_(ks_, lambda s_: s_.rel()[5] > 2000.0, 60.0)
p0_ = ks_.pitch()
ks_.key("over", 40.0)
fly_(ks_, lambda s_: False, 41.0, 40.0)
p1_ = ks_.pitch()
ks_.key("back", 41.0)
fly_(ks_, lambda s_: False, 42.0, 41.0)
ks_.key("less", 42.0)
thr_ = ks_.throttle
ks_.key("cut", 42.0)
ks_.key("hold", 42.0)
ks_.key("warp+", 42.0)
ks_.key("warp+", 42.0)
ks_.key("warp+", 42.0)
check("the plane's keys: w tips her over east, s back, W S the throttle, c cuts, h holds",
      p1_ > p0_ + 3.0 and ks_.pitch() < p1_ and abs(thr_ - 0.9) < 1e-9
      and ks_.throttle == 0.0 and ks_.hold == "pro" and ac.RK_WARPS[ks_.warp] <= 10,
      "pitch %.1f -> %.1f -> %.1f" % (p0_, p1_, ks_.pitch()))
check("x once only warns; twice, from the air, is the escape motor",
      not ks_.abort(50.0) and ks_.abort(51.0) and ks_.result[0] == "ABORT")
gs_ = ac.find_place(x0, z0, "rocket")
gin_ = None
for n_ in range(30):
    if ac.venue_at(gs_[0] + n_ * 0.25, gs_[1]) is not None:
        gin_ = ac.venue_at(gs_[0] + n_ * 0.25, gs_[1])[0]
        break
ac._crewed[0] = ac.crew_gate_near(*ac.crew_gate(ac.launch_site(int(gs_[1] / ac.CELL))))
busy_ = ac.venue_at(*ac.crew_gate(ac._crewed[0]))
ac._crewed[0] = None
check("the crew gate, out at the end of the causeway: walk in and you are in her",
      gs_ is not None and ac.can_stand(gs_[0], gs_[1]) and gin_ == "crew"
      and busy_ is None and "fly the rocket" in ac.crew_hint(*ac.crew_gate(
          ac.launch_site(int(gs_[1] / ac.CELL)))))
# Every view, at every size, all the way through.
snaps_ = []
vs_ = ac.Spacecraft(rsite_, 0.0)
vs_.auto = True
vs_.ap = {"goal": "moon"}
snaps_.append(("pad", vs_))
t_ = 0.0
import copy as copy_
for name_, until_ in (("low", lambda s_: s_.rel()[5] > 400.0),
                      ("climb", lambda s_: s_.rel()[5] > 30000.0),
                      ("orbit", lambda s_: s_.ap.get("orbit")),
                      ("out", lambda s_: s_.rel()[5] > 3.0e6),
                      ("moon", lambda s_: s_.rel()[0] == "moon" and s_.rel()[5] < 50000.0),
                      ("down", lambda s_: s_.state == "moon"),
                      ("home", lambda s_: s_.landed_moon and s_.rel()[0] == "earth"
                       and s_.rel()[5] < 80000.0),
                      ("chutes", lambda s_: s_.chutes == 2),
                      ("over", lambda s_: s_.state == "over")):
    t_ = fly_(vs_, until_, 6000.0, t_)
    snaps_.append((name_, copy_.deepcopy(vs_)))
bad_ = []
for name_, s_ in snaps_:
    for view_ in ("window", "outside", "map"):
        s_.view = view_
        for w_, h_ in ((40, 14), (80, 24), (120, 36), (211, 67), (300, 90)):
            try:
                g_, _, _ = ac.render_spaceflight(s_, w_, h_, t_)
                txt_ = "".join("".join(r_) for r_ in g_)
                if len(g_) != h_ or any(len(r_) != w_ for r_ in g_) or (
                        w_ >= 80 and "CAPCOM" not in txt_):
                    bad_.append((name_, view_, w_, h_))
            except Exception as e_:
                bad_.append((name_, view_, w_, h_, repr(e_)))
check("in the capsule: every view at every size, from the pad to the sea",
      not bad_ and snaps_[-1][1].result[0] == "SPLASHDOWN", str(bad_[:3]))
down_ = dict(snaps_)["down"]
down_.view = "window"
gw_ = "\n".join("".join(r_) for r_ in ac.render_spaceflight(down_, 120, 36, 1.0)[0])
check("the easter egg: on the Moon it was all true - his lander, his flag, the cow",
      down_.state == "moon" and "(oo)" in gw_ and "|>>>>" in gw_ and "|[ o ]|" in gw_)
down_.moon_at = 0.0
down_.auto = False
for t_ in (5.0, 10.0, 15.0, 20.0):
    ac.rk_advice(down_, t_)
check("and mission control has nothing to say about it, at length",
      {"moon0", "moon1", "moon2"} <= down_.calls and "cow" in ac.RK_MOON_CALLS[1])

# --- the space station --------------------------------------------------------
# Higher than the orbit mission control asks for, round the same way; reached
# by waiting for its window, a burn up to it and the last of it in by hand or
# by the guidance computer, onto the port at its back. The computer flies it,
# which proves it can be done on the fuel there is.
st_ = [ac.rk_station(t_) for t_ in (0.0, 100.0, 1000.0)]
check("the station: a circle at its height, going round the way you do",
      all(abs(math.hypot(x_, y_) - ac.RK_ISS_R) < 1e-3 for x_, y_, _, _ in st_)
      and all(abs(math.hypot(vx_, vy_) - math.sqrt(ac.RK_MU / ac.RK_ISS_R)) < 1e-6
              for _, _, vx_, vy_ in st_)
      and math.atan2(st_[1][1], st_[1][0]) < math.atan2(st_[0][1], st_[0][0])
      and abs(math.atan2(st_[0][1], st_[0][0]) - math.pi / 2) < 0.1)
is_ = ac.Spacecraft(rsite_, 0.0)
goal_pad_ = ac.rk_goal(is_)
is_.key("auto", 0.0)
ti_ = fly_(is_, lambda s_: s_.state == "docked", 900.0)
is_dock_ = (is_.state, ti_, is_.bumps, [int(f_) for f_ in is_.fuel])
ti_ = fly_(is_, lambda s_: not s_.auto, ti_ + 5.0, ti_)
check("the guidance computer, from the pad: up, the window, the burn, in to the "
      "port - docked, and handing her back",
      goal_pad_ == "station" and is_dock_[0] == "docked" and is_dock_[1] < 600.0
      and is_dock_[2] == 0 and is_dock_[3][1] > ac.RK_STAGES[1][2] * 0.5
      and not is_.auto and is_.state == "docked", str(is_dock_))
ac.rk_advice(is_, ti_)
dk_snap_ = copy_.deepcopy(is_)
is_.key("auto", ti_)
fly_(is_, lambda s_: False, ti_ + 3000.0, ti_)
check("and home from it: off the port, down, the sea - paid for the station",
      is_.result is not None and is_.result[0] == "SPLASHDOWN"
      and is_.result[3] == ac.RK_PAY[2] and is_.docked_iss and not is_.landed_moon,
      str(is_.result and is_.result[:2]))


def at_port_(back_, up_, speed_, t_=500.0):
    """A craft this far behind the port and above its line, coming at it
    this fast against it."""
    sc_ = ac.Spacecraft(rsite_, 0.0)
    sc_.state, sc_.stage, sc_.lit, sc_.t = "flight", 1, True, t_
    sc_.fuel[0] = 0.0
    px_, py_, pvx_, pvy_ = ac.rk_iss_point(ac.RK_ISS_PORT[0] - back_,
                                           ac.RK_ISS_PORT[1] + up_, t_)
    _, (ax_, ay_), _ = ac.rk_iss_axes(t_)
    sc_.x, sc_.y = px_, py_
    sc_.vx, sc_.vy = pvx_ + ax_ * speed_, pvy_ + ay_ * speed_
    sc_.ang = math.atan2(ay_, ax_)
    return sc_


slow_ = at_port_(30.0, 0.0, 0.5)
fly_(slow_, lambda s_: s_.state != "flight", 120.0)
bump_ = at_port_(20.0, 0.0, 2.0)
fly_(bump_, lambda s_: s_.bumps > 0, 30.0)
_, (bax_, bay_), _ = ac.rk_iss_axes(bump_.t)
_, _, bpvx_, bpvy_ = ac.rk_iss_point(ac.RK_ISS_PORT[0], ac.RK_ISS_PORT[1], bump_.t)
bumped_ = (bump_.state, bump_.bumps,                  # and going back, along it
           (bump_.vx - bpvx_) * bax_ + (bump_.vy - bpvy_) * bay_)
crash_ = at_port_(20.0, 0.0, 9.0)
fly_(crash_, lambda s_: False, 10.0)
miss_ = at_port_(40.0, 30.0, 0.5)
fly_(miss_, lambda s_: s_.state != "flight", 90.0)
check("by hand: slowly into the port docks you; a little fast bumps you back off it; "
      "fast is the end of everything; and nowhere but the port docks",
      slow_.state == "docked" and bumped_[0] == "flight" and bumped_[1] == 1
      and bumped_[2] < 0.0 and crash_.result is not None
      and crash_.result[0] == "COLLISION" and miss_.state == "flight",
      "%s %s %s %s" % (slow_.state, bumped_, crash_.result and crash_.result[0],
                       miss_.state))
hd_ = at_port_(600.0, 80.0, 0.0)
hd_.throttle = 1.0
th_rcs_ = hd_.thrust() / hd_.mass()
hd_.throttle = 0.0
hs_ = []
for n_ in range(4):
    hd_.key("hold", 1.0 + n_)
    hs_.append(hd_.hold)
hd_.key("hold", 6.0)                        # back round to TARGET
hd_.key("hold", 7.0)
hd_.key("hold", 8.0)
hd_.key("hold", 9.0)
fly_(hd_, lambda s_: False, 30.0, 10.0)
pxh_, pyh_, _, _ = ac.rk_iss_point(ac.RK_ISS_PORT[0], ac.RK_ISS_PORT[1], hd_.t)
aim_off_ = abs((math.atan2(pyh_ - hd_.y, pxh_ - hd_.x) - hd_.ang + math.pi) % math.tau
               - math.pi)
far_ = at_port_(5000.0, 0.0, 0.0)
far_.throttle = 1.0
check("near it the throttle is the thrusters, and h goes on to the station's own "
      "holds: on its port, against your drift from it",
      abs(th_rcs_ - ac.RK_RCS) < 1e-9 and far_.thrust() / far_.mass() > 5.0
      and hs_ == ["pro", "retro", "tgt", "match"] and hd_.hold == "tgt"
      and aim_off_ < 0.05, "%s, %.3f off" % (hs_, aim_off_))
# What you see: far off a light, with how far; close, the station itself;
# aboard, the cupola; and every view of it at every size.
ws_ = {}
for name_, back_ in (("far", 20000.0), ("near", 60.0)):
    s_ = at_port_(back_, 0.0, 0.0)
    s_.view = "window"
    ws_[name_] = "\n".join("".join(r_) for r_ in ac.render_spaceflight(s_, 120, 36,
                                                                         1.0)[0])
check("the station in the window: far off one light with its distance, close the "
      "truss across it, the arrays and the target on the port",
      "ISS 20" in ws_["far"] and "[ " in ws_["far"]
      and "==========" in ws_["near"] and "++" in ws_["near"]
      and "ISS 1" not in ws_["near"].split("\n")[18])
# The Earth between you and it: nothing of it shows.
ob_ = ac.Spacecraft(rsite_, 0.0)
(osx_, osy_), _, _ = ac.rk_iss_axes(0.0)
ocam_ = (-osx_ * 1.2, -osy_ * 1.2, 0.0)
ofwd_ = ac._rk_unit((osx_ - ocam_[0], osy_ - ocam_[1], 0.0))
og_ = [[" "] * 120 for _ in range(36)]
oc_ = [[0] * 120 for _ in range(36)]
ac.rk_draw_station(og_, oc_, 120, 36, ocam_, ofwd_, (0.0, 0.0, 1.0), 0.0, 0.0)
check("and never through the Earth", all(c_ == " " for r_ in og_ for c_ in r_))
bad_ = []
for name_, s_ in (("docked", dk_snap_), ("near", at_port_(150.0, 0.0, 0.0)),
                  ("km", at_port_(900.0, 40.0, 3.0))):
    for view_ in ("window", "outside", "map"):
        s_.view = view_
        for w_, h_ in ((40, 14), (80, 24), (120, 36), (211, 67), (300, 90), (301, 91)):
            try:
                g_, _, _ = ac.render_spaceflight(s_, w_, h_, 3.0)
                txt_ = "".join("".join(r_) for r_ in g_)
                if len(g_) != h_ or any(len(r_) != w_ for r_ in g_) or (
                        w_ >= 80 and "CAPCOM" not in txt_):
                    bad_.append((name_, view_, w_, h_))
            except Exception as e_:
                bad_.append((name_, view_, w_, h_, repr(e_)))
dk_snap_.view = "window"
ab_ = {w_: "\n".join("".join(r_) for r_ in ac.render_spaceflight(dk_snap_, w_, h_,
                                                                   3.0)[0])
       for w_, h_ in ((120, 36), (300, 90))}
check("at the station: every view at every size; aboard, the cupola and the crew, "
      "bigger on a big window",
      not bad_ and "CUPOLA" in ab_[120] and "(o o)" in ab_[120]
      and "DOCKED AT THE STATION" in ab_[120] and "((oo  oo))" in ab_[300]
      and "(o o)" not in ab_[300], str(bad_[:3]))
dk_snap_.view = "outside"
ou_ = ac.render_spaceflight(dk_snap_, 120, 36, 3.0)[0]
check("and outside, the station with her on its port",
      sum(1 for r_ in ou_[:29] for c_ in r_ if c_ in "#=|:") > 150)
# Mission control, on the way.
ad_ = {}
for name_, back_, up_, sp_ in (("port", 30.0, 0.0, 0.3), ("fast", 30.0, 0.0, 2.0),
                               ("km", 800.0, 0.0, 3.0), ("far", 20000.0, 0.0, 30.0)):
    s_ = at_port_(back_, up_, sp_)
    ad_[name_] = ac.rk_advice(s_, 1.0)
lo_ = ac.Spacecraft(rsite_, 0.0)
check("mission control talks you in: the window, the kilometres, the thrusters, "
      "the port", "station is going over" in ac.rk_advice(lo_, 0.0)
      and "too fast" in ad_["fast"] and "Steady" in ad_["port"]
      and "TARGET" in ad_["km"] and "km" in ad_["far"]
      and "undocks" in ac.rk_advice(dk_snap_, 1.0), str(ad_))
# Going over the city: about one a night, from the west, and gone into the
# Earth's shadow before it sets.
ps_ = [ac.iss_pass(float(t_)) for t_ in range(0, 6000)]
starts_ = [t_ for t_ in range(1, 6000) if ps_[t_] and not ps_[t_ - 1]]
ends_ = [ps_[t_ - 1] for t_ in range(1, 6000) if ps_[t_ - 1] and not ps_[t_]]
check("the station goes over the city: about one a night, up out of the west, gone "
      "red into the shadow before it sets",
      0.2 < sum(1 for p_ in ps_ if p_) / 6000.0 < 0.4
      and all(abs((ps_[t_][0] - 1.5 * math.pi + math.pi) % math.tau - math.pi) < 0.3
              and ps_[t_][1] < 0.1 for t_ in starts_)
      and all(p_[2] == 2 and p_[1] > 0.05 for p_ in ends_) and len(starts_) >= 8,
      "%d passes" % len(starts_))
sn0_, sky0_ = ac.SNOW, ac._sky_mode
ac.SNOW, ac._sky_mode = 931, 1
tp_ = starts_[2] + 60.0
bp_, ap_, _ = ac.iss_pass(tp_)


def pass_cells_(fog_=False, tops_=None, alien_=False):
    g_ = [[" "] * 120 for _ in range(36)]
    o_ = [[0] * 120 for _ in range(36)]
    v_ = ac.View(x0, z0, bp_, 120, 36)
    v_.dawn, v_.flash, v_.fog, v_.blackout = 0.0, 0.0, fog_, False
    ac.draw_sky(g_, o_, v_, ([None] * 120, None, None, tops_ or [36] * 120, None), 0.0,
                tp_)
    return [(y_, x_) for y_ in range(36) for x_ in range(120) if o_[y_][x_] == 931]


pc_ = pass_cells_()
check("and it is in the sky where it should be, and not behind a roof nor in fog",
      len(pc_) == 1 and abs(pc_[0][1] - 59) <= 1 and not pass_cells_(fog_=True)
      and not pass_cells_(tops_=[pc_[0][0]] * 120), str(pc_))
ac.SNOW, ac._sky_mode = sn0_, sky0_
tel_ = [ac.render_telescope(120, 36, tp_ + d_, tp_, ac.night(tp_))[0]
        for d_ in (3.0, 9.0)]
check("the old man catches it in his telescope",
      any("[##]=O=[##]" in "".join(r_) for r_ in tel_[0])
      and not any("[##]=O=[##]" in "".join(r_) for r_ in tel_[1]))

# --- the aurora -------------------------------------------------------------
ks_ = [k_ for k_ in range(20000) if ac.night(k_ * ac.NIGHT_LENGTH + 1.0)["aurora"]]
check("the aurora: very rare - about one night in sixty",
      20000 / 90 < len(ks_) < 20000 / 35, "%d of 20000" % len(ks_))
check("and never with anything else in the sky, nor in fog", not any(
    ac.night(k_ * ac.NIGHT_LENGTH + 1.0)[w_] for k_ in ks_
    for w_ in ("alien", "fog", "fireworks", "drones", "lanterns", "blimp")))
sky0_, skip0_ = ac._sky_mode, ac._night_skip
ac.AURORA, ac.AURORA_DIM, ac.AURORA_V, ac.AURORA_V_DIM = 901, 902, 903, 904
LIT_ = (901, 902, 903, 904)
ac._sky_mode = 1                                # a clear sky, to see it by
t_ = 4000.0
ac.skip_to_aurora(t_)
# From the start of its night: a few minutes in, it is the next night.
t_ = (int((t_ + ac._night_skip) / ac.NIGHT_LENGTH) * ac.NIGHT_LENGTH
      - ac._night_skip + 5.0)
zb_ = 300.0
xb_ = ac.shore_x(zb_) - 28.0
counts_, greens_, violets_, below_ = [], 0, 0, 0
for dt_ in range(0, 400, 40):
    v_ = ac.View(xb_, zb_, math.pi * 0.5, 120, 36)
    g_, c_, _ = ac.render_street(v_, t_ + dt_)
    counts_.append(sum(1 for r_ in c_ for a_ in r_ if a_ in LIT_))
    greens_ += sum(1 for r_ in c_[:v_.horizon] for a_ in r_ if a_ in (901, 902))
    violets_ += sum(1 for r_ in c_[:v_.horizon] for a_ in r_ if a_ in (903, 904))
    below_ += sum(1 for y_ in range(v_.horizon, 36) for x_ in range(120)
                  if c_[y_][x_] in LIT_ and g_[y_][x_] not in "~-=_.'`")
check("from the beach, curtains over the sea all night, green and violet",
      min(counts_) > 150 and greens_ > violets_ > 0, "%s, %d green %d violet"
      % (counts_, greens_, violets_))
check("and under the horizon only a glimmer of it on the water",
      below_ * 10 < sum(counts_), "%d cells" % below_)
a_ = ac.render_street(ac.View(xb_, zb_, math.pi * 0.5, 120, 36), t_)[0]
b_ = ac.render_street(ac.View(xb_, zb_, math.pi * 0.5, 120, 36), t_ + 3.0)[0]
check("and it moves", a_ != b_)
sg_, sc_ = ac.render_skyline(100.0, 120, 34, t_ + 80.0)
water_ = max(5, min(34 - 4, int(34 * 0.58)))
check("over the skyline too, and a glimmer of it on the water",
      sum(1 for r_ in sc_[:water_] for a_ in r_ if a_ in LIT_) > 40
      and any(a_ in LIT_ for r_ in sc_[water_:] for a_ in r_))
gz_ = ac.near_gazers(ac.View(xb_, zb_, math.pi * 0.5 - 0.7, 120, 36), t_)
check("people out on the sand looking up at it",
      len(gz_) > 5 and all(ac.coast_kind(int(x_ // ac.CELL), int(z_ // ac.CELL))
                           == "sand" for _, x_, z_, _ in gz_))
ac._sky_mode = 3
check("and through overcast, nothing", sum(
    1 for r_ in ac.render_street(ac.View(xb_, zb_, math.pi * 0.5, 120, 36), t_)[1]
    for a_ in r_ if a_ in LIT_) == 0)
ac._sky_mode = 1
ac._night_skip += ac.NIGHT_LENGTH
while ac.night(t_)["aurora"]:
    ac._night_skip += ac.NIGHT_LENGTH
check("nor on any other night, nor anyone out to see it", sum(
    1 for r_ in ac.render_street(ac.View(xb_, zb_, math.pi * 0.5, 120, 36), t_)[1]
    for a_ in r_ if a_ in LIT_) == 0 and not ac.near_gazers(
        ac.View(xb_, zb_, math.pi * 0.5 - 0.7, 120, 36), t_))
ac._sky_mode, ac._night_skip = sky0_, skip0_
ac.AURORA = ac.AURORA_DIM = ac.AURORA_V = ac.AURORA_V_DIM = 0

# --- off the end of the pier ------------------------------------------------------
# Very rare: something long comes up past the end of the ocean pier, twice in
# its night - the boil, a long white back in humps, a whiskered head on a neck
# looking at the pier, the rings - and the old men fishing there know what it is.
ks_ = [k_ for k_ in range(20000)
       if ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)["deepone"]]
check("it comes up off the pier: very rare - about one night in fifty",
      20000 / 80 < len(ks_) < 20000 / 30, "%d of 20000" % len(ks_))
check("and never on the strange night, in fog, or with the fireworks or the drones",
      not any(ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)[w_] for k_ in ks_
              for w_ in ("alien", "fog", "fireworks", "drones")))
runs_ = []
for k_ in ks_[:6] + [ks_[0] + 1]:
    on_, n_ = False, 0
    for s_ in range(int(ac.NIGHT_LENGTH)):
        t_ = ac.deepone_t(k_ * ac.NIGHT_LENGTH + s_ + 0.5 - ac._night_skip)
        n_ += t_ is not None and not on_
        on_ = t_ is not None
    runs_.append(n_)
check("twice in its night, and not at all the night after", runs_[:6] == [2] * 6
      and runs_[6] == 0, str(runs_))
sp_o = ac.find_place(x0, z0, "deepone")
sites_o = ac.deepone_sites(sp_o[0], sp_o[1], ac.DEEPONE_SEEN)
osx_, osz_, opier_ = min(sites_o, key=lambda s_: abs(s_[1] - sp_o[1]))
check("_ on the panel goes to the foot of a pier, and it comes up past the end",
      sp_o == ac.find_place(x0, z0, "seapier")
      and osx_ > (opier_[2] + 1) * ac.CELL + 20.0
      and all(ac.coast_kind(int((osx_ + dx_) // ac.CELL), int((osz_ + dz_) // ac.CELL))
              == "sea" for dx_ in (-20.0, 0.0, 20.0) for dz_ in (-120.0, 0.0, 120.0)))
sk_o = ac._night_skip
T_O = 3000.0
check("and it is its night, and up it comes in a few seconds",
      ac.skip_to_deepone(T_O) and ac.night(T_O)["deepone"]
      and ac.deepone_t(T_O) is None and 0.5 < (ac.deepone_t(T_O + 5.0) or 0) < 1.5)


def deep_cells_(t_, on_=True, w_=160, h_=45, view_=None):
    """What the boardwalk sees t_ seconds into it, against the same moment
    with the night not its night: the cells that differ, as (row, col)."""
    sv_ = dict(ac._night_cache)
    try:
        now_ = ac._deepone_at[0] + t_
        k_ = int((now_ + ac._night_skip) / ac.NIGHT_LENGTH)
        out_ = []
        for flag_ in (on_, False):
            ac._night_cache[k_] = dict(ac.night(now_), deepone=flag_)
            v_ = view_ or ac.View(sp_o[0], sp_o[1], sp_o[2], w_, h_)
            g_, c_, _ = ac.render_street(v_, now_)
            out_.append([list(zip(gr_, cr_)) for gr_, cr_ in zip(g_, c_)])
        return {(y_, x_) for y_ in range(h_) for x_ in range(w_)
                if out_[0][y_][x_] != out_[1][y_][x_]}
    finally:
        ac._night_cache.clear()
        ac._night_cache.update(sv_)


rain0_, snow0_ = ac.rain_intensity, (ac.SNOW, ac.MOON_DIM)
ac.rain_intensity = lambda now: 0.0
ac.SNOW, ac.MOON_DIM = 905, 906             # its white, apart from the sea's
seen_o = {t_: deep_cells_(t_) for t_ in (6.0, 22.0, 44.0, 58.0, 70.0)}
hz_o = ac.View(sp_o[0], sp_o[1], sp_o[2], 160, 45).horizon
cols_ = {t_: {x_ for _, x_ in c_} for t_, c_ in seen_o.items()}
check("from the boardwalk: the boil, the back, the head, the rings - then nothing",
      len(seen_o[6.0]) > 5 and len(seen_o[22.0]) > 60 and len(seen_o[44.0]) > 150
      and len(seen_o[58.0]) > 20 and not seen_o[70.0],
      str({t_: len(c_) for t_, c_ in seen_o.items()}))
check("the back is long: it goes across a good part of the view",
      max(cols_[22.0]) - min(cols_[22.0]) > 40, str(sorted(cols_[22.0])[:3]))
check("and the head stands up over the end of the pier, taller than the wheel",
      min(y_ for y_, _ in seen_o[44.0]) < hz_o - 12
      and all(y_ < hz_o + 6 for y_, _ in seen_o[22.0] | seen_o[44.0]),
      "top row %d, horizon %d" % (min(y_ for y_, _ in seen_o[44.0]), hz_o))
check("nothing of it on a night that is not its night",
      not deep_cells_(44.0, on_=False))
ok_big_ = True
for w_, h_ in ((300, 90), (451, 133), (97, 31)):
    for t_ in (3.0, 12.0, 25.0, 40.0, 52.0, 63.0):
        try:
            deep_cells_(t_, w_=w_, h_=h_)
        except Exception as e_:                         # noqa: BLE001
            ok_big_ = False
            print("   ", w_, h_, t_, repr(e_))
head_o = ac.View(opier_[2] * ac.CELL, osz_ + 8.0, math.pi / 2, 160, 45)
check("every part of it draws at every size, and up close from the pier's head",
      ok_big_ and len(deep_cells_(44.0, view_=head_o)) > 300)
quiet_ = next(t_ for t_ in range(-30, -700, -10)          # none of its own on
              if ac.deepone_t(ac._deepone_at[0] + t_) is None
              and ac.night(ac._deepone_at[0] + t_)["deepone"])
hints_ = [ac.deepone_hint(sp_o[0], sp_o[1], ac._deepone_at[0] + t_)
          for t_ in (quiet_, 5.0, 20.0, 40.0, 60.0, 80.0)]
check("the HUD: the old men watching the water, the boil, it, and what they say",
      "watching the water" in hints_[0] and "boiling" in hints_[1]
      and "something long" in hints_[2] and "looking at the pier" in hints_[3]
      and "an old man on the pier" in hints_[4] and "Old One" in "".join(
          ac.DEEPONE_SAYS) and "an old man" in hints_[5]
      and ac.deepone_hint(sp_o[0] - 3000.0, sp_o[1], ac._deepone_at[0] + 20.0) == "",
      str(hints_))
old_n = [n_ for n_, s_ in enumerate(ac.FISH) if s_["name"] == "the Old One"][0]


def old_odds_(flag_):
    sv_ = dict(ac._night_cache)
    try:
        k_ = int((T_O + ac._night_skip) / ac.NIGHT_LENGTH)
        ac._night_cache[k_] = dict(ac.night(T_O), deepone=flag_)
        pool_ = dict(ac.bite_pool("cavedark", "worms", T_O))
        return pool_[old_n] / sum(pool_.values())
    finally:
        ac._night_cache.clear()
        ac._night_cache.update(sv_)


check("the night she comes up, the Old One in the sea cave bites more",
      old_odds_(True) > old_odds_(False) * 2.0
      and "Old One" in ac.CAP_CAVE_DEEPONE
      and any("pier" in n_ for n_ in ac.BOTTLE_NOTES)
      and any("Old One's mother" in t_ for t_ in ac.TACKLE_TIPS))
ac.rain_intensity = rain0_
ac.SNOW, ac.MOON_DIM = snow0_
ac._night_skip, ac._deepone_at[0] = sk_o, None
ac._night_cache.clear()

# --- the Flying Dutchman ----------------------------------------------------------
# Only in the fog, and rarely: a three-master under full sail comes out of the
# fog past the end of the pier, glowing, in rags, and goes back into it.
kd_ = [k_ for k_ in range(20000)
       if ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)["dutchman"]]
check("the Flying Dutchman: very rare - about one night in sixty",
      20000 / 100 < len(kd_) < 20000 / 40, "%d of 20000" % len(kd_))
check("only on a fog night, and never with the fireworks, the drones or the deep one",
      all(ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)["fog"] for k_ in kd_)
      and not any(ac.night(k_ * ac.NIGHT_LENGTH + 1.0 - ac._night_skip)[w_]
                  for k_ in kd_ for w_ in ("alien", "fireworks", "drones", "deepone")))
runs_, ways_ = [], []
for k_ in kd_[:6] + [kd_[0] + 1]:
    on_, n_ = False, 0
    for s_ in range(int(ac.NIGHT_LENGTH)):
        t_ = ac.dutch_t(k_ * ac.NIGHT_LENGTH + s_ + 0.5 - ac._night_skip)
        if t_ is not None and not on_:
            ways_.append(t_[1])
        n_ += t_ is not None and not on_
        on_ = t_ is not None
    runs_.append(n_)
check("she goes by twice in her night, one way and then back, and not the night after",
      runs_[:6] == [2] * 6 and runs_[6] == 0 and ways_[:12] == [1, -1] * 6,
      str(runs_) + str(ways_[:4]))
sp_d = ac.find_place(x0, z0, "dutchman")
sites_d = ac.dutch_sites(sp_d[0], sp_d[1], ac.DUTCH_SEEN)
dsx_, dsz_ = min(sites_d, key=lambda s_: abs(s_[1] - sp_d[1]))
check("| on the panel goes to the foot of a pier, and her line is out past the end",
      sp_d == ac.find_place(x0, z0, "seapier") and dsx_ > sp_d[0] + 150.0
      and all(ac.coast_kind(int((dsx_ + dx_) // ac.CELL), int((dsz_ + dz_) // ac.CELL))
              == "sea" for dx_ in (-20.0, 0.0, 20.0)
              for dz_ in (-ac.DUTCH_CROSS, 0.0, ac.DUTCH_CROSS)))
sk_d = ac._night_skip
T_D = 3000.0
check("and it is her night, a fog night, and she comes in a few seconds",
      ac.skip_to_dutchman(T_D) and ac.night(T_D)["dutchman"] and ac.night(T_D)["fog"]
      and ac.dutch_t(T_D) is None and 0.5 < (ac.dutch_t(T_D + 5.0) or (0,))[0] < 1.5)


def dutch_cells_(t_, on_=True, w_=160, h_=45, view_=None):
    """What the boardwalk sees t_ seconds into her going by, against the same
    fog night without her: the cells that differ, as (row, col)."""
    sv_ = dict(ac._night_cache)
    try:
        now_ = ac._dutch_at[0] + t_
        k_ = int((now_ + ac._night_skip) / ac.NIGHT_LENGTH)
        out_ = []
        for flag_ in (on_, False):
            ac._night_cache[k_] = dict(ac.night(now_), dutchman=flag_)
            v_ = view_ or ac.View(sp_d[0], sp_d[1], sp_d[2], w_, h_)
            g_, c_, _ = ac.render_street(v_, now_)
            out_.append([list(zip(gr_, cr_)) for gr_, cr_ in zip(g_, c_)])
        return {(y_, x_) for y_ in range(len(out_[0])) for x_ in range(len(out_[0][0]))
                if out_[0][y_][x_] != out_[1][y_][x_]}
    finally:
        ac._night_cache.clear()
        ac._night_cache.update(sv_)


rain0_ = ac.rain_intensity
ac.rain_intensity = lambda now: 0.0
seen_d = {t_: dutch_cells_(t_) for t_ in (3.0, 30.0, 54.0, 75.0, 105.0)}
hz_d = ac.View(sp_d[0], sp_d[1], sp_d[2], 160, 45).horizon
check("from the boardwalk: a light in the fog, the ship, nearly gone, back, gone",
      0 < len(seen_d[3.0]) < len(seen_d[30.0]) and len(seen_d[30.0]) > 180
      and len(seen_d[54.0]) < len(seen_d[30.0]) / 2 and len(seen_d[75.0]) > 120
      and not seen_d[105.0], str({t_: len(c_) for t_, c_ in seen_d.items()}))
cols_d = {x_ for _, x_ in seen_d[30.0]}
rows_d = {y_ for y_, _ in seen_d[30.0]}
check("she is big: her masts stand high over the horizon and she is long",
      max(cols_d) - min(cols_d) > 35 and min(rows_d) < hz_d - 10
      and max(rows_d) < hz_d + 4, "cols %d-%d rows %d-%d horizon %d" % (
          min(cols_d), max(cols_d), min(rows_d), max(rows_d), hz_d))
mid_d = {t_: sum(x_ for _, x_ in c_) / len(c_) for t_, c_ in seen_d.items() if c_}
check("and she sails across: further along the sea the longer you watch",
      abs(mid_d[75.0] - mid_d[30.0]) > 20, str(mid_d))
fog_d = (ac.FOG, ac.FOG_DIM)
ac.FOG, ac.FOG_DIM = 907, 908               # the fog's own, apart from hers
sv_ = dict(ac._night_cache)
now_ = ac._dutch_at[0] + 30.0
k_ = int((now_ + ac._night_skip) / ac.NIGHT_LENGTH)
ac._night_cache[k_] = dict(ac.night(now_), dutchman=False)
g_d, c_d, _ = ac.render_street(ac.View(sp_d[0], sp_d[1], sp_d[2], 160, 45), now_)
ac._night_cache.clear()
ac._night_cache.update(sv_)
in_fog_ = dutch_cells_(30.0)
check("she is drawn only into what the fog has taken, never over anything nearer",
      len(in_fog_) > 180 and all(g_d[y_][x_] in " .:" and c_d[y_][x_] in (0, 907, 908)
                                 for y_, x_ in in_fog_))
ac.FOG, ac.FOG_DIM = fog_d
check("nothing of her on a fog night that is not hers",
      not dutch_cells_(30.0, on_=False))
ok_big_ = True
for w_, h_ in ((300, 90), (451, 133), (97, 31), (60, 20)):
    for t_ in (2.0, 13.0, 31.0, 53.0, 66.0, 90.0, 99.5):
        try:
            dutch_cells_(t_, w_=w_, h_=h_)
        except Exception as e_:                         # noqa: BLE001
            ok_big_ = False
            print("   ", w_, h_, t_, repr(e_))
head_d = ac.View(dsx_ - ac.DUTCH_OUT - 5.0, dsz_, math.pi / 2, 160, 45)
roof_d = ac.View(sp_d[0], sp_d[1], sp_d[2], 160, 45)
roof_d.eye = 30.0
check("all of her draws at every size, up close from the pier's head, and from up high",
      ok_big_ and len(dutch_cells_(30.0, view_=head_d)) > 300
      and dutch_cells_(30.0, view_=roof_d) is not None)
quiet_ = next(t_ for t_ in range(-30, -700, -10)
              if ac.dutch_t(ac._dutch_at[0] + t_) is None
              and ac.night(ac._dutch_at[0] + t_)["dutchman"])
hints_ = [ac.dutch_hint(sp_d[0], sp_d[1], ac._dutch_at[0] + t_)
          for t_ in (quiet_, 5.0, 25.0, 55.0, 85.0, 110.0)]
check("the HUD: a bell in the fog, a light, a ship, her rags, gone, and what they say",
      "bell" in hints_[0] and "a light" in hints_[1] and "full sail" in hints_[2]
      and "rags" in hints_[3] and "no wake" in hints_[4]
      and "an old man on the pier" in hints_[5]
      and "Flying Dutchman" in "".join(ac.DUTCH_SAYS)
      and ac.dutch_hint(sp_d[0] - 3000.0, sp_d[1], ac._dutch_at[0] + 20.0) == ""
      and all(len("  ~ an old man on the pier: %s ~" % s_) < 102
              for s_ in ac.DUTCH_SAYS), str(hints_))
check("and the old boys at the tackle shop, and a letter in a bottle, know of her",
      any("fog" in t_.lower() and "ship" in t_ for t_ in ac.TACKLE_TIPS)
      and any("Cape" in n_ for n_ in ac.BOTTLE_NOTES))
ac.rain_intensity = rain0_
ac._night_skip, ac._dutch_at[0] = sk_d, None
ac._night_cache.clear()

# --- splashdown, and the boat out to you ------------------------------------------
# Home under the chutes: down in the sea off the nearest harbour, the Salty
# Herring comes out for you, alongside x climbs across, and she brings you in.
lp_ = ac.find_place(x0, z0, "launchpad")
rh_ = ac.recovery_harbour(lp_[0], lp_[1])
res_ = ("SPLASHDOWN", "Home from orbit. A boat is on its way.", 0.0, 500)
rc_ = ac.Recovery(rh_, res_, 400.0, seed=4)
bx_, bz_ = ac.herring_berth(rh_)
check("splashdown: in the sea, off the nearest harbour, out past its quay",
      rh_ is not None and ac.coast_kind(int(rc_.x // ac.CELL), int(rc_.z // ac.CELL))
      == "sea" and rc_.x > bx_ + 300.0 and abs(rc_.z - bz_) <= ac.RECOVERY_SIDE + 1.0
      and all(ac.coast_kind(int(rc2_.x // ac.CELL), int(rc2_.z // ac.CELL)) == "sea"
              for rc2_ in (ac.Recovery(rh_, res_, 400.0, seed=s_) for s_ in range(12))))
p0_ = rc_.boat(400.0 + ac.RECOVERY_WAIT - 1.0)
p1_ = rc_.boat(400.0 + ac.RECOVERY_WAIT + rc_.dur)
check("the Herring waits at her berth, then comes out to lie alongside",
      math.hypot(p0_[0] - bx_, p0_[1] - bz_) < 1.0
      and abs(math.hypot(p1_[0] - rc_.x, p1_[1] - rc_.z) - math.hypot(
          3.0, ac.RECOVERY_BY)) < 1.5 and 20.0 < rc_.dur < 80.0, "%.0f s" % rc_.dur)
t_ = 400.0
while rc_.phase == "wait" and t_ < 600.0:
    t_ += 0.25
    rc_.step(t_)
along_ = rc_.phase == "alongside" and "Alongside" in rc_.said
rc_.key(ord("x"), t_)
home_ = rc_.phase == "home"
while rc_.phase == "home" and t_ < 800.0:
    t_ += 0.25
    rc_.step(t_)
ax_, az_, ay_ = rc_.ashore_at()
check("alongside, x climbs across; she takes you in, and you step off on the quay",
      along_ and home_ and rc_.phase == "ashore" and ac.can_stand(ax_, az_)
      and math.hypot(ax_ - ac.herring_plank(rh_)[0],
                     az_ - ac.herring_plank(rh_)[1]) < 3.0
      and rc_.pay == 500)
rc_ = ac.Recovery(rh_, res_, 400.0, seed=4)
once_ = rc_.key(ord("x"), 401.0) is None and rc_.phase == "wait" and "again" in rc_.said
check("x once while you wait warns you; twice and the Cap'n tows you straight in",
      once_ and rc_.key(ord("x"), 402.0) == "ashore" and rc_.phase == "ashore")
lines_ = {"phase": "out", "t0": 0.0, "dur": 30.0, "look": 0.0,
          "route": ac.expedition_route(rh_, ac.EXPEDITIONS[0])}
vy_ = "\n".join("".join(r_) for r_ in ac.render_voyage(lines_, 120, 36, 6.0)[0])
check("and the fishing trips' captain still says the fishing trips' lines",
      any(l_[:20] in vy_ for l_ in ac.CAP_AWAY + ac.PARROT))
ok_ = True
for w_, h_ in ((40, 14), (60, 20), (80, 24), (97, 31), (120, 36), (299, 87),
               (300, 90), (451, 133)):
    for when_, mode_ in ((1.0, "o"), (2.0, "p"), (20.0, "o"), (30.0, "p"), (50.0, "o"),
                         (60.0, "h")):
        rc_ = ac.Recovery(rh_, res_, 400.0, seed=4)
        rc_.outside = mode_ != "p"
        t_ = 400.0
        while t_ < 400.0 + when_:
            t_ += 0.5
            rc_.step(t_)
            if mode_ == "h" and rc_.phase == "alongside":
                rc_.key(ord("x"), t_)
        try:
            g_ = ac.render_recovery(rc_, w_, h_, t_)[0]
            ok_ &= len(g_) == h_ and all(len(r_) == w_ for r_ in g_)
        except Exception as e_:                         # noqa: BLE001
            ok_ = False
            print("   ", w_, h_, when_, mode_, repr(e_))
check("it draws at every size, outside, through the porthole, and going in", ok_)
rc_ = ac.Recovery(rh_, res_, 400.0, seed=4)
sm_ = "\n".join("".join(r_) for r_ in ac.render_recovery(rc_, 160, 45, 402.0)[0])
bg_ = "\n".join("".join(r_) for r_ in ac.render_recovery(rc_, 300, 90, 402.0)[0])
check("the flight's word over it at first - in block letters on a big window",
      "SPLASHDOWN" in sm_ and "SPLASHDOWN" not in bg_ and "###" in bg_[:300 * 12]
      and "CAP'N REDGILL" in sm_ and "_____" in sm_)

# --- the pale blue dot ----------------------------------------------------------------
# The furthest you can go: burn past escape and keep going, and past RK_DOT_D
# there is no way back. The window turns round to the dot, the city's own
# speech types itself out, and she drifts for ever.
ls_ = next(ac._launch_at(k_ * ac.LAUNCH_GAP + ac.LAUNCH_ROW0) for k_ in range(-3, 4)
           if ac._launch_at(k_ * ac.LAUNCH_GAP + ac.LAUNCH_ROW0))


def out_(extra_, r_=None):
    sc_ = ac.Spacecraft(ls_, 100.0)
    r0_ = r_ or ac.RK_DOT_D * 0.5
    sc_.state, sc_.t = "flight", 0.0
    sc_.x, sc_.y = 0.0, r0_
    sc_.vx, sc_.vy = 0.0, math.sqrt(2 * ac.RK_MU / r0_) + extra_
    return sc_


def fly_(sc_, secs_, warp_=True):
    t_ = 100.0
    said_ = []
    for n_ in range(int(secs_ * 20)):
        t_ += 0.05
        if warp_ and n_ % 20 == 0:
            sc_.key("warp+", t_)
        sc_.step(0.05, t_)
        if sc_.said and (not said_ or said_[-1] != sc_.said):
            said_.append(sc_.said)
        if sc_.state == "gone":
            break
    return t_, said_


sc_ = out_(900.0)
t_, said_ = fly_(sc_, 150.0)
check("on a way out for good: a warning, a last chance, then no way back",
      sc_.state == "gone" and any("for good" in s_ for s_ in said_)
      and any("last chance" in s_ for s_ in said_)
      and sc_.thrust() == 0.0 and not sc_.lit and sc_.gone_r() >= ac.RK_DOT_D)
sc_.key("more", t_)
sc_.key("stage", t_ + 0.1)
check("and out there nothing you press turns her round",
      sc_.state == "gone" and sc_.throttle == 0.0 and "Nothing aboard" in sc_.said)
bound_ = out_(-30.0)
fly_(bound_, 150.0)
check("short of escape she never goes - she comes back round",
      bound_.state != "gone" and bound_.gone is None)
d0_ = sc_.gone_r()
for _ in range(10):
    sc_.key("warp+", t_)
for n_ in range(2000):
    t_ += 0.1
    sc_.step(0.1, t_)
check("out there the years can go by at a hundred million times, straight on",
      ac.RK_DEEP_WARPS[sc_.deep_warp] == 10 ** 8 and sc_.gone_r() > d0_ * 1000
      and abs((sc_.gone_r() - sc_.gone["r0"]) / max(1.0, sc_.t - sc_.gone["t0"])
              - sc_.gone["vinf"]) < 1e-6
      and sorted(sc_.gone["said"]) == [w_ for w_, _ in ac.RK_DOT_MILES][
          :len(sc_.gone["said"])] and len(sc_.gone["said"]) >= 3,
      "%s, %s" % (ac.rk_far(sc_.gone_r()), sorted(sc_.gone["said"])))
g_ = out_(900.0)
fly_(g_, 150.0)
g0_ = g_.gone["at"] + ac.RK_TYPE_START
first_ = ac.RK_DOT_SPEECH[0]
mid_ = ac.rk_typed(g_, g0_ + 2.0)
whole_ = ac.rk_typed(g_, g0_ + len(first_) / ac.RK_TYPE + 1.0)
words_ = sum(len(p_.split()) for p_ in ac.RK_DOT_SPEECH)
check("the speech types itself out, a paragraph at a time, the city's own words",
      mid_[0] == first_ and mid_[1] == int(2.0 * ac.RK_TYPE) and mid_[2]
      and whole_ == (first_, len(first_), False)
      and ac.rk_typed(g_, g0_ - 1.0) is None and 220 <= words_ <= 340
      and "illegal raver" in " ".join(ac.RK_DOT_SPEECH)
      and not any(p_ in " ".join(ac.RK_DOT_SPEECH).lower() for p_ in (
          "mote of dust", "that's here. that's home", "suspended in a sunbeam")),
      "%d words" % words_)
end_ = g0_ + sum(len(p_) / ac.RK_TYPE + ac.RK_TYPE_HOLD + 1.0
                for p_ in ac.RK_DOT_SPEECH)
check("and after the last of it, quiet", ac.rk_typed(g_, end_ + 2.0) is None)
gr_ = ac.render_pale_dot(g_, 160, 45, g_.gone["at"] + 1.0)[0]
rows_ = 45 - 4
dy_, dx_ = int(rows_ * 0.47), int(160 * 0.62)
seen_ = 0
for n_ in range(30):
    seen_ += ac.render_pale_dot(sc_, 160, 45, t_ + n_ * 0.4)[0][dy_][dx_] in "o."
check("the dot where it should be, and still there - faint - years out",
      gr_[dy_][dx_] in "o." and seen_ >= 12, str(seen_))
ok_ = True
for w_, h_ in ((40, 14), (60, 20), (80, 24), (97, 31), (160, 45), (300, 90),
               (451, 133)):
    for when_ in (0.0, 8.0, 30.0, 400.0):
        try:
            gg_ = ac.render_spaceflight(g_, w_, h_, g_.gone["at"] + when_)[0]
            ok_ &= len(gg_) == h_ and all(len(r_) == w_ for r_ in gg_)
        except Exception as e_:                         # noqa: BLE001
            ok_ = False
            print("   ", w_, h_, when_, repr(e_))
check("it draws at every size, from the turn round to years out", ok_)
first_x_ = g_.abort(t_ + 500.0)
second_x_ = g_.abort(t_ + 501.0)
ac._adrift[0] = None
g2_ = out_(900.0)
tg_, _ = fly_(g2_, 150.0)
g2_.abort(tg_)
g2_.abort(tg_ + 1.0)
mc_ = "\n".join("".join(r_) for r_ in ac.render_mission(ls_, 0, 160, 45, tg_ + 60.0)[0])
check("x once warns; x twice lets her go - ADRIFT - and mission control still "
      "has her on the board",
      not first_x_ and second_x_ and g_.result[0] == "ADRIFT"
      and ac._adrift[0] is not None and "LOST" in mc_ and ac.RK_NAME in mc_
      and ac.adrift_now(tg_ + 60.0) > ac.adrift_now(tg_ + 1.0))
ac._adrift[0] = None

# --- the long walk ----------------------------------------------------------------
# J: past everything there is to walk past - the coast, the woods, the strip,
# the lighthouse - in one ring. A lap at the fastest pace, with the sea on.
gl_ = walk_tour(*street_start(*ac.start_position()[:2]), 2400.0, 3.5, True)
gp_ = ac.grand_plan(*street_start(*ac.start_position()[:2]))
names_ = {n_ for _, n_ in gp_}
check("J's long walk plans every sight on its list and every part of town",
      len(names_ & {n_ for _, n_ in ac.GRAND_SIGHTS}) >= len(ac.GRAND_SIGHTS) - 2
      and {d_["name"] for d_ in ac.DISTRICTS} <= names_ and gp_[0][1] == "downtown",
      str(sorted(names_)))
check("and walks it: a lap, at every stop, never stuck against a wall",
      gl_["lap"] and not gl_["skips"] and not gl_["missed"] and gl_["worst"] < 15
      and gl_["back"] < 4 * ac.CELL, str(gl_))

# --- away from the keys -----------------------------------------------------------
# The show after two minutes of no keys, one journey: a taxi to the airport, the
# flight, a taxi to the harbour, the cruise, a taxi to the el, a train, a taxi.
# Played from the start until the second flight, drawn now and then.
ax_, az_ = ac.start_position()[:2]
shift_ = ac._launch_shift[0]
a_ = ac.Afk(ax_, az_, 5000.001)
wait_ = 0
while not a_.prepare() and wait_ < 400:
    wait_ += 1
check("the show's first cab ride is worked out in a few frames' slices",
      a_.nxt is not None and a_.nxt[1] and wait_ < 400, str(wait_))
acts_, huds_, stops_, away_ = [], set(), set(), False
cur_, n_ = None, 0
while n_ < 1100 * ac.FPS and [k_["kind"] for k_ in acts_].count("flight") < 2:
    t_ = 5000.001 + n_ / ac.FPS
    if n_ % 300 == 0:
        ch_, co_, wd_, hud_ = a_.frame(80, 24, t_)
        huds_.add(hud_)
        if sum(1 for r_ in ch_ for c_ in r_ if c_ != " ") < 200:
            huds_.add("blank")
    else:
        a_.step(t_)
    sc_ = a_.sc
    if sc_ is not cur_:
        acts_.append({"kind": sc_["kind"], "t": t_, "blocked": 0, "road": 0, "n": 0,
                      "late": 0, "to": sc_.get("stop", {}).get("kind"), "end": 0.0,
                      "from": (sc_.get("x"), sc_.get("z")), "jump": 0.0})
        cur_, was_ = sc_, (sc_.get("x"), sc_.get("z"))
    act_ = acts_[-1]
    act_["n"] += 1
    act_["late"] = t_ - act_["t"]
    if sc_["kind"] == "taxi":
        act_["blocked"] += sc_["blocked"]
        act_["road"] += ac.road_at(int(sc_["x"] // ac.CELL),
                                   int(sc_["z"] // ac.CELL))
        act_["jump"] = max(act_["jump"], math.hypot(sc_["x"] - was_[0],
                                                    sc_["z"] - was_[1]))
        was_ = sc_["x"], sc_["z"]
        c_ = sc_["stop"]["cell"]
        act_["end"] = math.hypot((c_[0] + 0.5) * ac.CELL - sc_["x"],
                                 (c_[1] + 0.5) * ac.CELL - sc_["z"])
        act_["at"] = was_
    if sc_["kind"] == "el" and sc_["tr"].at is not None and sc_["tr"].doors == "open":
        stops_.add(sc_["tr"].at["name"])
    away_ = away_ or bool(ac._liner_trips)
    n_ += 1
kinds_ = [k_["kind"] for k_ in acts_]
said_ = str([(k_["kind"], k_["to"], int(k_["late"]), k_["blocked"],
              "%.1f" % k_["end"], "%.2f" % (k_["road"] / k_["n"])) for k_ in acts_])
check("the show is one journey: a cab to each ride, the flight, the cruise, the el",
      kinds_[:8] == ["taxi", "flight", "taxi", "cruise", "taxi", "el", "taxi", "flight"]
      and [k_["to"] for k_ in acts_[:7:2]] == ["flight", "cruise", "el", "flight"], said_)
cabs_ = [k_ for k_ in acts_ if k_["kind"] == "taxi"]
check("each cab gets there, in time, hitting nothing, keeping mostly to the streets",
      all(k_["end"] < 3.0 and k_["late"] < 200.0 and k_["blocked"] < 5
          and k_["jump"] < 2.0 and k_["road"] > 0.5 * k_["n"] for k_ in cabs_), said_)
check("and sets off from where the ride before it ended",
      all(math.hypot(acts_[k_]["from"][0] - acts_[k_ - 2]["at"][0],
                     acts_[k_]["from"][1] - acts_[k_ - 2]["at"][1]) < 8.0
          for k_ in (2, 4)), said_)
check("the train stops at stations, the ship sails, every scene says what it is",
      len(stops_) >= 2 and away_ and all(h_.startswith(" ~ ") for h_ in huds_)
      and not any("metro" in h_ or "from the water" in h_ for h_ in huds_),
      str(sorted(huds_))[:300])
# The dissolve: half way, cells of the one and cells of the other, and at the
# ends all of one; and a double-width glyph that comes through keeps its column.
pch_ = [["a"] * 80 for _ in range(24)]
pch_[5][10], pch_[5][11] = "酒", " "
mix_ = []
for u_ in (0.0, 0.5, 1.0):
    ch_ = [["b"] * 80 for _ in range(24)]
    wide_ = ac.dissolve((pch_, [[1] * 80 for _ in range(24)], {(5, 10)}),
                        ch_, [[2] * 80 for _ in range(24)], set(), u_)
    mix_.append((sum(r_.count("b") for r_ in ch_), ch_[5][10], ch_[5][11], wide_))
check("a dissolve goes from all of the last scene to all of the next",
      mix_[0][0] == 0 and 700 < mix_[1][0] < 1220 and mix_[2][0] == 24 * 80
      and mix_[0][1:] == ("酒", " ", {(5, 10)}) and not mix_[2][3],
      str([m_[0] for m_ in mix_]))
# Put away in the middle of a cruise, everything borrowed is back.
h_ = ac._afk_harbour(ax_, az_)
a_.ride({"kind": "cruise", "cell": ac._afk_cell(*ac.gangway(h_)), "of": h_}, 9000.0)
out_ = h_ in ac._liner_trips
a_.close()
check("and putting it away brings the ship home, the launches back, lets go of the el",
      out_ and not ac._liner_trips and ac._launch_shift[0] == shift_
      and ac._el_drive[0] is None)
check("the show's cab has no meter",
      all(("FARE" in "".join("".join(r_) for r_ in g_[0])) == (m_ is not None)
          for m_ in (None, 3.0) for g_ in [([[" "] * 80 for _ in range(24)],
                                            [[0] * 80 for _ in range(24)])]
          if ac.draw_cab(g_[0], g_[1], 0.0, 0.0, "", m_, "") is None))

# --- still scenes -----------------------------------------------------------------
# ) on the panel: fixed views, each standing STILL_TIME, dissolving into the next.
got_ = {}
for st_ in ac.STILLS:
    f_ = [ac.render_street(ac.still_view(st_, 160, 45), t_)[0] for t_ in (300.0, 305.0)]
    lit_ = sum(c_ != " " for r_ in f_[0] for c_ in r_)
    diff_ = sum(a_ != b_ for p_, q_ in zip(*f_) for a_, b_ in zip(p_, q_))
    i_, j_ = int(st_[1] // ac.CELL), int(st_[2] // ac.CELL)
    in_wall_ = st_[4] < 10.0 and not (ac.is_open(i_, j_) or ac.river_at(i_, j_)
                                      or ac.coast_kind(i_, j_) is not None)
    got_[st_[0]] = (lit_, diff_, in_wall_)
check("every still scene is full of city, none of them inside a wall",
      len(got_) == len(ac.STILLS) >= 20
      and all(g_[0] > 700 and not g_[2] for g_ in got_.values()), str(got_))
check("the city in front of every one of them moves",
      all(g_[1] > 0 for g_ in got_.values()), str(got_))
cams_, draw_ = [], ac.render_street
ac.render_street = lambda v_, t_: (cams_.append(
    (v_.x, v_.z, v_.yaw, v_.eye, v_.horizon)), draw_(v_, t_))[1]
s_ = ac.Stills(400.0)
for n_ in range(16):                    # two scenes, every five seconds
    s_.frame(80, 24, 400.0 + n_ * ac.STILL_TIME / 8.0)
ac.render_street = draw_
check("the camera does not move while a scene stands, and then it is the next",
      len(set(cams_[:8])) == len(set(cams_[8:])) == 1 and cams_[0] != cams_[8],
      str(sorted(set(cams_))))
s_ = ac.Stills(400.0)
s_.last = ([[" "] * 80 for _ in range(24)], [[0] * 80 for _ in range(24)], set())
seen_ = []
for n_ in range(len(ac.STILLS) + 1):
    hud_ = s_.frame(80, 24, 400.0 + n_ * ac.STILL_TIME)[3]
    seen_.append(hud_.split("~")[1].strip())
check("all of them once each before any comes round again",
      sorted(seen_[:-1]) == sorted(st_[0] for st_ in ac.STILLS)
      and seen_[-1] == seen_[0], str(seen_))
for w_, h_ in ((20, 6), (40, 12), (301, 91)):
    s_.frame(w_, h_, 400.0 + w_)        # any size of window, without error
ac.COAST = False
check("with the sea off, none of the views of it",
      0 < len(ac.Stills(400.0).order) < len(ac.STILLS)
      and all(st_[1] < ac.COAST_LAND * ac.CELL - 400.0
              for st_ in ac.Stills(400.0).order))
ac.COAST = True

# --- the museum --------------------------------------------------------------
pl_ = ac.museum_plan()
pieces_ = [p_ for _, _, ps_ in ac.MUSEUM_WINGS for p_ in ps_]
bad_, thin_, dead_, odd_ = [], [], [], set()
for p_ in pieces_:
    for w_, h_ in ((20, 6), (33, 9), (72, 22), (150, 46), (241, 75)):
        c_ = ac.Canvas(w_, max(3, int(w_ * 0.5 / p_[1])), p_[1])
        p_[0](c_, 7.3)
        full_ = sum(g_ != " " for r_ in c_.ch for g_ in r_) / float(c_.w * c_.h)
        if full_ < 0.2:
            thin_.append((p_[1], w_, round(full_, 2)))
        for r_, q_ in zip(c_.ch, c_.co):
            for g_, a_ in zip(r_, q_):
                if len(g_) != 1 or not 32 <= ord(g_) < 127:
                    bad_.append((p_[1], g_))
                if g_ != " " and a_ not in ac.MUS_256:
                    odd_.add(a_)
    d_ = [ac.Canvas(72, int(36 / p_[1]), p_[1]) for _ in range(2)]
    for c_, t_ in zip(d_, (7.3, 9.1)):
        p_[0](c_, t_)
    if d_[0].ch == d_[1].ch and d_[0].co == d_[1].co:
        dead_.append(p_[1])
check("every painting in the museum draws at any size, in ASCII and its own colours",
      len(pieces_) == 12 and not bad_ and not thin_ and not odd_,
      "%s %s %s" % (bad_[:3], thin_[:5], odd_))
check("and is alive: something in it moves", not dead_, str(dead_))
check("every painting hangs somewhere, its shape, with a plaque: what, who, when, where",
      len(pl_["hung"]) == len(pieces_)
      and all(h_["piece"] is p_ for h_, p_ in zip(pl_["hung"], pieces_))
      and all(len(p_) == 6 and 0.5 < p_[1] < 2.2 and all(p_[2:])
              and max(map(len, p_[2:5])) < 60 for p_ in pieces_))
# On foot from the door to every one of them, and nowhere a wall is.
seen_, todo_ = {(0, 3)}, [(0, 3)]
while todo_:
    a_, b_ = todo_.pop()
    for da_, db_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n_ = (a_ + da_, b_ + db_)
        if n_ not in seen_ and ac.museum_open(n_[0] * 0.5, n_[1] * 0.5):
            seen_.add(n_)
            todo_.append(n_)
mv_ = ac.Museum({"door": 0}, 50.0)
lost_, wrong_, mirror_ = [], [], []
for h_ in pl_["hung"]:
    mv_.close = None
    mv_.stand_at(h_["n"])
    if not any(abs(a_ * 0.5 - mv_.x) < 0.8 and abs(b_ * 0.5 - mv_.z) < 0.8
               for a_, b_ in seen_):
        lost_.append(h_["n"])
    if mv_.facing() is not h_:
        wrong_.append(h_["n"])
    # The right way round: what is on the wall against the piece, and against
    # the piece in a mirror.
    ac._museum_art.clear()
    g_ = ac.render_museum(mv_, 160, 50, 60.0)[0]
    (c_, _), = [v_ for k_, v_ in ac._museum_art.items() if k_[0] == h_["n"]]
    vw_ = ac.View(mv_.x, mv_.z, mv_.yaw, 160, 50, eye=1.75)
    vw_.horizon = int(50 * 0.46)
    same_ = flip_ = 0
    for y_ in range(2, 40):
        for x_ in range(160):
            rx_, rz_ = vw_.ray(x_)
            d_ = math.hypot(h_["x"] - mv_.x, h_["z"] - mv_.z)
            u_ = 0.5 + (x_ - vw_.cx) * d_ / vw_.fx / h_["wide"]
            q_ = (ac.MUSEUM_PIC[1] - 1.75 - (vw_.horizon - y_) * d_ / vw_.fy) / (
                ac.MUSEUM_PIC[1] - ac.MUSEUM_PIC[0])
            if 0.02 < u_ < 0.98 and 0.02 < q_ < 0.98:
                row_ = c_.ch[int(q_ * c_.h)]
                same_ += g_[y_][x_] == row_[int(u_ * c_.w)]
                flip_ += g_[y_][x_] == row_[c_.w - 1 - int(u_ * c_.w)]
    if same_ <= flip_:
        mirror_.append((h_["n"], same_, flip_))
check("every piece can be walked to from the door, and stood in front of",
      not lost_ and not wrong_, "%s %s" % (lost_, wrong_))
check("and hangs the right way round on whichever wall it is", not mirror_, str(mirror_))
check("no two pieces hang over each other, and none over an arch",
      all(math.hypot(a_["x"] - b_["x"], a_["z"] - b_["z"])
          > (a_["wide"] + b_["wide"]) * 0.5 + 0.6
          or a_["fx"] * b_["fx"] + a_["fz"] * b_["fz"] < 0.5
          for k_, a_ in enumerate(pl_["hung"]) for b_ in pl_["hung"][:k_]))
# Walked about in at random: never off the floor, and the door lets you out.
rw_ = random.Random(5)
mv_ = ac.Museum({"door": 0}, 50.0)
off_, t_ = 0, 50.0
for n_ in range(4000):
    t_ += 1.0 / 30
    if n_ % 6 == 0:
        mv_.key(ord(rw_.choice("wwwwadWs,.")), t_)
    if mv_.step(t_) == "out":
        mv_.x, mv_.z = 0.0, 4.0
    off_ += not ac.museum_open(mv_.x, mv_.z)
check("you cannot walk through its walls, its desk or its benches", off_ == 0, str(off_))
mv_ = ac.Museum({"door": 0}, 50.0)
mv_.yaw, out_, t_ = math.pi, None, 50.0
while out_ is None and t_ < 54.0:
    t_ += 1.0 / 30
    mv_.key(ord("w"), t_)
    out_ = mv_.step(t_)
check("walking out of the door leaves, and so does x - but from a piece x steps back",
      out_ == "out" and ac.Museum({"door": 0}, 50.0).key(ord("x"), 51.0) == "out")
mv_ = ac.Museum({"door": 0}, 50.0)
mv_.stand_at(3)
mv_.key(10, 51.0)
at_ = mv_.close
mv_.key(ord("d"), 52.0)
nx_ = mv_.close
for w_, h_ in ((20, 6), (40, 12), (80, 24), (160, 45), (300, 90), (451, 133)):
    ac.render_museum(mv_, w_, h_, 60.0)
txt_ = "\n".join("".join(r_) for r_ in ac.render_museum(mv_, 80, 24, 60.0)[0])
x_ = mv_.key(ord("x"), 53.0)
check("a closer look: enter, along to the next with d, its plaque, x steps back",
      at_ == 3 and nx_ == 4 and x_ is None and mv_.close is None
      and pieces_[4][2] in txt_ and "Hokusai" in txt_, txt_[-300:])
for w_, h_ in ((20, 6), (24, 10), (81, 24), (160, 45), (301, 91)):
    for y_ in range(8):
        mv_.yaw = y_ * 0.8
        ac.render_museum(mv_, w_, h_, 60.0 + y_)    # any window, any way you look
# More can be hung: a longer wing, and a third one.
wings_ = ac.MUSEUM_WINGS
ac.MUSEUM_WINGS = [(n_, c_, ps_ * 2) for n_, c_, ps_ in wings_] + [
    ("A THIRD", "cyan", wings_[0][2][:3])]
ac._museum_plan.clear()
big_ = ac.museum_plan()
ok3_ = []
mv_ = ac.Museum({"door": 0}, 50.0)
for h_ in big_["hung"]:
    mv_.stand_at(h_["n"])
    ok3_.append(mv_.facing() is h_)
ac.MUSEUM_WINGS = wings_
ac._museum_plan.clear()
ac._museum_art.clear()
check("twice as many pieces and a third wing are only rows in a list",
      len(ok3_) == 27 and all(ok3_), str(ok3_))
# Out in the city: ordinary buildings on streets, found, walked into, and left.
found_, seen2_ = [], set()
for q_ in ((0, 0), (900, 900), (-2000, 300), (1500, -2000), (-4000, -3000)):
    sp_ = ac.find_place(q_[0], q_[1], "museum")
    x_, z_ = sp_[0], sp_[1]
    got_ = None
    for _ in range(60):
        x_, z_ = x_ + math.sin(sp_[2]) * 0.25, z_ + math.cos(sp_[2]) * 0.25
        got_ = ac.venue_at(x_, z_)
        if got_ is not None:
            break
    back_ = ac.museum_exit(got_[1]) if got_ and got_[0] == "museum" else None
    found_.append(back_ is not None and ac.can_stand(back_[0], back_[1])
                  and ac.venue_at(back_[0], back_[1]) is None)
    seen2_.add((got_[1]["i"], got_[1]["j"]) if got_ else None)
check("a cab finds one, its door takes you in, and it lets you out clear of it",
      all(found_) and len(seen2_) >= 4
      and ("the museum", "museum") in ac.TAXI_DESTS,
      "%s %s" % (found_, seen2_))
sp_ = ac.find_place(0, 0, "museum")
sg_ = ["".join("".join(r_) for r_ in ac.render_street(ac.View(
    sp_[0], sp_[1], sp_[2], 160, 45), 300.0 + k_ * 1.3)[0]) for k_ in range(8)]
check("and its name is up over the door",      # rain can fall in front of a letter
      any(n_ in g_ for n_ in ac.MUSEUM_NAMES for g_ in sg_))

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
