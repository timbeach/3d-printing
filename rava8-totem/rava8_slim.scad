// RAVA8 slim enclosure
// Board lies flat, component side up, micro USB facing out the end wall
// through a snug port opening. Sliding lid in side grooves, no supports.
// Outer size roughly 42 x 65 x 15 mm.
//
// The board drops onto four M3 posts before the lid slides on. Note: a
// permanently soldered ICSP header does not fit under the lid (pins stand
// ~8 mm proud). Program boards before casing (press fit / tilt trick), trim
// the header pins, or set icsp_window = true for a lid cutout.
//
// Parts: -D 'part="body"' | -D 'part="lid"' | "all" for preview.
// Print: body bottom down, lid flat. Lid in clear or white PLA if you want
// light through the top later.

part = "all"; // "body" | "lid" | "all"

/* ---- Board facts (from rng_rava.brd, do not change) ---- */
pcb_w  = 37.02;
pcb_l  = 59.92;             // board runs along the case length
pcb_t  = 1.6;
hole_x = [3.865, 33.19];    // from board lower left, component side up
hole_y = [2.545, 57.37];
usb_cx = 22.99;             // USB center from board left edge, this orientation
usb_h  = 2.5;               // receptacle height above board top

/* ---- Tunables ---- */
wall       = 2.0;
floor_t    = 2.0;
clr        = 0.5;   // board clearance each side
standoff_h = 4;     // room for solder tails under the board
comp_clr   = 4;     // room above the board surface (covers USB and crystal)
lid_t      = 1.6;
lid_clr    = 0.4;
groove     = 1.5;   // groove depth into each side wall
lid_lip    = 1.5;   // material above the lid channel
post_od    = 7;
screw_d    = 2.7;
port_w     = 10;    // port hole for the micro USB metal shell
port_h     = 4.5;
recess_w   = 16;    // outside recess so the plug overmold seats close
recess_h   = 9;
recess_keep= 1.2;   // wall thickness left inside the recess
icsp_window = false; // true cuts a lid opening over the ICSP header
label      = "timothyb.org/rava8";
label2     = "ionospherelabs.com";  // left flank, mirror-corrected
label_size = 4.2;
label_dep  = 0.5;
lid_line1  = "Ionosphere";
lid_line2  = "Labs";
lid_text_size = 7;
lid_text_dep  = 0.5;

/* ---- Derived ---- */
inner_w = pcb_w + 2*clr;
outer_w = inner_w + 2*wall;
inner_l = pcb_l + 2*clr;
outer_l = inner_l + 2*wall;
cav_top = floor_t + standoff_h + pcb_t + comp_clr;  // lid channel bottom
ch_t    = lid_t + lid_clr;
outer_h = cav_top + ch_t + lid_lip;
ch_w    = inner_w + 2*groove;
board_x0 = wall + clr;
board_y0 = wall + clr;
board_top = floor_t + standoff_h + pcb_t;
port_cx = board_x0 + usb_cx;
port_cz = board_top + usb_h/2;

$fn = 48;

module body() {
  difference() {
    cube([outer_w, outer_l, outer_h]);

    // cavity
    translate([wall, wall, floor_t])
      cube([inner_w, inner_l, outer_h]);

    // lid channel: grooves into both side walls, full length to the far wall
    translate([(outer_w - ch_w)/2, -0.1, cav_top])
      cube([ch_w, outer_l - wall + 0.1, ch_t]);

    // lid entry: the near end wall is open from the channel up
    translate([(outer_w - ch_w)/2, -0.1, cav_top])
      cube([ch_w, wall + 0.2, outer_h]);

    // USB port hole through the far end wall
    translate([port_cx - port_w/2, outer_l - wall - 0.1, port_cz - port_h/2])
      cube([port_w, wall + 0.2, port_h]);

    // outside recess so the plug body seats close to the receptacle
    translate([port_cx - recess_w/2, outer_l - wall + recess_keep, port_cz - recess_h/2])
      cube([recess_w, wall, recess_h]);

    // right side wall label, reads from the right
    translate([outer_w - label_dep, 5.3, outer_h/2])
      rotate([90, 0, 90])
        linear_extrude(label_dep + 0.01)
          text(label, size = label_size, font = "Liberation Sans:style=Bold",
               halign = "left", valign = "center");

    // left side wall label, reads from the left (mirror-corrected transform)
    translate([label_dep, outer_l - 5.3, outer_h/2])
      rotate([90, 0, -90])
        linear_extrude(label_dep + 0.01)
          text(label2, size = label_size, font = "Liberation Sans:style=Bold",
               halign = "left", valign = "center");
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
      // over the ICSP header region (near the USB end, left half)
      translate([(outer_w - ch_w)/2*0 + board_x0 - (outer_w - lw)/2 + 6, board_y0 + 47 - 0.3, -1])
        cube([22, 12, lid_t + 2]);
    // two line wordmark, engraved in the lid top, reading along the length
    for (line = [[lid_line1, lw/2 + 5.5], [lid_line2, lw/2 - 5.5]])
      translate([line[1], ll/2 + 3, lid_t - lid_text_dep])
        rotate([0, 0, -90])
          linear_extrude(lid_text_dep + 0.01)
            text(line[0], size = lid_text_size,
                 font = "Liberation Sans:style=Bold",
                 halign = "center", valign = "center");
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

echo(str("Slim outer: ", outer_w, " x ", outer_l, " x ", outer_h, " mm"));
