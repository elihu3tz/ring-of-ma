"""Read exactly two FET projections, preserving original decimal values."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
from honeycomb import compare, event_rdf

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("--ttl",type=Path)
    args=parser.parse_args()
    records=[json.loads(l,parse_float=Decimal) for l in args.input.read_text().splitlines() if l.strip()]
    if len(records)!=2:
        parser.error("expected two same-frame projections")
    report=compare(*records)
    print(json.dumps(report,ensure_ascii=False))
    if args.ttl:
        args.ttl.write_text(event_rdf(report),encoding="utf-8")
if __name__=="__main__":main()
