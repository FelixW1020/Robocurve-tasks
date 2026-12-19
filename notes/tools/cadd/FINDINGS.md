# Ambulatory pump cassette task: ruled out offline (18 November 2026)

Idea: hook a medication cassette onto the hinge pins under a CADD-Solis pump, swing it up until it clicks, close the
latch lever. Stopped before any build or simulator time.

Sourced:
- Steps: CADD-Solis Operator's Manual, "Attaching a Cassette", pp. 25-26 (open the latch; hooks into the hinge pins on
  the bottom of the pump; push up until it firmly clicks, or stand the pump on a firm surface and press down on the
  latch side; lift the latch "with minimal to no resistance"). A maker's workbook (Aug 2015): "Hold the pump in one hand
  and the cassette in the other".
- Pump: 4.1 x 10.2 x 12.7 cm, 595 g with four AA cells; a polemount bracket fixes it to an IV pole (manual p. 18).
- Cassettes: 50 mL (21-7301) and 100 mL (21-7302), 20 cm of tubing (maker's catalog).
- Architecture: two hooks on a suspended pin assembly and a loop held by a rotating latch (US 6,077,055).

Why it fails:
1. Sourcing: the cassette's size and weight, the hook, pin and loop shapes, the lever's size and the click force are
   published nowhere found. They carry the whole difficulty.
2. Arms: the pump weighs about 5.8 N against about 3 N of lift, and its 10.2 cm width exceeds the 9.39 cm gripper
   opening, so neither documented posture works. On a pole bracket the cassette can only be pinched across its 4 cm
   depth from the latch side; a hand leaning 75 degrees or less reaches there, level or upward does not; a rigid hold
   on the opened cassette needs over 100 degrees of lean; a hold at the hinge end needs about 0.27 N m of twist, ten
   times what a pinch gives; at 75 degrees the finger carriages pass through the open latch lever.
3. Overlap was not the problem: hook, swing and lever latch differ from the two accepted pump-loading tasks.

Useful: the accepted pump tasks passed with disclosed estimates ("a 2 N push"; "Stand-in sizes ... measure them on the
real pump"). `tasks/alaris-set-load/cordkit.py` in upstream main is a tubing-chain kit. WebFetch saves PDFs it cannot
read; `pdftotext` or Read with `pages` works on the saved file. Reach script: `reach_under_pump.py` here.
