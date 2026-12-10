// Parametric snowflake ornament, geometry decided by TrueRNG entropy.
// All geometry is a single connected 2D region extruded once:
// no overhangs, no supports, connectivity by construction.
// OpenSCAD 2021.01. Driven via -D by seed_flakes.py.
// Shared arm/hub/tip modules live in snowflake_lib.scad.

$fn = 48;

// Parameters (ranges enforced by seed_flakes.py)
arm_l = 35;            // 33..37.5 mm, hub center to arm tip
arm_w = 3.2;           // 2.6..4.0 mm, spine width at hub
arm_taper = 0.55;      // 0.4..0.75, tip width = arm_w*arm_taper, floor 1.6
n_branch = 3;          // 2..4 branches per half-arm
branch_pos = [0.30, 0.50, 0.68, 0.73];   // each 0.22..0.73 of arm_l, ascending
branch_ang = 52;       // 38..66 deg off the spine, leaning toward the tip
branch_frac = [0.45, 0.40, 0.32, 0.25];  // branch length / arm_l, each 0.2..0.5
branch_w = 2.0;        // 1.6..2.6 mm
hub_style = 0;         // 0 hexagon, 1 ring, 2 six-point star
hub_r = 7;             // 5.5..8.5 mm
tip_style = 1;         // 0 plain, 1 diamond, 2 hexagon
thickness = 2.4;       // mm

// Design options (not entropy). Defaults reproduce the original flakes.
eyelet = 0;            // 0: ring past the top tip; 1: eyelet inside the tip
eyelet_r = 4;          // tip-eyelet boss radius
eyelet_hole_r = 2;     // hook hole radius
eyelet_out = 2.5;      // how far the boss reaches past the arm tip
deco_s = 1;            // tip-ornament scale (0.5 for minis)

include <snowflake_lib.scad>

// Hanging loop on arm 0 only: ring overlapping the arm tip
module loop2d() {
    translate([0, arm_l + 2.5])
        difference() {
            circle(r = 4);
            circle(r = 2);
        }
}

module snowflake() {
    if (eyelet == 0)
        linear_extrude(thickness)
            union() {
                hub2d();
                // Arm 0 carries the hanging loop instead of a tip ornament,
                // which would intrude into the 4 mm hole.
                for (a = [0 : 5])
                    rotate([0, 0, a * 60]) {
                        arm();
                        if (a > 0) tip2d();
                    }
                loop2d();
            }
    else
        // Eyelet inside the top tip: a boss on arm 0 with the hole cut
        // after the union, so no branch can ever fill it. Arm 0's spine
        // is trimmed above the boss centre so its square end can't poke
        // out past the round boss.
        linear_extrude(thickness)
            difference() {
                union() {
                    hub2d();
                    for (a = [0 : 5])
                        rotate([0, 0, a * 60]) {
                            if (a == 0)
                                difference() {
                                    arm();
                                    translate([-arm_w, eyelet_cy])
                                        square([2 * arm_w, arm_l]);
                                }
                            else {
                                arm();
                                tip2d();
                            }
                        }
                    translate([0, eyelet_cy]) circle(r = eyelet_r);
                }
                translate([0, eyelet_cy]) circle(r = eyelet_hole_r);
            }
}

eyelet_cy = arm_l + eyelet_out - eyelet_r;  // tip-eyelet centre on arm 0

snowflake();
