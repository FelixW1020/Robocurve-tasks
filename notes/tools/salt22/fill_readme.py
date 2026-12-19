"""Fill the README's placeholders. Usage: python fill_readme.py <results table file>"""
import sys
p = "/Users/felixwang1020/wt-salt22/tasks/salt-an-icy-walkway-with-a-hand-scoop/README.md"
t = open(p).read()
SIMPLIFIES = """- Everything is rigid. A grain is a 4 mm cube of 0.138 g; real rock salt is a mix of sizes and shapes, and its
  fines are not modelled.
- **No rules.** Grains are loose bodies that slide on the scoop's floor, fall off its lip, bounce and come to rest
  by contact and friction alone. The scorer only reads where they are.
- **The scoop starts loaded.** It holds 80 grains (11 g) from the start; filling it from a bag or a pail is left
  out. The amount is nearly twice the cap, so how much to put down is still the robot's decision.
- **The walk is dry.** Ice, meltwater and salt sticking to a wet surface are not modelled; grains bounce and roll on
  the stones as on dry concrete.
- **Sourced:** the scoop's length, bowl length and width, height and handle section (its maker's page); the rate,
  the spacing and the no-piles rule (the guides under Sources); the grading of de-icing rock salt (a state
  specification).
- **Estimates, not measurements:** the grain's size within that grading, and halite's density (2,160 kg/m3, a
  handbook value); the scoop's wall thickness (modelled 3 mm), its weight (80 g; the maker's case weight allows at
  most 91 g), the height of its handle above its underside and the taper of its side walls, which are modelled as
  flat boards where the casting is curved; all friction and bounce values (salt on aluminium 0.40, salt on concrete
  and turf 0.60, bounce 0.15); the stones' size (nominal 16 x 16 in) and thickness; the bricks' nominal size; the
  turf's width and pile height. The turf is a flat green slab: its pile, which would hold a grain where it lands, is
  not modelled.
- Not tried on a physical rig."""
NEAREST = """- "Measure powdered formula into a 4-ounce bottle: two unpacked scoops, each leveled against the tin's leveling bar"
  (accepted) fills a scoop and empties all of it into a bottle. Here a scoop is emptied only in part, a few grains
  at a time, over an area.
- "Pour and sort mixed coins" (accepted) pours a container out and then picks pieces up. Nothing has to land spread
  out.
- "Salt half a rocks glass's rim on its outer edge only" (pending) presses a wet rim into a dish of salt.
- BEHAVIOR-1K has two snow activities. "shoveling_snow" starts with a bucket of salt and ends at
  `(not (covered ?lawn.n.01_1 ?snow.n.01_1)) (covered ?floor.n.01_1 ?granulated_salt.n.01_1)`: the floor "covered"
  with salt. That is a yes-or-no state with no amount and no evenness, and tipping the bucket out satisfies it.
  This task scores the opposite: a capped amount scattered with gaps (2 to 10 grains a square, at most 46 in all),
  0 for a pile and 0 for an emptied scoop. "removing_ice_from_walkways" clears lumps of ice off a driveway; no salt
  is spread.
- Other public task sets have pouring and scoop-and-pour into a container. None spreads loose material over a
  surface at a set density.

No accepted or pending task spreads salt, grit, seed or any loose material over an area."""
SOURCES = """- O*NET OnLine, 37-2011.00 Janitors and Cleaners, Except Maids and Housekeeping Cleaners
  (onetonline.org/link/details/37-2011.00): "Employment (2025) 2,432,600 employees"; task (listed as supplemental):
  "Remove snow from sidewalks, driveways, or parking areas, using snowplows, snow blowers, or snow shovels, or spread
  snow-melting chemicals."
- O*NET OnLine, 37-3011.00 Landscaping and Groundskeeping Workers (onetonline.org/link/details/37-3011.00):
  "Employment (2025) 1,188,600 employees"; task (listed as supplemental): "Shovel snow from walks, driveways, or
  parking lots, and spread salt in those areas."
- University of Minnesota, Minnesota LTAP, Winter Salt Guide, Homeowners, "How Much Granular Salt Do I Need?"
  (mnltap.umn.edu/guides/smartwintersalt/homeowners/rates/howmuch): "For larger areas, apply about 1 pound of salt
  per 250 square feet. This is equivalent to a 12-oz coffee cup (about 1 lb.) of salt scattered upon 10 sidewalk
  squares or a small 20 foot long by 12-foot-wide driveway. Use no more than 4 lbs. of salt per 1,000 square feet.";
  "Granular salt crystals should be spaced about 2 to 3 inches apart. You should see space between the grains, not a
  layer of salt."
- The same guide, Property Managers, "How Much Deicing Product Do I Need?"
  (mnltap.umn.edu/guides/smartwintersalt/property-managers/rates/howmuch): "Do not spread salt over the entire
  cleared surface 'just in case.'"; "Adjust rate between 1 to 4 pounds depending on the amount of snow or ice
  remaining on the surface after clearing."
- City of Minneapolis, "Salt Best Practices"
  (minneapolismn.gov/government/programs-initiatives/environmental-programs/salt-mini-course/salt-best-practices/):
  "More salt does not mean more melting. Space each grain of salt about three inches apart."; "Salt should not be in
  visible piles."; "Do not put salt on bare pavement that has no ice."
- Wisconsin Salt Wise (Dane County), "Smart Winter Salting" (wisaltwise.com/Take-Action/Smart-Winter-Salting): "If you
  use salt, scatter it so that there is space between the grains. Believe it or not, a coffee mug of salt is enough
  to treat an entire 20-foot driveway or 10 sidewalk squares."
- Louisiana Department of Transportation and Development, MS Spec. 317-001, "Salt, Grade 1 and Grade 2" (rev.
  09-10-2018; material to ASTM D632), sieve analysis, % passing, Grade 1: "½ inch 100", "3/8 inch 95 – 100",
  "No. 4 20 – 90", "No. 8 10 – 60", "No. 30 0 - 15". So most of a bag is between 2.4 and 9.5 mm.
- Vollrath, model 46890, 5-ounce cast-aluminum scoop
  (vollrathfoodservice.com/products/smallwares/kitchen-essentials/measuring-tools/scoops/46890): "Length (CM) 18.3",
  "Bowl Width (CM) 6", "Bowl Depth (CM) 12.1", "Height (CM) 4", "Handle Height (CM) 1.4", "Handle Width (CM) 1.7",
  "Capacity (ML) 147", "Case Lot 24", "Case Lot Weight (lbs.) 4.8".
- BEHAVIOR-1K knowledge base, task shoveling_snow-0 (behavior.stanford.edu/knowledgebase/tasks/shoveling_snow-0.html):
  init "(filled bucket.n.01_1 granulated_salt.n.01_1)"; goal "(and (not (covered ?lawn.n.01_1 ?snow.n.01_1) )
  (covered ?floor.n.01_1 ?granulated_salt.n.01_1) )". Task removing_ice_from_walkways-0: goal "(forall (?ice.n.01 -
  ice.n.01) (not (ontop ?ice.n.01 ?driveway.n.01_1) ) )"."""
for key, val in (("SIMPLIFIES", SIMPLIFIES), ("NEAREST", NEAREST), ("SOURCES", SOURCES)):
    if "\n" + key + "\n" in t:
        t = t.replace("\n" + key + "\n", "\n" + val + "\n")
if len(sys.argv) > 1 and "\nRESULTS_TABLE\n" in t:
    t = t.replace("\nRESULTS_TABLE\n", "\n" + open(sys.argv[1]).read().rstrip() + "\n")
open(p, "w").write(t)
print("filled", [k for k in ("SIMPLIFIES", "NEAREST", "SOURCES", "RESULTS_TABLE") if "\n" + k + "\n" in t], "left")
