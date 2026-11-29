const std = @import("std");

const pi: f64 = std.math.pi;
const tau: f64 = 2.0 * pi;

const asteroid_count = 42;

const Complex = struct {
    re: f64,
    im: f64,

    pub fn exp(z: Complex) Complex {
        const magnitude = @exp(z.re);

        // Native trig avoids the observed false unit-circle result.
        return .{
            .re = magnitude * @cos(z.im),
            .im = magnitude * @sin(z.im),
        };
    }

    pub fn logRadius(self: Complex) f64 {
        return 0.5 * @log(
            self.re * self.re + self.im * self.im,
        );
    }

    pub fn phase(theta: f64) Complex {
        return exp(.{
            .re = 0.0,
            .im = theta,
        });
    }
};

const Vec3 = struct {
    x: f64 = 0,
    y: f64 = 0,
    z: f64 = 0,

    pub fn magnitude(self: Vec3) f64 {
        return @sqrt(
            self.x * self.x +
                self.y * self.y +
                self.z * self.z,
        );
    }
};

const GodotIgnore = struct {
    ignore: bool = false,
    residual: ?f64 = null,
    error_value: ?f64 = null,
    invalid_count: usize = 0,
};

const Arc = struct {
    phase: f64 = 0,
    hemisphere: u1 = 0, // azimuthal half-turn bit, not geographic N/S
    runtime: usize = 0, // arc bin, independent of actual worker thread
    residual: f64 = 0,
};

const State = struct {
    position: Vec3 = .{},
    velocity: Vec3 = .{},
    arc: Arc = .{},
    godot: GodotIgnore = .{},
};

const Asteroid = struct {
    id: usize,
    a: f64,
    e: f64,
    inclination: f64,
    node: f64,
    perihelion: f64,
    anomaly: f64,
    epoch: f64,

    pub fn position(self: Asteroid, jd: f64) !Vec3 {
        if (!std.math.isFinite(jd) or
            !std.math.isFinite(self.epoch) or
            !std.math.isFinite(self.a) or
            !std.math.isFinite(self.e) or
            !std.math.isFinite(self.inclination) or
            !std.math.isFinite(self.node) or
            !std.math.isFinite(self.perihelion) or
            !std.math.isFinite(self.anomaly) or
            self.a <= 0 or
            self.e < 0 or
            self.e >= 1)
        {
            return error.InvalidOrbit;
        }

        const n = 0.01720209895 *
            @exp(-1.5 * @log(self.a));

        const raw_m = self.anomaly +
            n * (jd - self.epoch);

        if (!std.math.isFinite(raw_m))
            return error.InvalidOrbit;

        const m = @mod(raw_m + pi, tau) - pi;

        var eccentric = m;
        var converged = false;

        for (0..100) |_| {
            const q = Complex.phase(eccentric);

            const denominator =
                1.0 - self.e * q.re;

            if (@abs(denominator) < 1e-15)
                return error.SingularOrbit;

            const delta =
                (eccentric - self.e * q.im - m) /
                denominator;

            eccentric -= delta;

            if (!std.math.isFinite(eccentric))
                return error.InvalidOrbit;

            if (@abs(delta) < 1e-12) {
                converged = true;
                break;
            }
        }

        if (!converged)
            return error.OrbitNotConverged;

        const q = Complex.phase(eccentric);

        const xp = self.a * (q.re - self.e);

        const yp = self.a *
            @exp(0.5 * @log(1.0 - self.e * self.e)) *
            q.im;

        const w = Complex.phase(self.perihelion);
        const o = Complex.phase(self.node);
        const i = Complex.phase(self.inclination);

        const u = xp * w.re - yp * w.im;
        const v = xp * w.im + yp * w.re;

        return .{
            .x = u * o.re - v * i.re * o.im,
            .y = u * o.im + v * i.re * o.re,
            .z = v * i.im,
        };
    }

    pub fn velocity(self: Asteroid, jd: f64) !Vec3 {
        const dt = 0.001;

        const p1 = try self.position(jd - dt);
        const p2 = try self.position(jd + dt);

        return .{
            .x = (p2.x - p1.x) / (2.0 * dt),
            .y = (p2.y - p1.y) / (2.0 * dt),
            .z = (p2.z - p1.z) / (2.0 * dt),
        };
    }
};

pub fn normalizePi(theta: f64, runtimes: usize) !Arc {
    if (runtimes < 6 or runtimes > 8)
        return error.InvalidRuntimeCount;

    if (!std.math.isFinite(theta))
        return error.InvalidAngle;

    const full = @mod(theta, tau);
    const phase = @mod(full, pi);

    const n: f64 = @floatFromInt(runtimes);
    const width = pi / n;

    const runtime = @min(
        @as(usize, @intFromFloat(phase / width)),
        runtimes - 1,
    );

    const start = @as(f64, @floatFromInt(runtime)) *
        width;

    return .{
        .phase = phase,
        .hemisphere = if (full >= pi) 1 else 0,
        .runtime = runtime,
        .residual = phase - start,
    };
}

fn calculate(
    asteroid: Asteroid,
    jd: f64,
    runtimes: usize,
    tolerance: f64,
) State {
    var state: State = .{};

    state.position = asteroid.position(jd) catch {
        state.godot.ignore = true;
        state.godot.invalid_count += 1;
        return state;
    };

    state.velocity = asteroid.velocity(jd) catch {
        state.godot.ignore = true;
        state.godot.invalid_count += 1;
        return state;
    };

    const p = state.position;

    if (p.x == 0 and p.y == 0) {
        state.godot.ignore = true;
        state.godot.invalid_count += 1;
        return state;
    }

    const angle = std.math.atan2(p.y, p.x);

    state.arc = normalizePi(angle, runtimes) catch {
        state.godot.ignore = true;
        state.godot.invalid_count += 1;
        return state;
    };

    const reconstructed = state.arc.phase +
        @as(f64, @floatFromInt(state.arc.hemisphere)) *
        pi;

    const angular_error = @abs(
        @mod(reconstructed - angle + pi, tau) - pi,
    );

    const q = Complex.phase(reconstructed);

    const unit_error = @abs(q.logRadius());

    // Preserve numerical errors independently of Godot.
    // Ignore is runtime metadata, not a compiler directive.
    state.godot.residual = state.arc.residual;
    state.godot.error_value = angular_error + unit_error;

    if (!std.math.isFinite(state.godot.error_value.?) or
        state.godot.error_value.? > tolerance)
    {
        state.godot.ignore = true;
        state.godot.invalid_count += 1;
    }

    return state;
}

fn worker(
    asteroids: []const Asteroid,
    results: []State,
    jd: f64,
    runtimes: usize,
    tolerance: f64,
) void {
    for (asteroids, results) |asteroid, *result| {
        result.* = calculate(
            asteroid,
            jd,
            runtimes,
            tolerance,
        );
    }
}

pub fn parallelCalculate(
    asteroids: []const Asteroid,
    results: []State,
    jd: f64,
    runtimes: usize,
    tolerance: f64,
) !void {
    if (runtimes < 6 or runtimes > 8)
        return error.InvalidRuntimeCount;

    if (asteroids.len != results.len)
        return error.InvalidLength;

    if (!std.math.isFinite(tolerance) or tolerance < 0)
        return error.InvalidTolerance;

    if (asteroids.len == 0) return;

    const workers = @min(runtimes, asteroids.len);

    var threads: [8]std.Thread = undefined;
    var started: usize = 0;

    defer {
        for (threads[0..started]) |thread|
            thread.join();
    }

    for (0..workers) |k| {
        const start = k * asteroids.len / workers;
        const end = (k + 1) * asteroids.len / workers;

        threads[k] = try std.Thread.spawn(
            .{},
            worker,
            .{
                asteroids[start..end],
                results[start..end],
                jd,
                runtimes,
                tolerance,
            },
        );

        started += 1;
    }
}

fn distance(a: Vec3, b: Vec3) f64 {
    return (Vec3{
        .x = a.x - b.x,
        .y = a.y - b.y,
        .z = a.z - b.z,
    }).magnitude();
}

pub fn distanceMatrix(
    states: *const [asteroid_count]State,
    matrix: *[asteroid_count][asteroid_count]f64,
) void {
    for (0..asteroid_count) |i| {
        for (i..asteroid_count) |j| {
            const d = if (states[i].godot.ignore or
                states[j].godot.ignore)
                std.math.nan(f64)
            else
                distance(
                    states[i].position,
                    states[j].position,
                );

            matrix[i][j] = d;
            matrix[j][i] = d;
        }
    }
}

fn printGodotState(id: usize, state: State) void {
    if (state.godot.ignore) {
        std.debug.print(
            "{{\"id\":{d},\"ignore\":true," ++
                "\"invalid_count\":{d}}}\n",
            .{ id, state.godot.invalid_count },
        );
        return;
    }

    std.debug.print(
        "{{\"id\":{d},\"runtime\":{d}," ++
            "\"hemisphere\":{d}," ++
            "\"phase\":{d:.12}," ++
            "\"residual\":{d:.12}," ++
            "\"error\":{d:.12}," ++
            "\"ignore\":false," ++
            "\"position\":[{d:.12},{d:.12},{d:.12}]," ++
            "\"velocity\":[{d:.12},{d:.12},{d:.12}]}}\n",
        .{
            id,
            state.arc.runtime,
            state.arc.hemisphere,
            state.arc.phase,
            state.godot.residual.?,
            state.godot.error_value.?,
            state.position.x,
            state.position.y,
            state.position.z,
            state.velocity.x,
            state.velocity.y,
            state.velocity.z,
        },
    );
}

pub fn main() !void {
    const jd: f64 = 2461373.5;
    const tolerance: f64 = 1e-10;

    var asteroids: [asteroid_count]Asteroid = undefined;
    var states: [asteroid_count]State = undefined;

    var matrix:
        [asteroid_count][asteroid_count]f64 = undefined;

    // Synthetic demonstration data.
    // Replace with verified NASA JPL orbital elements.
    for (&asteroids, 0..) |*asteroid, i| {
        const k: f64 = @floatFromInt(i);

        asteroid.* = .{
            .id = i + 1,
            .a = 2.1 + k * 0.025,
            .e = 0.05 + k * 0.003,
            .inclination = k * 0.01,
            .node = @mod(k * pi / 7.0, tau),
            .perihelion = @mod(k * pi / 6.0, tau),
            .anomaly = k * tau / 42.0,
            .epoch = 2457400.5,
        };
    }

    for (6..9) |runtimes| {
        try parallelCalculate(
            &asteroids,
            &states,
            jd,
            runtimes,
            tolerance,
        );

        distanceMatrix(&states, &matrix);

        var counts: [8]usize = @splat(0);
        var ignored: usize = 0;
        var residual_sum: f64 = 0;
        var error_sum: f64 = 0;

        for (asteroids, states) |asteroid, state| {
            if (state.godot.ignore) {
                ignored += 1;
            } else {
                counts[state.arc.runtime] += 1;
            }

            if (state.godot.residual) |v| { if (std.math.isFinite(v)) residual_sum += v; }
            if (state.godot.error_value) |v| { if (std.math.isFinite(v)) error_sum += v; }

            printGodotState(asteroid.id, state);
        }

        std.debug.print(
            "{{\"runtimes\":{d},\"total\":42," ++
                "\"ignored\":{d}," ++
                "\"residual_sum\":{d:.12}," ++
                "\"error_sum\":{d:.12}}}\n",
            .{
                runtimes,
                ignored,
                residual_sum,
                error_sum,
            },
        );

        for (counts[0..runtimes], 0..) |count, i| {
            std.debug.print(
                "{{\"runtime\":{d},\"count\":{d}}}\n",
                .{ i, count },
            );
        }
    }
}

test "complex exponential preserves unit radius" {
    const q = Complex.phase(pi / 7.0);

    try std.testing.expectApproxEqAbs(
        @as(f64, 0.0),
        q.logRadius(),
        1e-10,
    );
}

test "pi normalization preserves opposite arcs" {
    for (6..9) |runtimes| {
        const a = try normalizePi(0.4, runtimes);
        const b = try normalizePi(0.4 + pi, runtimes);

        try std.testing.expectEqual(a.runtime, b.runtime);

        try std.testing.expect(
            a.hemisphere != b.hemisphere,
        );

        try std.testing.expectApproxEqAbs(
            a.residual,
            b.residual,
            1e-12,
        );
    }
}

// Standalone Zig implementation.
// Godot-compatible JSON records, not a GDExtension binding.
// Checked variant: native trig and explicit unknown residuals.

test "phase checks actual real and imaginary values, not only modulus" {
    for ([_]f64{0.0, pi/7.0, -pi/2.0, pi, 2.0*pi+0.4}) |a| {
        const q = Complex.phase(a);
        std.debug.print("phase {d} -> ({d},{d}), sin={d}\n", .{a,q.re,q.im,@sin(a)});
        try std.testing.expectApproxEqAbs(@cos(a),q.re,1e-10);
        try std.testing.expectApproxEqAbs(@sin(a),q.im,1e-10);
    }
}
test "circular orbit has nonzero velocity and changes with time" {
    const body=Asteroid{.id=1,.a=2.8,.e=0,.inclination=0,.node=0,.perihelion=0,.anomaly=0,.epoch=2457400.5};
    const a=try body.position(body.epoch);
    const b=try body.position(body.epoch+100);
    const v=try body.velocity(body.epoch+100);
    std.debug.print("position delta {d} velocity magnitude {d}\n",.{distance(a,b),v.magnitude()});
    try std.testing.expect(distance(a,b)>0.01);
    try std.testing.expect(v.magnitude()>0.001);
}


test "invalid orbit leaves residual unknown" {
    const body=Asteroid{.id=1,.a=0,.e=0,.inclination=0,.node=0,.perihelion=0,.anomaly=0,.epoch=2457400.5};
    const state=calculate(body,2461373.5,7,1e-10);
    try std.testing.expect(state.godot.ignore);
    try std.testing.expect(state.godot.residual==null);
    try std.testing.expect(state.godot.error_value==null);
}
