const std = @import("std");

const State = enum { T, F, U };

const cache_path =
    ".godot/editor/project_metadata.cfg";

fn equal(a: []const u8, b: []const u8) bool {
    return std.mem.eql(u8, a, b);
}

fn finish(code: u8, message: []const u8) noreturn {
    std.fs.File.stdout().writeAll(message) catch {
        std.process.exit(2);
    };
    std.process.exit(code);
}

fn ignored(path: []const u8) State {
    const result = std.process.Child.run(.{
        .allocator = std.heap.page_allocator,
        .argv = &.{
            "git", "check-ignore", "-q", "--", path,
        },
    }) catch return .U;

    return switch (result.term) {
        .Exited => |code| switch (code) {
            0 => .T,
            1 => .F,
            else => .U,
        },
        else => .U,
    };
}

pub fn main() void {
    const args = std.process.argsAlloc(
        std.heap.page_allocator,
    ) catch finish(2, "U: arguments unavailable\n");

    if (args.len != 2) {
        finish(2, "U: required CI status missing\n");
    }

    const status = args[1];

    // Never hide a required CI failure.
    if (equal(status, "failure")) {
        finish(1, "F: required CI failed\n");
    }

    if (!equal(status, "success")) {
        finish(2, "U: required CI not verified\n");
    }

    // Observe optional Godot cache.
    std.fs.cwd().access(cache_path, .{}) catch |err| {
        if (err != error.FileNotFound) {
            finish(2, "U: cache inaccessible\n");
        }

        switch (ignored(cache_path)) {
            .T => finish(
                0,
                "CI=T CACHE=U OPTIONAL=TRUE\n",
            ),
            .F => finish(
                2,
                "U: missing cache not ignored\n",
            ),
            .U => finish(
                2,
                "U: ignore rules unavailable\n",
            ),
        }
    };

    finish(0, "CI=T CACHE_PRESENT=T\n");
}
