from __future__ import annotations

import ast
import cmath
import math
import operator
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

SQ2 = 1.0 / math.sqrt(2.0)

SINGLE_GATES: Dict[str, List[List[complex]]] = {
    "h": [[SQ2, SQ2], [SQ2, -SQ2]],
    "x": [[0, 1], [1, 0]],
    "y": [[0, -1j], [1j, 0]],
    "z": [[1, 0], [0, -1]],
    "s": [[1, 0], [0, 1j]],
    "sdg": [[1, 0], [0, -1j]],
    "t": [[1, 0], [0, cmath.exp(1j * math.pi / 4)]],
    "tdg": [[1, 0], [0, cmath.exp(-1j * math.pi / 4)]],
}

def _rot_gate(name: str, theta: float) -> List[List[complex]]:
    c, s = math.cos(theta / 2.0), math.sin(theta / 2.0)
    if name == "rx":
        return [[c, -1j * s], [-1j * s, c]]
    if name == "ry":
        return [[c, -s], [s, c]]
    if name == "rz":
        return [[cmath.exp(-0.5j * theta), 0], [0, cmath.exp(0.5j * theta)]]
    raise ValueError(f"Unsupported rotation gate: {name}")

@dataclass
class Op:
    name: str
    qubits: List[int]
    params: List[float]
    line: int

def parse_qasm(source: str) -> Tuple[int, List[Op], List[dict]]:
    n_qubits = 0
    regs: Dict[str, Tuple[int, int]] = {}
    ops: List[Op] = []
    issues: List[dict] = []
    measured = set()

    for lineno, raw in enumerate(source.splitlines(), start=1):
        line = raw.split("//", 1)[0].strip().rstrip(";").strip()
        if not line or line.startswith(("OPENQASM", "include", "creg", "barrier")):
            continue
        mq = re.match(r"^qreg\s+(\w+)\s*\[\s*(\d+)\s*\]$", line)
        if mq:
            rname, size = mq.group(1), int(mq.group(2))
            regs[rname] = (n_qubits, size)
            n_qubits += size
            continue
        mm = re.match(r"^measure\s+(\w+)\[(\d+)\]\s*->\s*\w+\[\d+\]$", line)
        if mm:
            rname, idx = mm.group(1), int(mm.group(2))
            if rname not in regs or idx >= regs[rname][1]:
                issues.append({"rule": "QL001", "line": lineno, "message": f"Out-of-range measure qubit {rname}[{idx}]"})
            else:
                q = regs[rname][0] + idx
                measured.add(q)
                ops.append(Op("measure", [q], [], lineno))
            continue
        mg = re.match(r"^([a-z]+)(?:\(([^)]+)\))?\s+(.+)$", line)
        if not mg:
            issues.append({"rule": "QL002", "line": lineno, "message": f"Unrecognized instruction: {line}"})
            continue
        gname = mg.group(1)
        params = [eval_angle(p.strip()) for p in mg.group(2).split(",")] if mg.group(2) else []
        qtokens = [t.strip() for t in mg.group(3).split(",")]
        qidxs: List[int] = []
        for qt in qtokens:
            mr = re.match(r"^(\w+)\[(\d+)\]$", qt)
            if not mr:
                issues.append({"rule": "QL002", "line": lineno, "message": f"Invalid qubit operand: {qt}"})
                continue
            rname, idx = mr.group(1), int(mr.group(2))
            if rname not in regs or idx >= regs[rname][1]:
                issues.append({"rule": "QL001", "line": lineno, "message": f"Out-of-range qubit {qt}"})
            else:
                qidxs.append(regs[rname][0] + idx)
        if len(qidxs) == 2 and qidxs[0] == qidxs[1]:
            issues.append({"rule": "QL003", "line": lineno, "message": f"Self-targeting two-qubit gate {gname} on q[{qidxs[0]}]"})
        for q in qidxs:
            if q in measured:
                issues.append({"rule": "QL004", "line": lineno, "message": f"Gate {gname} applied after measure on q[{q}]"})
        ops.append(Op(gname, qidxs, params, lineno))
    return n_qubits, ops, issues

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _eval_ast_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id == "pi":
        return math.pi
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_eval_ast_node(node.operand)))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_ast_node(node.left)
        right = _eval_ast_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError(f"Exponent out of safe bounds: {right}")
        return float(_BIN_OPS[type(node.op)](left, right))
    raise ValueError(f"Unsupported angle expression syntax: {type(node).__name__}")


def eval_angle(expr: str) -> float:
    text = expr.strip()
    if not text:
        raise ValueError("Empty angle expression")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Unsafe angle expression: {expr}") from exc
    return float(_eval_ast_node(tree.body))

def simulate(n_qubits: int, ops: List[Op]) -> List[complex]:
    if n_qubits > 12:
        raise ValueError("Statevector simulator supports at most 12 qubits.")
    dim = 1 << n_qubits
    state = [0j] * dim
    state[0] = 1 + 0j
    for op in ops:
        if op.name == "measure":
            continue
        if op.name in SINGLE_GATES or op.name in ("rx", "ry", "rz"):
            mat = SINGLE_GATES[op.name] if op.name in SINGLE_GATES else _rot_gate(op.name, op.params[0])
            t = op.qubits[0]
            bit = 1 << t
            for i in range(dim):
                if (i & bit) == 0:
                    j = i | bit
                    a0, a1 = state[i], state[j]
                    state[i] = mat[0][0] * a0 + mat[0][1] * a1
                    state[j] = mat[1][0] * a0 + mat[1][1] * a1
        elif op.name == "cx":
            c, t = op.qubits
            bc, bt = 1 << c, 1 << t
            for i in range(dim):
                if (i & bc) and not (i & bt):
                    j = i | bt
                    state[i], state[j] = state[j], state[i]
        elif op.name == "cz":
            c, t = op.qubits
            bc, bt = 1 << c, 1 << t
            for i in range(dim):
                if (i & bc) and (i & bt):
                    state[i] = -state[i]
        elif op.name == "swap":
            a, b = op.qubits
            ba, bb = 1 << a, 1 << b
            for i in range(dim):
                if (i & ba) and not (i & bb):
                    j = (i ^ ba) | bb
                    state[i], state[j] = state[j], state[i]
        else:
            raise ValueError(f"Unsupported gate: {op.name}")
    return state

def entanglement_entropy_q0(n_qubits: int, state: List[complex]) -> float:
    """Exact von Neumann entropy (bits) of reduced density matrix of qubit 0."""
    rho00 = rho11 = 0.0
    rho01 = 0j
    for i in range(0, 1 << n_qubits, 2):
        a0, a1 = state[i], state[i + 1]
        rho00 += (a0 * a0.conjugate()).real
        rho11 += (a1 * a1.conjugate()).real
        rho01 += a0 * a1.conjugate()
    tr = rho00 + rho11
    disc = math.sqrt(max(0.0, (rho00 - rho11) ** 2 + 4 * (abs(rho01) ** 2)))
    l1 = max(0.0, 0.5 * (tr + disc))
    l2 = max(0.0, 0.5 * (tr - disc))
    return sum(-l * math.log2(l) for l in (l1, l2) if l > 1e-12)

def analyze_qasm(source: str) -> dict:
    n_qubits, ops, issues = parse_qasm(source)
    depths = [0] * max(n_qubits, 1)
    t_count = cx_count = 0
    for op in ops:
        if op.name == "measure" or not op.qubits:
            continue
        if op.name in ("t", "tdg"):
            t_count += 1
        if op.name in ("cx", "cz", "swap"):
            cx_count += 1
        d = max(depths[q] for q in op.qubits) + 1
        for q in op.qubits:
            depths[q] = d
    entropy = 0.0
    if n_qubits >= 1 and not any(i["rule"] in ("QL001", "QL003") for i in issues):
        try:
            st = simulate(n_qubits, ops)
            entropy = entanglement_entropy_q0(n_qubits, st)
        except ValueError as e:
            issues.append({"rule": "QL005", "line": 0, "message": str(e)})
    return {
        "qubits": n_qubits,
        "depth": max(depths) if depths else 0,
        "t_count": t_count,
        "two_qubit_gates": cx_count,
        "entanglement_entropy_q0_bits": round(entropy, 6),
        "issues": issues,
    }

def states_equivalent(qasm_a: str, qasm_b: str, tol: float = 1e-7) -> Tuple[bool, float]:
    na, opa, _ = parse_qasm(qasm_a)
    nb, opb, _ = parse_qasm(qasm_b)
    if na != nb:
        return False, 0.0
    sa, sb = simulate(na, opa), simulate(nb, opb)
    overlap = abs(sum(a.conjugate() * b for a, b in zip(sa, sb)))
    return overlap >= 1.0 - tol, overlap
