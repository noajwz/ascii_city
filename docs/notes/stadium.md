# The stadium, game nights, the betting window and the penalties

Asked for on 2026-12-05, from an ideas list: "A stadium on game nights. Floodlight towers
glowing from across the city and from the roofs; a roar from streets away; walk in and watch a
made-up match from the stands" - built with betting and the half-time shootout, which the
owner chose from the three ways in that were offered (watching only was the third).

**Where** (`stadium_of()`, `stadium_at()`): one in each `STADIUM_TILE` (400 cells) square
that has room, worked out like the landmark's block (see The landmark) - pure in its
coordinates, so `is_open()` can ask it. It needs a block `STADIUM_LONG` (10 to 16) cells
one way and `STADIUM_WIDE` (7 to 9) the other, which an ordinary block never is: it is
always two blocks run together where an avenue or a cross street was dropped (see Getting
lost is the feature). Away from the river, the woods, parks, car parks, the landmark, the
placed parts of town, the slope to the runway and the seafront; held against its south and
west streets, so the gate - the middle of the south side, face 3 - is on a road. About 124
of 144 squares have one, so one is never much more than a kilometre off. Every cell of it
is solid (`is_open()` says no right after the landmark), and `lot()` gives each its height
by `stadium_part()`: a **corner** cell under each mast (`STADIUM_CORNER_H`), the **stand**
a cell deep round the rest (`STADIUM_H`), and the **pitch** inside at `STADIUM_PITCH_H`.

**The stands are one cell deep and 8 high on purpose.** At two cells and 13 high, which
was tried first, a seven-cell-wide stadium had a pitch three cells wide, and the stand hid
all of it from any roof more than about 120 units off. The pitch is the thing to see from
up there.

**Game nights** are one in `GAME_ODDS` (3), on `night()`'s own hash (salt 23) - never the
strange night, nor a blackout, which would take the floodlights. All night a match kicks
off every `MATCH_CYCLE` (280 s) on `match_clock()`: 90 s a half (a minute of the match is
two seconds), 40 s of half-time, and a minute's break before the next. `<` on the panel
(NIGHTLIFE: NIGHTS and AND THE REST are as tall as an 80x24 window allows) goes on to the next game night and puts the next
kick-off twenty seconds away (`_match_shift`), time to get to the window.

**From the street** (`draw_stadium_column()`, `draw_stadium_lights()`): concrete, thin ribs
every half cell, two bands round it with the concourse lit warm through its openings
between them, the steel of the stand braced across the top, a chasing line of lights along
the roof on a game night, and the turnstiles lit in the gate. Over the gate its name in the
big font, lit in the neon colours on a game night, and under it who is playing. Facing the
pitch, seen from up high, the stand is terraces full of people in the two teams' colours.
Four masts, one over each corner, `STADIUM_MAST` (40) high, each with a bank of 7 by 4
lamps facing in: `@` in white on a game night and grey dots the rest, seen from
`STADIUM_GLOW` (900) off; and over the pitch a haze of light standing in the air. The
camera does not tilt, so close up the lamps are over the top of the screen; from about 110
units off they come into the top rows. The HUD (`stadium_hint()`) gives the roar on a game
night from `STADIUM_ROAR` off ("a roar from the south-east: a game on at the bowl"), what
is on at the gate, and "dark tonight" on the other nights.

**From up high** on a game night the pitch is drawn into its roof (`roof_over()` asks
`pitch_glyph()` for a pitch cell's rows): mown stripes in two greens and the chalk lines,
reverse video. The "don't fill the dark" rule for roofs is about ordinary roofs; this one is
floodlit grass. And the match is on it: `live_match()` keeps the match on at each stadium
and plays it on to the clock, and the players and the ball are world points
(`pitch_world()`), within 420 units and from 10 up.

**The gate** is a door (`venue_at()`, `stadium_gate()`): on a game night it takes you in
for `FEES["stadium"]` ($20) a visit, like a cinema seat; can't pay, and the turnstile won't
turn. The rest of the nights it is shut and you walk into a wall. A taxi destination ("the
stadium"), so no panel key of its own; ctrl-a `U` for the checks (free since the pool hall
went).

## The match

`Match` is eleven a side on a 105 by 68 pitch in metres, stepped from its kick-off at
`MATCH_DT` (1/20 s) on its own seed (`_mix(stadium seed, number)`), so it is the same match
whenever you come in, and coming in late plays what you missed: a whole match is about
0.05 s. A 4-4-2 (`FORMATION`) each, everyone easing to their place as the ball moves; the
one on the ball runs at the goal and every so often decides - shoot inside 25 m, pass
(forward, to someone unmarked, more so under pressure) or carry on; the nearest of the
other side closes him down at a jog, two of them in the last 30 m, and tackles; the nearest
of each side goes for a loose ball, the one a pass is meant for first. A shot is a shot
(`shot`) until it is out or picked up: the keeper catches it on the way in sometimes,
another player blocks it now and then, and at the line the keeper saves what is in his
reach most of the time. Corners, goal kicks, throw-ins; three seconds after a goal, the
side that conceded kicks off.

**Tuned by measuring, over hundreds of matches.** It took a few tries, and each one showed
something:

- The first version had the home side take 429 shots in 60 matches and the away side 1.
  The two strikers won the ball off each other in a scrum just over halfway, and the home
  side, kicking off with a head start, drifted forward. Closing down at a jog instead of a
  sprint, fewer tackles, and passing more readily fixed it: 38 goals to 37.
- Whoever was first in the list of players took every loose ball. That was home, so the
  list is now gone through from a random place.
- How good a team is first set how fast its players ran, and the better side won nearly
  every time. Its effect on speed is 0.3 of what it was.
- Now 2.6 goals a match, 3% goalless, about 50% home wins, 20% draws, 30% away.

**A match never quite got to full time**: 4400 steps of 0.05 add up a hair short of 220,
so `done()` was never true and bets would never have settled. `update()` and `done()` have
the slack in them now, and a check plays matches to the end.

## The betting window

`match_odds()` prices six bets - either side to win, a draw, either side to score next, no
more goals - from the score, the time left (`play_left()`) and the two sides, as Poisson
goals for each. The numbers in it were fitted to the matches, not guessed: `GOAL_RATE`
from the goals a second of play, `GOAL_SWAY` (5) for how much a better rating tilts it,
`HOME_TILT` for playing at home, and `QUIET` (1.3) because a goalless match is rarer than
Poisson says - with plain Poisson, "no more goals" before kick-off paid back 33% over the
stake. The house takes 14% off the fair price (`0.86 / p`), capped from 1.05 to 40. Measured
over 390 matches, a dollar on every bet before kick-off loses 16 to 21 cents on the five
main bets and 40 on "no more goals"; a check holds it so that none pays.

In the stands `a`/`d` pick the bet (the line scrolls so the picked one is always in sight),
`n` the stake (`BET_STAKES`), `p` puts it on at the price on the board. The window is open
from the break before a match until `BET_CLOSE` (10 s of play) from the end; in the break
it is the next match's prices. Bets are in `Stands`, which `main()` keeps for the session:
they go on being played and paid whether you stay in the stands or not, and the HUD says
when one comes in or is lost.

## Inside

`render_stadium()`: the scoreboard (block letters on a big window, short names and the
clock: the minute, HT, FT, or the time to kick-off), the far stand two rows of fans in the
teams' colours with a wave going round and up on their feet for their side's goal, the
pitch under the floodlights - a trapezoid, the far touchline narrower, worked out once a
window (`_pitch_cells()`) with its stripes, boxes, circle and goals - the players and the
ball on it, GOAL / HALF TIME / FULL TIME / KICK OFF over it in block letters, the heads of
the row in front, and the window along the bottom. It grows with the window, which is the
big-window scaling for it (see Big windows in CLAUDE.md); `z` gives the small one back.

## The penalties

At half-time and in the break between matches (`pens_open()`), `k` is five penalties for
`PEN_COST` ($10); three in pays $15, four $40, all five $100 (`PEN_PRIZES`). `Penalties`:
the aim sweeps across the goal (`p` stops it), the power goes up and down (`p` shoots).
Over 0.93 it is over the bar, past 0.99 of the way to a post it is wide and past 0.93 off
the post; the keeper dives left, right or stays (two in five each way), and anything within
his reach of where he goes is saved - more of the goal when the shot is soft. Anywhere else
is in. `render_penalties()`: the crowd behind the goal, the goal six times as wide as it is
tall with its net, and the keeper (`draw_keeper()`) drawn from his own height as limbs -
legs apart, arms out with white gloves, his arms covering a third of the goal, which is what
he saves - and turned about his feet for a dive, his arms on past his head. He was a
three-row sprite in a goal that filled the window at first, and a solid pillar after that.
`x` gives up the kicks and goes back to your seat; leaving the stadium does too.

## Not built

People walking towards it before a game, scarf sellers and a burger van outside were in
the pitch for it and are not here.
