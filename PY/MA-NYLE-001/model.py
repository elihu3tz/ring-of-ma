"""Nyle-MA: a closed, synthetic tracer experiment, not reconstructed Martian hydrology."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent
G = 3.71
R = 1000.0
DT = 1.0
STEPS = 1100
N = 900
DRAG = 0.0008
SLOPE = 0.005

def simulate(angle_deg):
    rng = np.random.default_rng(187)
    # All tracer enters the circular basin through the west inlet. Angled
    # entry represents channel orientation, not an imposed rotating field.
    y = rng.uniform(-20, 20, N)
    p = np.column_stack((-np.sqrt(R*R-y*y)+1, y))
    a = np.deg2rad(angle_deg) + rng.normal(0, 0.03, N)
    speed = rng.uniform(7.5, 8.5, N)
    v = np.column_stack((speed*np.cos(a), speed*np.sin(a)))
    initial = p.copy()
    paths = [p.copy()]
    momentum = []
    winding = np.zeros(N)
    for i in range(STEPS):
        old = p.copy()
        # Shallow bowl: h = SLOPE*r²/(2R), acceleration is downhill.
        v += DT*(-G*SLOPE*p/R-DRAG*v)
        p += DT*v
        outside = np.linalg.norm(p, axis=1) > R
        if outside.any():
            # Continuous collision location on each straight segment.
            o = old[outside]
            d = p[outside] - o
            aa = np.sum(d*d, axis=1)
            bb = 2*np.sum(o*d, axis=1)
            cc = np.sum(o*o, axis=1)-R*R
            f = (-bb+np.sqrt(np.maximum(0,bb*bb-4*aa*cc)))/(2*aa)
            hit = o+f[:,None]*d
            normal = hit/R
            vv = v[outside]
            vv -= 2*np.sum(vv*normal, axis=1)[:,None]*normal
            v[outside] = vv
            p[outside] = hit+(1-f)[:,None]*DT*vv
        assert np.isfinite(p).all()
        assert np.max(np.linalg.norm(p,axis=1)) <= R+1e-6
        cross = old[:,0]*p[:,1]-old[:,1]*p[:,0]
        dot = np.sum(old*p,axis=1)
        winding += np.arctan2(cross,dot)
        momentum.append(float(np.mean(p[:,0]*v[:,1]-p[:,1]*v[:,0])))
        if i % 10 == 0: paths.append(p.copy())
    assert len(p) == N
    return np.asarray(paths), np.asarray(momentum), winding/(2*np.pi)

def main():
    results = {}
    fig, axes = plt.subplots(1,2,figsize=(12,6),facecolor="#101923")
    for ax, angle, label in zip(axes, [0,35], ["radial inlet","angled inlet"]):
        paths, L, turns = simulate(angle)
        results[label] = {"inlet_angle_deg":angle,"tracers_before":N,"tracers_after":N,
            "mass_residual":0,"mean_signed_turns":float(np.mean(turns)),
            "median_signed_turns":float(np.median(turns)),
            "mean_angular_momentum_final_m2_s":float(L[-1]),
            "fraction_abs_turns_gt_half":float(np.mean(np.abs(turns)>.5))}
        ax.set_facecolor("#101923")
        ax.add_patch(plt.Circle((0,0),R,color="#ffb95f",fill=False,lw=2))
        for k in range(0,N,30):
            ax.plot(paths[:,k,0],paths[:,k,1],color="#68d9d0",alpha=.45,lw=.7)
        ax.scatter(paths[-1,:,0],paths[-1,:,1],s=3,c="#d7f9ff",alpha=.5)
        ax.plot([-1450,-1000],[0,0],color="#68d9d0",lw=3)
        ax.set_title(f"{label} | mean turns {np.mean(turns):+.2f}",color="#f8d66d")
        ax.set_aspect("equal")
        ax.set_xlim(-1500,1100); ax.set_ylim(-1100,1100)
        ax.axis("off")
    assert all(x["mass_residual"]==0 for x in results.values())
    assert abs(results["angled inlet"]["mean_signed_turns"]) > abs(results["radial inlet"]["mean_signed_turns"])
    fig.suptitle("NYLE-MA / EYE OF THE NILE — synthetic closed-basin experiment",color="#e9f1f7",fontsize=15)
    fig.text(.5,.025,"Particle trajectories; equal tracer mass; Mars gravity 3.71 m/s²; not a fluid or real terrain prediction.",ha="center",color="#9fb4c5")
    fig.savefig(OUT/"eye-of-the-nile.png",dpi=160,facecolor=fig.get_facecolor())
    (OUT/"result.json").write_text(json.dumps({"schema":"ma/nyle-tracer/1","projection":"synthetic",
        "gravity_m_s2":G,"radius_m":R,"dt_s":DT,"steps":STEPS,"slope":SLOPE,
        "drag_per_s":DRAG,"cases":results,"limitations":"Noninteracting tracer particles with specular wall collision; no pressure, viscosity, real terrain, or actual water. Directional circulation is a geometric inlet effect, not proof of a hydrodynamic vortex."},indent=2)+"\n")
    print(json.dumps(results,indent=2))

if __name__=="__main__": main()
