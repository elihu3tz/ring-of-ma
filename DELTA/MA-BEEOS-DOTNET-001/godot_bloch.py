"""Synthetic Bloch direction model and normalized volcanic pressure reservoir."""
import argparse
import json
import math
import numpy as np
from qiskit.quantum_info import DensityMatrix, Pauli
from qiskit.visualization import plot_bloch_multivector

GODOT_PAYLOAD_BYTES = None
GODOT_STATE = None
ENVELOPE_RADIUS = 1.0
ENVELOPE_AREA = 4*math.pi*ENVELOPE_RADIUS**2
VOLCANOES = ("Ascraeus Mons","Pavonis Mons","Arsia Mons")
THRESHOLDS = (0.20,0.25,0.30)

def direction_density(qin, qout):
    if qin is None or qout is None:
        return None, "UNOBSERVED"
    if not all(math.isfinite(x) and x >= 0 for x in (qin,qout)):
        raise ValueError("nonnegative finite flow magnitudes required")
    if qin + qout == 0:
        return None, "NO_FLOW"
    p = qout/(qin+qout)
    rho = DensityMatrix(np.diag([p,1-p]))
    assert rho.is_valid()
    return rho, "BALANCED" if abs(qin-qout)<=1e-12 else "RESIDUAL"

def bloch(rho):
    return None if rho is None else [float(np.real(rho.expectation_value(Pauli(a)))) for a in "XYZ"]

def pressure(qin, qreturn, dt=.05, steps=400):
    """Prescribed flow and linear reservoir compliance C=1; no real Mars units."""
    p=0.0
    max_error=0.0
    for _ in range(steps):
        vents=[max(0.0,p-t) for t in THRESHOLDS]
        out=qreturn+sum(vents)
        new=p+dt*(qin-out)
        max_error=max(max_error,abs(new-p-dt*(qin-out)))
        p=new
    vents=[max(0.0,p-t) for t in THRESHOLDS]
    out=qreturn+sum(vents)
    rho,status=direction_density(qin,out)
    return dict(pressure=p,vents=dict(zip(VOLCANOES,vents)),out=out,
                net=qin-out,bloch=bloch(rho),status=status,max_residual=max_error)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--plot", help="optional PNG path")
    args=parser.parse_args()
    balanced_reference=DensityMatrix(np.eye(2)/2)
    assert GODOT_STATE is None and GODOT_PAYLOAD_BYTES is None and bloch(GODOT_STATE) is None
    assert ENVELOPE_AREA > 0
    assert np.allclose(bloch(balanced_reference),[0,0,0])
    assert math.isclose(float(np.real(balanced_reference.purity())),.5)
    assert direction_density(None,1)[1]=="UNOBSERVED"
    assert direction_density(0,0)[1]=="NO_FLOW"
    assert np.allclose(bloch(direction_density(0,1)[0]),[0,0,1])
    assert np.allclose(bloch(direction_density(1,0)[0]),[0,0,-1])
    balanced=pressure(1,1); restricted=pressure(1,.7)
    assert abs(balanced["pressure"])<1e-12
    assert abs(restricted["pressure"]-.35)<1e-8
    assert all(x>0 for x in restricted["vents"].values())
    assert restricted["max_residual"]<1e-12
    print(json.dumps(dict(godot_payload_bytes=GODOT_PAYLOAD_BYTES, godot_bloch=bloch(GODOT_STATE),
        godot_plot_location=[0,0,0], envelope_area=ENVELOPE_AREA,
        balanced_reference_bloch=bloch(balanced_reference),
        balanced=balanced, restricted_return=restricted),indent=2))
    if args.plot:
        fig=plot_bloch_multivector(balanced_reference,title="MA | GODOT: NULL (geometric marker)")
        ax=fig.axes[0]
        ax.scatter([0],[0],[0],color="gold",s=80)
        ax.text(0,0,0," GODOT • NULL",color="black")
        fig.savefig(args.plot,dpi=180,bbox_inches="tight")

if __name__=="__main__":
    main()
