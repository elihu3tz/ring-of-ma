const std = @import("std");
const Projection = struct { x: f64, y: f64, phase: ?f64, flag: u16 };
fn project(r: f64, theta: f64, base: f64) Projection {
    const k = base / 100.0;
    if (r <= 2.8) return .{ .x = 85.0*r/2.8*k, .y = 0, .phase = null, .flag = 0 };
    const d = 15.0*(1.0-2.8/r);
    const p = 1.5*theta;
    return .{ .x = (85.0+d*@cos(p))*k, .y = d*@sin(p)*k, .phase = p, .flag = 0x8000 };
}
test "sparse anchors rebase without identity loss" {
    const au = [_]f64{0.39,0.72,1.0,1.52,2.8,5.2,9.58,19.2,30.05,39.24};
    const bases = [_]f64{20,100,500};
    const theta = std.math.pi * 9810.429 / 14000.0;
    for (au) |r| {
        const a = project(r,theta,100);
        for (bases) |b| {
            const p = project(r,theta,b);
            try std.testing.expectApproxEqAbs(a.x,p.x*100/b,1e-10);
            try std.testing.expectApproxEqAbs(a.y,p.y*100/b,1e-10);
            try std.testing.expectEqual(a.flag,p.flag);
            try std.testing.expectEqual(a.phase,p.phase);
        }
    }
    try std.testing.expect(project(2.8,theta,100).phase == null);
    try std.testing.expect(project(2.800000001,theta,100).phase != null);
}
