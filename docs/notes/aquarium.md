# The aquarium

Asked for on 2026-12-04, from an ideas list of 2026-11-16 ("An aquarium in town ... a dark hall
of lit tanks"): "Make the aquarium, sounds cool. And definitely the tunnel tank to walk under as
an extra."

**Where** (`lot()`, right after the museum, the same way): one ordinary building with a street
front in `AQUA_ODDS`, on its own hash (salt 8101), only where there is nothing else - the museum
included - and not in a placed zone, so it moves nothing: of 37,997 buildings compared with the
code before it, none changed but the six that became aquariums. A taxi goes ("the aquarium"),
so no key on the panel; ctrl-a `Q` is the checks'. A ticket is `AQUA_FEE` at the door: can't pay,
and you are stepped back out with the price.

**From the street** (`draw_aquarium_column()`): dark, and along the front one great window lit
blue in reverse video, deeper blue lower down, its top an arch with a line of waves rolling
along it, a manta going slowly by in it and bubbles. `draw_aquarium_front()` is AQUARIUM in cyan
over the doors (big within `ARCADE_BIG`), a letter at a time lit white, the name under it, and a
fish swimming to and fro along the top of the board with bubbles going up. The board hangs at
4.9, just over the arch: hung where the museum's does, from across the street it was off the top
of the screen.

**Inside** (`Aquarium`, `render_aquarium()`): walked round in first person, a raycaster of its own
over a list of walls, as the museum's is, and the keys are the museum's: `w` `a` `s` `d`, `,` `.`,
`W` hurries, **enter** at a tank is your nose to the glass (`render_tank()`: the tank as big as
the window has room for, `a` `d` the next, `x` back), `x` or the door leaves (`aqua_exit()`).
The rooms go one after another away from the door, deeper as you go (`AQUA_ROOMS`, the ways
through `AQUA_DOORS`): the lobby with the reef and the kelp forest set in its walls and the
ticket desk; **the tunnel**, glass both sides and overhead, the open sea; the jellies, in the
dark; the deep, its two tanks and at the very end the giant squid's window, a bench before it.
The walls are dark, the tanks are the light, the floor has the blue of the tanks rippling on it
near them, and people stand at the glass as silhouettes, a child among them.

**A tank is drawn where the ray meets its glass**, not as a picture: at each cell, what swims
there or else the water (`_aq_glass()`). What swims is a function of the time (`aqua_swimmers()`,
once a tank a frame): each creature crosses its tank and turns at the ends, rising and falling a
little; a shoal shares one way and each fish is a little off it; a jelly drifts and pulses
between two drawings; **the giant squid comes out of the dark** for 30 seconds in every 75 and
crosses the window. Creatures are drawn facing right (`AQUA_ART`) and turned with `_aq_flip()`.
The water (`aqua_water()`): lit tanks lighter at the top where the light comes in, the bands of
blue dithered where they meet, light rippling along the top, bubbles going up in thin streams,
coral heads along the reef's bottom, kelp swaying from the sand; the jellies' water slowly going
round dark blue and plum; the deep black, with marine snow falling and only the creatures' own
lights bright. In a lit tank creatures are reverse video, coloured shapes in front of the light;
in the deep they are glyphs glowing on black.

**Up close a creature is a shape, not its letters stretched.** A creature's glyph can cover many
cells of the screen when you are near the glass; drawn by sampling, `|` became `|||||`. So where a
glyph of it is more than 1.6 cells across, the creature is a solid shape of its colour and each
glyph is drawn in one cell, the middle one (`aqua_creature()`, given the size of a screen cell on
the glass). Its colour still comes from the glyph, so the clownfish keeps its white bands.

**The tunnel** (`AQUA_TUNNEL`): its two side walls are one tank each, glass from the floor to the
ceiling, and above the walls each column carries on into the roof - the ceiling point of each
cell found by its distance and drawn as the same water - so it is one arch of sea over you. What
passes overhead (`AQUA_OVER`, drawn from under in `AQUA_UNDER`: a manta, sharks, a turtle, a few
tuna) goes down the length of it and round again, drawn only into the tunnel's water cells, dark
against the light. Two traps: the line `render_aquarium()` puts along the top of a wall wrote
over water, which is a blank in reverse video, and made black steps up the arch (it only goes
where nothing has been drawn now); and the glass stopped at its own top while the ceiling
started a row above, leaving the same steps.

**Speed.** At 300x90, close to the reef (the whole screen glass, 27,000 cells) the first version
took 35 ms. `aqua_col()` works out once a column what does not change up it - the coral's height
and colour, the kelp, whether bubbles go up it, its colours - and `aq_ink()` remembers each colour
instead of asking `mus()` a cell; the noise that breaks the bands is only made near a band's
edge. About 20 ms now for the reef and the tunnel at 300x90 and 10-13 elsewhere, 3-7 ms at
160x45. The whole frame depends on the window: it is first person, so on a big window it is
simply more of it, like the museum.
