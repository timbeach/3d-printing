// Entropy medallion: ring with arced name, quantum-seeded snowflake interior,
// and the seed hex engraved on the back. Driven via -D by seed_medallions.py.
// OpenSCAD 2021.01. Shared snowflake modules come from snowflake_lib.scad.

$fn = 48;

// Personalization (set via -D)
name = "MASON";
year = "2026";
seed_hex = "0123456789abcdef0123456789abcdef";

// Snowflake parameters (same ranges as snowflake.scad, minus arm_l/tip_style)
arm_w = 3.2;
arm_taper = 0.55;
n_branch = 3;
branch_pos = [0.30, 0.50, 0.68, 0.73];
branch_ang = 52;
branch_frac = [0.45, 0.40, 0.32, 0.25];
branch_w = 2.0;
hub_style = 0;
hub_r = 7;

// Fixed medallion geometry
arm_l = 29;            // MED_ARM_L: tips reach 2 mm into the ring wall
tip_style = 0;         // unused: the ring is the structure, arms carry no tips
thickness = 2.4;
ring_outer = 35;
ring_inner = 27;
text_r = 31;
name_size = 7;
name_step = 9;         // degrees per character
seed_size = 3.5;
seed_step = 5.5;
engrave = 0.6;
font = "Noto Sans:style=Black";

include <snowflake_lib.scad>

// One character at polar angle a, its up vector radial.
// flip=false: up points outward (top arcs); flip=true: up points inward
// (bottom arcs), and character order runs with increasing angle.
module arc_text(txt, r, size, center_deg, step_deg, flip) {
    n = len(txt);
    for (i = [0 : n - 1]) {
        a = flip ? center_deg - ((n - 1) / 2 - i) * step_deg
                 : center_deg + ((n - 1) / 2 - i) * step_deg;
        translate([r * cos(a), r * sin(a)])
            rotate([0, 0, flip ? a + 90 : a - 90])
                text(txt[i], size = size, font = font,
                     halign = "center", valign = "center", spacing = 0.95);
    }
}

module ring2d() {
    difference() {
        circle(r = ring_outer, $fn = 96);
        circle(r = ring_inner, $fn = 96);
    }
    // hanging tab; +2.5 keeps a 0.5 mm web between the hole and the
    // ring's outer edge (at +2 they are tangent and the solid pinches)
    difference() {
        translate([0, ring_outer + 2.5]) circle(r = 4);
        translate([0, ring_outer + 2.5]) circle(r = 2);
    }
}

module body() {
    linear_extrude(thickness)
        union() {
            ring2d();
            hub2d();
            for (a = [0 : 5]) rotate([0, 0, a * 60]) arm();
        }
}

module medallion() {
    difference() {
        body();
        // front: name over the top, year along the bottom
        translate([0, 0, thickness - engrave])
            linear_extrude(engrave + 0.1) {
                arc_text(name, text_r, name_size, 90, name_step, false);
                arc_text(year, text_r, name_size, 270, name_step, true);
            }
        // back: seed hex, mirrored so it reads correctly when flipped over
        mirror([1, 0, 0])
            translate([0, 0, -0.1])
                linear_extrude(engrave + 0.1)
                    arc_text(seed_hex, text_r, seed_size, 270, seed_step, true);
    }
}

medallion();
