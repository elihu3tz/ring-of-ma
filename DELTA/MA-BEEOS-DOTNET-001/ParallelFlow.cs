using System.Text.Json;
using System.Text.Json.Serialization;

sealed record FlowSample(int Step, int Position, string Direction, decimal? Milliamp);
sealed record FlowJoin(int Position, decimal? ForwardMilliamp, decimal? ReverseMilliamp,
                       decimal? NetMilliamp, string Status);

static class ParallelFlow
{
    public const decimal Current = 1m;
    const int Intervals = 15;
    static FlowSample[] Stream(bool reverse) =>
        Enumerable.Range(0,Intervals+1)
        .Select(step => new FlowSample(step, reverse ? Intervals-step : step,
            reverse ? "SHELL_TO_CORE" : "CORE_TO_SHELL", reverse ? -Current : Current))
        .ToArray();

    public static FlowJoin Join(FlowSample forward, FlowSample reverse)
    {
        if(forward.Position!=reverse.Position || forward.Direction!="CORE_TO_SHELL" ||
           reverse.Direction!="SHELL_TO_CORE") throw new ArgumentException("frame mismatch");
        decimal? net=forward.Milliamp+reverse.Milliamp;
        return new(forward.Position,forward.Milliamp,reverse.Milliamp,net,
            net is null ? "UNOBSERVED" : net.Value==0m ? "BALANCED" : "RESIDUAL");
    }

    public static async Task<FlowJoin[]> Run()
    {
        var forward=Task.Run(()=>Stream(false));
        var reverse=Task.Run(()=>Stream(true));
        await Task.WhenAll(forward,reverse);
        var inverse=reverse.Result.ToDictionary(x=>x.Position);
        return forward.Result.Select(x=>Join(x,inverse[x.Position])).ToArray();
    }

    public static async Task Validate()
    {
        var rows=await Run();
        if(rows.Length!=16 || rows.Any(x=>x.NetMilliamp!=0m || x.Status!="BALANCED" ||
               x.ForwardMilliamp!=1m || x.ReverseMilliamp!=-1m))
            throw new InvalidOperationException("parallel current balance");
        var missing=Join(new(0,0,"CORE_TO_SHELL",1m),new(15,0,"SHELL_TO_CORE",null));
        if(missing.NetMilliamp is not null || missing.Status!="UNOBSERVED")
            throw new InvalidOperationException("missing current is not zero");
        var zero=Join(new(0,0,"CORE_TO_SHELL",0m),new(15,0,"SHELL_TO_CORE",0m));
        if(zero.NetMilliamp!=0m || zero.Status!="BALANCED") throw new InvalidOperationException("measured zero");
    }
}
