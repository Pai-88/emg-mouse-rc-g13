# Signals, control, Monte Carlo and animations

All of this is simulation of the Rev D circuit and the final firmware. None of it is a recording from a person or a bench measurement. Added 22 December 2026, after the demo.

Run everything from this folder:

```
matlab -batch "run_all"
```

| Script | What it does | Output |
|---|---|---|
| `s0_spice.m` | runs the circuit in ngspice: frequency response, one squeeze, a five-muscle sequence, 25 random builds | `spice/out/` (not in the repo, about 1 min to make) |
| `s1_signals_systems.m` | Bode, poles and zeros, impulse and step, every stage of a squeeze, spectrum, sampling, five muscles to cursor | `figures/01` to `07` |
| `s2_control.m` | five Simulink diagrams, driven right leg, user in the loop | `simulink/`, `figures/10` to `14` |
| `s3_monte_carlo.m` | 10,000 random channels and 10,000 random driven right leg loops | `figures/20` to `24` |
| `s4_animations.m` | six animations | `animations/` |

`revd.m` holds every component value. `firmware.m` is the final Arduino sketch rewritten as a simulation.

## Assumptions

| Item | Value used | Source |
|---|---|---|
| Muscle signal | noise, 1 mV rms before filtering | assumed |
| Signal picked up from a neighbouring forearm muscle | 0.25 of a full squeeze | assumed |
| Body to mains, body to circuit | 3 pF, 200 pF | assumed textbook values |
| Electrode and skin | 50 k in parallel with 47 nF | assumed |
| Human reaction, muscle lag | 150 ms, 50 ms | assumed |
| Op-amp | general model with TL084 bandwidth (3 MHz) and slew rate, not the maker's model | datasheet typical |
| Part tolerances | resistors 1 %, C0G 5 %, X7R 10 %, spread evenly over the range | nominal ratings |

In the final sketch the click channel can be switched off with the `USE` table. The simulation has all five channels on.

## Checks

- The transfer functions and ngspice agree within 0.05 dB up to 2 kHz.
- 25 of the random builds were repeated in ngspice and agree with the formula within 0.05 dB up to 1 kHz.
- The Simulink firmware diagram ends within 5 px of the full sketch simulation after a move of about 1,200 px.
