# Contributing to `quantum-lint`

Zero-dependency OpenQASM 2.0 quantum circuit linter, depth/entanglement analyzer, and exact statevector equivalence checker.

This project follows the [Senku.exe Contributing Guidelines](https://github.com/Senku-exe/.github/blob/main/CONTRIBUTING.md).

## Local Setup & Verification

```bash
git clone https://github.com/Senku-exe/quantum-lint.git
cd quantum-lint
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Standards

- Keep runtime dependencies at zero (`dependencies = []`).
- Preserve deterministic outputs and clear CLI exit codes.
- Add unit tests for every bug fix or feature.
- Never commit secrets, tokens, or `.env` values.
