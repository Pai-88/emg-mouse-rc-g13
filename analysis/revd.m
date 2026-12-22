function p = revd()
%REVD  Component values of one EMG channel and the driven right leg, Rev D, and the transfer function of every stage.
p.name = {'R1a','R1b','R2a','R2b','C10','C8','C9','RG','kINA','R3','C1','R4','C2','R5','R6','R7','C3','C4','C19','R21','R22','R23','R24','R25','R26','R27','C20','R8','C5'};
p.nom  = [220e3 220e3 220e3 220e3 200e-12 10e-12 10e-12 10e3 1 9.1e3 1e-6 120e3 2.2e-9 10e3 120e3 15e3 47e-9 1e-9 1e-6 10e3 10e3 220e3 220e3 220e3 220e3 220e3 100e-9 33e3 10e-9];
R = 0.01; N = 0.05; X = 0.10;                     % 1 % resistors, 5 % C0G, 10 % X7R; INA129 gain error 0.4 %
p.tol  = [R R R R N N N R 0.004 R X R X R R R X N X R R R R R R R X R X];
v = p.nom; i = @(n) v(strcmp(p.name, n));
R1 = i('R1a') + i('R1b'); s = tf('s');
p.Gina = 1 + 49.4e3/i('RG');
p.Hrfi = 1/(1 + s*2*R1*(i('C10') + i('C8')/2));
p.H2   = -s*i('R4')*i('C1')/((1 + s*i('R3')*i('C1'))*(1 + s*i('R4')*i('C2')));
p.H3   = -(i('R6')/i('R5'))/(1 + s*i('C4')*(i('R6') + i('R7') + i('R6')*i('R7')/i('R5')) + s^2*i('C3')*i('C4')*i('R6')*i('R7'));
Rin4   = i('R21')*i('R23')/(i('R21') + i('R23'));
p.Hdc  = s*Rin4*i('C19')/(1 + s*Rin4*i('C19'));
p.Henv = 1/(1 + s*(i('R26') + i('R27'))*i('C20'));
p.Hrc  = 1/(1 + s*i('R8')*i('C5'));
p.Hlin = p.Hrfi*p.Gina*p.H2*p.H3;                 % electrodes to the low-pass output (LPO), the linear part
% final firmware (EMG_Mouse.ino): every 10 ms each value moves 8 % of the way to the new reading
p.Ts = 0.010; p.a = 0.08; z = tf('z', p.Ts); p.Hz = p.a/(1 - (1 - p.a)*z^-1);
% driven right leg
d.R1 = R1; d.C8 = 10e-12; d.R11 = 4.7e6; d.R13 = 100e3; d.R14 = 10e6; d.C7 = 2.2e-9; d.R15 = 2e6;
d.A0 = 2e5; d.wp = 2*pi*3e6/d.A0;                 % TL084, 3 MHz gain-bandwidth
d.Cs = 200e-12; d.Cin = 4e-12; d.Re = 50e3; d.Ce = 47e-9;      % ASSUMED: body to common, op-amp input, electrode and skin
p.drl = d;
end
