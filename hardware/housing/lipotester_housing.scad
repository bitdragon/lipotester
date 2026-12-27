// LipoTester housing for the 160 x 100 mm stripboard build.
// Units: mm. Origin: inner floor corner, front left. +x right, +y back, +z up.
// Board positions use the design check's drawing: x from the left edge,
// yd from the BACK edge. at_board(x, yd) converts them.
//
//   openscad -D 'part="base"' -o base.stl lipotester_housing.scad

include <board_parts.scad>

part = "assembly"; // assembly, base, frame, qs8_front, qs8_rear, oled_bar;
                   // 2D: panel_text; fit check: a_* and hw_*
explode = 0;       // assembly only: lifts frame and panel
show_hardware = true;

/* [Measure these when the parts arrive] */
// QS8-S male. Published by one shop as "approximately"; shape not confirmed.
qs_len     = 24.5;
qs_span    = 27.5;  // across both contacts
qs_w_front = 11.5;  // narrow part, faces the pack
qs_w_rear  = 13.5;  // wide part; ASSUMED to be at the solder end
qs_rear_len = 7;    // ASSUMED length of the wide part
// Waveshare 14747: outline is published, the rest is assumed.
oled_w = 44.5;  oled_h = 37;
oled_stack = 3.2;             // glass front to PCB back
// Fuse block with fuse, no cover: room for an Eaton BMM603-1SQ or a Littelfuse L60030M1PQ.
// Upper bounds from both data sheets, whose dimensions I could only read without labels.
fuse_l = 95;  fuse_w = 21;  fuse_h = 41;
// Panel push buttons, not chosen yet
btn_d = 12.2;  btn_nut = 16;  btn_depth = 18;
// Top of the stripboard to centre of the ESP32's USB sockets
usb_h = 14.2;

/* [Board and load plate] */
pcb = [160, 100, 1.6];
pcb_clear = 1;        // all round
pcb_top_room = 24;    // component side to panel
pcb_pins = 3;         // solder side
air = 6;              // solder side to top of fuse
plate = [148, 44, 2]; // aluminium
plate_pos = [6, 4];   // x, yd of its back left corner
plate_lift = 6;

/* [Printing] */
wall = 2.4;  floor_t = 3;
panel_t = 3;          // clear acrylic or polycarbonate sheet, not printed
gap = 0.3;            // between printed parts
pilot = 2.6;          // M3 screwed straight into plastic
insert_d = 4.0;  insert_l = 6.3;  // M3 heat-set insert, 5.7 mm long
$fn = 48;

// ---- derived ----
in_x = pcb.x + 2*pcb_clear;
in_y = pcb.y + 2*pcb_clear;
pad_h = 3;                                      // under the fuse block
z_fuse_top = pad_h + fuse_h;
z_pcb = z_fuse_top + air + pcb_pins;            // solder face
z_lid = z_pcb + pcb.z + pcb_top_room;           // underside of the panel
z_split = z_fuse_top + air - 10.5;              // lugs end below the pins
out = [in_x + 2*wall, in_y + 2*wall, floor_t + z_lid + panel_t];
echo(outer = out, split = z_split, base_h = z_split + floor_t, frame_h = z_lid - z_split);
assert(max(out.x, out.y) <= 176, "too large for the 180 mm bed of the MINI");

// Six screws hold the frame on the base: [x, y, rotation]. The lug grows towards local +y.
lug_yd = 38;
lugs = [[30, 0, 0], [135, 0, 0], [30, in_y, 180], [105, in_y, 180],
        [0, in_y - lug_yd, -90], [in_x, in_y - lug_yd, 90]];

board_screws = [[16, 3], [129.5, 3], [4, 97], [69, 97], [156, 97]]; // x, yd
oled_c = [83, 58];
buttons = [[18, 77, "PACK -"], [44, 77, "PACK +"], [124, 77, "TEST"]];
usb_x = 144;          // centre of the ESP32 board
cable_slots = [[14, 5.5], [25, 4.5]]; // yd, width: balance lead, probe

qs_yd = 78;  qs_z = 18.5;             // centre of the QS8
qs_lip = 4;                           // solid depth in front of the shoulder
qs_plate = 4;                         // rear plate
qs_half = 20;                         // half width of the holder
qs_slot = 15.5;                       // half width of the wall slot
qs_body = qs_lip + qs_rear_len;
fuse_x = 45;

function by(yd) = in_y - pcb_clear - yd;
module at_board(x, yd) translate([x + pcb_clear, by(yd), 0]) children();
module at_qs() translate([0, by(qs_yd), 0]) children();

module rbox(size, r) linear_extrude(size.z)
    translate([r, r]) offset(r) square([size.x - 2*r, size.y - 2*r]);
module shell(z0, z1) translate([0, 0, z0]) difference() {
    translate([-wall, -wall, 0]) rbox([out.x, out.y, z1 - z0], 4);
    translate([0, 0, -1]) rbox([in_x, in_y, z1 - z0 + 2], 1.6);
}
module cbox(size) translate([-size.x/2, -size.y/2, 0]) cube(size);

// ---- base ----
module lug() translate([-5, 0, 0]) rotate([90, 0, 90]) linear_extrude(10)
    polygon([[-0.5, z_split - 12], [0, z_split - 12], [7.3, z_split - 4.7],
             [7.3, z_split + 10], [gap, z_split + 10], [gap, z_split], [-0.5, z_split]]);

module qs_channel() at_qs() {
    x1 = qs_body + qs_plate + gap;   // the ribs start here
    for (s = [-1, 1]) scale([1, s, 1]) {
        translate([-0.5, qs_half + gap, -0.5]) cube([x1 + 4.5, 3, z_split + 0.5]);
        // Rib with gusset: takes the push force down into the floor.
        translate([0, qs_half + gap + 3, 0]) rotate([90, 0, 0]) linear_extrude(8.3)
            polygon([[x1, -0.5], [x1 + 18, -0.5], [x1 + 6, z_split], [x1, z_split]]);
    }
}
module vent(l) translate([-1.2, -5, 0]) cube([2.4, 10, l]);

module base() difference() {
    union() {
        translate([-wall, -wall, -floor_t]) rbox([out.x, out.y, floor_t], 4);
        shell(-0.01, z_split);
        for (l = lugs) translate([l[0], l[1], 0]) rotate(l[2]) lug();
        for (x = [4, plate.x - 4], y = [4, plate.y - 4])
            at_board(plate_pos.x + x, plate_pos.y + y) cylinder(d = 8, h = plate_lift);
        // Fuse pad with a fence. No holes: drill through the block's own.
        at_board(fuse_x + fuse_l/2, qs_yd) difference() {
            cbox([fuse_l + 5, fuse_w + 5, pad_h + 2]);
            translate([0, 0, pad_h]) cbox([fuse_l + 1, fuse_w + 1, 5]);
        }
        qs_channel();
    }
    for (l = lugs) translate([l[0], l[1], z_split + 5.5]) rotate(l[2])
        rotate([-90, 0, 0]) cylinder(d = insert_d, h = gap + insert_l);
    for (x = [4, plate.x - 4], y = [4, plate.y - 4])
        at_board(plate_pos.x + x, plate_pos.y + y) translate([0, 0, -1.5])
            cylinder(d = pilot, h = 20);
    // The QS8 holder drops in from above.
    at_qs() translate([-wall - 1, -qs_slot, 0]) cube([wall + 1.01, 2*qs_slot, 100]);
    at_qs() for (s = [-1, 1]) translate([qs_body + qs_plate + gap + 3, s*(qs_half - 1), z_split - 10])
        cylinder(d = pilot, h = 20);
    for (x = [14 : 7 : 150]) translate([x, in_y, 8]) vent(16);
    for (x = [45 : 7 : 157]) if (abs(x - 135) > 7) translate([x, 0, 20]) vent(12);
}

// ---- QS8 holder: front carries pull, rear plate carries push ----
module qs_front() at_qs() difference() {
    union() {
        translate([gap/2, -qs_half, 0]) cube([qs_body - gap/2, 2*qs_half, z_split - gap]);
        translate([-wall, -qs_slot + gap, 0]) cube([wall + 1, 2*(qs_slot - gap), z_split - gap]);
    }
    translate([-wall - 1, 0, qs_z]) rotate([90, 0, 90])
        translate([0, -(qs_w_front + 0.4)/2, 0]) cbox_y([qs_span + 0.4, qs_w_front + 0.4, 50]);
    translate([qs_lip, 0, qs_z]) rotate([90, 0, 90])
        translate([0, -(qs_w_rear + 0.3)/2, 0]) cbox_y([qs_span + 0.4, qs_w_rear + 0.3, 50]);
}
module cbox_y(size) translate([-size.x/2, 0, 0]) cube(size);

module qs_rear() at_qs() difference() {
    translate([qs_body + gap/2, -qs_half, 0]) cube([qs_plate - gap/2, 2*qs_half, z_split - gap]);
    // Open at the top, so it also fits over leads that are already soldered.
    translate([0, -(qs_span/2 - 2.5), qs_z - 5]) cube([50, qs_span - 5, 100]);
}

// ---- frame: printed ring that carries the stripboard and the panel ----
module frame() difference() {
    union() {
        shell(z_split, z_lid);
        // Seat for the panel, tapered so that it prints without supports
        intersection() {
            translate([-wall, -wall, z_lid - 3]) rbox([out.x, out.y, 3], 4);
            difference() {
                translate([-1, -1, z_lid - 2.6]) cube([in_x + 2, in_y + 2, 2.6]);
                hull() {
                    translate([0, 0, z_lid - 2.61]) rbox([in_x, in_y, 0.01], 1.6);
                    translate([2.6, 2.6, z_lid]) rbox([in_x - 5.2, in_y - 5.2, 0.01], 1.6);
                }
            }
        }
        // Columns: board screws from below, panel screws from above. A web ties each to its wall.
        for (p = board_screws) at_board(p[0], p[1]) translate([0, 0, z_pcb + pcb.z]) {
            cylinder(d = 6.4, h = pcb_top_room);
            translate([-1.5, p[1] < 50 ? 0 : -4.5, 0]) cube([3, 4.5, pcb_top_room]);
        }
    }
    for (p = board_screws) at_board(p[0], p[1]) {
        translate([0, 0, z_pcb]) cylinder(d = pilot, h = 14);
        translate([0, 0, z_lid - 10]) cylinder(d = pilot, h = 11);
    }
    for (l = lugs) translate([l[0], l[1], z_split + 5.5]) rotate(l[2])
        translate([0, 1, 0]) rotate([90, 0, 0]) cylinder(d = 3.4, h = 10);
    // Both USB sockets, wide enough for the plug bodies
    at_board(usb_x, 0) translate([0, 5, z_pcb + pcb.z + usb_h - 4.75]) cbox([27, 20, 9.5]);
    // Open towards the split, so plugs never have to pass through
    for (c = cable_slots) at_board(0, c[0]) translate([-10, -c[1]/2, z_split - 1])
        cube([12, c[1], z_pcb + pcb.z + 7 - z_split + 1]);
}

// ---- clear panel: cut from sheet, carries display and buttons ----
oled_post = [oled_w/2 + 5.2, oled_h/2 - 3];
module at_board2(x, yd) translate([x + pcb_clear, by(yd)]) children();
panel_r = 4;
panel_holes = concat(     // x, yd, diameter
    [for (p = board_screws) [p[0], p[1], 3.4]],
    [for (x = [-1, 1], y = [-1, 1]) [oled_c.x + x*oled_post.x, oled_c.y + y*oled_post.y, 3.4]],
    [for (b = buttons) [b[0], b[1], btn_d]]);
module panel_2d() difference() {
    translate([-wall + panel_r, -wall + panel_r]) offset(panel_r) square([out.x - 2*panel_r, out.y - 2*panel_r]);
    for (h = panel_holes) at_board2(h[0], h[1]) circle(d = h[2]);
}
module labels_2d() for (b = buttons) at_board2(b[0], b[1] + 14)
    text(b[2], size = 4, font = "DejaVu Sans:style=Bold", halign = "center", valign = "center");
module panel() translate([0, 0, z_lid]) linear_extrude(panel_t) panel_2d();
module labels(h) translate([0, 0, z_lid + panel_t - 0.6]) linear_extrude(h) labels_2d();

// Holds one long edge of the display against the panel; two needed.
module oled_bar() difference() {
    top = 3 + 8;                          // the panel's underside
    edge_x = oled_w/2 + 0.3;
    edge_y = oled_h/2 + 0.3 - oled_post.y;
    union() {
        cbox([2*oled_post.x + 6.4, 6.4, 3]);
        for (s = [-1, 1]) scale([s, 1, 1]) {
            translate([oled_post.x, 0, 0]) cylinder(d = 6.4, h = top);
            translate([edge_x, -3.2, 0]) cube([oled_post.x - edge_x, 6.4, top - 0.4]);
            translate([oled_w/2 - 3, 0, 0]) cbox([5, 6, top - oled_stack]);
            // Lip along the edge, only at the ends: the display header is in the middle
            translate([12, 0, 0]) cube([8, edge_y + 1.5, 3]);
            translate([12, edge_y, 0]) cube([8, 1.5, top - 0.4]);
        }
    }
    for (s = [-1, 1]) translate([s*oled_post.x, 0, 1]) cylinder(d = pilot, h = 20);
}

// ---- hardware, for the pictures and the fit check ----
module at_plate() at_board(plate_pos.x, plate_pos.y) translate([0, 0, plate_lift]) children();
module hw_plate() { hw_sheet(); hw_resistors(); hw_to220(); }
module hw_sheet() color("silver") at_plate() translate([0, -plate.y, 0]) cube(plate);
module hw_resistors() color("goldenrod") at_plate()
    for (i = [0:3]) translate([15 + 29.2*i, -plate.y/2 - 1, plate.z]) {
        cbox([28, 28, 14.2]);
        translate([0, 0, 5]) cbox([4, 51, 4]);
    }
module hw_to220() color("dimgray") at_plate()
    for (i = [0:2]) translate([126, -8 - 14*i, plate.z]) cbox([16, 10.5, 4.6]);
module hw_fuse() color("firebrick") at_board(fuse_x + fuse_l/2, qs_yd) translate([0, 0, pad_h])
    cbox([fuse_l, fuse_w, fuse_h]);
module hw_qs8() color("gold") at_qs() translate([qs_body, 0, qs_z]) {
    translate([-qs_rear_len, -qs_span/2, -qs_w_rear/2]) cube([qs_rear_len, qs_span, qs_w_rear]);
    translate([-qs_len, -qs_span/2, -qs_w_front/2]) cube([qs_len, qs_span, qs_w_front]);
}
module on_pcb(p) at_board(p[2], p[5]) translate([0, 0, z_pcb + pcb.z + 0.01 + p[6]])
    cube([p[4] - p[2], p[5] - p[3], p[7] - p[6]]);
module hw_frame() {
    hw_board();
    color("gray") for (p = board_parts) on_pcb(p);
    hw_oled();
    hw_buttons();
}
module hw_board() {
    color("seagreen") difference() {
        at_board(0, pcb.y) translate([0, 0, z_pcb]) cube(pcb);
        for (p = board_screws) at_board(p[0], p[1]) translate([0, 0, z_pcb - 1]) cylinder(d = 3.2, h = 5);
        at_board(wire_slot[0], pcb.y + 1) translate([0, 0, z_pcb - 1])
            cube([wire_slot[2] - wire_slot[0], pcb.y + 1 - wire_slot[1], 5]);
    }
}
module hw_oled() {
    color("navy") at_board(oled_c.x, oled_c.y) translate([0, 0, z_lid - oled_stack])
        cbox([oled_w, oled_h, oled_stack]);
    color("navy") at_board(oled_c.x, oled_c.y) translate([0, 0, z_lid - oled_stack - 6])
        cbox([oled_w - 14, 20, 6]);    // plug on the back of the display
}
module hw_buttons() {
    color("black") for (b = buttons) at_board(b[0], b[1]) {
        translate([0, 0, z_lid - btn_depth]) cylinder(d = btn_d - 0.4, h = btn_depth + panel_t + 3);
        translate([0, 0, z_lid - 3]) cylinder(d = btn_nut, h = 2.9);
    }
}
module bars_in_place() at_board(oled_c.x, oled_c.y) for (s = [-1, 1])
    translate([0, s*oled_post.y, z_lid - 8 - 3]) rotate(s < 0 ? 180 : 0) oled_bar();

// ---- output, in print orientation ----
if (part == "base") translate([wall, wall, floor_t]) base();
else if (part == "frame") translate([wall, out.y - wall, z_lid]) rotate([180, 0, 0]) frame();
else if (part == "panel_text") {   // panel_drawing.py takes the sheet from this echo
    echo(str("PANEL", [out.x, out.y, panel_r, panel_t]));
    for (h = panel_holes) echo(str("PANEL", [h[0] + pcb_clear + wall, by(h[1]) + wall, h[2]]));
    translate([wall, wall]) labels_2d();
}
else if (part == "qs8_front") translate([0, 0, qs_body]) rotate([0, 90, 0]) translate([0, -by(qs_yd), 0]) qs_front();
else if (part == "qs8_rear") translate([0, 0, qs_body + qs_plate]) rotate([0, 90, 0]) translate([0, -by(qs_yd), 0]) qs_rear();
else if (part == "oled_bar") oled_bar();
// fit check, in assembly position
else if (part == "a_base") base();
else if (part == "a_frame") frame();
else if (part == "a_panel") panel();
else if (part == "a_holder") { qs_front(); qs_rear(); }
else if (part == "a_bars") bars_in_place();
else if (part == "hw_base") { hw_plate(); hw_fuse(); }
else if (part == "hw_qs8") hw_qs8();
else if (part == "hw_frame") hw_frame();
else if (part != "none") {
    color("#e8803a") base();
    color("#444") { qs_front(); qs_rear(); }
    if (show_hardware) { hw_plate(); hw_fuse(); hw_qs8(); }
    translate([0, 0, explode]) {
        color("#e8803a") frame();
        color("#444") bars_in_place();
        color("white") labels(0.65);
        color("#bfe3ee", 0.25) panel();
        if (show_hardware) hw_frame();
    }
}
