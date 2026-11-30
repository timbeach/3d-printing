// RAVA8 slim enclosure, rev 2
// Board lies flat, component side up, micro USB facing out the end wall
// through a snug port opening. Sliding lid in side grooves, no supports.
//
// Rev 2 changes: walls 3 mm (1.5 mm of material now remains outside the lid
// groove, was 0.5), lid and lip thickened to 2 mm, typography reworked in
// Noto Sans Black with tightened spacing so letters merge and engrave as
// continuous channels, engrave depth 0.6 (three 0.2 layers), lid wordmark
// moved clear of the grip ridges.
//
// The board drops onto four M3 posts before the lid slides on. A permanently
// soldered ICSP header does not fit under the lid: program first, trim the
// pins, or set icsp_window = true.
//
// Parts: -D 'part="body"' | -D 'part="lid"' | "all" for preview.
// Print: body bottom down, lid flat (text up). PLA or PETG.

part = "all"; // "body" | "lid" | "all"

/* ---- Board facts (from rng_rava.brd, do not change) ---- */
pcb_w  = 37.02;
pcb_l  = 59.92;
pcb_t  = 1.6;
hole_x = [3.865, 33.19];
hole_y = [2.545, 57.37];
usb_cx = 22.99;
usb_h  = 2.5;

/* ---- Tunables ---- */
wall       = 3.0;   // rev 2: was 2.0
floor_t    = 2.0;
clr        = 0.5;
standoff_h = 4;
comp_clr   = 4;
lid_t      = 2.0;   // rev 2: was 1.6
lid_clr    = 0.4;
groove     = 1.5;
lid_lip    = 2.0;   // rev 2: was 1.5
post_od    = 7;
screw_d    = 2.7;
port_w     = 10;
port_h     = 4.5;
recess_w   = 16;
recess_h   = 9;
recess_keep= 1.2;
icsp_window = false;

/* ---- Typography ---- */
brand_font = "Noto Sans:style=Black";
label      = "Quantum RNG";          // right flank
label2     = "ionospherelabs.com";   // left flank
label_size = 4.2;
label_spc  = 0.95;  // letter spacing multiplier, <1 merges letters
label_dep  = 0.6;
lid_line1  = "Ionosphere";
lid_line2  = "Labs";
lid_line3  = "Dual QRNG";
lid_sub_size = 4.5;
lid_sub_align = 24.5;  // left edge offset: half the rendered Ionosphere length
lid_text_size = 6.5;
lid_text_spc  = 0.9;
lid_text_dep  = 0.6;

/* ---- Derived ---- */
inner_w = pcb_w + 2*clr;
outer_w = inner_w + 2*wall;
inner_l = pcb_l + 2*clr;
outer_l = inner_l + 2*wall;
cav_top = floor_t + standoff_h + pcb_t + comp_clr;
ch_t    = lid_t + lid_clr;
outer_h = cav_top + ch_t + lid_lip;
ch_w    = inner_w + 2*groove;
board_x0 = wall + clr;
board_y0 = wall + clr;
board_top = floor_t + standoff_h + pcb_t;
port_cx = board_x0 + usb_cx;
port_cz = board_top + usb_h/2;
flank_margin = 9;  // flank text start inset from each end

$fn = 48;

module body() {
  difference() {
    cube([outer_w, outer_l, outer_h]);

    // cavity
    translate([wall, wall, floor_t])
      cube([inner_w, inner_l, outer_h]);

    // lid channel: grooves into both side walls, to the far wall
    translate([(outer_w - ch_w)/2, -0.1, cav_top])
      cube([ch_w, outer_l - wall + 0.1, ch_t]);

    // lid entry: near end wall open from the channel up
    translate([(outer_w - ch_w)/2, -0.1, cav_top])
      cube([ch_w, wall + 0.2, outer_h]);

    // USB port hole through the far end wall
    translate([port_cx - port_w/2, outer_l - wall - 0.1, port_cz - port_h/2])
      cube([port_w, wall + 0.2, port_h]);

    // outside recess so the plug body seats close to the receptacle
    translate([port_cx - recess_w/2, outer_l - wall + recess_keep, port_cz - recess_h/2])
      cube([recess_w, wall, recess_h]);

    // right flank label, reads from the right, centered on the length
    translate([outer_w - label_dep, outer_l/2, outer_h/2])
      rotate([90, 0, 90])
        linear_extrude(label_dep + 0.01)
          text(label, size = label_size, font = brand_font,
               spacing = label_spc, halign = "center", valign = "center");

    // left flank label, reads from the left (mirror-corrected), centered
    translate([label_dep, outer_l/2, outer_h/2])
      rotate([90, 0, -90])
        linear_extrude(label_dep + 0.01)
          text(label2, size = label_size, font = brand_font,
               spacing = label_spc, halign = "center", valign = "center");
  }

  // standoff posts
  for (hx = hole_x, hy = hole_y)
    translate([board_x0 + hx, board_y0 + hy, 0])
      difference() {
        cylinder(d = post_od, h = floor_t + standoff_h);
        translate([0, 0, floor_t]) cylinder(d = screw_d, h = standoff_h + 1);
      }
}

module lid() {
  lw = ch_w - 0.4;
  ll = outer_l - wall - 0.3;
  difference() {
    cube([lw, ll, lid_t]);
    // thumb grip ridges at the entry end
    for (i = [0:2])
      translate([lw/2 - 12, 3 + i*2.5, lid_t - 0.4])
        cube([24, 1.2, 0.5]);
    if (icsp_window)
      translate([board_x0 - (outer_w - lw)/2 + 6, board_y0 + 47 - 0.3, -1])
        cube([22, 12, lid_t + 2]);
    // two line wordmark, centered between the grip ridges and the far edge
    ridge_top = 3 + 2*2.5 + 1.2;
    cy = (ridge_top + ll)/2;
    // Ionosphere, centered: defines the block and its left edge
    translate([lw/2 + 10.3, cy, lid_t - lid_text_dep])
      rotate([0, 0, -90])
        linear_extrude(lid_text_dep + 0.01)
          text(lid_line1, size = lid_text_size, font = brand_font,
               spacing = lid_text_spc, halign = "center", valign = "center");
    // Labs, left-aligned to the brand's left edge
    translate([lw/2 + 0.8, cy + lid_sub_align, lid_t - lid_text_dep])
      rotate([0, 0, -90])
        linear_extrude(lid_text_dep + 0.01)
          text(lid_line2, size = lid_text_size, font = brand_font,
               spacing = lid_text_spc, halign = "left", valign = "center");
    // Dual QRNG, centered beneath
    translate([lw/2 - 11.2, cy, lid_t - lid_text_dep])
      rotate([0, 0, -90])
        linear_extrude(lid_text_dep + 0.01)
          text(lid_line3, size = lid_sub_size, font = brand_font,
               spacing = lid_text_spc, halign = "center", valign = "center");
  }
}

if (part == "body") body();
if (part == "lid") lid();
if (part == "all") {
  body();
  color("white", 0.4)
    translate([(outer_w - (ch_w - 0.4))/2, 0, cav_top + lid_clr/2])
      lid();
  color("green", 0.6)
    translate([board_x0, board_y0, floor_t + standoff_h])
      cube([pcb_w, pcb_l, pcb_t]);
}

echo(str("Slim rev2 outer: ", outer_w, " x ", outer_l, " x ", outer_h, " mm"));
