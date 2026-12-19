# Instrument stringer idea: why it was stopped before building (18 Nov 2026)

Idea: thread unlatched ring-handled instruments onto an instrument stringer (both finger rings) and close it.
Stopped at the offline feasibility gate. No simulator time was used.

## Sourced facts
- Stringers: U-/D-shaped locking bar that hangs hinged ring-handled instruments open for sterilization (FDA GUDID
  device text for Key Surgical stringers). Widths 2.5 in (6.35 cm; Bay Medical, Bowers Medical, Teleflex 6.5 cm) or
  2.75 in (Key Surgical, Teleflex 7.0 cm); lengths 4 to 14 in (Bay Medical), 10/15/20/25 cm (Bowers).
- Closure (Bowers Medical ball & socket stringer): "To open or close, squeeze side bars together, then move cross bar."
  No source gives the rod diameter, the ball or socket shape, or where the open cross bar sits.
- Use: "a fixed stringer positioned through both of the finger rings"; traditional U-shaped stringers "are laid flat on
  a table" (US 11,678,949 background). "Instrument stringer holders will hold stringers securely in the upright
  position, allowing the user to string instruments with one hand" (Healthcare Purchasing News Q&A).
- O*NET (2025 employment): 31-9093.00 Medical Equipment Preparers 79,900 ("Organize and assemble routine or specialty
  surgical instrument trays..."); 31-9092.00 Medical Assistants 833,900 ("Clean and sterilize instruments and dispose
  of contaminated supplies."); 31-9091.00 Dental Assistants 388,600.
- No maker publishes a hemostat's ring size, ring or shank thickness, box-lock size or weight (searched).

## Why the arms cannot do it at real size
All instrument sizes below are my estimates for a 14 cm Kelly hemostat (ring hole about 19 x 22 mm, rings and shanks
3.5 to 4.5 mm thick, box lock about 10 x 10 x 7 mm, 30 g); the finger sizes are from the robot's collision meshes.
1. The only part thick enough to pinch off a flat surface is the box lock. The fingertips are 16 mm wide at the end
   and 28 mm wide 13 mm up, wider than the box lock, so the pads also press on the other half's shank and jaw. The
   pinch squeezes the instrument shut (and would latch the ratchet). It cannot be carried open that way, and the
   other half cannot swing open past about 18 degrees while held; a 6.35 cm stringer needs about 26 degrees.
2. Rings and shanks are under the 5 mm limit for pinching off the table, and a ring hole admits only the last 3 to
   5 mm of a fingertip, so a finger cannot work inside a ring.
3. The one workable hold is a pinch on the outside of one ring in the air (the bar then passes through the ring
   between the pads). It needs the rings presented in the air (overhanging a mat or tray edge), the instruments left
   open about 10 degrees so a pad fits between the rings, and a hook-one-ring-then-swing move with the hand rolled
   about 13 degrees.
4. Stringers lying flat (the traditional use) put the bars 2 to 4 mm above the table: nothing can be threaded there.
   Upright in a holder, the ring has to clear the bar tops: only the 4 in stringer keeps that under the arms' reach
   (top-down right hand holds 13 to 15 cm with +-15 degrees of roll for x 0.15 to 0.30, y -0.25 to -0.10; see
   reach_upright.py).
5. How rings get onto the bar that carries the hinged cross bar, and where the open cross bar sits, could not be
   established from text sources; any model of the closure would be invented.

## The accepted neighbour
"Load hinged surgical forceps into a sterilizer basket for the steam cycle" (TK-F3U4TE) is in upstream main at
tasks/forceps-open-for-steam. Its own fidelity text: 20 cm "training-scale" forceps, 0.8 cm square bars, 2.6 cm
square rings, no ratchet, 0.03 N m pivot friction, 25 degree stop, "Instruments are scaled up and simplified".
Accepted tasks' code can be read this way before building a neighbour.
