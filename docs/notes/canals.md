# The canal quarter, its brown cafés, the ice, the flower market, and the boat tour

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

**Ideas offered for later**: the carillon at the hour; bikes ringing past along the quays. (The
brown café, the frozen canals and the flower market were picked from this list on 2026-12-25,
and the canal boat tour on 2026-12-26; all four are below.)

## The brown café

Asked for on 2026-12-25 ("please add the Brown Cafe"), and the first of the three picked that day.
**One to a canal** (`canal_cafe()`, cached per canal): a corner house on one of its quays - the
quay's side by the canal's hash - next to a cross street, so it stands by a bridge, its front to
the water (`_cafe_fits()`: a canal house, tall enough, not a store's or the fortune teller's
front, nothing special). Every canal so far has one. `cafe_at()` is the wall pass's question;
outside a quarter `canal_span()` answers it from its cache. A made-up Dutch name
(`CAFE_NAMES`).

**From the quay** (`cafe_window()`, in the wall pass after the store's): the ground floor is dark
wood, the door in the middle, a window of small panes either side lit amber **by reverse video**
(like the store's white, so the light is a block of colour), a lace curtain across the bottom of
it (reverse cream with the holes dark), whoever is in dark against the light, coloured panes
along the top, and the board over it. The bars and rails are drawn where this column and the last
(`_cafe_column`) or this row and the one over it fall either side of one, so they are a cell thick
from across the canal or with your nose on the glass - the store's way (`su < 0.18`) made them
five columns wide up close. The name in gold on the board, a lamp by the door, two bikes and a
bench (`draw_cafe_front()`, a prop); warm light on the quay (`collect_glow()`). In a blackout
the panes go dark with a candle here and there.

**Inside** (`render_cafe()`): sat at the table by the window. The room is cast once per window
size (`_cafe_room()`, the store's way): a long narrow room of dark wood, the boards, the beams,
**the window down the left onto the canal** (`cafe_outside()`: the water with the far lamps lying
on it, a houseboat moored over the way, the houses with their gables and lit windows, the sky; the
rain or the snow on the glass), the bar down the right with its bottles and a row of barrels over
it, two more tables with rugs, the back wall with the WC door, two pictures and the clock. Then
the barman (pulling a pint while one is poured), the cat asleep on the near end of the bar (its
tail, now and then), Henk on his stool, someone reading the paper, three lamps low on their cords,
and across the bottom your own table: a Persian rug over it, a candle in a bottle, the beer mat
with a line for each round, and what you asked for.

**Ordering**: `1`-`6` (`CAFE_MENU`, `cafe_order()`): biertje, jenever (to the brim), kopstootje,
koffie, appeltaart, bitterballen - paid as ordered, `CAFE_POUR` seconds to come, one at a time,
with something said. After `CAFE_LIMIT` rounds it is coffee on the house, whatever you ask for.
`kroeg` in `main()` is the visit. `x` walks out; `z` for the big screen (the name in block
letters, the drawings blown up as the beach bar's are). No panel key - none left - and the taxi
goes to the canals; ctrl-a `B` for the checks stands you on the quay at its window.

Cost: nothing on the street walk (20.3 ms against 20.3, 300x90); 0.3 ms in the quarter.

Checks: "the canal quarter" in `checks.py` - where they are and none by the headland; every
other avenue; water into the river; the quays and their houses; a bridge at every cross street;
the way across goes over one; no car in a canal; the river's bridges; the gables; what you see
from the quay; the same picture with the caches cleared; the taxi. A pty case jumps there and
walks.


## The canals frozen

Asked for on 2026-12-25: "Frozen Canals with skaters during when it snows". **How frozen**
(`canal_ice()`) follows the snow lying (`snow_cover()`): the ice comes from `CANAL_ICE_FROM`
(0.35) to `CANAL_ICE_FULL` (0.75) of a full cover, and goes the same way as it melts, so it is
there while it snows and for a minute or two after. With the weather held on snow (the panel's
`w`, six times round) it is frozen at once - the way to see it. The river never freezes: it is
moving, and the skaters and you stay off it.

- **The ice** (in `draw_ground()`, from `CANAL_ICE_SEEN`): a canal cell that is not a bridge is
  drawn as grey ice - scratches along it in the museum's pale `ice` colour, snow blown across it,
  the lamps lying on it still - instead of moving water, and it is not put in `v.water`, so no
  rippling reflections. `frozen` is worked out once a cell, with the rest of `ground_cell()`'s
  answers, and only when `v.ice` says to.
- **The houseboats** are frozen in (no bob) with snow on their cabin roofs.
- **Skaters** (`skaters_on()`, `draw_skaters()`, from `SKATE_ON`): up to `SKATERS` a canal, up
  and down its length and back at a pace each, swaying stride to stride, hands behind their
  backs, coats in colour - kept `za + 2` to `zb - 6`, so never out onto the open river. Each
  canal has a **koek-en-zopie** stall on the ice a little short of half way (`KOEK_STALL`), a lamp
  on it, steam off it, and its sign in screen space like the shop signs: as part of the sprite
  the letters stretched into ZZZZOOOO up close.
- **You can skate.** On a frozen canal (`skate_` in `main()`), `can_skate()` lets you onto the
  ice - every side of you dry or a canal's ice - where `can_stand()` would not; only you, so the
  cars (`near_cars()` asks `dry_at()`) and the walkers keep off it as before. On the ice you
  glide: a push takes you up to `SKATE_FAST` times walking pace (`SKATE_PUSH`), let go and you
  carry on, slowing (`SKATE_GLIDE`); run into the quay or the edge of the river and that way
  stops. "on the ice - push with w, and let go to glide" as you step on.
- **The brown café knows**: "The ice is in!" when you sit down, and the window shows the ice and
  skaters going past both ways (`CAFE_SKATE`, in `cafe_outside()`).

Cost: nothing when it is not frozen; 0.5 ms a frame in the quarter when it is (300x90).


## The flower market

Asked for on 2026-12-25 ("the flower-market"), the third of the three. **One canal in each
quarter** has one (`canal_market()`, cached per canal: the canal by the quarter's hash), on the
quay across the water from its brown café, in the longest stretch between two bridges: a row of
up to `MARKET_MOST` stalls `MARKET_STALL_L` long, moored on the water against the quay. No
houseboat moors where they are.

- **From outside** (`draw_market()`, from `draw_canal_things()`): each stall a green barge with
  a glasshouse on it - its white frame, a pitched roof of panes in the pale `ice` colour (snow on
  it when the snow lies), a light every 1.3 along the eaves (out in a blackout) - and three tiers
  of buckets down its front, a colour a bucket, with more buckets out on the quay in front (taken
  in when the snow lies), a gap left at the middle where you walk up. All world points, like the
  houseboats, so it holds together from along the quay and from across the water. **The points
  get closer together the nearer the stall** (by its distance, `d`): at the old fixed spacing a
  stall seen from the quay in front of it was a few specks across the whole screen. The name of
  the nearest stall goes over its eaves in screen space, spaces and all, so nothing shows
  between the words; only the nearest, because from along the quay six names overlapped.
- **Walked up to** (`venue_at()`: within `MARKET_REACH` of the quay's edge in front of a stall,
  `"door"`). That is the half of the quay by the water: walking down the middle of it past the
  row does not take you in - a check walks it - and the hurry rule applies as at any door.
- **At the counter** (`render_market()`): the glass roof, the name on its board, the lights and
  what hangs from the frame (nets of bulbs, dried flowers upside down), the canal and the houses
  over the way through the back of it (`cafe_outside()`, the café's own view, skaters and all
  when it is frozen - `window_skaters()` is shared), the florist, rows of buckets to the front
  row of six - what is for sale, its price on the quay in front of each - and the bunches you
  have bought in your arms. **1-6 buys** (`market_buy()`): she wraps it (`MARKET_WRAP`, her
  face and hands change), it is in your arms, `MARKET_ARMS` at most; your arms are empty again
  next visit. At 80 columns the menu drops "tulpen". Big windows: the name in block letters on
  a clear board, the drawings `k` times over; `z` as everywhere.
- Ctrl-a `Y` for the checks (`&`, the first pick, is the panel's blackout key, and the panel
  is asked first).

Cost: nothing away from it. Walking along the quay past the stalls at 300x90, 23.4 ms a frame
against 21.3 before.

The skaters keep to the middle of the ice now, clear of the boats and stalls along each side.

## The canal boat tour

Asked for on 2026-12-26: "build the canal boat tour, and have the boat wave the dutch flag if
possible". One landing stage per quarter, a long low glass-roofed tour boat alongside it with
the Dutch flag at her bow, and a ride round every canal of the quarter and back. The names are
`VAART_` / `vaart_` (a *rondvaart* is a canal tour) because `TOUR_` and `tour_` already belong
to the walk round town.

- **The stage** (`vaart_stage(ci)`, cached per quarter by its middle column): on a canal
  without the flower market if there is one, in the stretch between bridges nearest the river
  that she fits (every cell of the stretch a canal cell: the river's bank is ragged, and the
  last row of a canal is sometimes river), on the quay away from the brown café. A side is
  refused where the stalls are, within 8 of the café's door, or where the spot three steps
  back from the edge is not somewhere to stand or is in front of some other door - a cathedral
  fronts one quay. A canal is passed over altogether if a pier comes off the bank across its
  mouth (`vaart_mouth_open()`), since she could not get out of it. Houseboats keep clear of
  her berth (`draw_houseboats()`). The booth past her stern says RONDVAART in gold, and
  CANAL TOURS $10 under it from nearer; her name is on her side from nearer still.
- **The boat** (`draw_vaart_boat()`, world points like the houseboats): a royal blue hull
  tapering to the bow, a white line along it, the cabin's windows lit, posts, the curved glass
  roof, and **the flag** (`draw_world_flag()`) on a staff at the bow: three reverse-video
  stripes, red, white and blue (`mus("red")`, `"white"`, `"royal"`), streaming aft and waving
  down its length, with `#` where it folds. While you are out in her (`_vaart_out`) she is not
  drawn at the stage.
- **Her way round** (`vaart_waypoints()`, `vaart_plan()`, worked out once, about 5 ms): down
  her canal to the river, along it a little out from the far bank (`_vaart_river_z()`,
  half a cell past the end of any pier within three columns, and short of the other side), up
  each other canal - east of hers first, then west - to its head and round, then home up her
  own and round, and in alongside. Out of a mouth she goes past the bank either side before
  turning (`_vaart_mouth_z()`), because where a canal ends is not always where the bank is.
  It is simulated at `VAART_DT` steps: steering for the next waypoint, coming round at
  `VAART_TURN` at most, slowing as she turns so that with the next point behind her she turns
  almost on the spot, and squaring up to the quay at the end. Two canals take about 3.5
  minutes, three about 6. A check plans every quarter for 80 quarters and asserts the hull,
  middle and either side, is on water and off every pier the whole way, she never comes round
  faster than she can, she reaches each canal's head and she ends alongside.
- **What the skipper says** (`_vaart_events()`, `vaart_said()`): hello, then by where she is -
  under a bridge (counting them), out on the river and back, turning at a canal's head, past
  the brown café and the flower market (on your left or right), and "home" near the end - with
  their lines from `VAART_LINES` in the quiet stretches, and a word about the rain or the snow.
  Events are thinned by rank so that two never overlap (`VAART_SAY`).
- **Aboard** (`render_vaart()`): the street renderer from her pose at `VAART_EYE`, rocking a
  little, with the boat over it - the glass roof's ribs across the top with rain or snow on
  the glass, the foredeck coming to a point, the flag at the bow in screen space
  (`draw_flag()`, sized from the window so it is the same size for its window at any scale),
  the window posts at the edges, the other passengers' heads along the sill (one holding a
  phone up now and then), and the skipper's line at the bottom in gold. Under a bridge a brick
  arch closes over the top of the picture, dripping.
- **Walked into** like the flower stalls: within `VAART_REACH` of the quay's edge by her
  (`venue_at()` gives `"rondvaart"`), $10 (`VAART_FEE`). Not when the canals are frozen
  (`VAART_ICE`: she is iced in). `a` and `d` look round, `x` (or esc) has the skipper put you
  off at the stage; at the end of the tour you are put off there anyway, three steps back
  from the edge, facing her. A panel jump puts you ashore. Ctrl-a `T` for the checks.

Cost: nothing outside the quarter - the 40-frame walk from the start is 16.7 ms a frame at
240x70 before and after, every frame identical. At 300x90, 24 ms a frame on the quay by her
and 26 aboard (worst 33).
