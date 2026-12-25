// One body at a time, in assembly position, for viewer/export.py
include <../lipotester_housing.scad>
part = "none";
body = "base";
i = 0;
if (body == "base") base();
if (body == "lid") lid();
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
if (body == "buttons") hw_buttons();
if (body == "board_part") { p = board_parts[i]; echo(name = p[0]); on_pcb(p[1], p[2], p[3], p[4], p[5]); }
