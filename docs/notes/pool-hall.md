# The pool hall

Picked from an ideas list on 2026-12-04 ("Built the pool hall", read as "build").

**Where.** One lot in `POOL_ODDS` (900), on its own hash (salt 7301; 3101 is the
manholes'), after the minigolf course in `lot()`'s chain, on a street face, not in the
financial or residential parts of town or a park (`b["pool"]`). Held at `POOL_H`, a storey
and a bit, so the windows are where you look from across the road. A taxi destination
("the pool hall"), no panel key (taxi places get none), and ctrl-a `U` for the checks (`u` is the panel's strange night, and the panel reads it first).

**From the street** (`draw_pool_column()`): dark brick, a band of green neon chasing under
the roof, and along the ground floor the windows - one table either side of the door, three
along a wall without one - each a green lamp shade hanging on its cord, its light under it,
the cloth (`=` in green) with a ball or two on it and the legs. Laid out round the door on
purpose: on a five-unit front, windows on a plain period put the door through the middle
of both tables, and you only ever saw half of one. `draw_pool_front()` is POOL over the door
(big within `ARCADE_BIG`), the name under it, and a neon cue drawing back slowly and
hitting an eight ball, which flashes. The ball is drawn solid between its edges or the
windows behind read through it ("(080)").

**It is really played.** `Pool` is eight-ball by bar rules against whoever is at the table,
on a nine-foot bed in inches (`POOL_L` x `POOL_W`, balls `POOL_R`). `step()` at `POOL_DT`
(1/800 s, half an inch at the hardest shot): each ball slows by `POOL_ROLL` plus
`POOL_DRAG` of its speed, comes off a cushion at `POOL_CUSHION`, and two touching balls are
pushed apart and pass what is along the line between them at `POOL_KISS` (equal mass). A
pocket is a reach round a point just off the table (`POOL_POCKETS`); within `POOL_JAW_C`
of a corner and `POOL_JAW_S` of a side pocket there is no cushion, so a ball can get in,
and one that gets past the mouth without dropping comes off the jaw. Spin is follow and
draw only, `w`/`s`, five steps: it wears off along the cloth (`POOL_SPIN_RUN`) and at the
first ball it touches pushes the cue ball on or back along the way it was going, by as much
as the hit took off it - so a full hit draws back and a thin cut keeps its line. Measured:
straight in drops in all six pockets at any power over the softest; round the cushions a
ball only ever slows.

**The rules** (`judge()`): a scratch, missing everything, the eight first on an open table,
or theirs first once the groups are set is a foul - the other player's turn with the cue
ball in hand anywhere. The first ball down after the break picks the groups; anything of
yours down and you go again. The eight on the break comes back to the foot spot. The eight
after your seven wins, early or with the cue ball loses. You break first, from behind the
head string; after that the breaker alternates.

**Whoever is at the table** (`HUSTLERS`, by the hall's seed: a name and how far off their
aim goes) thinks with `think()`: every pot in sight by the ghost-ball method, with the path
to the ghost and the ball to the pocket clear, scored by the cut and the distances; with
the cue ball in hand, it tries spots straight in behind each pot and a few anywhere. The
power is worked out (`speed_for()`, from `pool_reach()`, the stopping distance of the
cloth's slowing) rather than guessed. Then they miss by `aim_off * POOL_SLACK[stake]`
degrees: **they play down to the money** - sloppy at $10 a rack, sharp at $250. Measured
over racks played out by `think()` on both sides: about 45 shots a rack at $10 and 21 at
$250. Each spot is tried only against its own pot: every spot against every pot was a
quarter of a second's hitch when they had the ball in hand.

**Money**: the stake (`POOL_STAKES`, `n` goes round them) is paid when the rack starts;
win and `payout` is twice it, which `main()` puts in the wallet. `x` gives up a rack;
walking out on one (a taxi, the menu) gives it up too. The racks won and lost at each hall
are kept for the session (`pool_tables`), and whoever is there says hello when you come in.

**Keys.** Placing the cue ball: arrows or `wasd` an inch, `WASD` four, `p` puts it down.
Aiming: `a`/`d` a degree, `A`/`D` 0.15 of one, `w`/`s` spin, `p` starts the power meter
and `p` again shoots (curses sees no key go up, as the bowling alley's meters), `s` backs
off the meter. While a rack is on every key is the table's, as at the bowling alley.

**Inside** (`render_pool()`): the table from above, as big as the window allows and capped
at `1.45 * big_scale()` columns an inch, so it grows on a big window and `z` puts the small
one back. A cell is twice as tall as wide, so a row is two inches and a column one. The
cloth is reverse video, lit green (`mus("felt")`, 28) in two pools under the lamps and
darker between (`mus("pine")`), the edge of the light broken up; worked out once per
window (`_pool_cloth()`, with the floor boards in `_pool_room_at()`): with the exps per
cell per frame it was 16 ms at 300x90, cached it is 2. The rail is wood in reverse video
with its diamonds, the pockets black holes cut into it. A ball is cells of its colour: on
one row always the same number of cells across (or they swelled and shrank as they
rolled), a solid all colour, a stripe white with its colour in the middle (on a big window
white top and bottom - a real stripe), the eight grey, numbers on them when they are three
cells wide. Ball six is `leaf`, not `green`: green on the lit cloth was invisible. On your
turn: dots to where the cue ball meets the first ball, the ghost ball there as a ring of
`o`, the way the object ball goes, and a comma line where the cue ball glances off; or the
cushion, and once off it. Lines out of a ball are counted from the ball's own cell, or a
ball on a row boundary had its cue a row off. The cue (reverse tan, a blue tip) is drawn
back with the power. Whoever you are playing stands beside the table on a window 120 wide
or more (`HUSTLER_ART`, `_bar_sprite()` k times over). Under it: whose balls are left in
their colours, the stake and the racks, what they last said, and what the keys do now.
Banners (SCRATCH, FOUL, YOU HAVE SOLIDS, YOU WIN) in `_blocks()` over the cloth - there is
no colon in the block font, hence no "YOU: SOLIDS".
