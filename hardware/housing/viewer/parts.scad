// One body at a time, in assembly position, for viewer/export.py
include <../lipotester_housing.scad>
part = "none";
body = "base";
i = 0;
if (body == "base") base();
if (body == "frame") frame();
if (body == "panel") panel();
if (body == "labels") labels(0.65);
if (body == "qs_front") qs_front();
if (body == "qs_rear") qs_rear();
if (body == "bars") bars_in_place();
if (body == "qs8") hw_qs8();
if (body == "fuse") hw_fuse();
if (body == "sheet") hw_sheet();
if (body == "resistors") hw_resistors();
if (body == "to220") hw_to220();
if (body == "board") hw_board();
if (body == "oled") hw_oled();
if (body == "picture") at_board(oled_c.x, oled_c.y) translate([0, 0, z_lid]) cbox([26.86, 26.86, 0.05]);
if (body == "buttons") hw_buttons();
if (body == "board_part") on_pcb(board_parts[i]);
