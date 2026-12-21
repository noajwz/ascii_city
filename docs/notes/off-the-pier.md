# What comes up off the end of the pier

Asked for on 2026-12-21, from an old list of ideas: "Very rare: something long surfaces off
the end of the pier, seen from the boardwalk. It could tie in with the Old One from the sea
cave." So it is the Old One's mother: the white whiskered catfish of the sea cave (see Fishing,
"The sea cave"), a great deal bigger.

**When.** One night in `DEEPONE_ODDS` (45; about one in sixty-five with the rest of the rules,
measured 311 in 20,000), its own hash in `night()` (`"deepone"`), never on the strange night, in
fog (it would be hidden), or with the fireworks or the drones (one show a night). On its night it
comes up **twice**, at hashed times in the first and second halves of the night
(`deepone_t()`), off **every** ocean pier at once, as the drone show is. Each time is
`DEEPONE_LIFE` (64 s) of it and `DEEPONE_AFTER` (30 s) of the old men talking about it.

**Where.** `deepone_sites()`: `DEEPONE_OUT` (45) units past the end of each pier's head, 8
units to the hall's side of the middle, so from the boardwalk at the pier's foot the head comes
up between the hall and the wheel and not behind the wheel's hub. It is drawn before the pier
(`draw_deepone()`, in `render_street()` just before `draw_sea_pier()`), so the wheel, the
lamps and the hall stand in front of it, which they are.

**What.** `_draw_deepone_at()`, by seconds in:
- 0-14, **the boil**: the sea going white along a band across the end of the pier, wider than
  its head so the shore sees it either side, with bubbles and spray. Faint from the boardwalk on
  purpose; the top bar says what it is.
- 9-34, **the back**: `DEEPONE_LONG` (240) units of white body in humps, a travelling sine,
  tapering to the tail, going along the sea crossways to the pier so that from the shore it
  reads as long (about 40 columns at 160 wide); its middle passes the end of the pier halfway
  through. Foam where it breaks the water.
- 33-54, **the head**: up out of the sea on a neck to `DEEPONE_NECK` (70) units - over the
  wheel - a broad flat face with two eyes at its sides catching the pier's lights (gold, now and
  then a blink), and whiskers: two long and one short each side, from the corners of the mouth,
  out and then down to the water, swinging. It looks at the pier, then goes back down.
- 50-64, **the rings**, going out over the water past the pier's head.

**How it is drawn.** Not sprites: each piece is a round blob in the world (`_deepone_blob()`),
projected and filled into a dict of cells only above the waterline at its distance, and the
union is painted as one body (`_deepone_paint()`): an edge (`/ - \ ( )`) in `SNOW` where it meets
the night, the hide inside in `MOON_DIM`, foam (`~`) on the waterline row. The cells go through
`put_cell()`, so walls hide it. The whiskers are world points, each drawn with the slant it has
on screen (`_deepone_line()`). `DEEPONE_SIZE` (2) scales the whole thing: at 1 it was about the
wheel's size from the boardwalk, which did not read as "something long". The sea reflects it,
for free. It costs under a millisecond at 300x90, on the boardwalk, the pier and the beach.

**The Old One.** The same white and the same whiskers. On its night:
- the top bar near a pier (`deepone_hint()`): "the old men fishing off the pier are watching
  the water" (within 300 of a site) all night; then the boil, "something long", "it is looking
  at the pier", and afterwards an old man on the pier says one of `DEEPONE_SAYS` - "that was the
  Old One's mother", "she comes up to see the lights", "the Old One in the cave is hers";
- the Old One bites three times as often in the sea cave (`bite_pool()`), and the captain, rowing
  you in, says she came up off the pier tonight (`CAP_CAVE_DEEPONE`);
- always: a tackle shop tip about it, and a message in a bottle.

**Getting there.** `_` on the panel ("the deep one", VIEWS): to the foot of the nearest pier
(as ctrl-a `2`), on to its night if this is not it, and it starts coming up in four seconds
(`skip_to_deepone()`, `_deepone_at`). `_` was one of the three keys left with no case twin
(`_`, `|`, `}`); `l` was free as a letter but `L` is the strike. ctrl-a `_` is still the car
park for the checks: the hidden list replaces the panel's after ctrl-a.

Checks: "off the end of the pier" in `checks.py` (its rarity, twice a night, where it is, what
the boardwalk sees in each phase compared with the same moment on another night, the head over
the wheel, every size, the HUD, the Old One's odds); a pty case plays `_` and watches the top bar.
