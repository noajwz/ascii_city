# ascii_city

An endless, procedurally generated city at night that you walk around in your terminal — and
fly over, and go into, and get lost in.

![The city from across the river, on a clear night](docs/screenshots/ASCII-CITY.png)

<table>
  <tr>
    <td><img src="docs/screenshots/street.svg" alt="A Chinatown street: neon signs in Chinese, NOODLES and RAMEN, people on the pavement"></td>
    <td><img src="docs/screenshots/arcade.svg" alt="Inside the arcade: six lit cabinets under the arcade's name in block letters"></td>
  </tr>
</table>

```bash
git clone https://github.com/noajwz/ascii_city
cd ascii_city
python3 ascii_city.py
```

One file of stdlib-only Python — `curses` and some arithmetic. No dependencies, no build step,
nothing saved. 

## What is in it

- **Two views** sharing one clock and one weather: the street, walked in first person, and the
  waterfront, the whole skyline seen from across the river.
- **Nine parts of town**, from downtown under the neon to Chinatown's night market, a financial
  district dark but for the cleaners' floor, the docks, the suburbs and the woods.
- **Weather that runs itself** — rain that comes and goes, rare and violent storms, fog nights,
  snow, a blackout, and a night sky with its own character every night.
- **Places to go into** — a casino, an arcade with six games and a pool table, a bowling alley,
  a karaoke bar, minigolf, an aquarium, a stadium, a stock exchange, a cinema, a club, a temple, a library,
  ramen shops, a diner, rooftop bars and more.
- **A plane to fly** — real handling, a full cockpit, a tower that talks you down, an autopilot,
  flight plans to other airports, crosswinds, and thunderstorms out there you can fly into.
- **A river** with piers, rowing boats and a carnival, and a bay with a suspension bridge and a
  lighthouse you can climb.
- **A coast** — east of where you start the city ends at the sea: hotels in neon along the front,
  a boardwalk, a beach with bars and fires on it, and a pier with a big wheel at the end.
- **Fishing** — buy a rod, bait and a float at a tackle shop and fish the river, the woods'
  lake, the surf, off the pier, or far out on a fishing boat whose captain is more or less a
  pirate: 44 kinds of fish, each where it lives.
- **Secrets** — tunnels under every street, somebody living down a manhole, and things in the
  woods you will not like.


## Install

All it needs is **Python 3.9 or newer** (3.11+ draws a frame much faster) with its `curses`
module, which macOS and Linux include, and a terminal. Nothing to `pip install`.

### macOS

Python 3 is already there as `/usr/bin/python3` (Apple's 3.9: it works, but slowly). For a newer
one, install [Homebrew](https://brew.sh) and then:

```bash
brew install python git
git clone https://github.com/noajwz/ascii_city
cd ascii_city
python3 ascii_city.py
```

The first time you type `git`, macOS may offer to install its command line tools: say yes.

### Linux

Most distributions come with Python 3. If `git` or `python3` is missing:

```bash
sudo apt install python3 git        # Debian, Ubuntu, Mint
sudo dnf install python3 git        # Fedora
sudo pacman -S python git           # Arch
```

Then:

```bash
git clone https://github.com/noajwz/ascii_city
cd ascii_city
python3 ascii_city.py
```

### Windows

Windows' own Python has no `curses`, so run it in **WSL** (Linux inside Windows), in
[Windows Terminal](https://aka.ms/terminal) (built into Windows 11). Once, in PowerShell opened
as administrator:

```powershell
wsl --install
```

Restart when it asks, then open **Ubuntu** from the Start menu, pick a user name and password,
and in that window:

```bash
sudo apt update && sudo apt install -y python3 git
git clone https://github.com/noajwz/ascii_city
cd ascii_city
python3 ascii_city.py
```

Next time, open Ubuntu and run `cd ascii_city && python3 ascii_city.py`.

### ChromeOS

Turn on **Linux** under Settings → Advanced → Developers, open the Terminal app, and follow the
Linux steps above.

### Without git

The game is one file, so you can also just download it and run it:

```bash
curl -O https://raw.githubusercontent.com/noajwz/ascii_city/main/ascii_city.py
python3 ascii_city.py
```

Everything works but the library's Wikipedia reader and the Pokemon Center's PC, which live in
`library/` (their shelves say they are empty). Or use **Code → Download ZIP** on GitHub, unzip it,
and run `python3 ascii_city.py` inside the folder.

### Updating

Inside the `ascii_city` folder:

```bash
git pull
```

## For the best experience

**Use a GPU-accelerated terminal.** The city redraws the whole window many times a second, and
on a big window that is a lot of coloured text. [Ghostty](https://ghostty.org) is what it is made
and tested in; Kitty, WezTerm and Alacritty are built the same way. Older terminals work, but
can fall behind once the window gets large.

The settings that matter, for your Ghostty config (`~/.config/ghostty/config`):

```ini
# Ligatures off: the walls are made of ==, |= and --, and a coding font
# would melt them into single symbols
font-feature = -calt
font-feature = -liga
font-feature = -dlig

# A mono font with full block and box glyphs, a touch heavier so the
# stars, the rain and the snow read
font-family = JetBrains Mono
font-thicken = true

# Solid black: the night sky is the terminal's own background
background-opacity = 1
background = #000000

# A big window to start; the bigger the window, the more city
window-width = 200
window-height = 55
```

And two things outside the terminal:

- **Go big.** At about 300×88 or more, the casino, the arcade, their games and the Pokemon Center
  switch to big layouts with block-letter figures (`z` toggles). Full screen and zoom out.
- **Run a recent Python.** It runs on 3.9, but 3.11 and newer draw a frame much faster. On a Mac,
  `/usr/bin/python3` is Apple's old 3.9; a Homebrew or python.org Python is the one to use.


## What is in it

- **Two views** sharing one clock and one weather: the street, walked in first person, and the
  waterfront, the whole skyline seen from across the river.
- **Nine parts of town**, from downtown under the neon to Chinatown's night market, a financial
  district dark but for the cleaners' floor, the docks, the suburbs and the woods.
- **Weather that runs itself** — rain that comes and goes, rare and violent storms, fog nights,
  snow, a blackout, and a night sky with its own character every night.
- **Places to go into** — a casino, an arcade with six games and a pool table, a bowling alley,
  a karaoke bar, minigolf, an aquarium, a stadium, a stock exchange, a cinema, a club, a temple, a library,
  ramen shops, a diner, rooftop bars and more.
- **A plane to fly** — real handling, a full cockpit, a tower that talks you down, an autopilot,
  flight plans to other airports, crosswinds, and thunderstorms out there you can fly into.
- **A river** with piers, rowing boats and a carnival, and a bay with a suspension bridge and a
  lighthouse you can climb.
- **A coast** — east of where you start the city ends at the sea: hotels in neon along the front,
  a boardwalk, a beach with bars and fires on it, and a pier with a big wheel at the end.
- **Fishing** — buy a rod, bait and a float at a tackle shop and fish the river, the woods'
  lake, the surf, off the pier, or far out on a fishing boat whose captain is more or less a
  pirate: 44 kinds of fish, each where it lives.
- **Secrets** — tunnels under every street, somebody living down a manhole, and things in the
  woods you will not like.

You start the night with $1,000, one balance for everything, and nothing tops it up.

Nothing is stored. Every street, building, sign and trail is a hash of its own coordinates, so
the city is infinite, identical every time you walk back to it, and held in no memory at all.

<details>
<summary><b>Everything, in full</b></summary>

### Around town

- **Nine parts of town** — downtown under the neon, quiet housing, Chinatown and a night market
  strung with lanterns, a financial district that is black but for the floor the cleaners are on,
  the docks, the old town, and small parks.
- **People out walking** — not many, it is night — under umbrellas when it rains.
- **Traffic on the wide streets**, headlights and tail lights, the odd bus — and now and then a
  police car, its lights washing the street red and blue. Most of it is up on **the highway**, an
  elevated deck running straight through the city on piers, over the river and all.
- **An elevated train** over some of the avenues, rattling along with its windows lit, and from
  across the water a row of lights sliding through the town.
- **Taxis** you can hail on any street and ride across town, and **a metro**, its lit M at the
  kerb, a platform and a train to anywhere for $3.
- **Drive the cab yourself.** The driver hands you the keys and goes for a coffee: dispatch
  finds you fares waving at the kerb, the satnav shows the way, and they pay on the meter and
  tip on the ride - the one honest way to earn money in town. Some are in a hurry, some want it
  gentle, and nobody likes the kerb. Hold the handbrake (`e`) into a corner, or shift with the
  steering key, and the back steps out: drift it, and leave the marks on the road. Speed past a police car and its lights go on in
  your mirror - pull over for a ticket, or lose them. Take the on-ramps up onto the highway, the
  quick way across town, and come down an exit.
- **Billboards** hung out over the wide streets, selling soda in neon.
- **Car parks** under orange sodium lamps, and **tunnels** under the road decks — under the short
  ones, a fire in a can.
- **Dark alleys**, some of which dead-end, and lit ones lined with tiny bars — and fire escapes
  you can climb to the roof.
- **Vending machines** glowing in the alleys: step up to the glass and pick from four shelves of
  snacks and drinks. Sometimes two drop; sometimes one hangs on the coil.
- **Up on the roofs**, some with somebody's something on them: a pigeon loft to feed and send
  notes from, a garden, a line of washing — and across the residential streets, more washing.
- **Sky decks**: ride the lift to the roof of the tallest towers and look out over the whole city,
  every tower's crown lit in the colour of the weather; and **rooftop bars** with the real skyline
  behind them, a drink off the wallet, a trio and a bartender with opinions.
- **A landmark skyscraper** a whole block wide in every part of the city, stepped like the old Art
  Deco towers with a spire on top, and a techno party on its roof, its lasers out over the city.
- **The Strip** — casino-hotels in towers of light, palms and dancing fountains down the median,
  and a fountain show on a lake in front of one of them.
- **The suburbs** — curving streets, white picket fences, lawns and porch lights, a lemonade stand
  open at 3am, and an old man with a telescope.
- **An industrial zone** of sheds and smoking chimneys, with a building site and a rave in the old
  factory.
- **A university quarter** of ivied brick round a quad, its clock tower showing the real time.

### Places to go into

- **A casino** — a blade sign up the corner, a red carpet and a doorman, and the whole building in
  gold when somebody hits 777. Inside, a roulette wheel that spins honestly, a slot machine, a
  blackjack table that deals straight, a plinko machine with up to 1000x on its outside edges,
  horse races to bet on and a High Flyer crash game.
- **An arcade** whose front is one big wall of flashing coloured lights, and six games inside: a
  rooftop runner, a neon tube puzzle, a delivery run, a racer, a fireworks show and an owl
  catching moths.
- **A bowling alley** under the black light: ten frames, aim and spin, and ten real pins knocking
  into each other, so a strike is earned and so is a split.
- **A karaoke bar**, its private rooms lit up the side of it, and one of your own inside: a
  song book of the city's own songs, the notes coming in on three lanes with the words, and a
  machine that scores you out of a hundred.
- **Minigolf** behind a fence of bulbs with a windmill turning over it: nine holes from above, a
  real ball off the walls, through the sand, down the slopes and into the water, and the
  windmill's sails shutting the way through.
- **A pool table** at the back of every arcade, past the last cabinet: eight-ball for money
  against whoever is leaning on a cue, sixteen real balls off the cushions and into the
  pockets, follow and draw, and an opponent who plays down to the stake - sloppy for ten
  dollars, sharp for two hundred and fifty.
- **An aquarium**, one great window lit blue on the street with a manta going by in it. Inside,
  a dark hall walked round in first person where the only light is the tanks: the reef, the kelp
  forest, a glass tunnel with the open sea on both sides and over your head - sharks, a manta
  and a turtle passing above you - the jellies, the deep, and at the very end the giant squid's
  window, if you wait.
- **A stadium** with floodlights you can see from across the city. On game nights there is a
  roar from streets away and the turnstiles open: watch the match from the stands, eleven a
  side and really played; bet on it at the window as the prices move with the score; and at
  half-time take five penalties against the keeper for money.
- **A stock exchange**, its ticker running across the front in green and red, and inside a trading
  floor with sixteen made-up stocks to buy and sell as they move every thirty seconds — bull and
  bear markets, sectors and hot streaks.
- **A cinema** showing a black-and-white film or a full-colour action picture, the title over the
  doors in big lit letters and searchlights sweeping the sky from its roof.
- **A club** with no sign, but a queue, a bouncer and a rope. The windows next door shake on the
  kick, the puddles ripple, and at closing time everyone spills out into the street.
- **A temple** with stained glass and a rose window, where a terminal on the altar gives you the
  word of God the way TempleOS did, and a priest in the confession booth hears what you type.
- **A library** with a reading room and a Wikipedia reader on the shelf.
- **A Pokemon Center** or two, Nurse Joy at the counter and a PC with a type chart on it.
- **Ramen shops** down the lit lanes, a neon bowl over the door, where you can sit and wait for
  your bowl; and **an all-night cyberpunk diner** with a giant neon coffee cup steaming on its
  roof, where a drone comes round with the coffee.

### Flying

- **An airport** where airliners land over your head and take off, and a sightseeing flight from
  it: a window seat once round the town, past the Strip and back down.
- **Or fly it yourself** — real handling, a cockpit with its instruments, the whole horizon tilting
  as you bank, and a grade for how you met the ground.
- **A flight plan** to another airport, and a tower on the radio that clears you, gives you
  headings and talks you down — and a flight director and an autopilot that fly its way.
- **Flaps and gear** (forget the gear and it is a belly landing), **a crosswind** every night,
  and runways lit from a long way off — two at every airport, and the tower gives you the one
  into the wind. You start at a gate: push back, taxi out along the yellow lines to the runway,
  and after landing taxi in to a gate — or let the autopilot do it.
- **A view from outside** the jet, and **a landing light** that picks out the runway's paint.
- **A moving map** in the panel, one page at a time — the way, with the runways and the other
  traffic, or the weather radar — and a
  **landing report** after every touchdown: how hard, how straight, where, and what to fix.
- **Height callouts** on the way down — 1000, 500, 100, then every ten feet from 50 — and, one
  flight in eight, **something goes wrong**: an engine in the cruise, birds on the climb out (one
  engine, or now and then both), or a truck on the runway on short final. Book a **check ride**
  at the desk (`t`) and the instructor makes sure of it.
- **A fuel tank** that the engines drink from, a gauge with the range it gives you, and a
  **fuel pad** at every airport: `k` taxis you there and fills you up — before you go, or on a
  stop along the way. Run it dry and you are a glider.
- **Thunderstorms** out over the country that you can see from far off and fly into — or let the
  tower take you round.
- **Other traffic** — airways full of flights at their own heights and every airport busy with
  arrivals and departures; the tower calls the ones near you, a TRAFFIC warning when one is close,
  and if a departure is still rolling when you come in, you are number two or sent round.

### On the water

- **A river**, with a promenade along it, piers, buoys, rowing boats drifting down with lanterns
  in them, mist on cold nights and footbridges with lamps along them.
- **A carnival** on the bank — always one beside the big bridge, out on a pleasure pier with a
  drop tower and a roller coaster — with a big wheel turning over the water, a claw machine
  (`p` to start, `p` to drop) and a strength tester (`p` to swing the hammer).
- **A bay** once in a long way, with a suspension bridge across it, lights the length of its
  cables, a ferry crossing beside it to a headland, and a lighthouse at the point whose beam goes
  round over all of it. Climb it, and up on its gallery `f` lights a fireworks show that you fire,
  one shell for every press on the beat.
- One night in a dozen the river is lanterns, and now and then there are fireworks over the bay.
- **Chinatown's festival**, one night in a dozen or so: lanterns strung across every street, the
  avenue shut and lined with people, and a dragon dancing up and down it on its poles after the
  pearl, firecrackers going off under its nose, a drum behind and sky lanterns going up over the
  roofs. The HUD hears the drums from across town; `*` on the F1 panel takes you there.
- **The sea.** A long way east the river runs out into it. Along the front: a row of hotels with
  their names in neon, a road, a boardwalk under a string of coloured bulbs, palms, and a beach
  — waves coming in, the moon's light lying on the water, a ship on the horizon now and then.
  A taxi goes to **the beach** and to **the pier**.
- **On the sand**: bars under thatched roofs (walk up to the counter and a number orders),
  fires with people round them, parasols shut for the night, a lifeguard's tower. Walk into
  the surf if you like.
- **The pier**: out over the sea, lights the length of it, a hall at the end and a **big wheel**
  — `p` at its foot rides it once round, over the whole coast.
- **Fishing.** A tackle shop on every ocean pier and a bait kiosk on the river's piers (a taxi
  goes to **the tackle shop**): walk up to the counter for rods, bait, floats, to sell your catch and
  to see your book. With a rod, `f` by any water casts: a meter for how
  far, a bite, `f` to strike, then a fight on the line's tension (`w` reels, `s` gives line when
  it runs, `a` `d` lean the rod against it). What bites depends on the water the float goes into
  and the bait on the hook: roach and pike in the river, trout and something very old in the
  woods' lake, bass in the surf, mackerel and conger off the pier, turbot past its head, tuna and
  marlin far out at sea, koi in the fountain on the Strip - and a good deal of rubbish.
- **The fishing boat**, the *Salty Herring*, at the harbour's quay (a taxi goes to **the fishing
  boat**): walk up the quay to him and Cap'n Redgill asks where to. Pay him and he sails you out to
  the open ocean - tuna, swordfish, marlin - drops anchor while you fish, and brings you home
  when you have had enough (`x`) - or to **the wreck** of the *Mary Ellen*, her masts out of
  the water, where conger, ling, lobster and a giant grouper live in her and dive for her iron
  when hooked: keep them up off her, or give them slack when they snag - or, on a night with
  little moon, to **the glowing sea**, a cove where every wave lights up blue-green, your float
  leaves rings of light and you can see the fish you are fighting under the water: lanternfish,
  moonfish, and the oarfish, a silver sea-serpent - or **the deep trench**, far out past the
  shipping lanes, where the lead takes a long count to sink and the giant squid comes up a long
  way, slowly - or **the ice floes**, far up the coast in the snow, where halibut the size of a
  door and the unicorn fish live, and your hands go numb unless he makes you a cocoa - or **the
  launch pad**, where he times it so a rocket goes up over you (and scares the three-eyed
  flounder off for a minute). Sit through enough of his tales and he gives you a **treasure
  map**: then **Treasure Island** is on his list, with its palm, its skull rock and the golden
  fish - and `g` rows you ashore with a shovel - or **the sea cave**, where he rows you in
  under the arch in the dinghy: past your lantern's light you fish blind, for the Old One, and
  the tide is coming in. Out there `c` takes you
  into **his cabin**: look all the way
  round, the sea through the windows, the wheel, a chart with an X where you are, the parrot,
  your biggest fish over the door - and him behind his counter, with grog, bait at sea prices
  and tall tales.

### Weather and the sky

- **Rain** that comes and goes, **storms** that are rare, violent and the only thing that brings
  lightning, and rarer still **snow** that settles on the whole city.
- **Fog nights**, when the neon goes soft and the far end of the street is gone, and **a
  blackout** one night in a while, when the power goes block by block and comes back in a wave.
- **A night sky with a different character every night** — clarity, the moon's phase, whether the
  milky way is up, the odd meteor, cloud coming and going. Now and then a night ends in a dawn, the
  city switching off sign by sign as the sky pales. Once in a great while, something else entirely.

### Underneath, and further out

- **Manholes** in the streets, some of them steaming, and **tunnels** under every street, with a
  ladder at every manhole — and somebody's door down there, if you can find it.
- **The woods** — one great block of trees, a long walk from anywhere, with trails you can get
  lost on, a lake with the stars in it, things in the dark with eyes, and once in a while a rave in
  the hollow in the middle that nobody asked permission for. Somebody there is not dancing, and
  you will not like who is on the decks.

</details>

## Tests

```bash
python3 tests/checks.py && python3 tests/pty_checks.py
```

A few hundred assertions, no framework and nothing to install. The first renders frames and counts
what landed where; the second forks a pty and actually plays the thing, six games at a time.

The two screenshots under the picture are made the same way: real frames from the renderer
(a Chinatown street, inside the arcade), written out as text
in an SVG, in the colours the renderer actually picked.

## Notes

`CLAUDE.md` is the long version: how the renderer works, why particular decisions were made, and
the traps that cost time.

Want to help? [`CONTRIBUTING.md`](CONTRIBUTING.md) says how to report a bug, suggest an idea or
send a change.
