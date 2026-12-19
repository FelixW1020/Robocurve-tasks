# Put a loose deck of cards back in its tuck box

A deck of 52 playing cards lies as a loose pile, the way it is left after a game: every card a few millimetres out of
line with the others. Its cardboard tuck box lies beside the pile on its back, open. The instruction is
"{INSTRUCTION}"

Everything is at full size, and every card is its own loose body: 52 plates 0.29 mm thick that slide on each other.

## Why it matters

Putting a deck of cards back in its box is something nearly everyone has done, and it is harder for a machine than it
looks. It is a small, complete example of a common kind of job: gather many thin loose things, get them all into a
container that only just fits them, and close it.

## What the task asks of a robot

- **52 loose cards, not one block.** A card cannot be picked off a pile, and a pile cannot be gripped like a brick: a
  push on some cards moves those cards and leaves the others behind; a squeeze on the pile's sides turns cards and
  fans them. The pile has to be moved by pushing every card at once.
- **A mouth 1.7 mm wider than a card.** The box's inside is 65.2 mm wide and a card 63.5 mm. The pile starts 72 mm
  wide. Every card that lies out of line has to be brought into line as it goes in, or it stops against the box's
  edge and holds the others back.
- **A box that weighs 6 g.** A deck pushed into a box that nothing holds pushes the box away (control run below).
- **A tuck flap.** The flap closes only over the two dust flaps, and stays closed only with its tongue inside the
  front panel. The tongue has to be bent down past the panel's edge while the flap comes over.
- **Two arms.** One hand holds the box while the other pushes the cards in; one hand holds the box up while the other
  tucks the flap.

The demo below is one way to do it with two parallel grippers. The task does not claim it is the only way.

## Files

| File | What it is |
|---|---|
| `task.py` | the scene, the instruction and the scoring rule |
| `tuckkit.py` | the parts: playing cards, the strip of board, the tuck box with its four creases |
| `demo.py` | the scripted demo and the control runs |
| `test_scoring.py` | {TESTS} offline checks of the scoring rule and the box's geometry |
| `task.json` | the task's details for the board |

## Run a trial

    inspect-robots run --embodiment yam_arena --policy dream \
      -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
      --instruction "{INSTRUCTION}" \
      --scorer task_score --max-steps {LIMIT}

## Scripted demo

    python demo.py task.py out_dir                  # the whole job
    python demo.py task.py out_dir --mode still     # control: nothing moves
    python demo.py task.py out_dir --mode nohold    # control: the box not held
    python demo.py task.py out_dir --mode open      # control: cards in, flap left open
    python demo.py task.py out_dir --mode notuck    # control: flap pushed shut with its tongue left outside

What the demo does, in order:

{DEMO_STEPS}

The demo is open loop. It reads nothing about the cards or the box from the simulator: every target comes from the
layout's numbers. The only readings it uses are the arms' own joint positions, to correct a hand's sag. {GRIP}

## Scoring

Scored once, at the end of the trial. Counting the cards in the box, a ruler and a look at the flap are enough.

| Score | What is true at the end |
|---|---|
| 1.0 | All 52 cards are in the box. The flap is shut (standing across the mouth within 10 degrees of square) with its tongue tucked inside the front panel (the tongue's edge at least 5 mm in from the mouth) and both dust flaps folded in under it (each turned at least 60 degrees across the mouth). The box lies on its back (within 10 degrees of level). Nothing is moving, and both grippers are at least 3 cm from the box. This has to hold for 2 s. |
| 0.75 | All 52 cards are in the box, but one of the other conditions for 1.0 fails. |
| 0.5 | At least 50 cards are in the box. |
| 0.25 | At least 26 cards are in the box. |
| 0 | Fewer than 26 cards are in the box. |

A card is in the box when no corner of it is more than 1 mm outside the box's inside space: a card whose end is
flush with the mouth counts, a card that sticks 2 mm out does not. Where the box lies at the end does not matter.
A flap pushed shut with the tongue lying outside over the front panel is not tucked (control run below): on a real
box it springs open.

## Verification

Scores are read from each run's `result.json` (the scorer's own report at the end of the run).

| Run | Score | What happened |
|---|---|---|
{RESULTS}

`test_scoring.py` checks, without the simulator: the box's sizes against the maker's; that the closed flap stands in
the mouth with its tongue under the front panel and over the deck; that no two parts of the open box overlap; how
cards are counted in and out of the box, wherever the box lies; each condition of the tuck; and every tier of the
rule.

## Runtime and seeds

{RUNTIME} Nothing is random: `object_jitter=0`, no seeds. The pile's starting offsets are a fixed table (drawn once
from a seeded generator; `task.py`, `OFFSETS`).

## The scene, and getting the real parts

- **The deck.** A standard poker-size deck, 52 cards, jokers and extra cards left out (Bicycle Standard, about $4,
  an estimate). A card is 63.5 x 88.9 mm; a measured Bicycle deck was 15.15 mm thick and ten of its cards weighed
  15.5 g (Sources), which gives 0.29 mm and 1.55 g a card.
- **The pile.** Each card is up to 3 mm out of line along the pile's length, up to 4 mm across it, and turned up to
  0.8 degrees. For a real trial: square the deck, then spread it with a fingertip until the pile is about 72 mm wide
  and 95 mm long.
- **The box.** A blank poker tuck box for 54 cards (The Game Crafter, "Blank Box, Tuck, Poker (54)", $3.55 on the
  maker's page; 6 g; finished size 3.6 x 2.6 x 0.91 in, 16 pt card stock). Its inside is then 91.0 x 65.2 x 22.3 mm
  (the outside less the card stock; an estimate, as the maker gives no inside size). A deck's own box will do if its
  inside is at least 65 mm wide. The box lies on its back with its flap opened out flat toward the pile, the tuck
  tongue standing up from the flap's end as its crease leaves it (about 80 degrees), and the two dust flaps
  splayed about 30 degrees outward.
- **The strip.** A strip of smooth board 6.35 mm (1/4 in) thick, 38 mm (1 1/2 in) wide and 205 mm long, fixed to
  the table, with the box's flap just beyond its far end. Any smooth strip of that thickness and width will do
  (sold as "1/4 x 2" hobby board; that nominal size is an assumption, measure it). The pile lies along the strip.
  The strip does two things for a gripper with fingertips 4 mm thick: the pile overhangs it on both sides, so a
  fingertip can stand beside the pile with its end below the bottom card; and the cards come off its end 4 mm
  above the box's floor, so that no card has to climb the box's lip.

## What the simulation simplifies

- **Rigid cards.** Each card is a rigid plate at full size and weight. Real cards bend, and a person uses that.
- **Friction is estimated**, not measured: card on card 0.26, card on the strip 0.18, card on the box 0.20,
  fingertip on a card 0.38.
- **The box's walls are 2 mm thick in the simulation**, built outward from the real inside size; real card stock is
  0.41 mm. With walls 0.41 mm thick, 0.29 mm cards pushed against them passed through in this simulator. The dust
  flaps are 1.5 mm thick for the same reason. The flap and its tongue are 0.41 mm.
- **Creases.** The four creases (flap, tongue, two dust flaps) are hinges. The flap and the dust flaps stay where
  they are put (holding friction 0.8 and 0.3 mN m); the tongue springs toward 80 degrees from the flap
  (2 mN m/rad). All these are estimates. Each dust flap is stopped at 35 degrees outward; a real one can be pushed
  further.
- **Solver aids.** Each flap part weighs 1 g (real: under 0.5 g); each card is solved with 255 position iterations.
- **Not tried on a real deck and box.**

## Nearest tasks

On the board, the nearest accepted tasks handle playing cards one at a time or close a carton that is already
packed: {NEAREST}

In the popular task sets, as far as their task lists show, none handles a loose deck of cards: LIBERO, RoboCasa,
SimplerEnv, BEHAVIOR-1K (its `putting_away_games` puts boxed games on a shelf), DataCenterBench and RoboDojo.

## Sources

- A card printer's page for its poker-size cards: "Dimensions: 63.5mm x 88.9mm, 2.5" x 3.5"".
  https://www.makeplayingcards.com/design/jumbo-index-traditional-size.html
- A reviewer's measurements of paper playing cards, under "Bicycle Playing Cards Review": "The thickness of all 52
  playing cards was 15.15mm. Ten cards weighed 15.5 grams."
  https://www.homepokertourney.org/reviews/cards-review-paper.htm
- The Game Crafter, "Poker Tuck Box (54 cards)": the product page's data give its finished dimensions as 2.6 x 3.6 x
  0.91 in and its material as "16pt matte card stock". https://thegamecrafter.com/make/products/PokerTuckBox54
- The Game Crafter, "Blank Box, Tuck, Poker (54)": "These are the same as our printed tuck boxes, only blank. This
  box will hold 54 cards."; weight "0.22 oz 6 g"; "Buy for $3.55". https://thegamecrafter.com/parts/blank-box-tuck-poker-54-
- A card printer's guide to tuck boxes, for the usual size: "Standard playing cards are 64mm x 89mm, so we have made
  this box slightly bigger at (W)66mm x (H)91mm x (D)19mm so that your cards fit snuggly inside."
  https://aura-print.com/uk/blog/post/how-to-make-a-playing-card-box

## Third-party assets

None. The cards, the strip and the box are built from primitive boxes in `tuckkit.py`.
