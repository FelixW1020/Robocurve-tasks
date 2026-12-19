"""Offline gate for the brittle task: what a mallet blow does to a bonded sheet of rigid tiles.

No simulator. Every material number here is an ESTIMATE (no published fracture strength of peanut brittle or
hard candy was found); the point is how the outcome depends on things that are not material properties.
"""
import math

T = 0.00635            # sheet thickness: "spread into a 1/4-inch layer" (a recipe; the one sourced number)
B = 0.05               # length of the bond between two neighbouring tiles (m), an assumed tile edge


def bond_moment(sigma_mpa: float, t: float = T, b: float = B) -> float:
    """Bending moment that breaks a bond of length b through a sheet t thick at flexural strength sigma."""
    return sigma_mpa * 1e6 * b * t * t / 6.0


def peak_force(mass: float, speed: float, contact_time: float) -> float:
    """Mean force of a dead blow that stops in contact_time."""
    return mass * speed / contact_time


print("1. Moment that breaks a 5 cm bond, by assumed flexural strength (no source for the strength):")
for s in (1.0, 3.0, 10.0):
    print(f"   {s:4.1f} MPa: 1/4 in sheet {bond_moment(s):.2f} N m;  1/8 in sheet {bond_moment(s, T / 2):.2f} N m")

print("\n2. Force of one blow (head 100 g at 1.0 m/s, impulse 0.10 N s) by how long the contact lasts:")
for label, dt in (("real, hard candy on a pan, about 0.5 ms (estimate)", 0.0005), ("simulator at 240 Hz, one step", 1 / 240),
                  ("simulator at 120 Hz, one step", 1 / 120), ("simulator at 60 Hz, one step", 1 / 60)):
    print(f"   {label:52s} {peak_force(0.1, 1.0, dt):6.0f} N")

print("\n3. Moment that force puts on a bond, by how the rigid sheet's support reaction is spread")
print("   (a rigid slab on a rigid tray is statically indeterminate; the solver, not the material, decides):")
for label, f in (("240 Hz step", peak_force(0.1, 1.0, 1 / 240)), ("60 Hz step", peak_force(0.1, 1.0, 1 / 60))):
    for spread in (0.0, 0.05, 0.12, 0.25):
        print(f"   {label}: reaction spread over {spread * 100:4.0f} cm of sheet -> {f * spread / 8:5.2f} N m")

print("\n4. Real sheet for comparison: an elastic plate on a stiff base bends only within about one 'radius of")
print("   relative stiffness' of the blow, l = (D/k)^(1/4):")
for E, k in ((3e9, 2e9), (3e9, 2e10), (10e9, 2e9)):
    D = E * T ** 3 / (12 * (1 - 0.3 ** 2))
    print(f"   E {E / 1e9:.0f} GPa (estimate), base {k:.0e} N/m3 (estimate): l = {100 * (D / k) ** 0.25:.1f} cm")
print("   Tiles 4 to 6 cm across are larger than l, so a tile model cannot hold the bending that starts a real crack.")
