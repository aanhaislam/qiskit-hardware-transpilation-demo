"""
Quantum teleportation, transpiled to a realistic IBM hardware topology and run
on both an ideal simulator and a noisy hardware-calibrated fake backend.

This demonstrates the full circuit-to-hardware pipeline I worked with during my
Fermilab QCIPU intensive: build a circuit, transpile it against real device
constraints (connectivity, native gate set, calibration data), and compare ideal
vs. noisy execution.

I use Qiskit's FakeSherbrooke backend here (a simulator built from real IBM
device calibration snapshots) rather than live hardware access, so this demo is
fully reproducible without requiring IBM Quantum credentials.

Author: Aanha Islam
"""

from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel
from qiskit_ibm_runtime.fake_provider import FakeSherbrooke
import numpy as np


def build_teleportation_circuit() -> QuantumCircuit:
    """
    Standard 3-qubit teleportation circuit:
    q0 = the state to teleport (prepared in a non-trivial state so teleportation is verifiable)
    q1, q2 = the entangled Bell pair shared between "sender" and "receiver"
    """
    qr = QuantumRegister(3, "q")
    cr_bell = ClassicalRegister(2, "bell_meas")
    cr_out = ClassicalRegister(1, "teleported")
    qc = QuantumCircuit(qr, cr_bell, cr_out)

    # Prepare a non-trivial state on q0 to teleport (not |0> or |1>, so a naive
    # "just measure and resend classically" approach provably cannot work)
    qc.ry(0.83, 0)
    qc.barrier()

    # Create Bell pair between q1 and q2
    qc.h(1)
    qc.cx(1, 2)
    qc.barrier()

    # Bell measurement on q0, q1
    qc.cx(0, 1)
    qc.h(0)
    qc.measure(0, cr_bell[0])
    qc.measure(1, cr_bell[1])
    qc.barrier()

    # Classically-controlled correction on q2
    with qc.if_test((cr_bell[1], 1)):
        qc.x(2)
    with qc.if_test((cr_bell[0], 1)):
        qc.z(2)

    qc.measure(2, cr_out[0])
    return qc


def reference_probability(theta: float) -> float:
    """Analytic P(measure 1) for Ry(theta)|0>, to check teleportation fidelity against."""
    return np.sin(theta / 2) ** 2


def run_on_ideal_simulator(qc: QuantumCircuit, shots: int = 4000) -> dict:
    sim = AerSimulator()
    result = sim.run(qc, shots=shots).result()
    return result.get_counts()


def run_on_noisy_backend(qc: QuantumCircuit, shots: int = 4000):
    """Transpile against a realistic IBM device topology and noise model, then run."""
    backend = FakeSherbrooke()
    noise_model = NoiseModel.from_backend(backend)

    transpiled = transpile(qc, backend=backend, optimization_level=2)
    sim = AerSimulator(noise_model=noise_model)
    result = sim.run(transpiled, shots=shots).result()
    return result.get_counts(), transpiled


def extract_p1_teleported(counts: dict) -> float:
    """From the counts dict, compute P(teleported qubit measured as 1)."""
    total = sum(counts.values())
    ones = sum(v for k, v in counts.items() if k.split(" ")[0].strip()[-1] == "1")
    return ones / total


if __name__ == "__main__":
    theta = 0.83
    qc = build_teleportation_circuit()

    expected = reference_probability(theta)
    print(f"Analytic expected P(1) for Ry({theta}): {expected:.4f}\n")

    ideal_counts = run_on_ideal_simulator(qc)
    p1_ideal = extract_p1_teleported(ideal_counts)
    print(f"Ideal simulator:  P(1) = {p1_ideal:.4f}  (error vs analytic: {abs(p1_ideal-expected):.4f})")

    noisy_counts, transpiled = run_on_noisy_backend(qc)
    p1_noisy = extract_p1_teleported(noisy_counts)
    print(f"Noisy (FakeSherbrooke, transpiled):  P(1) = {p1_noisy:.4f}  (error vs analytic: {abs(p1_noisy-expected):.4f})")

    print(f"\nOriginal circuit depth: {qc.depth()}, gate count: {sum(qc.count_ops().values())}")
    print(f"Transpiled circuit depth: {transpiled.depth()}, gate count: {sum(transpiled.count_ops().values())}")
    print("(Transpiled circuit is deeper because it's decomposed into the device's native gate set")
    print(" and routed to respect real qubit connectivity -- this overhead is exactly why")
    print(" resource estimation and control-system efficiency matter for real hardware.)")
