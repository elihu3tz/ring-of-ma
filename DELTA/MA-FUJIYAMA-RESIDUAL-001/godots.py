"""Sparse, observed-only GODOTS projection (data adapter, not a Godot renderer)."""
from __future__ import annotations
from dataclasses import dataclass
import math
import re
from model import Reg, phase_residual

PERIOD_S=14000
@dataclass(frozen=True)
class Event:
    reg: Reg
    epoch_elapsed_ms: int | None
    state: str
    anchor: str | None = None
    def __post_init__(self):
        if self.epoch_elapsed_ms is not None and type(self.epoch_elapsed_ms) is not int:
            raise ValueError('epoch elapsed must be integer milliseconds or null')
        if self.state not in {'PASS','FAIL','PENDING'}: raise ValueError('invalid state')
        if self.anchor is not None and not re.fullmatch('[0-9a-f]{40}',self.anchor): raise ValueError('invalid Git SHA1 anchor')
    def point(self):
        x=None if self.epoch_elapsed_ms is None else math.pi*(self.epoch_elapsed_ms%(PERIOD_S*1000))/(PERIOD_S*1000)
        return [x,self.reg.remaining_ms/1000,self.reg.residual]
    def key(self):
        return (self.state,self.reg.exit_code,self.reg.residual,(self.reg.remaining_ms>0)-(self.reg.remaining_ms<0),self.anchor)

def sparse(events: list[Event], scales=(math.pi,PERIOD_S,1.0)):
    """Keep observed state transitions; positions missing any coordinate stay incomplete."""
    if len(scales)!=3 or not all(math.isfinite(x) and x>0 for x in scales): raise ValueError('positive finite scales required')
    selected=[]; previous=None; last_known=None
    for e in events:
        if e.epoch_elapsed_ms is not None:
            if last_known is not None and e.epoch_elapsed_ms<last_known: raise ValueError('epoch regression')
            last_known=e.epoch_elapsed_ms
        if previous is None or e.key()!=previous.key():selected.append(e)
        previous=e
    points=[]; gaps=[]
    for i,e in enumerate(selected):
        p=e.point(); color='red' if e.anchor else 'green' if e.state=='PASS' else 'yellow' if e.state=='PENDING' else 'orange'
        points.append({'xyz':p,'state':e.state,'color':color,'anchor':e.anchor,'epoch_elapsed_ms':e.epoch_elapsed_ms})
        if i:
            prev=selected[i-1]; q=prev.point()
            dt=None if e.epoch_elapsed_ms is None or prev.epoch_elapsed_ms is None else (e.epoch_elapsed_ms-prev.epoch_elapsed_ms)/1000
            d=None if None in p or None in q else math.sqrt((phase_residual(p[0],q[0])/scales[0])**2+((p[1]-q[1])/scales[1])**2+((p[2]-q[2])/scales[2])**2)
            gaps.append({'elapsed_gap_s':dt,'normalized_distance':d})
    duration=None if len(selected)<2 or any(e.epoch_elapsed_ms is None for e in selected) else (selected[-1].epoch_elapsed_ms-selected[0].epoch_elapsed_ms)/1000
    return {'axes':['phase_mod_pi_rad','remaining_s','residual'],'normalization_scales':list(scales),'points':points,'gaps':gaps,'transitions_per_s':(len(selected)-1)/duration if duration and duration>0 else None,'source_event_count':len(events),'selected_event_count':len(selected)}
