// Shared snowflake geometry, included by snowflake.scad and medallion.scad.
// The including file declares: arm_l, arm_w, arm_taper, n_branch, branch_pos,
// branch_ang, branch_frac, branch_w, hub_style, hub_r, tip_style.
// include is textual, so those variables are visible here.

tip_w = max(arm_w * arm_taper, 1.6);
// decoration scale for tip ornaments; includers may set deco_s (minis)
_ds = is_undef(deco_s) ? 1 : deco_s;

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
            polygon([[0, -4 * _ds], [2.5 * _ds, 0], [0, 4 * _ds], [-2.5 * _ds, 0]]);
    else if (tip_style == 2)
        translate([0, arm_l])
            circle(r = 3.5 * _ds, $fn = 6);
}
