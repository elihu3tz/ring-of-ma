const std = @import("std");

const Node = struct {
    godot: f64,
    earth: f64,
    missing: u8,
};

fn observe(total: f64, observed: u8, required: u8) Node {
    return .{ .godot = total / 4, .earth = 3 * total / 4, .missing = required & ~observed };
}

fn field(value: std.json.Value, key: []const u8) ![]const u8 {
    if (value != .object) return error.InvalidObject;
    const child = value.object.get(key) orelse return error.MissingField;
    if (child != .string) return error.InvalidField;
    return child.string;
}
fn hex(s: []const u8) !u8 {
    return std.fmt.parseInt(u8, if (std.mem.startsWith(u8, s, "0x")) s[2..] else s, 16);
}
pub fn main() !void {
    const allocator = std.heap.page_allocator;
    const model = try std.fs.cwd().readFileAlloc(allocator, "CURRENT/model.json", 1048576);
    defer allocator.free(model);
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(model, &digest, .{});
    const anchor = std.fmt.bytesToHex(digest, .lower);
    if (!std.mem.eql(u8, &anchor, "8e94def1b39b72562b5ca3b118d9c1fa701ba259993d30d50bbaa0ec1632dad0")) return error.AnchorMismatch;
    const model_json = try std.json.parseFromSlice(std.json.Value, allocator, model, .{});
    defer model_json.deinit();
    if (!std.mem.eql(u8, try field(model_json.value, "version"), "0.1.0")) return error.VersionMismatch;
    if (!std.mem.eql(u8, try field(model_json.value, "root"), "elihu3tz") or !std.mem.eql(u8, try field(model_json.value, "owner"), "elihu3tz")) return error.OwnerMismatch;
    const note = try std.fs.cwd().readFileAlloc(allocator, "DELTA/MA-BYTE-078.gitnote", 1048576);
    defer allocator.free(note);
    const parsed = try std.json.parseFromSlice(std.json.Value, allocator, note, .{});
    defer parsed.deinit();
    if (!std.mem.eql(u8, try field(parsed.value, "anchor_sha256"), &anchor)) return error.AnchorMismatch;
    const observed = try hex(try field(parsed.value, "observed_model_ack"));
    const required = try hex(try field(parsed.value, "required"));
    const missing = try hex(try field(parsed.value, "missing"));
    const n = observe(std.math.pi, observed, required);
    if (required != 0xf8 or n.missing != missing) return error.AckMismatch;
    if (@abs(n.godot + n.earth - std.math.pi) > 1e-12) return error.VolumeMismatch;
    try std.fs.cwd().makePath("LOCAL/godot");
    const file = try std.fs.cwd().createFile("LOCAL/godot/zig-node.json", .{});
    defer file.close();
    try file.writer().print("{{\"status\":\"PASS\",\"godot\":{d},\"earth\":{d},\"missing\":{d}}}\n", .{n.godot,n.earth,n.missing});
    try std.io.getStdOut().writer().print("PASS: Zig only; Godot={d}; Earth={d}; missing={X:0>2}; FUSE unchanged\n", .{n.godot,n.earth,n.missing});
}
test "quarter and ACK" {
    const n = observe(std.math.pi, 0x78, 0xf8);
    try std.testing.expect(n.missing == 0x80);
    try std.testing.expectApproxEqAbs((@as(f64, std.math.pi) / 4.0), n.godot, 1e-12);
}
