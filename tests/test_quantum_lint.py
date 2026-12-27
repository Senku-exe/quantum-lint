import unittest
from quantum_lint.core import analyze_qasm, states_equivalent

BELL = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
creg c[2];
h q[0];
cx q[0], q[1];
measure q[0] -> c[0];
"""

class TestQuantumLint(unittest.TestCase):
    def test_bell_state_maximally_entangled(self):
        r = analyze_qasm(BELL)
        self.assertEqual(r["qubits"], 2)
        self.assertEqual(r["depth"], 2)
        self.assertEqual(r["two_qubit_gates"], 1)
        self.assertAlmostEqual(r["entanglement_entropy_q0_bits"], 1.0, places=5)
        self.assertEqual(r["issues"], [])

    def test_detects_gate_after_measure_and_self_cx(self):
        bad = "qreg q[2];\ncx q[0], q[0];\nmeasure q[0] -> c[0];\nx q[0];\n"
        rules = {i["rule"] for i in analyze_qasm(bad)["issues"]}
        self.assertIn("QL003", rules)
        self.assertIn("QL004", rules)

    def test_circuit_equivalence(self):
        a = "qreg q[1];\nx q[0];\n"
        b = "qreg q[1];\nh q[0];\nz q[0];\nh q[0];\n"
        ok, ov = states_equivalent(a, b)
        self.assertTrue(ok)
        self.assertAlmostEqual(ov, 1.0, places=6)
