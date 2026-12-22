# Flying the rocket, and the space station

Asked for on 2026-11-16: "It's time to make the rocket fly-able. Take your time it's literally
rocket science ;) . Also I'd love it if I was able to fly to the moon as an easter egg."

**Getting in**: out along the causeway to the fence at the end; in the fence is the crew gate
(`crew_gate()`, CREW in green over it while there is a seat) - walk into it, like any door
(`venue_at()`, so the hurry rule and the panel's shut doors apply), and you are strapped in on
top of the rocket (`Spacecraft`). `i` on the panel puts you straight there. While you are in it
that pad's own rocket is not drawn (`_crewed`): it would stand under you or go up beside you.
Whatever happens, `x` at the end puts you back at the foot of the causeway (`_launch_spot()`),
paid if you earned it (`RK_PAY`: home from orbit, home from the Moon, home from the
station).

## The physics

**Real orbital mechanics on a small world**, the way games about rockets do it, so orbit is a few
minutes of flying and not an hour: an Earth `RK_R` (600 km) in radius with the real pull at the
surface (`RK_MU`), air that thins out exponentially (`RK_RHO`, `RK_SCALE`) and ends at `RK_ATM`
(70 km), a Moon `RK_MOON_D` (12,000 km) out going round it (`rk_moon()`, clockwise, the way you
go) with its own pull and its own sphere of influence (`RK_SOI`). In a plane: the Earth's centre
at the origin, the launch site up the y axis, east along +x; z only exists for the views. Metres
and seconds throughout. `rk_gravity()` is the Earth's pull, the Moon's, and less the Earth's own
fall towards the Moon (everything is measured from the Earth).

**Three stages** (`RK_STAGES`): the booster, the upper stage, the lander - each its dry mass,
fuel, thrust, Isp and drag area. The rocket equation is the game: what is left decides what you
can do. As built, the booster all but makes orbit, the upper stage does the rest and the burn to
the Moon and the landing, and the lander's own tank is spare - the guidance computer has
never touched it.

**Integration** (`_integrate()`): kick-drift-kick, the thrust, gravity and drag together, with a
step that is short while burning or in the air and longer the further from anything you are
(`_h()`), so time can be warped (`RK_WARPS`, to 10,000x) without the orbit creeping: a check
coasts twenty orbits at full warp and the periapsis moves 0.005%. A plain step with a changing
size let it creep. **The burn's own total** is kept (`burned`): a trim stops when the engine
has given what was asked, not when the speed has changed by it - falling away from the Earth
the speed drops by itself, and the first trims overshot by hundreds of metres a second.

**Heat** (`RK_HEAT`, `RK_COOL`): the shield takes rho v^3, coming down, and only if it faces the
way you go (nose back: retrograde); going up the rocket is built for it - an earlier version
burned up beginners' climbs. Measured in from the Moon's distance with the shield first: a
periapsis of 27 to 45 km comes home, 24 and under burns up (`RK_HOME_AIM`, 34, is the
middle). **The chutes**: armed by space on the last stage, open under `RK_CHUTE_OPEN`; under
them you come down at nine metres a second and hit the sea under `RK_SPLASH`.

**Touching down on the Moon** (`_touch_moon()`): under `RK_LANDS` metres a second and upright,
you are down - standing on it from then on (`_stand()`), going round with it, on the same spot
of it (it keeps one face to the Earth). Faster is a new crater.

## Flying it

**The plane's keys** (asked for, after "in some places S is leaving and in others it's X"):
`w` tips the nose over to the east and `s` brings it back up (a tap a nudge, held a steady turn
- the wing's way, `RK_TAP`, `RK_GRACE`), `W` and `S` the throttle a tenth at a time, `c` cuts
it, `space` lights it, stages, then arms the chutes; `h` the holds (prograde, retrograde, off);
`>` and `<` (or `.` and `,`) time, up to what is safe (`max_warp()`: 4 while burning, 10 in the
air with the engine off, all of it in space); `m` the map, `+` and `-` its zoom; `v` the view
from outside; `p` the guidance computer; `x` twice to abort (the escape motor in the air,
"mission control brings you home" elsewhere), and once more to get out.

**Mission control talks you through it** (`rk_advice()`, the dash's last line): the pitch the
climb wants (`rk_pitch_target()`: straight up to 1 km, then over, level by `RK_TURN_ALT`), max
Q, staging, cutting the engine at an 80 km apoapsis, coasting up to it and burning level till
the periapsis clears the air, the way home from orbit. In orbit it says how to come home - and,
not asking, that the Moon is up there and when its window opens (`rk_tli()`). Things it says
once go across the top (`call()`). "...where are you going?" when you burn for it.

**The guidance computer** (`rk_autopilot()`, `p`): from wherever you are, it works out what you
want (`rk_goal()`: the station from the pad or from orbit until you have been aboard it, home from
the station or from orbit after it, a landing about the Moon, home from it - see The space station
below)
and does it with your keys (`hand=False`), and any key of yours takes her back. It flies the
gravity turn; coasts to apoapsis and circularises (keeps burning once started, nosed up if it is
sinking - it gave up halfway once, when the time to apoapsis jumped to a whole orbit); waits for
the Moon's window and burns; **trims** on the way out to a signed miss distance (`_ap_trim()`:
tries 2 m/s and works out the burn; the plain distance is a V and the trim went off the wrong
side of it); brakes into the Moon's orbit or straight in; lands by a suicide burn and a slow
last 100 m; lifts off, makes orbit, and burns for home where leaving the Moon's sphere sends you
backwards against its way round (the way out turns about 50 degrees from the burn); trims to
`RK_HOME_AIM` - by the Kepler periapsis once clear of the Moon (`rk_predict()`'s "peri"), since
a path into the ground stops the prediction at the ground and the trim had nothing to steer by;
drops the stages, rides in on the shield, arms the chutes. **It is the test**: checks.py has it
fly to orbit, home from orbit, and the whole way to the Moon and back.

**Warping, the computer's way** (`_ap_warp()`): as fast as leaves three real seconds before
whatever is next. A whole Moon mission is about eighteen minutes on the clock, most of it the
climb and the landing, which are the parts to watch.

## What you see

`render_spaceflight()`: the window, the outside, or the map, the dash under it.

- **Low down** (under `RK_STREET`, 900 m, near the pad) the window is the city itself, from the
  capsule, looking back west at the land - mission control's onboard camera. The outside view
  here is the street renderer from beside the rocket, at her height (a camera on the ground
  loses her above twenty degrees: it cannot look up).
- **Above that**, `rk_scene()`: every cell a ray, tried against the Earth and the Moon as
  spheres, with what does not change across a row or down a column worked out once. The Earth
  (`_rk_earth()`) lit by `RK_SUN`, which is behind it from the city: the night side with the
  coast - the hotels' line of light - the city's lights thinning inland, the dark sea, clouds; the
  day side, round the far side of an orbit, blue sea, land, white cloud; dusk between. The air's
  edge is a thin blue line - only rays through the lowest 20 km glow, and only from over it (from
  inside it the whole sky lit). The sun, the stars by direction so they hold still. The Moon
  (`_rk_moon_surface()`): grey, seas, craters, its night lit faintly by the Earth - without that
  you came down on nothing.
- **The camera** (`rk_camera()`): round the Earth, back along the way you came and down at it
  more the higher you are; about the Moon, along the ground towards the Earth, down at the
  horizon from up there and up a little at the Earth once down; between them, at the Moon on the
  way out and the Earth on the way home.
- **Outside** (`v`): beside her, near enough that what is left of her is a good part of the
  picture; `rk_draw_rocket()` draws the stack turned to her pitch - white, dark bands at the
  joins (reverse-video blanks, which reached the terminal only from 2026-12-04: see The
  corner store), ASCII down the booster - the flame (longer and wider the thinner the air), the chutes,
  and coming in the air on fire round the shield.
- **The map** (`rk_map()`): the body you are about and its air, your orbit from the elements
  with A and P and their heights, the Moon and its path when they are in it, the prediction
  (`rk_forecast()`, a few thousand steps, worked out every second or so) when it leaves the orbit,
  and MOON ENCOUNTER with how close. Its title is on the second row: the top bar covers the first,
  and a pty case caught the map "never drawing" because of it.
- **The dash** (`rk_dash()`): height, speed, climb, mission time; apoapsis and periapsis and the
  time to the high point; the stage, its fuel, the throttle, the pitch and what the climb wants,
  the hold, the warp; Q or the heat. On a big window height and speed in block letters.

**What it costs**, at 300x90: 15 to 23 ms a frame, every view, all the way through.

## The easter egg

The Moon is not on the panel and mission control never sends you: in orbit it only lets slip
that the Moon is up there and when its window opens ("Mission control would never ask you
to"), and when you burn for it, "...where are you going?". Once you are on the way, `p` will
land you (`rk_goal()` takes it you want the Moon), and once there, take you home.

**On the Moon it was all true.** Through the old man's telescope (see the telescope, in
`render_telescope()`) the Moon does something on a loop: a lander comes down, somebody plants a
flag and waves, a cow goes over it, and it winks. Come down on it yourself and in front of you
across the dust (`rk_moon_props()`, `RK_MOON_PROPS`): his lander (`RK_LANDER_ART`), his flag
(`RK_FLAG_ART`), and the cow (`RK_COW_ART`), chewing, now and then winking (`RK_COW_WINK`), now
and then a moo - and the Earth over the horizon behind them. Mission control, a few seconds
apart (`RK_MOON_CALLS`), has nothing to say about it, at length. Each drawing is a whole number
of times its own size from where you stand (`fit()`): stretched by any other amount some
characters doubled and some did not, and the cow's face came out `((__~~)`. They stand
wherever you come down - the Moon is the old man's, all of it.

## The space station

Asked for on 2026-12-21: "Let's expand on outer space a bit. Build the international space
station." It goes round at `RK_ISS_ALT` (110 km), higher than the 80 km orbit mission control
asks for, on a circle the way you go (`rk_station()`): from that orbit you are lower and faster,
catching it up, so **getting there is the real thing** - wait for the window, burn up to its
height timed to arrive a little behind it, and close in the last of the way. Everything stays in
the plane, as the rest of the flight does: its middle is on the orbit, the line of modules is in
the plane along the way it goes (`RK_ISS_BODY`, the only part of it you can hit), and the truss
and arrays stand out of the plane, where nothing of yours goes. `rk_iss_axes()` gives its own
two directions, along and up; `rk_iss_local()` and `rk_iss_point()` go between those and the
plane, the point's speed with the turning in it (it keeps one side to the Earth).

**Where it is at liftoff** (`RK_ISS_AT`) was measured: the guidance computer's climb, and the
station put so that the wait for its window after it is about an orbit. It comes out all but
overhead at liftoff, which is how a launch to a station is timed, and mission control on the pad
says so.

**The window** (`rk_iss_window()`): the Moon's transfer again, to arrive `RK_ISS_BEHIND` (2.5 km)
behind it. It is not exact - the orbit under it is a little eccentric - and measured, the burn
alone passes 10 km off it. **The last of the way** (`_ap_close()`, inside `RK_ISS_CLOSE`) takes
that up: it wants to close on the port at a speed that falls with the distance (`0.3 + d / 40`,
at most 40 m/s), and burns, nose along it, for whatever that wants and her speed against the port
has not got - closed loop, so orbital mechanics' odd ways close in (thrust at it and you rise
and fall behind) are corrected as they happen. From anywhere but behind the station it goes out
from it and round behind first; behind it but off the port's line, onto the line first, so the
last of it is straight along the port's axis and the window sees the station square on.
Measured from the pad: orbit at 173 s, the burn up at 218, docked at about 300 - 79 s of
closing in - with no bumps, and about half the upper stage's fuel left. A slow
`0.3 + d / 250` took ten minutes, and dropping the warp to nothing whenever it burned did too:
it warps at four while it burns, ten in the last kilometres (`max_warp()`).

**Docking** (`_near_station()`, every step near its height): inside `RK_DOCK_R` (8 m) of the
port (`RK_ISS_PORT`, at its back) at under `RK_DOCK_V` (0.8 m/s) against it and you are docked
(`dock()`); into the rest of it under `RK_BUMP_V` (4 m/s) a bump, put back outside it at a third
of the speed going the other way; faster, COLLISION and the end of the flight. Near it the step
is short (`_h()`), so nothing goes through the port between one step and the next. Docked
(`state "docked"`), she rides on the port (`_ride()`), time can go at any warp, and SPACE
undocks (`undock()`), backing off at 0.6 m/s; she has to be 24 m off before the port will take
her again (`port_clear`).

**By hand.** Inside `RK_RCS_RANGE` (1 km) the throttle works the thrusters (`rcs()`, `RK_RCS`:
1 m/s2 at full, a tap of W a tenth of that), and inside `RK_ISS_NEAR` (100 km) `h` goes on past
retrograde to TARGET (nose on the port) and MATCH (nose against your drift from it). The dash
says how far the port is and how fast it closes (range rate, minus closing); mission control
(`rk_iss_advice()`) says when the window opens, how far ahead it is, and then the kilometres,
the thrusters, the port. The guidance computer from the pad (`p`) flies the whole thing and
hands her back docked; `p` docked brings her home ($1500, `RK_PAY[2]`). The Moon's hint in
orbit comes after the station now, and `rk_goal()` no longer sends her to the Moon from the pad
- before, an orbit with no apoapsis yet (the pad, the climb straight up) read as one bound for
the Moon.

**What you see.** Within 60 km (`RK_ISS_LOOK`) the window turns to the port (`rk_camera()`).
`rk_draw_station()`: far off one steady light - white in the sun, a grey + in the Earth's shadow
- with brackets and how far, so it can be found; closer, `ISS_PARTS`, a box model, every cell
over a box's outline a ray tried against it in the station's own frame (a slab test), nearest
wins. **A box thinner than a row where it is gets widened to one**: the truss, three metres
thick, fell between the rays from 150 m and was not there. The arrays are gold and follow the
sun (lit whenever it is on the station); modules white in the sun, grey in the shade, a dark band
at each join, the odd lit window; the port at its back a ring with a green cross on it; red and
green at the ends of the truss, a strobe, two lights by your port. Nothing of it shows round the
far side of the Earth. From 60 m in the port's cross fills the middle of the window.

**Aboard** (docked, the window; `render_aboard()`): the cupola - the round window and six
round it, the hexagon turned a twelfth so that no frame between two windows is level (a level
one is two rows of solid frame across, at two to one) - with the Earth straight down through
it, the way she goes up the window; the inside dark round it, seams, handrails, a light or two;
the crew floating either side (`ISS_CREW`, `_blow_up()` on a big window), a pen going round,
and what they say (`iss_talk()`): about the city as it goes under (it is on the night side, so
the coast's line of light), about the day when the sun is on the station. `v` docked is outside:
a camera going slowly to and fro round the station with her on its port (`rk_iss_camera()`).

**What it costs**, at 300x90: the window in to the port 18 to 26 ms; aboard 13 (41 at first:
the cupola's shape is worked out once per size, `_cupola_shape()`, and the Earth is drawn
through the windows only - `rk_scene()`'s `spans`); outside docked 22.

**Going over the city** (`iss_pass()`, `draw_iss_pass()`; see The night sky): every
`ISS_PASS_EVERY` (600 s, about one a night), up out of the west and across the southern sky or
the northern, a steady white light, never blinking - which is how you tell it from a plane - and
gone before it sets, red and then out, into the Earth's shadow. On the street by bearing, like
the moon; on the skyline on the moon's scroll. Under 0.15 clarity, in fog and on the strange
night it is not there. It has no key: a pass is up about a third of the time. Through the old
man's telescope, while one is over, it crosses the field before the lander comes down, and he
says so. Nothing ties it to the station you fly to: from the city a pass in the one plane
everything flies in would go straight overhead, and the street sees 25 degrees of sky.

## Splashdown, and the boat out to you

Asked for on 2026-12-22 ("I like the splashdown idea for sure"). Home under the chutes used to
end on the flight's last screen and `x` put you at the foot of the causeway. Now, with the sea
on, a SPLASHDOWN hands over to `Recovery` - after `RK_SPLASH_HOLD` (6 s) of that screen, or
at once on `x` - and you are down in the city's own sea:

- **Where** (`recovery_harbour()`, `recovery_site()`): off the nearest harbour, the splashdown
  zone `RECOVERY_OUT` (520) out past the end of its quay and up to `RECOVERY_SIDE` up or down the
  coast, stepped further out till it is "sea". The orbit's own geometry is not mapped onto the
  city: a small world 600 km round would put you anywhere, and anywhere is rarely near a boat.
- **What you see** (`render_recovery()`): from out at sea looking back at it (`RECOVERY_CAM`)
  with the shore's lights behind - the capsule (`CAPSULE_ART`, scorched, its window lit) riding
  the swell (`capsule_bob()`: in deep at first, then up), its beacon going, the three chutes flat
  on the water off to the side (off to the side: between it and the camera they were a mess of
  dots in your face), lines back to it, the green dye going out round it, and at first the
  splash. `v` is the porthole (`draw_porthole()`): round, its frame, the picture rolling, and
  the sea slapping up over the bottom of it now and then. SPLASHDOWN and the flight's words over
  it for the first seconds, in block letters on a big window.
- **The boat** (`draw_herring_at()`, `recovery_route()`): Cap'n Redgill's Salty Herring (see
  Fishing), her berth empty while she is out (`_herring_out`), casts off after `RECOVERY_WAIT`
  and comes out at `RECOVERY_SPEED` with her light on you, to lie `RECOVERY_BY` off the capsule
  up or down the coast - beside it from the camera; lying between it and the shore she was
  drawn over it. The camera swings to take her in as she comes. On the radio meanwhile
  (`CAP_SPLASH`, and the parrot's `CAP_SPLASH_PARROT`).
- **Alongside**, `x` climbs across, and the ride in is `render_voyage()` back along her way out
  with lines of its own (`CAP_RIDE`; `render_voyage()` takes a trip's `lines` now), `a`/`d`
  looking round. On the quay (`ashore_at()`, the end of it facing the town) you are paid the
  flight's money (`RK_PAY`) and the top bar says so.
- **`x` twice while you wait** has him tow you straight in, as before but on the quay.

Without the sea, or with no harbour near, it is the old way: paid, and the foot of the
causeway. ctrl-a `R` (checks only) puts you straight in the sea, as a flight would. About
28 ms a frame at 300x90 from outside, 31 through the porthole, on the machine that measured the
roof at 44.

## The pale blue dot, and no way back

Asked for on 2026-12-22: "I want the pale blue dot to be the furthest destination you can
travel with the rocket. However you can never return, just like voyager one. It'll kinda be like
a game over endlessly drifting in space." Escape is in reach: from orbit it is only about 90 m/s
more than the burn to the Moon, and the upper stage has plenty. Before this, nothing happened if
you escaped; the flight just went on into nothing.

- **The way out** (`rk_escaping()`): over the speed to leave the Earth's pull, clear of the
  Moon's, going away. Mission control says so once ("for good... burn retrograde now"), and
  once more at 60% of `RK_DOT_D` ("last chance"). Past `RK_DOT_D` (40,000 km) she is **gone**
  (`_go()`): no engine, no holds, no guidance computer; any key but time says nothing aboard
  could turn her round. Short of escape she never goes, however far the apoapsis.
- **Out there** (`step()`, state "gone") nothing is worked out any more: straight on at her
  speed to infinity (`gone_r()`), and `>` / `<` go to a hundred million times
  (`RK_DEEP_WARPS`). As the signal home passes a light-minute, an hour, a day (Voyager 1's own
  mark, reached in the autumn of 2026), a year and the nearest star's distance, a line for each
  (`RK_DOT_MILES`).
- **The view** (`render_pale_dot()`, instead of everything else in `render_spaceflight()`):
  black, a few stars that hold still, the sunlight scattered across the picture in soft dotted
  rays leaning a little, as in the photograph (a scatter of dots read as noise), and in one of
  them the Earth: a small disc while it is one, then `o`, then a pale `.` that grows fainter and
  flickers further out but is never gone; the Moon a grey `.` beside it while they are more
  than a cell apart. Along the bottom: how far (km, millions, AU, light-years: `rk_far()`), the
  signal time (`rk_span()`), her speed, how long out, the time warp; how far in block letters on
  a big window.
- **The speech** (`RK_DOT_SPEECH`, `rk_typed()`, `draw_typed()`): asked for as "an ascii city
  related parody of the speech ... with the same kind of tone and length" - "how every illegal
  raver you've ever known took place on that blue dot" - typed "letter for letter, 8-bit style".
  Carl Sagan's words are his estate's, so this is the city's own, written new: about 270 words in
  eight paragraphs (the ravers in the hollow, the cab drivers, the fishermen, the claw machine,
  the stadium, the karaoke bar, the noodle counter, the fortune teller, the Old One and his
  mother, Chinatown's ramen, the fire escapes, the league... and "That was you."). A paragraph at
  a time at `RK_TYPE` letters a second, in a dark box like an old game's, the letter just struck
  white and a cursor blinking after it, each held `RK_TYPE_HOLD`; then quiet but for the marks.
  A check makes sure the original's phrases are not in it.
- **Letting her go**: `x` twice is ADRIFT - game over. You are back at the foot of the causeway
  ("another stands on the pad"), and she goes on for the rest of the session (`_adrift`,
  `adrift_now()`): mission control's screen has her at the bottom, LOST, how far and the signal
  time, still going.
