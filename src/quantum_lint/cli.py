from __future__ import annotations

import argparse
import json
from pathlib import Path
from .core import analyze_qasm, states_equivalent

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="quantum-lint", description="OpenQASM 2.0 linter & equivalence checker.")
    sub = p.add_subparsers(dest="cmd", required=True)
    ck = sub.add_parser("check", help="Lint and analyze an OpenQASM 2.0 file")
    ck.add_argument("path")
    ck.add_argument("--json", action="store_true")
    eq = sub.add_parser("equiv", help="Check statevector equivalence up to global phase")
    eq.add_argument("circuit_a")
    eq.add_argument("circuit_b")
    args = p.parse_args(argv)
    if args.cmd == "check":
        res = analyze_qasm(Path(args.path).read_text(encoding="utf-8"))
        print(json.dumps(res, indent=2) if args.json else
              f"Qubits: {res['qubits']} | Depth: {res['depth']} | 2Q: {res['two_qubit_gates']} | T: {res['t_count']} | S(q0): {res['entanglement_entropy_q0_bits']} bits | Issues: {len(res['issues'])}")
        return 1 if res["issues"] else 0
    ok, ov = states_equivalent(Path(args.circuit_a).read_text(encoding="utf-8"), Path(args.circuit_b).read_text(encoding="utf-8"))
    print(f"Equivalent: {ok} (fidelity overlap = {ov:.8f})")
    return 0 if ok else 1
