# The control tower, working the traffic

Asked for on 2026-12-22: "an air traffic control minigame when walking in the ATC tower". The
tower stood at every airport already (see The airport, "The control tower, with its radar"), and
talked to you on the radio when you flew; now its door takes you up to the cab and you are the
one talking.

**The door.** At the foot of the shaft (`airport_part()` "tower", cell `(ci - 19, cj + 38)`), on
its east face, towards the runway: lit like the terminal's doors, in `draw_airport_column()`.
`atc_door()` is where you stand to walk in; `venue_at()` gives `("atc", {"home": ...})` there,
and main makes an `Atc`. `x` leaves, out of the door facing the runway (`atc_exit()`), and the
top bar says what the shift came to. Free: it is a job, not a ticket.

**The scope** (`render_atc()`) is that airport's: its two runways (`runways()`) drawn to scale at
`ATC_NM` world units a nm, so the long one is two nm; the end of each in use for the shift
(`atc_ends()`: into tonight's wind, `air_wind()`, and **fixed for the shift** - worked out every
frame, the wind's wander flipped a runway and left a departure holding for the wrong end) with
its centre line dotted out along the approach and its number; range rings at 8, 16 and the edge
at `ATC_RANGE` (24); the compass; six fixes round the edge (`ATC_FIXES`: NEONS, DOCKS, TIDES,
LAMPS, OWLET, STRIP). **The sweep goes round in `RADAR_TURN`**, the same four seconds as the
radar on the roof, and a plane is painted where the sweep last found it, with the three before
that as its trail (`_paint()`): positions jump once a turn, the way a real scope's do. A plane is
its slot number (the key that picks it), a tag (callsign, height in hundreds, `^`/`v` if it is
climbing or coming down), gold if picked, red and flashing in a conflict. Beside it the strips
(`#`, callsign, height now>given, heading now>given, and what it is doing); under it the radio,
your instructions in gold and the pilots' answers. On a big window the scope grows to fill the
room and `TWR` goes up in block letters over the strips; `z` takes it back down. Text stays
small.

**The traffic** (`Atc.spawn()`): arrivals come in at a fix, 7,000 to 11,000 feet, pointed at the
field, never two at one fix at one height; departures wait at the hold of a runway in use, each
for a fix. Callsigns from made-up lines (`ATC_LINES`: Ascii, Nightair, Lantern, Tidewater, Owl,
Harbour, Midnight). A shift starts with two in and one to go; then one every `ATC_EVERY` (30) s,
coming down to `ATC_BUSIEST` (14), up to `ATC_MOST` (9: the keys 1 to 9). A game's sky: about
three times faster than life (`ATC_FAST` 0.21 nm a second, `ATC_TURN` 6 degrees a second,
`ATC_CLIMB` 120 feet a second).

**What you tell them.** `1`-`9` (or tab) picks one. `a`/`d` (arrows too) turn it ten degrees and
the radio says left or right the short way; `w`/`s` a thousand feet, between `ATC_LOW` (2,000)
and `ATC_CEILING` (12,000). `l` is the approach, only if it is within `ATC_CATCH` (15 nm), inside
`ATC_CONE` (20 degrees) of the centre line, heading within 50 degrees of the runway and not more
than 1,500 feet over the three-degree slope (`ATC_GLIDE`); otherwise the pilot says why it is
unable. Cleared, it flies itself onto the line and down it and lands. `t` clears a departure off:
`ATC_ROLL` seconds down the runway, then climbing to 3,000 on runway heading until you turn it.
`h` is a hold, right turns, until you give it a heading. Turning one on the approach cancels it.

**What counts.** A landing pays `ATC_PAY["land"]` ($20) and a departure leaving the edge within
`ATC_FIX_ARC` of its fix at `ATC_HANDOFF` (5,000) or more pays `ATC_PAY["off"]` ($15), into the
wallet as it happens, the way the cab's fares do. Anything else off the edge is lost (a fine).
Closer than `ATC_SEP` (3 nm) and `ATC_SEP_UP` (1,000 feet) is a conflict, fined once a pair;
inside `ATC_MISS` (1 nm and 500 feet) a near miss, fined more; `ATC_MISSES` (3) of those and the
supervisor takes the scope off you and only `x` does anything. Clearing one off with another on
short final to the same runway (under 4 nm) sends that one round, a small fine; so does one too
high on short final, or one landing on a runway with a departure still rolling.

**A name clash on the way in.** `ATC_TOP` was already the tower's own roof height (34). Defined
again for the game's ceiling (12,000) it made every control tower twelve thousand units tall
and crashed the pilot checks' landings; the duplicate-name check caught it. The game's is
`ATC_CEILING`.

**Getting there.** `}` on the panel ("airport } tower", on the airport's row in TRAVEL, which is
full): in front of the tower's door, facing it; `w` walks you in.

Checks: "up in the control tower" in `checks.py` - the door and the walk in, the lit door in the
view, the runways into the wind, a landing paid, unable when too high or across, the keys and
their readbacks, a departure handed on, one lost, conflicts and near misses to the supervisor,
a go-around, the sweep's painting, five minutes worked by a robot (it gets them down and sends
them on), every size, big and `z`, and 80x24. A pty case walks in with `}`, turns one, climbs
it and leaves.
