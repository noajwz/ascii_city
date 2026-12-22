# The canal quarter

Asked for on 2026-12-22, picked from a list of new parts of town ("The canal quarters sound
very cool"). A quarter of canals, quays, little bridges and tall narrow gabled houses on the far
bank of the river, where the canals run down into it.

**Where** (`canal_home()`, `canal_quarter()`): one a stretch of `CANAL_GAP` (240) cells along
the river, at a hashed place in it, `CANAL_HALF` (22) cells either way along the river and
`CANAL_DEEP` (26) back from the **far** bank (`far_shore()`: the river is `lo < j < hi`, and the
far bank is the `lo` side). Not the near bank: the promenade and the carnival are there. Not
within `CANAL_HEAD` (70) of a big bridge's avenue: the headland's rock and its moat reach about
28 cells and the quarter is 22 either side, so that keeps them apart; at first it was 160 and
half the stretches had none - with the sea on, the nearest was 5000 units from the start. Not
within reach of the coast. Measured: 29 of 40 stretches have one; from the start the nearest is
about 500 units off.

**What a canal is** (`canal_span()`, `canal_at()`): every other avenue in the quarter, by the
quarter's own parity, is a canal instead of a street, from the back of the quarter down into the
river; the avenues at the quarter's edges, and those between, stay streets with their traffic.
**The canal is water like the river's**: `water_at()` says so, so `is_open()` sees across it,
`dry_at()` will not let you stand on it, and everything that keys on those already does the
right thing - the cars stop at it (`near_cars()` asks `dry_at()`), the walkers keep off it, the
walk round town plans round it (`_walkable()`), the ground pass draws it moving with the light
lying on it, and it goes in `v.water` so `reflect_river()` lays the lamps and lit windows on
it. Nothing about the canals had to be taught to any of that.

- **Quays** (`canal_quay_at()`): the column either side of a canal, where the first house of the
  block would have stood - open, dry, paved, and `road_at()`, so the houses along it are lit like
  a street's.
- **Bridges** (`canal_bridge_at()`): wherever a cross street goes over a canal, the cells are
  water and a deck (`deck_at()`), so you, the cars and the walk round town cross there.
  `road_at()` is true only on the bridges, not the water.
- **The river's own bridges** (`bridge_at()`) are never on a canal's avenue - a crossing would
  have landed in the canal - and the streets between keep theirs.

**The houses** (`CANALS`, the quarter's row for `district()`): warm brick (`pal="red"`), four or
five storeys (`lo`/`hi` 11-15.5), many tall lit windows, few signs, a doorway at the foot of
nearly every one. One cell is one building everywhere here, which is what makes them narrow.
**The gables** (`gable_top()`, in `draw_wall_column()` when the row has `gable`): a house's
`height` is the top of its gable, and along its front the roofline comes down `CANAL_GABLE` to
its sides - stepped, bell (a neck and shoulders) or plain, by the house's seed - drawn with
`/`, `\`, `_` and `|` by the slope from the last column. A round window, lit in about half, up in
the gable. Inside the rows the renderer already gives a building (its height is the peak), so
the walls' runs and everything that asks `hidden()` are unchanged.

**On and along the water** (`draw_canal_things()`, within `CANAL_SEEN`):
- the stone edge of each quay, a line along the water, thinned close to (at arm's length every
  point was its own row and the edge came out as a band of bars);
- the bridges (`draw_canal_bridges()`): a brick parapet each side rising to a hump, the arch you
  see from along the water, a lamp on each corner, and a bike against the rail on one side in
  three;
- houseboats (`draw_houseboats()`, `draw_houseboat()`): moored along both quays in slots
  `CANAL_BOAT` apart, not under a bridge, a low hull, a cabin with its windows lit, pots on the
  roof, a stovepipe smoking - as points in the world, not a sprite, because from a quay you see
  one end-on;
- lamps down each quay by the water, `CANAL_LAMP` apart, and trees between (`draw_canal_lamps()`).

**Getting there**: the taxi ("the canals") - no panel key was left without a twin, and the
panel's own rule is that nothing the taxi goes to is on it. It stands you on the west quay of the
nearest canal, looking down it to the river (`_canal_spot()`). ctrl-a `C` for the checks.

**Cost**: none on the rest of the city - a 40-frame walk from the start with the caches cleared
is 9.0 ms a frame before and 9.1 after, every frame identical. In the quarter, 8 ms a frame at
120x36 and 17 at 300x90; its own drawing about 1 ms.

**Ideas offered for later**: frozen canals with skaters on snow nights; a canal boat tour from a
landing stage; a brown café; a flower market on barges; the carillon at the hour; bikes ringing
past along the quays.

Checks: "the canal quarter" in `checks.py` - where they are and none by the headland; every
other avenue; water into the river; the quays and their houses; a bridge at every cross street;
the way across goes over one; no car in a canal; the river's bridges; the gables; what you see
from the quay; the same picture with the caches cleared; the taxi. A pty case jumps there and
walks.
