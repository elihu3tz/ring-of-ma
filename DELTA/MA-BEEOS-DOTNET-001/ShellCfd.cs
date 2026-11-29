// Conservative radial finite-volume benchmark; not a pressure/Navier-Stokes solver.
sealed record CfdStep(int Step,double Mass,double Inflow,double Outflow,double Residual);
sealed record CfdResult(int Cells,int ChannelsEachDirection,double InnerRadius,double OuterRadius,
    double ShellVolume,double InnerNormalNet,double OuterNormalNet,double InnerSpeed,double OuterSpeed,
    double MaxDivergence,double Dt,double MaxTracerResidual,CfdStep[] Steps);
static class ShellCfd
{
    public static CfdResult Run()
    {
        const int sectors=42,layers=8,half=21;
        const double outer=1.0, areaRatio=0.1, cfl=0.5;
        double inner=Math.Sqrt(areaRatio), omega=4*Math.PI/sectors, q=1.0/half;
        var edges=Enumerable.Range(0,layers+1).Select(k=>Math.Cbrt(
            Math.Pow(inner,3)+(1-Math.Pow(inner,3))*k/layers)).ToArray();
        var vol=Enumerable.Range(0,layers).Select(k=>omega/3*
            (Math.Pow(edges[k+1],3)-Math.Pow(edges[k],3))).ToArray();
        double maxDiv=0,innerNet=0,outerNet=0;
        for(int j=0;j<sectors;j++)
        {
            double flux=j<half?q:-q;
            innerNet-=flux; outerNet+=flux;
            for(int k=0;k<layers;k++)
            {
                double ai=omega*edges[k]*edges[k],ao=omega*edges[k+1]*edges[k+1];
                double fi=flux/ai*ai,fo=flux/ao*ao;
                maxDiv=Math.Max(maxDiv,Math.Abs((fo-fi)/vol[k]));
            }
        }
        double dt=cfl*vol.Min()/q;
        var concentration=new double[sectors,layers];
        var steps=new List<CfdStep>();
        double Mass(double[,] a)
        {
            double m=0;
            for(int j=0;j<sectors;j++) for(int k=0;k<layers;k++) m+=a[j,k]*vol[k];
            return m;
        }
        double maxMassError=0;
        for(int t=0;t<16;t++)
        {
            var next=new double[sectors,layers];
            double inflow=0,outflow=0;
            for(int j=0;j<sectors;j++)
            {
                bool reverse=j>=half;
                inflow+=q; outflow+=q*concentration[j,reverse?0:layers-1];
                for(int k=0;k<layers;k++)
                {
                    double up=reverse?(k==layers-1?1:concentration[j,k+1]):
                        (k==0?1:concentration[j,k-1]);
                    double v=concentration[j,k]+dt*q*(up-concentration[j,k])/vol[k];
                    if(v< -1e-12 || v>1+1e-12) throw new InvalidOperationException("tracer bounds");
                    next[j,k]=v;
                }
            }
            double mass=Mass(next),error=mass-Mass(concentration)-dt*(inflow-outflow);
            maxMassError=Math.Max(maxMassError,Math.Abs(error));
            steps.Add(new(t+1,mass,inflow,outflow,error)); concentration=next;
        }
        if(Math.Abs(innerNet)>1e-12 || Math.Abs(outerNet)>1e-12 || maxDiv>1e-12 || maxMassError>1e-12)
            throw new InvalidOperationException("shell continuity or tracer conservation");
        return new(sectors*layers,half,inner,outer,4*Math.PI/3*(1-Math.Pow(inner,3)),
            innerNet,outerNet,q/(omega*inner*inner),q/omega,maxDiv,dt,maxMassError,steps.ToArray());
    }
}
