// Drill guide blocks: 5/8", 1/2", 5/16". Bore axis vertical; run the bit through once to clean the bore.
$fn = 96;
module guide(d, lab) {
  difference() {
    cube([40, 40, 50]);
    translate([20, 20, -1]) cylinder(d = d + 0.3, h = 52);
    for (p = [[20, 0], [20, 40], [0, 20], [40, 20]]) translate([p[0], p[1], -1]) rotate([0, 0, 45]) translate([-2, -2, 0]) cube([4, 4, 52]);
    translate([20, 31, 49.2]) linear_extrude(1) text(lab, size = 5, halign = "center", valign = "center");
  }
}
guide(15.875, "5/8"); translate([48, 0, 0]) guide(12.7, "1/2"); translate([96, 0, 0]) guide(7.94, "5/16");
