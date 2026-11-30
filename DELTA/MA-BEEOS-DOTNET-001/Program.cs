using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;

const string ReferenceSha = "09561b51c8849274664eeb7cb1401c76c482b673ee202af3a412f1ba818bbda7";
const string CoreSha = "407ce8b33c515227dd20a32fb97a9367023f9e5fd4956ca2eaf4cdc5f6c0eb54";
var bees = BeeOs.Population();
BeeOs.Validate(bees);
var options = new JsonSerializerOptions { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
var jsonl = string.Concat(bees.Select(b => JsonSerializer.Serialize(b.Payload(), options) + "\n"));
var digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(jsonl))).ToLowerInvariant();
Require(digest == ReferenceSha, "GitBee Python reference population differs");
Require(BeeOs.Radix85(1190) == "E0", "radix address mismatch");
Require(BeeOs.Radix85(17144) == "2Vx", "shell byte difference mismatch");
Honeycomb.Validate();
await ParallelFlow.Validate();
var cfd = ShellCfd.Run();

if (args.Length == 2 && args[0] == "--repo")
{
    var root = Path.GetFullPath(args[1]);
    var region = Path.Combine(root, "DELTA", "MA-MARS-CORE-PACK-001");
    var core = File.ReadAllBytes(Path.Combine(region, "mars-core.pack"));
    Require(Convert.ToHexString(SHA256.HashData(core)).ToLowerInvariant() == CoreSha, "core digest mismatch");
    foreach (var carrier in new[] { "VORTEX", "VERTEX", "NULL" })
    {
        var dir = Path.Combine(region, "bees", carrier);
        Require(File.ReadAllText(Path.Combine(dir, "tail")) == ".head/GIT\n", "tail mismatch");
        using var doc = JsonDocument.Parse(File.ReadAllText(Path.Combine(dir, ".head", "GIT")));
        var h = doc.RootElement;
        Require(h.GetProperty("bee").GetString() == carrier, "carrier label");
        Require(h.GetProperty("parent").GetString() == (carrier == "VORTEX" ? null : "VORTEX"), "carrier inheritance");
        var radix = h.GetProperty("radix");
        Require(radix.GetProperty("source").GetInt32() == 15 && radix.GetProperty("target").GetInt32() == 85, "radix inheritance");
        Require(h.GetProperty("core_pack_blob").GetString() == "53b7712e8e9293cc176eb74045892077c63f60d8", "core identity");
        var tar = File.ReadAllBytes(Path.Combine(dir, carrier.ToLowerInvariant() + ".tar"));
        Require(h.GetProperty("payload_bytes").GetInt32() == 0 && tar.Length == 1024 && tar.All(x => x == 0), "empty TAR framing");
    }
    Console.Error.WriteLine("PASS: three separate zero-payload carrier identities, core pack pinned");
}
else if (args.Length != 0 && !(args.Length == 1 && (args[0] == "--self-test" || args[0] == "--flow" || args[0] == "--cfd")))
    throw new ArgumentException("usage: --self-test | --flow | --cfd | --repo <repository root>");

Console.Error.WriteLine($"PASS: {bees.Count} logical bees; 595 complementary pairs; 64 cells; SHA256 {digest}");
if (args.Length == 0) Console.Write(jsonl);
if (args.Length == 1 && args[0] == "--flow")
    foreach (var row in await ParallelFlow.Run()) Console.WriteLine(JsonSerializer.Serialize(row));
if (args.Length == 1 && args[0] == "--cfd") Console.WriteLine(JsonSerializer.Serialize(cfd));

static void Require(bool condition, string reason)
{
    if (!condition) throw new InvalidOperationException(reason);
}

sealed record Bee(string Id, string Role, string? Parent, int Cell, string Region, string Address85,
                  int? K = null, int? Rank = null, ulong? Mask = null, int? I = null, int? J = null)
{
    public Dictionary<string, object?> Payload()
    {
        var d = new Dictionary<string, object?> {
            ["id"] = Id, ["role"] = Role, ["parent"] = Parent
        };
        if (K is int k)
        {
            d["row"] = 35; d["k"] = k; d["mirror_rank"] = Rank;
            d["mask"] = $"0x{Mask!.Value:x9}";
            d["cell"] = Cell; d["q"] = Cell/8; d["r"] = Cell%8;
            d["pair"] = new[] { I!.Value, J!.Value };
            d["address85"] = Address85; d["region"] = Region;
        }
        else
        {
            d["cell"] = Cell; d["region"] = Region; d["address85"] = Address85;
        }
        return d;
    }
}

static class BeeOs
{
    const int N = 35, Workers = 1190, Cells = 64;
    const ulong Full = (1UL << N)-1;
    const string Alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~";
    public static string Radix85(int n)
    {
        if (n < 0) throw new ArgumentOutOfRangeException(nameof(n));
        var result = "";
        do { result = Alphabet[n%85] + result; n /= 85; } while(n != 0);
        return result;
    }
    static int CellFor(int i)
    {
        if (i < 0 || i >= Workers) throw new ArgumentOutOfRangeException(nameof(i));
        int limit = 0;
        for (int c=0;c<Cells;c++)
        {
            limit += Workers/Cells + (c<Workers%Cells ? 1:0);
            if (i<limit) return c;
        }
        throw new InvalidOperationException("unallocated worker");
    }
    public static List<Bee> Population()
    {
        var bees = new List<Bee> { new("GitBee","queen",null,0,"CORE","0") };
        int rank=0;
        for (int i=0;i<N;i++) for (int j=i+1;j<N;j++,rank++)
        {
            ulong mask=(1UL<<i)|(1UL<<j);
            for(int side=0;side<2;side++)
            {
                int index=2*rank+side, k=side==0?2:33;
                bees.Add(new($"GitBee/{(side==0?"FLIP":"FLOP")}/{rank:000}","logical_worker","GitBee",
                    CellFor(index),"BeeOS",Radix85(index+1),k,rank,side==0?mask:Full^mask,i,j));
            }
        }
        return bees;
    }
    public static void Validate(List<Bee> bees)
    {
        void Check(bool ok) { if(!ok) throw new InvalidOperationException("BeeOS invariant"); }
        Check(Alphabet.Length==85 && bees.Count==1191);
        Check(bees.Select(b=>b.Id).Distinct().Count()==1191);
        Check(bees.Select(b=>b.Address85).Distinct().Count()==1191);
        Check(bees[0].Id=="GitBee" && bees[0].Parent is null && bees[0].Region=="CORE");
        var w=bees.Skip(1).ToArray();
        Check(w.All(b=>b.Parent=="GitBee" && b.Region=="BeeOS"));
        Check(w.Select(b=>b.Mask).Distinct().Count()==1190);
        for (int i=0;i<w.Length;i+=2)
        {
            ulong x=w[i].Mask!.Value,y=w[i+1].Mask!.Value;
            Check(BitOperations.PopCount(x)==2 && BitOperations.PopCount(y)==33);
            Check((x&y)==0 && (x|y)==Full && w[i].Rank==w[i+1].Rank);
        }
        for (int c=0;c<Cells;c++) Check(w.Count(b=>b.Cell==c)==(c<38?19:18));
    }
}

static class Honeycomb
{
    static readonly (int Q,int R)[] Neighbors = { (1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1) };
    public static string Eps(decimal? delta) =>
        delta is null ? "U" : Math.Abs(delta.Value)<=0.05m ? "HOLD" : "TRANSITION";
    public static (double X,double Y) Arc(int step)
    {
        if(step<0 || step>15) throw new ArgumentOutOfRangeException(nameof(step));
        var theta=step*Math.PI/15;
        return (Math.Cos(theta),Math.Sin(theta));
    }
    public static void Validate()
    {
        var cells=new HashSet<(int Q,int R)>();
        for(int q=-2;q<=2;q++) for(int r=-2;r<=2;r++)
            if(Math.Abs(q+r)<=2) cells.Add((q,r));
        int directed=cells.Sum(p=>Neighbors.Count(d=>cells.Contains((p.Q+d.Q,p.R+d.R))));
        if(cells.Count!=19 || directed!=84) throw new InvalidOperationException("Honeycomb graph");
        if(Eps(null)!="U" || Eps(-0.05m)!="HOLD" || Eps(0.05m)!="HOLD" || Eps(0.051m)!="TRANSITION")
            throw new InvalidOperationException("EPS");
        var a=Arc(0); var b=Arc(15);
        if(Math.Abs(a.X+b.X)>1e-12 || Math.Abs(a.Y+b.Y)>1e-12)
            throw new InvalidOperationException("pi arc endpoints");
    }
}
