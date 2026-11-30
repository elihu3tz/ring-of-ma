"""FujiyaMA local observation model; standard library only."""
from __future__ import annotations
import base64
import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

LOCAL = Path(__file__).parent / 'LOCAL'

def encode(raw: bytes) -> dict:
    """Base256 is the raw byte alphabet; hex and Base64 are canonical views."""
    return {'length': len(raw), 'hex': raw.hex(), 'base64': base64.b64encode(raw).decode('ascii'),
            'sha256': hashlib.sha256(raw).hexdigest()}

def decode(view: dict) -> bytes:
    raw = base64.b64decode(view['base64'], validate=True)
    if encode(raw) != view:
        raise ValueError('noncanonical or inconsistent encoding')
    return raw

def pack24(raw: bytes) -> tuple[int, list[int]]:
    return len(raw), [int.from_bytes(raw[i:i+3].ljust(3,b'\0'),'big') for i in range(0,len(raw),3)]

def unpack24(length: int, words: list[int]) -> bytes:
    if type(length) is not int or length < 0 or len(words) != (length+2)//3:
        raise ValueError('invalid length')
    if any(type(w) is not int or not 0 <= w < 2**24 for w in words):
        raise ValueError('invalid u24')
    padded = b''.join(w.to_bytes(3,'big') for w in words)
    if any(padded[length:]):
        raise ValueError('nonzero padding')
    return padded[:length]

def phase_residual(phase: float, reference: float) -> float:
    if not all(math.isfinite(x) for x in (phase,reference)):
        raise ValueError('nonfinite phase')
    return (phase-reference+math.pi/2)%math.pi-math.pi/2

def metrics(values: list[float | None]) -> dict:
    observed = [x for x in values if x is not None]
    if not all(math.isfinite(x) for x in observed):
        raise ValueError('nonfinite residual')
    mse = math.fsum(x*x for x in observed)/len(observed) if observed else None
    return {'observed':len(observed),'total':len(values),'mse':mse,'rmse':math.sqrt(mse) if mse is not None else None}

@dataclass(frozen=True)
class Reg:
    elapsed_ms: int
    remaining_ms: int
    exit_code: int | None
    residual: float | None

    def __post_init__(self):
        if type(self.elapsed_ms) is not int or not 0 <= self.elapsed_ms < 2**64:
            raise ValueError('elapsed outside u64')
        if type(self.remaining_ms) is not int or not -(2**63) <= self.remaining_ms < 2**63:
            raise ValueError('remaining outside i64')
        if self.exit_code is not None and (type(self.exit_code) is not int or not 0 <= self.exit_code <= 255):
            raise ValueError('exit outside optional u8')
        if self.residual is not None and not math.isfinite(self.residual):
            raise ValueError('nonfinite residual')

    @classmethod
    def observe(cls, elapsed_ms: int, budget_ms: int, exit_code=None, residual=None):
        if type(budget_ms) is not int or not 0 <= budget_ms < 2**64:
            raise ValueError('budget outside u64')
        return cls(elapsed_ms,budget_ms-elapsed_ms,exit_code,residual)

class LocalHistory:
    """Local-only raw observations; no shell commands or remote transport."""
    def __init__(self, directory: Path = LOCAL):
        self.directory = directory
        self.directory.mkdir(parents=True,exist_ok=True)
        self.path = self.directory/'history.jsonl'

    def read(self):
        if not self.path.exists(): return []
        rows = [json.loads(line) for line in self.path.read_text(encoding='utf-8').splitlines() if line]
        for index,row in enumerate(rows):
            if row['sequence'] != index: raise ValueError('invalid sequence')
            Reg(**row['reg']); decode(row['bytes'])
            if index and row['reg']['elapsed_ms'] < rows[index-1]['reg']['elapsed_ms']:
                raise ValueError('elapsed regression')
        return rows

    def append(self, reg: Reg, raw: bytes):
        rows = self.read()
        if rows and reg.elapsed_ms < rows[-1]['reg']['elapsed_ms']:
            raise ValueError('elapsed regression')
        row = {'sequence':len(rows),'reg':asdict(reg),'bytes':encode(raw)}
        with self.path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
        return row['sequence']

    def spatial_trail(self):
        """Piecewise-linear display trail; missing observations break segments."""
        segments=[]; run=[]
        for row in self.read():
            reg=row['reg']
            if reg['residual'] is None:
                if run: segments.append(run); run=[]
            else:
                run.append([reg['elapsed_ms']/1000,reg['residual']])
        if run: segments.append(run)
        return {'axes':['elapsed_s','residual'],'interpolation':'linear_between_observed_points_only','segments':segments}

    def summary(self):
        """Only aggregate metrics, no raw text, bytes or local points."""
        rows=self.read()
        return {'observations':len(rows),'residual_metrics':metrics([r['reg']['residual'] for r in rows]),
                'exit_observed':sum(r['reg']['exit_code'] is not None for r in rows),
                'over_budget':sum(r['reg']['remaining_ms']<0 for r in rows)}
