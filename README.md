# Qiskit Hardware Transpilation Demo — Quantum Teleportation

Quantum teleportation, transpiled against a realistic IBM device topology and noise
model, comparing ideal vs. hardware-realistic execution.

## Why I built this

During my QCIPU intensive at Fermilab, I worked with Qiskit circuit development and
executed custom circuits on IBM quantum hardware (`ibm_fez`). This repo reproduces
that circuit-to-hardware pipeline in a fully reproducible way: build a circuit,
transpile it against a real device's native gate set and qubit connectivity, and
measure how much that transpilation costs in circuit depth and gate count — which is
directly the kind of resource-estimation question I work on for magic-state
distillation overhead in my Fermilab research.

I use Qiskit's `FakeSherbrooke` backend (a simulator built from real IBM device
calibration snapshots) rather than live hardware access, so anyone can run this
without needing IBM Quantum credentials.

## What it does

1. Builds a standard 3-qubit teleportation circuit, with the input qubit prepared in
   a non-trivial state (`Ry(0.83)`) so the teleportation result is independently
   checkable against the analytic expected probability
2. Runs it on an ideal noiseless simulator
3. Transpiles it against `FakeSherbrooke`'s real qubit connectivity and native gate
   set, then runs it through a noise model built from that device's actual
   calibration data
4. Compares both results against the analytic expectation, and reports the circuit
   depth/gate count cost of transpilation

## Result

```
Analytic expected P(1) for Ry(0.83): 0.1626

Ideal simulator:  P(1) = 0.1565  (error vs analytic: 0.0061)
Noisy (FakeSherbrooke, transpiled):  P(1) = 0.1857  (error vs analytic: 0.0232)

Original circuit depth: 9, gate count: 13
Transpiled circuit depth: 20, gate count: 27
```

The ideal simulator matches theory closely (small deviation is shot noise). The
hardware-realistic run shows measurably more error, and the transpiled circuit is
more than double the depth of the logical circuit — entirely from decomposing into
the device's native gates and routing for real qubit connectivity. That overhead is
exactly why resource estimation matters before you ever touch real hardware.

## Usage

```bash
pip install -r requirements.txt
cd src
python teleportation_demo.py
```

## What I'd do next

- Sweep the input state angle and plot error vs. angle, to see if certain states are
  more noise-sensitive
- Compare `FakeSherbrooke` against other fake backends to see how topology choice
  affects transpiled depth
- Extend to actual IBM Quantum hardware access once credentials are available outside
  this portfolio context

## Files

- `src/teleportation_demo.py` — circuit construction, transpilation, ideal vs. noisy
  execution
