# The stadium, game nights, the league, the betting window and the penalties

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
`MATCH_DT` (1/20 s) on its own seed, so it is the same match whenever you come in, and
coming in late plays what you missed: a whole match is about 0.08 s. The play runs at
`PLAY_SPEED` (1.4) of life, since ninety minutes go in three and a match wants its goals.

**Rewritten on 2026-12-13**, after the owner watched one: "the match itself usually results
in 2 characters being stuck on the ball together, or stuck inside the sideline of the other
goal". Measured, the first version had three faults under the look of it:

- **Whoever passed the ball took it straight back.** A pass starts at the passer's feet,
  and pick-up let any of the passer's side have a loose ball. Most "passes" were the
  same man again. `kicker` keeps him off it for half a second.
- **The man closing him down stood on the ball**, and a tackle only came now and then, so
  the two sat on it together. Now he stands off 2.2 m on the goal side, a tackle settles it
  three ways - won, knocked loose, or missed - and whoever lost out is left behind for
  `TACKLE_STUN` (`down()`, `is_down()`): he stands while play goes on.
- **The shapes shoved people onto the goal line.** Everyone's place moved with the ball
  and was clamped 2 m short of the line, so a whole side ended up stacked along it.

**How it plays now.** `plan()` every `PLAN_DT` (0.3 s): each side's 4-4-2 slides with the
ball - longer with it (back four `br - 18` from the ball), tighter without (`br - 20`,
never nearer goal than 7 m) - and forwards are held onside (the other side's last but one).
Teammates are pushed `SHAPE_GAP` (7 m) apart, places are kept `MARK_GAP` clear of the other
side's, and two of opposite sides running alongside on top of each other step off. Round
the ball, `roles`: one to press and, within 35 m of goal, one to cover; for a loose ball the
nearest of each side, the one a pass is for first, and the keeper only in his box. Nobody
goes near a keeper with it in his hands. The one on the ball (`carry()`) runs at goal round
whoever is in front of him, cuts in from the byline, and on his `think` timer shoots inside
`SHOOT_FROM` (32 m; most likely inside 22), crosses from the byline (`cross()`, in the air),
passes (`best_pass()`: forward, to someone free, along a lane nobody is on - or a through
ball `THROUGH` in front of a forward with nobody to beat him to it), keeps going if he has
room, or under pressure near his own goal clears it (`clear()`). Passes are hit to roll as
far as they must (`roll_speed()`, the inverse of the ball's drag); anything over 28 m goes
in the air, and nobody touches a ball in the air (`lofted`) till it comes down. The one a
pass is for, once he is within 3.5 m of it, has it - before, his marker took 40% of passes
off his toes. The keeper catches a shot on the way in now and then, saves at the line
`KEEPER_SAVES` (0.55) of what is in his reach, and throws or kicks it out (`distribute()`).

**Measured, 800 matches:** 2.4 goals a match, 6% goalless, 47% home wins, 24% draws, 29%
away; 96% of passes get to their man; about 10 shots, 70 passes and 7 restarts a match.
Against the old match, the same measure: pairs within 1.2 m of each other for two
seconds or more, 10 a match before and 1.7 now; outfield players stood on a goal line, a
sixth of one at any moment before (the ball was within 15 m of a goal line 23% of the
time) and none now. The old one's ball was loose 3% of the time - every pass came
straight back to the passer - and is loose 46% now, passes on their way. `HOME_EDGE` (1.08) is the home side's lift - at 1.04 home and
away won as often as each other. The checks count passes received, own passes retaken
(none), pairs glued together and players on the line.

**Kits** (`match_kits()`, "the match I watched was like pink vs hot pink"): each team in
`TEAMS` has its colour and a change strip. The home side wears its colours; the away side
wears theirs unless the two are nearer than `KIT_GAP` by `_kit_gap()` - the "redmean"
distance between the two xterm colours - and then its change strip, or the furthest of
`KIT_SPARE`. The keepers wear whichever of `KEEPER_KITS` is furthest from both. The worst
pairing of the 90 is orange against violet. The pink teams went: Neon City is the one in
hot pink, and nobody else is near it. The terraces from the roofs are in tonight's kits.

## The league

The ten teams play each other home and away (`fixtures()`, the circle method, in a new
order each season): 18 rounds, a round every `MATCH_CYCLE`, the same round all over town.
Every stadium has one of the round's five games (`stadium_game()`), and a game is the same
match wherever it is on - its seed is the season, the round and the game, not the stadium.
Nothing is kept, so `league_table()` builds the table from the season's rounds gone by:
each game's real result if it was played out this session (`_league_results`, written by
`Match.update()` at the whistle), otherwise `quick_result()` - Poisson goals from
`goal_rates()`, the window's own model, on the game's seed. Simulating the whole season
instead would be 85 matches, seven seconds. A match you watched is in the table as it
finished.

In the stands, `l` puts the table up on the big screen instead of the pitch, and it comes
up by itself at half-time and in the break (`table_time()`): position, played, won, drawn,
lost, goals, difference, points and the last five, the two sides playing here marked, then
the round's five games as they stand, played on to the clock (`Stands.round_of()`).
The other four are caught up `CATCH_UP` steps a frame, not all at once: a match from its
kick-off is a tenth of a second, and four of them in one frame was a hitch you could see -
and enough, with six games at once, to make the museum's pty case miss its timing. Once a
game's score has been up on the board, `Stands.update()` plays it on to the whistle, so
it goes in the table as it finished. The
window gives the two sides' places, "DOCKERS (3rd) v UNITED (7th)".

## The betting window

`match_odds()` prices six bets - either side to win, a draw, either side to score next, no
more goals - from the score, the time left (`play_left()`) and the two sides, as Poisson
goals for each (`goal_rates()`). The numbers in it were fitted to the matches, not guessed,
and fitted again when the match was rewritten (800 matches, maximum likelihood):
`GOAL_RATE`, `GOAL_SWAY` (2) for how much a better rating tilts it, `HOME_TILT` (1.0 now:
the home edge is in the ratings), and `QUIET` (1.18) because a goalless match is rarer than
Poisson says. The house takes 14% off the fair price, more on a long shot the way a
bookmaker does (`(0.86 - max(0, 0.2 - p)) / p`), capped from 1.05 to 40.

The check prices 120 matches at one stadium and holds every bet to losing money - each
against twice its own sampling error. A goalless match is about one in sixteen, so over 120
matches its return swings by a third on luck alone: the check's stadium happened to have 14
goalless matches where 7 were due, and "no more goals" came out 73% up on a fair price.

In the stands `a`/`d` pick the bet (the line scrolls so the picked one is always in sight),
`n` the stake (`BET_STAKES`), `p` puts it on at the price on the board, `l` the
league table. The window is open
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
