// Entropy medallion: ring with arced name, quantum-seeded snowflake interior,
// and the seed hex engraved on the back. Driven via -D by seed_medallions.py.
// OpenSCAD 2021.01. Shared snowflake modules come from snowflake_lib.scad.

$fn = 48;

// Personalization (set via -D)
name = "MASON";
year = "2026";
seed_hex = "0123456789abcdef0123456789abcdef";
text_only = 0;  // 1: render just the name arc solid (kerning test hook)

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
name_size = 6;
name_gap = 1.2;        // mm between glyph edges along the arc
seed_size = 3.5;
seed_gap = 0.5;
engrave = 0.6;
font = "Noto Sans:style=Black";

// Measured glyph widths (mm at size 6) for proportional arc spacing.
// Fixed per-character steps weld wide glyphs: MASON read NASON.
// seed_medallions.py parses these two lines; keep the format.
glyph_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcdef_&";
glyph_w = [6.05, 4.58, 4.72, 5.05, 3.53, 3.52, 5.17, 5.1, 3.1, 2.95, 5.12, 3.9, 6.78, 5.67, 5.78, 4.32, 5.95, 5.1, 4.17, 4.51, 5.09, 5.78, 8.41, 5.98, 5.53, 4.63, 4.3, 3.49, 4.38, 4.26, 4.62, 4.12, 4.34, 4.29, 4.34, 4.34, 4.36, 4.45, 3.93, 4.46, 4.45, 3.47, 4.2, 6.41];

include <snowflake_lib.scad>

function glyph_width(ch, size) =
    let (idx = search(ch, glyph_chars))
    (len(idx) == 0 ? 4.5 : glyph_w[idx[0]]) * size / 6;

// arc length (mm) consumed by the first i characters, gaps included
function cum_arc(txt, size, gap, i) =
    i <= 0 ? 0 : cum_arc(txt, size, gap, i - 1) + glyph_width(txt[i - 1], size) + gap;

// One character per polar angle, proportionally spaced, its up vector
// radial. flip=false: up points outward (top arcs); flip=true: up points
// inward (bottom arcs), and character order runs with increasing angle.
module arc_text(txt, r, size, center_deg, gap, flip) {
    n = len(txt);
    total = cum_arc(txt, size, gap, n) - gap;
    for (i = [0 : n - 1]) {
        s = cum_arc(txt, size, gap, i) + glyph_width(txt[i], size) / 2;
        off = (total / 2 - s) * 180 / (PI * r);
        a = flip ? center_deg - off : center_deg + off;
        translate([r * cos(a), r * sin(a)])
            rotate([0, 0, flip ? a + 90 : a - 90])
                text(txt[i], size = size, font = font,
                     halign = "center", valign = "center");
    }
}

module ring2d() {
    difference() {
        circle(r = ring_outer, $fn = 96);
        circle(r = ring_inner, $fn = 96);
    }
    // hanging tab; r 5 at +4 keeps a 2 mm web between the hole and the
    // ring's outer edge (the spec's 1.6 mm structural minimum) and a
    // 6 mm wide joint where the tab meets the ring
    difference() {
        translate([0, ring_outer + 4]) circle(r = 5);
        translate([0, ring_outer + 4]) circle(r = 2);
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
                arc_text(name, text_r, name_size, 90, name_gap, false);
                arc_text(year, text_r, name_size, 270, name_gap, true);
            }
        // back: seed hex, mirrored so it reads correctly when flipped over
        mirror([1, 0, 0])
            translate([0, 0, -0.1])
                linear_extrude(engrave + 0.1)
                    arc_text(seed_hex, text_r, seed_size, 270, seed_gap, true);
    }
}

if (text_only)
    linear_extrude(1) arc_text(name, text_r, name_size, 90, name_gap, false);
else
    medallion();
