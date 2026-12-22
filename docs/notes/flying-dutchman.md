# The Flying Dutchman

Asked for on 2026-12-22, from a list of suggestions ("a ghost ship on fog nights"): "make it the
ship of the Flying Dutchman". So on a rare fog night an old three-master under full sail comes out
of the fog past the end of the ocean pier, glowing, her sails in rags, a lantern at her stern and
nobody at the wheel, crosses the sea with no wind and no wake, and goes back into the fog. Folklore
only: Captain van der Decken, who swore he would round the Cape of Good Hope if it took him till
doomsday, and the ship that is still trying. Nothing from any film.

**When.** Only on a fog night (see Fog nights): one fog night in `DUTCH_ODDS` (7), on its own
hash (salt 41), never with the fireworks or the drones. That is about one night in seventy (290
in 20,000). The deep one never comes up in fog, so the two never share a night. She goes by
**twice** on her night (`dutch_t()`, salt 43 for the times), at hashed times in the first and
second halves of the night, the second time the other way, off **every** ocean pier at once, as
the deep one does. Each time is `DUTCH_LIFE` (100 s) of her and `DUTCH_AFTER` (30 s) of the old
men talking about it.

**Where.** `dutch_sites()`: `DUTCH_OUT` (95) units past the end of each pier, sailing a line
crossways to it from `DUTCH_CROSS` (260) one side to as far the other. From the boardwalk at the
pier's foot she comes in from one edge of the view, passes behind the end of the pier and goes out
at the other.

**Why she is drawn after the fog.** The fog takes everything past `FOG_FAR` (42), so the end of the
pier, never mind past it, is fog from the boardwalk. Drawn in the scene she would be hidden like
everything else. So `draw_dutchman()` runs after `draw_fog()` in `render_street()` and paints her
**only into the cells the fog has taken** (a blank, `.` or `:` in `FOG`, `FOG_DIM` or nothing).
Anything still clear of the fog is nearer than she is and stands in front of her: the pier's lamps,
its blooms, the hall. Buildings hide her too (`hidden()`). From a roof there is no fog
(`v.fog` is street level only) and she is drawn over what is there; she is still a long way out.

**What.** A flat broadside profile in the plane she sails along: her length `DUTCH_LONG` (150)
of her own units, from the stern lantern to the tip of the bowsprit, times `DUTCH_SIZE` (1.4).
Every cell of the screen in her box is turned back into a point on that plane (the projection
inverted) and asked what of her is there (`dutch_part()`):
- the **hull**: a high stern, the waist low, a raised forecastle (`DUTCH_SHEER`), a row of
  gunports with a few lit, and the great cabin's windows astern;
- three **masts**, square sails in three tiers on the main and the fore (`DUTCH_SAILS`), a lateen
  on the mizzen and a jib, all **in rags**: holes by hash (`_torn()`), the same rags every night,
  and a ragged, bellied foot to each sail. The sails are narrower than a real ship's: as wide as
  they ought to be they ran into one grey mass from the shore;
- the **yards**, the stays and the bowsprit as lines with the slant they have on screen. The
  shrouds were drawn too, and from the boardwalk they were a thicket of slashes, so they went;
- **St Elmo's fire** flickering at the three mast heads, the stern lantern, and a **pennant** from
  the main top streaming aft: she sails into the wind.

`dutch_column()` works out once per screen column which of those can be in it, so each row asks
only those. `_dutch_paint()` paints the union as a ghost: the edges of the hull and the sails in
`ghost` (pale green-white, 158), the planking and the cloth inside in `wraith` (72) and thin, the
fog showing through, every cell coming and going a little (a hash of the cell and the third of a
second); the lights steady, in lime and ice. A few cells of lit fog round her. **No wake and no
reflection** - that is in the legend.

**How she goes by** (`dutch_alpha()`): out of the fog over 14 s, there, then at 50-57 s she is
nearly not there for a moment, there again, and back into the fog from 82 to 100 s.

**What it costs.** About 1 ms at 160x45 and 4-5 ms at 300x90, only while she is going by. A fog
night on the boardwalk at 300x90 is 27 ms a frame without her and 32-33 with her. Tried and
dropped: her hull and sails worked out once into a grid in her own units, looked up per cell. It
saved under a millisecond and cost an 85 ms hitch the first time she showed.

**The top bar** near a pier (`dutch_hint()`): on her night, within 300 of a site, "a ship's bell,
out in the fog past the pier. there is no buoy"; then "a light out in the fog", "a ship under
full sail ... and not a breath of wind", "three masts, a high stern, her sails in rags. nobody at
the wheel", "she is going back into the fog. no wake behind her"; then an old man on the pier says
one of `DUTCH_SAYS` - "the Flying Dutchman. trying to round the Cape since 1641", van der Decken's
oath, "never hail her. they ask you to take letters home - to the dead", "I've seen her four
times". Always: a tackle shop tip (the old boys stay out late on fog nights for a ship that isn't
there) and a message in a bottle ("to my wife, Amsterdam. we are off the Cape. home soon. - W.").

**Getting there.** `|` on the panel, on the fog night's row in NIGHTS ("# fog  | dutchman",
`fog_row()`, because the panel is as tall as 80x24 allows): to the foot of the nearest ocean
pier, on to her night (a fog night) if this is not it, and she comes in four seconds
(`skip_to_dutchman()`, `_dutch_at`); none of the night's own passes in the minute before, or
she would be two ships. With the sea off the row is "# a fog night" as before. ctrl-a `|` is still
the fire escape for the checks: the hidden list replaces the panel's after ctrl-a.

Checks: "the Flying Dutchman" in `checks.py` (rarity, only in fog, twice and back, where she is,
the boardwalk in each phase against the same fog night without her, her size and her crossing,
**only into the fog's cells**, every size and from up high, the HUD, the tip and the bottle); a
pty case plays `|` and watches the top bar.
