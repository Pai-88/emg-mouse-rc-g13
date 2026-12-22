* Rev D chain WITH the electrode leads (2 x 220k per lead, C10 200p, C8/C9 10p), values as params.
* electrode leads: R1+R17 and R2+R18 (2 x 220k each), C10 across the inputs, C8/C9 to GND
R1  ep_e xl1 {vR1a}
R17 xl1  ep  {vR1b}
R2  em_e xl2 {vR2a}
R18 xl2  em  {vR2b}
C10 ep em {vC10}
C8  ep 0 {vC8}
C9  em 0 {vC9}
* EMG mouse Rev D core: every stage referenced to GND, full-wave precision
* rectifier + envelope after the low-pass.
* Op amp: behavioural TL084-class block (GBW 3 MHz, slew 13 V/us, second pole 10 MHz,
* output swing to 1.5 V from each rail, 3 pF input capacitances). Not a vendor macromodel.
.model D1N4148 D(Is=2.52n Rs=0.568 N=1.752 Cjo=4p M=0.4 tt=20n Bv=100 Ibv=100u)
.model DCL D(Is=1e-12 N=0.5)
.subckt TL084X inp inn out vp vn vos=0
Vos inp ip2 {vos}
Cd ip2 inn 3p
Cp ip2 0 3p
Cn inn 0 3p
Bg 0 n1 I = 0.69m*tanh(v(ip2,inn)*1m/0.69m)
R1 n1 0 200Meg
C1 n1 0 53p
D1c n1 c1 DCL
V1c c1 0 13
D2c c2 n1 DCL
V2c c2 0 -13
E2 n2 0 n1 0 1
R2 n2 n3 1k
C2 n3 0 15.9p
Bo o1 0 V = min(max(v(n3), v(vn)+1.5), v(vp)-1.5)
Ro o1 out 150
.ends
Vp vp 0 12
Vn vn 0 -12
* 1 in-amp INA129, G = 1 + 49.4k/10k = 5.94, REF = GND
Eina ina 0 ep em {gina}
* 2 AC gain -13.2, high-pass 17.5 Hz
C1 ina a1 {vC1}
R3 a1 m2 {vR3}
R4 m2 s2o {vR4}
C2 m2 s2o {vC2}
XU2A 0 m2 s2o vp vn TL084X vos={vos2}
* 3 MFB low-pass, gain -12, f0 547 Hz, Q 0.92 
R5 s2o na {vR5}
C3 na 0 {vC3}
R6 na lpo {vR6}
R7 na m3 {vR7}
C4 m3 lpo {vC4}
XU2B 0 m3 lpo vp vn TL084X vos={vos3}
* 4 rectifier + envelope: C19 blocks the DC offset of stage 3, U2C half-wave (gain -1),
*   U2D sums LPO/220k + V1/110k into 440k || 100n  ->  ENV = 2 x |LPO|, 3.6 Hz
C19 lpo p {vC19}
R21 p n1 {vR21}
R22 n1 v1 {vR22}
D3 o1 n1 D1N4148
D2 v1 o1 D1N4148
XU2C 0 n1 o1 vp vn TL084X vos={vos4}
Cs1 n1 0 {cstray}
R23 p n2 {vR23}
R24 v1 n2 {vR24}
R25 v1 n2 {vR25}
R26 n2 x2 {vR26}
R27 x2 env {vR27}
C20 n2 env {vC20}
XU2D 0 n2 env vp vn TL084X vos={vos5}
Cs2 n2 0 {cstray}
* 5 output to the Leonardo
R8 env a0 {vR8}
C5 a0 0 {vC5}
