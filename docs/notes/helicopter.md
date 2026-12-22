# The helicopter, off the sky decks

On the list of ideas since November ("a helicopter landing on sky decks", the owner's top pick
of one list) and built on 2026-12-22: "let's also finally make time for the helicopter we've been
talking about for months". You fly it yourself, from the roof of a sky deck (see The sky deck),
low between the towers or high over them, and set it down on another deck's roof.

**Pads and bases.** Every sky deck's roof has a pad (`heli_pad()`: decks only, not the rooftop
bars or the landmark's party), and one in `HELI_ODDS` (3) keeps a helicopter on it
(`heli_base()`, on its own hash). Up high, `draw_helipads()` (from `render_street()`, after the
towers' beacons) puts an H on each pad within `HELI_PAD_SEEN`, four slow green lights at its
corners, and on a base the helicopter itself, tied down, its blades still
(`draw_heli_model()` with the rotor at 0) - unless it is the one you are flying (`_heli_out`).
Not on the roof you are standing on: the camera is in it. Sky decks are commoner than they
look: one block in six downtown, the nearest pad typically 25 units from the last.

**Getting in.** On a base's roof the HUD says so (`HELI_ROOF_HUD`), and `p` hires it for
`HELI_FARE` ($40) - `p`, like the boat hire, since on a roof there is no walking into anything
(see the walk-in rule in the cheat menu's note). `F` on the panel, on the plane's row ("f plane
F heli"), puts you in one free, on the nearest base's pad (`_heli_spot()`, `heli_base_at()`).

**Flying it** (`Heli`). Curses sees no key go up, so like the cab and the plane the controls are
the kind that stay put: `w`/`s` step the speed it holds by `HELI_STEP` (to `HELI_TOP` 40 units a
second, about 78 knots, or `HELI_BACK` backwards), the up and down arrows (or `r`/`f`) the
height it holds by `HELI_UP`, and `a`/`d` turn while they are repeating - a fresh press holds
`HELI_FIRST`, as the street's turning does, and it turns slower the faster it goes. `space`
holds the hover where you are. It gets to what you hold at `HELI_ACC` along and `HELI_CLIMB` /
`HELI_SINK` up and down; it leans nose down to go and into a turn, which is only for the look of
it (the cockpit's picture is rolled with `roll_picture()`, the plane's). On the pad the rotor
takes `HELI_SPOOL` (3 s) to come up to speed before anything lifts it.

**Landing** is holding a height at or under what is beneath you (`x` in the air does that: down
on whatever is under you, the speed to nothing). Within `HELI_FLARE` of the roof or the ground it
eases the descent itself, to `HELI_SOFT` at the touch. **The first version never touched down**:
with the held height exactly at the roof, the easing-off approached it for ever; held at or
under what is beneath, it now aims a unit below it and lets the flare decide how it arrives.
The landing is graded on the sink and on still moving (`HELI_GRADES`: BUTTER, NICE, FIRM), and
past `HELI_HARD` sinking or `HELI_SKID` along the ground it is a wreck. On a sky deck or the
ground `x` gets you out (`heli_leave()`): onto that roof, where the lift goes down as ever, or
into the street where you can stand. On anybody else's roof it lands, but nobody gets out
there. Away from its base, the company takes it back.

**Wrecks** (`HELI_WRECKS`): into a building - the body (`HELI_BODY` fore and aft) or the rotor
disc (`HELI_DISC`, six points round it at `HELI_MAST`) inside one - at more than walking pace;
nudged into a wall slowly it just stops. Down onto water (`heli_wet()`: the river, the lake,
the sea, but not a pier, a jetty, a deck or a bridge over it). Too hard, or still moving. Then
`x`, and you come round outside the door of the tower it came from. Landing on an ordinary roof
among taller ones is usually the rotor finding a neighbour - which is as it should be.

**Passengers** (`heli_trip()`): off every roof there is someone wanting to go to another sky
deck's pad, `HELI_TRIP` (350 to 1400) away. Land on that pad and they pay (`heli_fare()`: $20
and 0.04 a unit, and $15 more for a BUTTER landing), into the wallet as it happens, and another
climbs in. Their pad flashes, with a green light standing over it, and it is gold on the map.
**It was a hitch at every landing at first**: `heli_trip()` looked at every tower in 1400 units,
a couple of thousand blocks and over a second. Now it picks a way and a distance from the seed
and looks in the blocks round that point (median 7 ms from cold caches, 43 at worst), trying
another way if they are empty; three times in 120 it finds nobody, and the panel says so.

**The views.** `render_heli()`:
- **The cockpit**: the city out of the bubble (`heli_view()`), the horizon going up the screen
  the higher you are so that you look down, as the window seat does, and with the nose; the
  bubble's frame, the rotor's shadow going over the top, and the panel (`draw_heli_cockpit()`,
  `cockpit_rows()` like the plane's): speed and height as they are and as held (and how far over
  what is under you), a compass strip, what it is doing (`heli_status()`: ROTOR, PULL UP with
  something taller ahead, FLARE, HOVER...), where the passenger is going and which way to turn
  (`heli_trip_words()`), and **the moving map** (`draw_heli_map()`): the town straight below, nose
  up, a cell to two columns - towers taller than you in red, roofs under you by how far under,
  the pads, the water, the passenger's pad flashing - because the camera cannot tilt, and a pad
  under the nose is otherwise out of sight just when you need it.
- **From outside** (`v`): a camera `HELI_CHASE_BACK` behind and `HELI_CHASE_UP` over, swinging
  round after it, and the helicopter as lines (`draw_heli_model()`: skids and struts, the cabin
  and its glass, the boom and fin, the tail rotor, and the main rotor - a blur of a disc and two
  blades - with its red and green lights, the beacon and the strobe) drawn `HELI_LOOK` (1.8) times
  life: at life size from 22 back it was a dozen dots, as the jet was before `PILOT_SPAN`.
- **The searchlight** (`l`, `draw_searchlight()`): a spot `HELI_LIGHT_DIP` below the nose -
  0.36, about the middle of the windscreen; at 0.62 it fell under the panel - with a half-angle
  of `HELI_LIGHT_HALF`. Over the box on the screen the spot can be in, each cell is a wall (its
  run in `walls[4]`) or the ground, turned back into a world point, and lit if it is in the cone:
  what is there keeps its glyph in white (people, cars, a front it sweeps across), dark ground
  gets the road's or the grass's or the water's. The beam itself in the haze, thicker in rain.

On a big window the speed and height go up in block letters and the map grows; text stays small;
`z` takes it back down. At 300x90 a whole charter flown by a robot is a median 38.7 ms in the
cockpit and 36.9 from outside on the machine it was built on, where the same benchmark gave a
roof 44 and the plane 59 - inside what the high views already cost; 23 ms at 160x45. Its own
drawing is a few ms: the parked helicopters most of it (`HELI_PAD_SEEN`, and only within 220).

Not done: a helicopter of the city's own going over the streets with its light (the pictures
have one); fuel; the radio; more than one passenger at a time.

Checks: "the helicopter, off the sky decks" in `checks.py` - the pads and the bases, the panel's
door, the spool, the held speed and hover, the turn, `x` down and out on the roof, a charter flown
to its pad and paid, a passenger nearly always, a building at speed and nudged, the river and the
street still moving, coming round after, an ordinary roof and the street, the light, the pads and
the parked one, the cockpit's words, every size inside and out and wrecked, big and `z`, the HUD
at 80. A pty case at 300x60: `F`, up, the light, outside, down on the pad, out on the roof.
