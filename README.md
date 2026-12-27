# quantum-lint

[![CI](https://github.com/Senku-exe/quantum-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/Senku-exe/quantum-lint/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-38bdf8?style=flat-square)](LICENSE)
[![Zero Dependency](https://img.shields.io/badge/Dependencies-Zero-34d399?style=flat-square)](pyproject.toml)

Zero-dependency OpenQASM 2.0 quantum circuit linter, depth/entanglement analyzer, and exact statevector equivalence checker.

Part of the [**Senku.exe**](https://github.com/Senku-exe) open-source scientific & agentic software engineering lab.

## Features

- Parses a clean OpenQASM 2.0 subset (`h`, `x`, `y`, `z`, `s`, `t`, `rx`, `ry`, `rz`, `cx`, `cz`, `swap`, `measure`).
- Flags lint defects: out-of-range qubits, duplicate `cx q[i], q[i]`, gate-after-measure bugs, and T-gate/2Q-depth metrics.
- Exact complex statevector simulator supporting up to 12 qubits with zero external dependencies.
- Computes bipartite entanglement entropy (von Neumann bits) for qubit 0 vs. the rest of the register.
- Verifies two circuits are equivalent up to global phase (`|⟨ψ₁|ψ₂⟩| ≈ 1`).

## Quick Start

```bash
git clone https://github.com/Senku-exe/quantum-lint.git
cd quantum-lint
PYTHONPATH=src python -m quantum_lint --help
```

### Example

```bash
PYTHONPATH=src python -m quantum_lint check bell.qasm
```

## Run Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## License

MIT License — see [LICENSE](LICENSE).
