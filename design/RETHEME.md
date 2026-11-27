# Re-theme: Little Red Riding Hood — design doc (draft)

**Status:** APPROVED by the student (2026-11-08). The §7 answers are folded in. **Applied 2026-11-08** (branch `retheme-wolf`): data files, intent text and the terminal player.
**Scope:** names, story, text and art direction only. **Rules, numbers and the AI don't change.** Code keeps its internal names (`mnemos`, `kairos`, `bastion`, ...); only data files and on-screen text get the new names once this is approved.

---

> **A-054 (2026-11-26):** the classes are now **Woodcutter / Hedge Witch / Huntsman** (fighter / mage / archer, each with its own mechanic: Grit, Brews, Arrows and Aim); see `design/CLASSES_V2.md`. The A-038 names (Defender / Poisoner / Trickster) are retired.
> **A-038 (2026-11-18):** the player-facing class names are now **Defender / Poisoner / Trickster** (named for their playstyles); the upbringing names below are retired from the UI.

## 0. Ground rules

- **Source:** the folk tale *Little Red Riding Hood* is public domain (Perrault 1697, Grimm 1812). We use the tale's shared pieces: the red hood, the basket for Grandmother, the path through the woods, the Wolf, "what big eyes you have".
- **Inspiration boundary:** *Night of the Full Moon* inspires only the **mood**: a dark, eerie storybook, muted colors, red as the one bright accent. We **don't** reuse its character designs, character list or names, card frames, map or UI layout, or story beats. To keep clear water between the two games we also avoid "full moon" in titles and headline names. Every name below is original to this project.
- **What stays exactly the same:** every number in `design/GDD.md`, the intent system, Kairos, the Ghost, the experiment, the honest intel lines (same measured triggers, only new wording) and all tests.

## 1. The big idea in one paragraph

You are **Red**, walking the long path through the woods to Grandmother's cottage. **Greymaw, the Wolf That Remembers**, stalks you the whole way. It is ancient, and it *learns*. Every stretch of path, it meets you again, having watched how you fight. "*What big eyes you have*": every habit it learns opens another eye glinting in the dark behind it. When it is sure what you'll do, it **pounces**. Reach Grandmother's cottage alive, and the Wolf will be waiting there too, in her nightgown.

The theme *is* the AI: a predator that studies its prey. It explains the core mechanic to a player in one sentence, which pixel violet magic never did.

## 2. Mapping: old name → new name

### 2.1 Characters and systems
| Old | New | Why it fits |
|---|---|---|
| Mnemos, "the One Who Remembers" | **Greymaw, the Wolf That Remembers** (usually just "the Wolf" in battle text) | Short, storybook, easy to say aloud. `mnemos` stays as the internal code name |
| The Eye / Certainty (0–3 glow) | **the Gaze** | The Wolf's stare brightens as it becomes sure of you |
| Habit eyes (up to 8) | **eyes in the dark**: new pairs of eyes open in the treeline behind the Wolf | "What big eyes you have", made literal |
| Kairos (predict-and-counter) | **the Pounce** (intent icon: crouched wolf with "?") | A predator commits before the prey moves |
| Staggered (after a missed Kairos) | **Startled** | The Wolf lunged at nothing |
| Phase change, "The Third Eye Opens" | **The Jaws Open** ("…all the better to eat you with") | Below 50% HP the Wolf stops toying with you |
| Enrage (turn 15+) | **Starving** | Long fights make it desperate |
| Recall (uses your most-played card) | **Mimicry**: it speaks in your voice and copies your move | The Wolf is a mimic: it imitated Grandmother |
| "Mnemos is studying you…" | **"The Wolf circles. It is learning your scent…"** | |
| The Ghost (player model) | *(unchanged; never named in game)* | Internal AI name |
| Intel screen | **What the Wolf Knows** | |
| Rivals and the Grudge Ledger | **Folk of the Wood** and the **Grudge Ledger** | See 2.6 |

### 2.2 Classes become Red's three upbringings
There is one heroine, but **who raised her** changes how she fights. Each run you pick which Red you are. One heroine keeps the story clear and makes the art cheaper: one sprite, three outfits.

| Old class | New | Identity | Passive (same rule) |
|---|---|---|---|
| Bastion | **Way of the Axe**: *raised by the Woodcutter* at the logging camp | Blocks with woodpiles and bark, hits back | **Steady Hands**: keep 25% of unused Block |
| Hexweaver | **Way of the Basket**: *raised by Grandmother*, who taught her herb-craft. The walk to the cottage is a walk home | The basket holds poisons as well as cake | **Bitter Herbs**: +1 to every status she applies |
| Trickster | **Way of the Stray**: *raised on the Road* by travelling players, who taught her disguise and misdirection | Misleads the Wolf, hides her scent | **Hard to Read**: when the Pounce misses, Startled lasts 2 turns and +1 energy; a beast whose blow she fully blocks is Startled (A-036) |

### 2.3 Statuses (same rules, new words)
| Old | New |
|---|---|
| Exposed | **Torn** (a rip in cloak or hide: takes +50% damage) |
| Sapped | **Weary** (deals −25% damage) |
| Might | **Fury** |
| Venom | **Poison** |

### 2.4 The Wolf's intents
| Old | New | Old | New |
|---|---|---|---|
| Strike | **Claw** | Gather | **Howl** |
| Crush | **Maul** | Unravel | **Stalk** (applies Torn) |
| Barrage | **Snapping Frenzy** | Drain | **Gnaw** (applies Weary) |
| Ward | **Bristle** | Blight | **Foul Bite** (applies Poison) |
| Guarded Strike | **Circle and Swipe** | Kairos / Recall | **the Pounce** / **Mimicry** |

**Pounce counters** (Kairos counters): Turnabout → **Turn the Bite**, Shatter → **Tear the Cloak**, Unmend → **Smell the Blood**, Unweave → **Snuff the Charm**.

### 2.5 All 36 cards
| Old | New | | Old | New |
|---|---|---|---|---|
| **Shared** | | | **Way of the Basket** | |
| Flicker | Hazel Switch | | Seep | Nightshade Drops |
| Hold Fast | Pull the Hood Tight | | Hex Bolt | Thorn Dart |
| Echoing Blow | Pebble Toss | | Wither Hex | Drowsy Poppy |
| Mend | Honey Cake | | Festering Mark | Nettle Rash |
| Sharp Recall | Hatpin Lunge | | Bloom of Rot | Let It Steep |
| Steady Breath | Catch Your Breath | | Venom Shroud | Wormwood Smoke |
| Shield Bash | Basket Swing | | Crescendo | Bitter Harvest |
| Weak Point | Find the Old Scar | | Eclipse | Wolfsbane Brew |
| Dull the Blade | Pepper in Its Eyes | | **Way of the Stray** | |
| Clean Slate | Shake It Off | | Quick Cut | Pocket Knife |
| Last Light | Grandmother's Wine | | Feint | Read the Tracks |
| Kindled Will | Red's Resolve | | Slip Away | Duck the Branches |
| **Way of the Axe** | | | Obscure | Fog in the Hollow |
| Rampart | Woodpile Wall | | Exploit the Gap | While It Stumbles |
| Answer in Kind | Answer the Axe | | Patient Knife | Whittled Patience |
| Stand Unbroken | Rooted Like Oak | | Thousand Faces | Many Hoods |
| Bulwark Slam | Timber! | | Forget | Scatter the Scent |
| Thornwall | Bramble Hedge | | | |
| Reprisal | Settle the Score | | | |
| Iron Memory | Father's Lessons | | | |
| Unyielding | Heartwood | | | |

Nice fits: *Honey Cake* and *Grandmother's Wine* are the gifts in Red's basket. *Wolfsbane Brew* is the Basket's strongest Ritual. *Scatter the Scent* (Forget) makes the Wolf literally lose track of you.

### 2.6 Keepsakes (relics) and the Folk of the Wood (rivals)
| Old relic | New keepsake | | Old rival archetype | New rival |
|---|---|---|---|---|
| Cracked Hourglass | Grandmother's Pocket Watch | | Toll-Taker | the Bridge Toll-Keeper |
| Mourning Veil | Mother's Shawl | | Ashen Ronin | the Charcoal Burner |
| Glass of Lethe | Lavender Sachet (hides your scent: the first Pounce misses) | | Thistle-Witch | the Hedge-Witch |
| Ink of Ruin | Mortar and Pestle | | Two-Coin | the Peddler |
| Seventh Slot | A Bigger Basket | | Hollow Warden | the Gamekeeper |
| | | | Sable | the Crow-Mother |

The Folk of the Wood stay **independent, one-on-one rivals** (the approved design: no ranks, no packs, no commanders). Each has a grudge against the girl in red, for reasons the Ledger records.

## 3. Story and run structure (same 8 rounds)

**Why the Wolf hunts Red (A-048):** long ago, Grandmother, then a girl in that same red hood, tricked Greymaw and got away, the only traveler who ever did. Since then he studies everyone who walks his road so he can never be fooled again. Now Grandmother is old and sick, and Red walks the road in her hood. That is why he learns Red's habits: he lost once to a clever girl in red and swore it would not happen twice.

Each round is a stretch of the path. The rival path nodes (`design/RIVALS.md`) sit along it.

1. The Edge of the Village · 2. Birch Hollow · 3. The Old Mill *(keepsake + rest)* · 4. The Bramble Path · 5. The Black Pond · 6. The Toll Bridge *(keepsake + rest)* · 7. The Deep Woods · 8. **Grandmother's Cottage**: the Wolf wears her nightgown (a different sprite and intro line; same fight rules)

- **Winning:** you reach Grandmother. The ending text says she's safe, because Greymaw "forgets you… for now."
- **Losing:** "The Wolf remembers you."

## 4. Intel lines: same triggers, the Wolf's voice
Every line keeps its exact measured trigger (`engine/data/intel.json`); only the words change. Examples:

| Trigger (unchanged) | Old line | New line |
|---|---|---|
| heals ≥70% of turns below 40% HP | "Mnemos has noticed you heal below 40% HP. It has come prepared." | "**The Wolf smells honey on your breath. It knows you mend when you bleed.**" |
| blocks ≥80% vs big attacks | "You raise your shield whenever it raises its blade." | "**You pull your hood tight whenever it bares its teeth.**" |
| ≥85% attack turns | "You only know how to strike." | "**You only know how to bite back.**" |
| hides on Kairos turns | "When the Eye asks, you hide." | "**When the Wolf crouches, you cower.**" |
| relearning | "You have changed. Mnemos is relearning you." | "**Your scent has changed. The Wolf is learning you again.**" |
| "It has come prepared" event | "Mnemos has come prepared: …" | "**The Wolf remembers: …**" |

The full rewrite of all 19 lines and 4 relearning lines happens when this doc is approved. Same rule as always: a line appears only when its measurement is true.

## 5. Art direction: dark storybook pixel art
- **Same technical rules, now in portrait:** **180×320**, nearest-neighbour ×4 (720×1280), whole-pixel positions, 2–4 frame animations, one shared palette file.
- **Mood:** night forest, cold blues and mossy greens, **Red's hood as the only warm, saturated color**. The Wolf's eyes are amber. Many eyes glint in the dark trees.
- **Sprites:**
  - **Red:** 32×32, three outfits, one per Way (axe on the back / basket / patched travelling cloak).
  - **The Wolf:** 96×96 in layers: body, head, base eyes, and up to **8 pairs of eyes in the treeline** at anchor points.
  - **Grandmother's nightgown variant** for round 8.
- **Proposed palette (24 colors)**, replacing the violet one:

| Role | Colors |
|---|---|
| Night and forest | ink `#0B0A14`, night blue `#141A33`, deep forest `#1E2B22`, moss `#2F4A36`, fern `#4E6B4A` |
| The Wolf | shadow `#3A3D47`, wolf grey `#5A5F6B`, silver fur `#8D93A0`, eye amber `#F2B33D`, eye glow `#FFE29A` |
| Red | deep red `#7A1E22`, hood red `#C8322F`, red highlight `#E8655A` |
| Folk and wood | parchment `#E9DFC7`, warm skin `#C9A27E`, wood `#7B5A3C`, bark `#4A3426` |
| Light and UI | moonlight `#DDE3EA`, mist grey `#8A8798` |
| Combat | damage `#FF6B5E` (brighter than the hood, so hits stay readable), block `#4A8FE7`, heal `#5CC46B`, poison `#8BC34A`, Pounce violet `#A77BFF` (the only magic color, saved for the Pounce) |

## 6. Platform notes (decided)
- **Web first:** the same Python engine runs in the browser via Pyodide, with a JavaScript canvas on top. It's playable on a phone, and playtesters just open a link.
- **End goal: an iOS App Store app.** On your Mac, the web build gets wrapped into a native app.
- **Phone layout: portrait (decided).** The game renders at **180×320** and scales ×4 to 720×1280. The Wolf and the path fill the top half; Red, her statuses and the hand of cards (**two rows of three**, 48×64 each) fill the bottom half.

## 7. Decisions (student, 2026-11-08)
1. **The Wolf's name:** a new one: **Greymaw**.
2. **Title:** **The Wolf That Remembers**. "Learned Behavior" is dropped from the game's title; it stays only as the project/repo code name.
3. **Heroine:** one Red, **three upbringings** (Woodcutter / Grandmother / the Road). The student suggested "who raised them"; the design uses one heroine over three characters.
4. **Orientation:** **portrait**, 180×320.
5. **Names:** the suggested card, keepsake and rival names are accepted as written above.