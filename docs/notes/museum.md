# The museum, and the paintings in it

Asked for on 2026-11-24 as "a videogame-museum you can walk in to and have ascii art of videogames
I love". Built that way - with pieces of its own for each game - and on 2026-11-29 made an art
museum instead: "Please remove the videogame aspect of the museum and make it a regular museum
with ascii paintings". The building and its front were kept: "I do like the museum and it's
outside design."

**Only paintings that are free to copy.** In the EU a painting is protected for its painter's
life and seventy years (the owner is in the Netherlands); in the US whatever was published before
1931 is out of copyright by 2026. Everything hanging is centuries or a century old, by painters
dead long before 1956. The ASCII is drawn here, not taken from anyone's photograph. **Before
hanging anything new, check the painter died more than seventy years ago** - Picasso, Dali,
Magritte, Hopper, Warhol and the like are not free.

**The paintings** (`art_*()`, `MUSEUM_WINGS`): THE OLD MASTERS - Mona Lisa, The Night Watch, Girl
with a Pearl Earring, Wanderer above the Sea of Fog, The Great Wave off Kanagawa; IMPRESSIONISTS
AND AFTER - Impression, Sunrise; A Sunday on La Grande Jatte; Sunflowers; The Starry Night; The
Scream; The Kiss; Water Lilies. Each its own shape (width for height: Mona Lisa 0.69, Water Lilies
1.9), with a plaque: title, painter, when and where it hangs, a line written here. Every one moves
a little - the stars turn, the wave curls, the mist drifts, the gold glints.

**Drawing** (`Canvas`): a painting is a function drawing in a space 100 high and 100 * its aspect
wide, y down, at whatever size it is asked for - never stretched. `area()` asks a function what
is at the middle of every character; `ell()`, `poly()`, `line()`, `put()` and `words()` go on top.
It answers with a brightness (`MUS_RAMP`) or a glyph and one of `MUS_256`, the museum's colours,
paired on a 256-colour terminal only; `mus()` finds the city's nearest on one without.
**Lessons, from looking at them in colour** (tools/screenshot.py's `to_svg()`, rasterised with
`qlmanage`, padded square): faces and hands are one glyph lit by its colour (`_skin()`), because a
ramp of glyphs over a face reads as texture; nothing is black on the terminal's black - "ink" is
for backgrounds only; the subject dense, the ground sparse; strokes follow the brush
(`_stroke()`). `_rough()` is cached. 1-7 ms each at 140 x 44.

**To hang another**: a function and a row in a wing - the painting, its aspect, title, painter,
when and where, a line. The wing is longer by it. A third wing is another entry and opens straight
ahead of the door; three is the most. A check hangs twice as many and a third wing.

**Where** (`lot()`, last of all): one ordinary building with a street front in `MUSEUM_ODDS`, only
where there is nothing else and not in a placed zone, so it moved nothing: 44,869 buildings compared
with the code before it, none changed but the museums. One is usually 150-350 units off. A taxi goes
("the museum"), so there is no key on the panel; ctrl-a `z` is the checks'. From the street: pale
stone, banners of squares that scroll, ART MUSEUM over the doors and a heart that beats
(`draw_museum_column()`, `draw_museum_front()`). Walked in to, like any door. Free.

**Inside** (`Museum`, `render_museum()`): walked round in first person, a raycaster of its own over a
list of walls, not the grid. `museum_plan()` works the rooms out from the wings: a lobby with the
desk and a heart of cubes turning on a stand, a wing through the arch on the left and one on the
right, a painting every `MUSEUM_BAY` down both sides and one on the end wall, benches, and four
visitors who move along, stood to one side of what they look at. Walls are dark and the paintings
are what is lit. On a wall a painting is drawn at the nearest of `MUSEUM_SIZES` to its size on
screen and looked up from that, and drawn again within `MUSEUM_BUDGET` a frame. `w` `a` `s` `d`,
`,` `.`, `W` hurries; its plaque comes up when you are stood at it, and **enter** is a closer look
(`render_piece()`): as big as the window has room for, moving, with its line; `a` `d` along to the
next, `x` back. `x` or walking out of the door leaves (`museum_exit()`). 4-8 ms a frame at 300x90.
