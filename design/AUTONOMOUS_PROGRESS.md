# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## 2026-11-18 (Opus): unlocks between runs (Phase 5, A-035)

- `engine/unlocks.py`, `engine/data/unlocks.json`, `Run(unlocks=...)`, `webgame/session.py` (`unlocks_json`, `unlock_info_json`), `tests/test_unlocks.py`.
- Web: the class screen shows the Hunger choice (once a tier is won) and the next thing to find; the end screen lists what the run unlocked. Profile saved as `wolf_unlocks` (autoplay never saves).
- Browser: class screen and end screen checked (autoplay run, 0 errors). pytest 1823 passed.
- **Stray balance pass done (A-036):** Stray 6% -> 12% run wins (Axe 20%, Basket 11%). How-to page shortened.
- **Next:** night sky art; testers on Phases 2-5; PR roguelike-acts into main; maybe trim the Axe.

## 2026-11-18 (Opus): art and layout, now done here (no more Fable access, see CLAUDE.md §1b)

- **Cards in the scene** (student's note): the forest floor continues under Red (`bg_floor_0..4`, `web/src/art/patterns/scenes.js`); the hand is a fan at the bottom; the chosen card lifts into the scene; mouse hover peeks; piles and End turn sit above the fan (`web/src/screens.js` cardPos/liftPos).
- **Map:** drawn icons for elite, chest, campfire, Peddler (a spool of red thread), mystery (?), and a lantern for the Clearing (`icons.js`); drag down / scroll up to look ahead over the whole act (`trail.js`).
- **Campfire** screen: a stitched fire with Red beside it; **? events**: a dark strip with eyes watching; **Peddler**: spool icon by the thread count (`sceneBox`, `campfireArt` in screens.js).
- Browser: autoplay 0 errors before the window went to the background; screens checked by drawing each once.
- **Still open from the "Needs from Fable" lists below:** darkening sky / moon for the night stages and a dawn moment, a thread HUD counter on the map, art for the 3 thread keepsakes and the act-mode keepsakes (they use `relic_unknown`), a proper Peddler stall, act transition screen, next-fight debuff display.
## Model split (student, 2026-11-11)

From now on **Opus 5.5** does code/backend (CP4 finish, NPC balance, rivals, the Pyodide engine bridge, playtest pipeline, CP6 analysis); **Fable** is used for art, music and visual design (polish bar Â§4b). Session 2 (Opus) picked up from here.

## Roguelike Phases 3-4: ? events and the night (2026-11-17, Opus), branch `roguelike-acts`

- Built: ? stops ("Mysteries", ~22% of act nodes) with 12 storybook events whose choices are data
  (`engine/data/events.json`), the night timer (Dusk / Dark / Deep Night / Witching Hour; beasts and elites stronger
  and richer as the night deepens; dawn after each act boss), heal cards rarer in act-mode offers (weight 0.15).
  Rules: GDD 9d / 9e. Decisions A-031 to A-033. Bots, play_cli, web session (v0.7-mysteries), placeholder web screen.
- Balance (`reports/balance_events/`): 3 tuning rounds, 0 crashes. Tier 0 run wins 15.0%, boss 55 / 53 / 61% by
  act; Honey Cake 56% / Wine 48% of winning runs (was 74 / 61%). The night bites late beast fights hard (50% vs 72%
  win at the witching hour) but costs whole long routes only ~1 HP point at the boss.
- **Questions for the student:** (1) should the night reach the Wolf (e.g. act boss +10% HP at the witching hour) or
  carry partly into the next act, so slow routes cost more? (2) keep the beast escape at night, or let a
  witching-hour loss end the run? (3) heal weight 0.15 OK, or prefer Honey Cake = Consume in act mode?
- **Next (A-019 order):** (5) unlocks.

### Needs from Fable (? events and the night; the placeholders reuse old widgets)
1. **Map icon** for `kind: "mystery"` (now `icon_eye`, `trail.js` STOPS): a "?" in the storybook style.
2. **Event screen** (`phase == "mystery"`, `screens.js` `drawMystery`): `state.mystery = {id, title, text, choices:
   [{index, label, hint, available}], card_op, card_slots, so_far}`. Wants a vignette per event (12 ids in
   `events.json`: wishing well, baker's door, scarecrow, mushroom ring, hunter's snare, hollow oak, lantern by the
   gate, den of bones, mirror pond, stuck tinker, counting owl, dice at the crossroads), locked-choice styling, and a
   card-picking layout for remove / upgrade / transform. The result text comes as a `mystery_result` event (now a
   note on the map panel).
3. **The night:** `state.night` (`value`, `stage` 0-3, `name`, `text`, `next_at`) in every act-mode state. Now only
   text in the map and fight headers plus a banner on a `night` event. Wants a sky that darkens by stage on the map
   and in beast fights, a small moon/clock HUD, and a `dawn` moment after the act boss.
4. **Next-fight debuffs** from events: `state.next_fight_debuffs` ([{status, amount}]) should show on the map HUD.

## Roguelike Phase 2: thread and the Peddler (2026-11-17, Opus), branch `roguelike-acts`

- Built: thread (money; start 99, drops per fight kind), the Peddler map node (5 cards with one on sale, 3 keepsakes,
  card removal 75 +25, leave any time; at least one per act in rows 7-11), three thread keepsakes, bots that shop,
  play_cli and web session support, a placeholder web screen. Rules: GDD 9c. Decisions A-026 to A-030.
- Balance: act-3 Wolf HP x1.6 -> x2.6 fixes the backwards act difficulty (tier 0 boss wins 59 / 51 / 46% by act).
  Honey Cake / Wine still dominant (81% / 61% of winning runs); a nerf what-if did not fix it (A-030). Run wins
  12.2% at tier 0 (below the old 15-20% band). Reports: `reports/balance_shop/` (final_t0, final_t1).
- Browser autoplay (seed 7, Bastion): 0 errors; reached the Peddler screen, bought/removed, finished the run.
- **Next (A-019 order):** (3) ? events, (4) the night timer, (5) unlocks. Events can reuse `_add_thread` (gain/lose
  thread) and the Peddler's stock code.

### Needs from Fable (web UI for the Peddler; the placeholder reuses old widgets)
1. **Map icon** for `kind: "peddler"` (now the keepsake icon, `trail.js` STOPS).
2. **The Peddler's stall** (`phase == "peddler"`, `screens.js` `drawPeddler`): a character (original; a travelling
   peddler of the woods), a blanket/cart for 5 cards and 3 keepsakes, price tags, a "sale" mark, "sold" state, the
   removal service (`state.peddler.remove`: `price`, `used`, `can_remove`), and the leave button. Remove mode now
   swaps the lower half for the basket grid.
3. **Thread icon and counter**: `state.thread` is in every act-mode state but only the Peddler screen shows it; it
   wants a small spool icon in the HUD/map and a "+N thread" pop after won fights (`thread` event: `gained`,
   `source`, `thread`). `buy` / `remove` events carry `price` and the `thread` left.
4. Sprites for the three new keepsakes (`magpie_feather`, `spool_of_thread`, `peddlers_favour`).

## Roguelike Phase 1: acts, elites, keepsakes (2026-11-17, Opus), branch `roguelike-acts`

- Built from `design/PROGRESSION_ROGUELIKE.md` "Phase 1 spec" (A-019); decisions A-020 to A-024. `Run(map=True)` and
  the web game are now the **act mode**: 3 acts x 12 rows + the Wolf, elites, treasure, campfires, 27 stacking
  keepsakes, rewards after every fight, the Ghost studying every fight. Rules: GDD section 9b. Numbers:
  `engine/data/acts.json`. Balance: `reports/balance_acts/` (A-024). The old path and the stretch map are untouched.
- Browser autoplay (seed 100, Bastion): 0 errors; campfire, relic, study, intel, draft, fight screens reached.
- **Next (build order of A-019):** (2) gold ("thread") + the Peddler, (3) ? events, (4) the night timer, (5) unlocks.
  Clean hooks left for them: `Run._pending` reward queue (a gold reward step slots in), node kinds in `acts.json`
  `node_weights` (add "peddler" / "event"), `ks.passive()` for keepsakes that change shop prices, `act_level()` for the
  night timer (add a night term to the level).

### Needs from Fable (web UI for the act mode; the current drawing is a placeholder that reuses old widgets)
1. **Map stops:** icons for **elite** (now the debuff skull), **treasure** (the keepsake icon), **campfire** (the
   Sanctum candle). Wolf nodes: `round` 2-8 and `boss` true/false are in each node; the act-3 boss draws the cottage
   because its round is 8. The map is 14 rows tall (start + 12 + boss): check scrolling on a phone.
2. **Wolf's ages by act:** `state.act`, `state.wolf_age` ("young" / "grown" / "ancient") and `state.wolf_age_index`
   (0-2), plus `state.wolf` during a Wolf fight (`boss`, `act`, `age`). The fight still uses `bandOfRound` / round.
3. **Campfire screen** (`phase == "campfire"`, `state.campfire = {rest_heal, can_rest, can_forge}`): now a panel and two
   buttons in `screens.js` `drawCampfire`. Wants a real fire scene.
4. **Keepsakes:** `state.keepsakes` = one entry per keepsake with `count`, `tier`, `stacks` (show the count on the
   icon). 22 new keepsakes have no sprite (`relic_unknown` is used). Relic offers carry `tier`, `stacks`, `owned`.
   The relic screen title follows `state.relic_source` (treasure / elite / wolf / boss); the boss offers 3 to choose.
5. **Act transitions:** an `act` event (`act`, `name`, `age`) fires when a new act starts; there is no act title card
   yet. The `watched` event (light study after beasts) is deliberately silent.
6. **Elite fights:** `state.enemy == "elite"`, `state.beast.elite == true`; elites need their own look (9 creatures in
   `engine/data/beasts.json`: Grey Gander, Old Brock, Crow Court, Mire Toad, Stone Ram, Moth Queen, Briar Bear, Barn
   Owl, Hag's Cat).
7. The run-end screen still says "rounds cleared"; act mode would read better as "acts cleared" (`summary.acts`).

## Where things stand (2026-11-14, Fable): art pass built on branch `art-pass`, PR open for the student

- **`main` = v0.3** (code side, Opus). **Branch `art-pass`** = the handcrafted stitched-storybook art pass (this section). The student merges the PR.
- Engine, AI, analysis and tests are untouched: 1,459 tests pass. Browser autoplay: 0 errors, every screen reached.

### RESUME HERE
1. **Student:** play it (`python web/build.py`, then `python web/dev_server.py`, open `http://localhost:8000`), read "Questions for the student" below, merge the PR if you like it.
2. **Opus (code):** build the draw pile: `prompts/opus_draw_pile.md` (it starts by asking the student six detail questions). Then the "Needs from Opus" list below.
3. **Fable (art), if the student wants more:** listed under "Left for a later art session".
4. **Hosting (student):** HOSTING.md steps 1-5 (Vercel + Upstash). The production branch is `main`.
5. **Older open items:** O-4 (Hexweaver+Combo bot wins 98% of tier-0 runs with folk + rivals ON), O-1 (Basket vs Random 88%), O-2 (close games 40%), Vercel functions untested until the first deploy.

## What I made and why (art pass, Fable, for the student)

**The look: everything is paper, thread and cloth, drawn by code.** One small renderer (`web/src/craft.js`) knows how to make a paper cut-out (wobbly scissor edge, grain, shadow), a running stitch, a satin-stitch fill, cross-stitches, French knots, and linen / felt / paper surfaces. Every picture is a short "pattern" that uses those tools (`web/src/art/patterns/`). No image files, no AI images, nothing from another game.

- **Greymaw** is a layered paper puppet: hunched back higher than his head, heavy mane, long narrow muzzle, slanted amber satin-stitch eyes, an old scar. He breathes, tilts his head, blinks, lunges, flinches and staggers. **He grows with the run:** a lean young wolf in rounds 1-2, grown in 3-5, old, scarred and huge in 6-8; in round 8 he wears Grandmother's nightcap and gown.
- **Red** is a paper doll with three outfits (axe / herb basket / patched cloak and scarf) and a different way of standing for each.
- **Cards** are felt (red Strike, blue Technique, violet Ritual) with a border sewn in the rarity's thread, a picture unique to each of the 36 cards, the cost on an amber button and **the rules text on the card**.
- **Five forest backdrops** that get darker (village edge, old mill, black pond and toll bridge, deep woods, the cottage), with fireflies, drifting fog and falling leaves.
- **Icons** in one style: claw marks, felt shield, the violet Pounce eye with a "?" (it pulses and glows), the Gaze eye in an embroidery hoop, energy as amber buttons.
- **Friendly folk portraits** in embroidery hoops and three hooded rival hunters.
- **Loading screen = a pop-up book** (CSS 3D): the book opens, layers stand up from the fold (forest, Greymaw's shape and eyes between the trunks, the cottage, Red on the path), and the loading progress is a line of stitches.
- **Fonts:** Patrick Hand (handwriting) and IM Fell English SC (titles), both open-licensed, in `assets/fonts/`, credited in `CREDITS.md`.

**Game feel**
- Cards are dealt out of Red's basket each turn, lift when chosen, fly to their target when played, and wobble when they can't be played.
- **The Wolf plays its move as a card of its own:** it pops up ("the Wolf plays: Maul"), then is thrown at you. Claw marks rake across Red; your hits leave a bright cut on the Wolf and throw off loose threads; the whole page wobbles like shaken paper on big hits.
- Damage numbers are little stitched luggage tags. HP ribbons drain smoothly.
- **PREDICTED** is a gold appliquÃ© patch slapped on and sewn down stitch by stitch, with one line saying what it guessed. A miss shows a violet "Startled!" patch with what it expected and what you did.
- A new habit: the forest dims and a new pair of eyes is stitched in thread by thread, then opens.
- **Every fight opens with an approach:** the trees slide past, Red walks in, the Wolf comes out of the dark, the place name is sewn across the sky.
- Page-turn transitions between screens. The study screen shows the Wolf circling Red, sewing a scent trail around her.
- **Reduced motion** (settings) turns off wobble, flashes, flying things and transitions.

**Clarity (from the student's playtest notes)**
- A one-page **"How the Wolf Hunts"** before the first run (and a "How it works" button on the title).
- **Tap the two corner icons** in a fight (each has a small "?") for a plain explanation of the intent tag and of the Gaze / the Pounce.
- The intent line now starts with "Next:"; the context line says "The Wolf will remember this turn as: attack".
- The path choice is now **a trail map**: eight Wolf nodes that get bigger, the cottage at the end, Red's marker, and the stops you can choose.

**Sound and music: all synthesized in code** (`web/src/audio.js`, Web Audio), so there is nothing to license. 20 effects (card, hit, block, heal, Poison, Pounce charge / hit / miss, PREDICTED, eye opening, click, victory, defeat...) and two loops in D minor (a slow music-box forest loop, a tenser fight loop with a heartbeat). Settings: music and sound volume, mute, remembered.

**Known visual issues from the handoff:** (1) cat-like wolf: fixed; (2) muddy victory: new morning-at-the-cottage scene; (3) tiny on desktop: the page now fills the window height at full resolution; (4) long card text: on the card, auto-sized; (5) Gaze words are now lost / guessing / knows you / certain, and "WAIT n" is "pounce in n" / "can pounce"; (6) font: done.

**Screenshots:** `reports/screenshots/before/` (placeholders), `reports/screenshots/after/` (every screen, plus 360x640 and desktop), `reports/screenshots/moments/` (approach, the Wolf's card, hits, help note, how-to).

### Visual review notes (what I criticised and fixed)
- Wolf read as a tombstone-shaped lump -> reshaped the back; legs darker than the chest so they recede.
- Title wolf silhouette read as a cat -> replaced by Greymaw's real shape as a shadow, with his real eyes.
- Moon collided with the Gaze hoop; habit eyes sat on the Wolf's ears -> moved (anchors changed in the manifest).
- Log ribbon covered the Wolf's mouth; PREDICTED patch and the Jaws banner covered his eyes -> moved lower.
- Damage tag appeared before the played card arrived -> feedback now waits for the card to land.
- "ready in 1" tag hid the card's name -> moved onto the picture.
- Still not perfect: the old wolf nearly fills the frame, so the intent tag overlaps his ear; the pond-and-bridge backdrop is the weakest of the five.

## Draw pile (2026-11-15, Opus): built on branch `draw-pile`, PR for the student

Decisions A-014/A-015, results in `reports/TEST_LOG.md` (2026-11-15). The student picked all six proposed defaults. **Student decisions waiting:** the balance suggestions (Catch Your Breath is in 91% of winning runs; Stray 7%; Honey Cake; Forge nearly unused) and whether to approve a new `reports/baseline.json`. Your playtest note 2 (draft your starting deck) is now the opening draft.

### Needs from Fable (web UI for the draw pile)
- **Draft and Forge screens:** `deckGrid` overflows with 10-16 cards (4 columns x 4 rows runs past the buttons). It needs scrolling, smaller cards, or a stacked "basket" view.
- **Opening draft:** `state.opening_picks_left` > 0 means a 3-pick opening draft with no Skip. `screens.js` now titles it "Pack Your Basket" and hides Skip (minimal edit by Opus); a proper opening screen would be nicer.
- **Pile counts:** `fight.player.piles` = `{draw, discard, spent, deck}`. Show draw and discard piles (and a reshuffle moment: the `reshuffle` event).
- **Hand size:** `fight.player.cards` is only the hand now (5, 6 with A Bigger Basket, up to 7 with Catch Your Breath draws). Each card also has `upgraded`. `draw` events give how many were drawn.
- **Forced Pounce:** a `kairos` event with `forced: true, hit: false` means the Wolf's guess was right but her hand allowed nothing else. It lands as a plain hit with no PREDICTED stamp. It needs its own small display (e.g. "No choice: a plain bite"), not the miss animation.
- Card texts changed: Catch Your Breath, Timber!+, A Bigger Basket.

## Forest map and draw-pile display (2026-11-15, Fable), on branch `draw-pile`

The student's direction: **"turn this into a roguelike"**, with a Slay-the-Spire-like node map in an immersive forest, and more animation.

- **The Path is now a forest map** (`web/src/trail.js`): a tall paper forest that scrolls up toward the Wolf, darker the deeper you go. Stops are nodes on stitched trails; tap one to read it, tap again (or "Go") and Red walks there. The beaten Wolf leaves a crossed mark, the next one waits as a shadow with eyes among the pines (bigger each stage), eyes in the dark multiply as he learns, pines sway, a crow crosses. Screenshots: `reports/screenshots/after/trail_map*.jpg`.
- **It draws a graph, not a fixed layout.** Today the engine offers one row of stops, so the map shows that. The real roguelike structure (several rows, branching, small fights) is rules work: **brief for Opus in `prompts/opus_roguelike_map.md`**, with the exact data the map screen expects (`state.map`). The screen needs no change when that data arrives.
- **Draw pile on screen:** basket and used-card counts in the fight, the rest of the hand is put away when you end the turn, the hand floats slightly, "basket refilled" on a reshuffle, a forced Pounce shows "No choice" instead of the miss animation, Draft and Forge scroll when the basket is big.
- **Bug fixed (found by browser autoplay):** tapping a card in the hand played a different card (hand position was used as the deck slot).
- **Checked:** autoplay 3 runs, seeds 200 and 201, 0 errors, every screen reached (including a full win). **Not checked:** real phones, sound by ear, the forced-Pounce and reshuffle moments by eye (they are rare in autoplay), `pytest` (no Python changed).
- Done from the "Needs from Fable" list above: Draft/Forge overflow, pile counts, reshuffle, forced Pounce. Still open: a nicer opening-draft screen.

## Storybook cover and first page (2026-11-16, Fable)

- **Loading screen** (`web/src/book.js`, replaces the pop-up spread): the closed cloth-bound storybook. While Python loads, a needle sews the gold border and a wreath of fir sprigs around Greymaw's head, so the thread is the progress bar. When the game is ready his eyes open and the cover swings open on its spine (inside: "This book belongs to Red, and to the Wolf who reads it"). Tap to open at once; reduced motion fades instead.
- **Opening screen** (`drawTitle`): the title page is the first page of the book: a gutter shadow at the spine and a gold border that sews itself in as the cover opens.
- **Checked:** opens in about 2 s on a warm load, title page shows, autoplay 0 errors. **Not checked:** the swing itself by eye at full size (only small pane screenshots), real phones.
- Screenshots: `reports/screenshots/after/book_cover_loading.jpg`, `book_inside_cover.jpg`, `title_first_page.jpg`.

## Inked night garden (2026-11-16, Fable), branch `ink-garden`

**The student's direction (2026-11-16):** rework all the art toward a hand-inked, dark-garden storybook look, from reference images of another indie game. Decided together: an **original** redraw in that general style (ink outlines, flat color, black pages crowded with flowers), nothing copied from the reference game (no characters, logo, layouts or its Alice motifs); and **red roses are allowed**, so "Red's hood is the only warm color" no longer holds.

- **The renderer changed, so every sprite changed at once** (`web/src/craft.js`): shapes are flat color with a hand-drawn ink outline and one band of cel shadow; stitches became drawn trim lines; satin became a glossy flat shape; knots are painted dots. The stitched look is in git history (before this branch).
- **The night garden** (`web/src/art/patterns/garden.js`): wild roses, bramble leaves, thorny canes, toadstools and star-flowers, planted by `thicket()`. It grows on the menu page, the title page, the fight backdrops and the forest map.
- **Red keeps her original small hooded sprites** (the student tried a taller, more realistic Red and rejected it). Each upbringing now has **reactions**: `red_<class>_<mood>` with calm, surprised, happy, hurt, angry, worried. In fights she reacts to being hit (hurt), healing (happy), blocking and striking (angry). Sheet: `reports/screenshots/after/red_reactions.jpg`.
- **Conversations are staged like a visual novel** (the Clearing): Red steps in from the left, the person from the right, large; the speaker is lit, their name is on a paper tag, their words are written out. With two people at the fire you tap a face to turn to them.
- **Checked:** browser autoplay, 12 runs, 0 errors (victory not reached: the autoplay bot did not win). **Not checked:** real phones; the loading cover and the folk portraits still carry their old designs (hoop frames, sewn border) redrawn in ink, not redesigned.
- **Folk redrawn (2026-11-16):** the Lamplighter, Beekeeper, Crow and Apprentice are whole small figures in Red's style, each with happy / surprised / worried (`folk_<id>_<mood>`, `web/src/art/patterns/folk.js`). In the Clearing they start worried, startle when Red first appears, and smile at full rapport. Sheet: `reports/screenshots/after/folk_reactions.jpg`.
- **Greymaw grows up (2026-11-16):** four ages instead of three, drawn in Red's style (`web/src/art/patterns/wolf.js`): the pup (rounds 1-2), the yearling (3-4), the grown wolf (5-6), the old wolf (7-8, and in Grandmother's nightgown in round 8). Each age has its own body, head, eyes (round at first, slits at the end) and jaws: `wolf_body_N`, `wolf_head_N`, `wolf_eyes_<state>_N`, `wolf_jaws_N`. The plain names are the grown wolf. `wolfStage()` in `screens.js` maps the round to the age. Sheet: `reports/screenshots/after/wolf_ages_and_rivals.jpg`.
- **Rivals redrawn (2026-11-16):** the Gamekeeper, Hedge Witch and Toll Keeper are hooded figures with faces, built like Red at three times her size (`folk.js`).
- **Still to do for this look:** restyle the book cover around the garden, give Greymaw a pass, surprised/worried reactions on the Pounce, `art/manifest.json` entries for the reaction sprites, and update `CLAUDE.md` section 6 once the student approves the look.

## Questions for the student (your playtest notes that change the RULES)

I did everything in your notes that is presentation. Three things you asked for change the rules, so they need your decision and an Opus session (code/AI side). I did not do them silently, because they affect your experiment.

1. **ANSWERED 2026-11-15: use a draw pile.** Brief for the Opus session: `prompts/opus_draw_pile.md` (decision A-014). Background: **A real hand drawn from a deck** (random cards each turn). Today all your cards are available every turn **on purpose** (CLAUDE.md section 4): with random draws the Ghost cannot tell "she chose not to heal" from "she had no heal in hand", which adds noise to exactly the thing your experiment measures. It is also why combat can feel like repeating one combo. Options: (a) keep the rule, add variety another way (more cooldowns, cards that change each turn); (b) draw piles, and log the hand each turn so the Ghost sees what was available (a real change: engine, Ghost features, retraining, new baseline). Right now the cards are *dealt* each turn as an animation only.
2. **Draft your starting deck, and draw new cards after each win.** Possible without hurting the AI. It changes balance (starting loadouts are tuned per upbringing), so it needs a sim round.
3. **More nodes between Wolf fights** (few early, more near the end; talk to folk, upgrade, draft there). Today there is exactly one stop between fights; the new trail map shows that honestly. More stops per stretch = more healing and upgrades = the difficulty must be re-tuned. Note the boundary in CLAUDE.md section 5b: the map must stay our own (no copy of *Night of the Full Moon*'s or *Slay the Spire*'s map layout).

Also still open from before: **consent wording** for testers under 18, and **where to host**.

## Needs from Opus (code side)

- The three rule questions above, once the student answers.
- `mnemos_acts` events carry only the intent name. The UI keeps the previous view's intent to show the Wolf's card; an `intent` object on the event would be cleaner.
- In a Hunt, the first damage line can say "The Wolf takes N damage" (foe name is tracked from the event stream in `web/src/events.js`; the rival's name arrives after the first event in some batches). Display only.
- `kairos` events: a short display name for the counter would let the PREDICTED patch name it.
- Balance/"same combo" feel: see question 1.

## Left for a later art session

- A second pass on the pond/bridge backdrop and on the old wolf's framing.
- Unique small sprites for the folk (they have portraits only) and per-card play effects.
- A page-turn between rounds inside the pop-up book; more music variety.
- Haptics (`navigator.vibrate`) on hits for phones.

## Steps for the student

- **Play locally:** `python web/build.py`, `python web/dev_server.py`, open `http://localhost:8000`. See every pattern: `http://localhost:8000/gallery.html?z=4`.
- **Replace art with your own drawings or photos of real crafts:** `art/HOW_TO_REPLACE_ART.md` (save a PNG, add its id to `"available"`, rebuild).
- **Hosting:** HOSTING.md (Vercel). The build folder is `web/dist`. Fonts and art ship inside it; Pyodide still loads from its CDN.
- **App Store (later, on your Mac):** wrap `web/dist` with Capacitor (`npm init @capacitor/app`, set `webDir` to `web/dist`, `npx cap add ios`, open in Xcode). Before that, download Pyodide into the build so the app works offline (an Opus task: change `PYODIDE_URL` in `web/src/bridge.js` to a local folder). You need an Apple Developer account ($99/year) to publish.

## What I built and why (session 3, for the student)

- **Rivals are in the game.** Three original hunters (the Gamekeeper, the Hedge-Witch, the Toll-Keeper) who remember you across runs. Their taunts come only from true facts in the Grudge Ledger.
  - Measured problem: rivals made runs much harder (3.6% wins), because a hunt gave no rest. The fix: a won hunt gives the same "catch your breath" heal (decision A-011), which brought it to 9.0%.
  - Rival fights never touch the wolf's memory or the Ghost, and the CP6 analysis skips them, so your experiment still measures only the wolf.
- **The NumPy AI is proven equal to PyTorch.** An independent check: the browser wolf made the same choice on 2,755 of 2,755 decisions. The hand-written backprop study reads players 88.8% of the time vs 89.0% for PyTorch, a difference smaller than its noise (z = -1.5). See NOTES concept 39 and Challenge 05.
- **A lesson from testing:** the game looked broken in the browser ("The Wolf uses Thorn Lash" in a rival fight) after I had already fixed it. The browser was running an old cached copy of the code. Always check you are testing the code you think you are.

## Plan

| # | Milestone | Due | Status |
|---|---|---|---|
| 1 | Finish CP4, PR, v0.2, baseline | Feb 26 | done (v0.2) |
| 2 | Friendly NPCs (`design/NPCS.md`) | - | done (v0.3) |
| 3 | Rivals (`design/RIVALS.md`) | - | done (v0.3) |
| 4 | CP5 web game (Pyodide + canvas), art, sound, polish loop | Mar 26 | playable on phones; art, sound and game feel done on branch `art-pass` (PR for the student) |
| 5 | Playtest pipeline (no real data) | Mar 26 | done, OFF by default; consent wording + hosting = student |
| 6 | CP6 analysis scripts | Apr 16 | done (tested on synthetic data) |
| 7 | Final report and presentation support | Apr 30 | not started |

## Questions batched for the student (hard stops only)

1. **Consent for playtesters.** How does your school want consent handled, especially for testers under 18?
2. **Publishing.** Where should the web build be hosted? I will not deploy it myself.

## What I built and why (session 1, for the student)

- **The Pounce mystery was an exploration problem, not a payoff problem** (decision A-001, NOTES concept 38).
  The last retrain never *tried* the Pounce enough to learn it pays. The older network that did Pounce still won
  more fights under today's rules. Starting training from that network fixed it: the new wolf (`mnemos_cp4_r2`)
  Pounces on 3% / 10% / 31% / 43% of allowed turns as the Ghost's confidence rises, and lands 87%.
  Look at: `python -m ai.cp4_report --model models/mnemos_cp4_r2.zip`.
- **A real bug:** Fog in the Hollow did nothing against the neural wolf. Fixed with an action mask (A-002).
- **The Axe was too weak against the stronger wolf** (33% against 47% and 52%). Axe HP 76 -> 90 and Stray HP
  80 -> 76 bring the classes within about 5 points in the probe (A-003). Not yet confirmed on the final network.
- **A full run was unwinnable** (0.2% run wins; round 2 was a cliff because HP carries over). New rule: Red
  heals 50% of max HP after each won fight at tiers 0-1 (A-005). Probe: about 23% run wins, close games 33%.
- **Friendly folk** (A-004): four helpers, one rapport ladder, all helps through existing hooks. Off by default.
- New tools: `ai/cp4_report.py`, `reports/balance_cp4/difficulty_sweep.py`, `--set` what-ifs in `sim.run`.
