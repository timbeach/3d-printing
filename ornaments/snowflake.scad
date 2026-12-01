// Parametric snowflake ornament, geometry decided by TrueRNG entropy.
// All geometry is a single connected 2D region extruded once:
// no overhangs, no supports, connectivity by construction.
// OpenSCAD 2021.01. Driven via -D by seed_flakes.py.

$fn = 48;

// Parameters (ranges enforced by seed_flakes.py)
arm_l = 35;            // 33..37.5 mm, hub center to arm tip
arm_w = 3.2;           // 2.6..4.0 mm, spine width at hub
arm_taper = 0.55;      // 0.4..0.75, tip width = arm_w*arm_taper, floor 1.6
n_branch = 3;          // 2..4 branches per half-arm
branch_pos = [0.30, 0.50, 0.68, 0.78];   // each 0.22..0.78 of arm_l, ascending
branch_ang = 52;       // 38..66 deg off the spine, leaning toward the tip
branch_frac = [0.45, 0.40, 0.32, 0.25];  // branch length / arm_l, each 0.2..0.5
branch_w = 2.0;        // 1.6..2.6 mm
hub_style = 0;         // 0 hexagon, 1 ring, 2 six-point star
hub_r = 7;             // 5.5..8.5 mm
tip_style = 1;         // 0 plain, 1 diamond, 2 hexagon
thickness = 2.4;       // mm

tip_w = max(arm_w * arm_taper, 1.6);

// +x half of one arm pointing along +y, branch roots centered on the spine
module half_arm() {
    polygon([[0, 0], [arm_w / 2, 0], [tip_w / 2, arm_l], [0, arm_l]]);
    for (i = [0 : n_branch - 1])
        translate([0, branch_pos[i] * arm_l])
            rotate([0, 0, -branch_ang])
                translate([-branch_w / 2, 0])
                    square([branch_w, branch_frac[i] * arm_l]);
}

module arm() {
    half_arm();
    mirror([1, 0, 0]) half_arm();
}

module hub2d() {
    if (hub_style == 0)
        circle(r = hub_r, $fn = 6);
    else if (hub_style == 1)
        difference() {
            circle(r = hub_r);
            circle(r = hub_r - 2);
        }
    else {
        circle(r = hub_r, $fn = 3);
        rotate([0, 0, 60]) circle(r = hub_r, $fn = 3);
    }
}

module tip2d() {
    if (tip_style == 1)
        translate([0, arm_l])
            polygon([[0, -4], [2.5, 0], [0, 4], [-2.5, 0]]);
    else if (tip_style == 2)
        translate([0, arm_l])
            circle(r = 3.5, $fn = 6);
}

// Hanging loop on arm 0 only: ring overlapping the arm tip
module loop2d() {
    translate([0, arm_l + 2.5])
        difference() {
            circle(r = 4);
            circle(r = 2);
        }
}

module snowflake() {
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
}

snowflake();
