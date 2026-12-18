# Bench results, channel 1 (15 Dec 2026)

Dummy body (resistor network), no person attached. Test tone 1 mVpp at the input, made with a 100 k / 100 ohm divider. Multimeter readings.

| Test | Design | Measured |
|---|---|---|
| Supplies | +/-12 V | +11.9 / -11.8 V, 20 mA |
| Gain to low-pass output, 100 Hz | 920 | 0.33 V AC = 0.93 Vpp, gain about 930 |
| A0 for 1 mVpp at 100 Hz | 0.58 V | 0.58 V |
| High corner | 486 Hz | low-pass output at 500 Hz = 0.70 of its 100 Hz value |
| Low corner | 17 Hz | A0 at 20 Hz = 0.73 of its 100 Hz value |
| Rest noise, 10 s | 2 counts or less | about 2 counts peak |
| Kill switch (D2) | click released | pass |

Simulated values (ngspice, MATLAB/Simulink) are in `signals_and_systems.pdf` and `control_blocks.pdf`.
