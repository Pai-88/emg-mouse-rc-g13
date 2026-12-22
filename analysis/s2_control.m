% Control: Simulink block diagrams, driven-right-leg loop, and the user steering the cursor as a feedback loop.
here = fileparts(mfilename('fullpath')); cd(here); X = fullfile(here, 'simulink'); F = fullfile(here, 'figures'); O = fullfile(here, 'spice', 'out');
bdclose all; rep = {}; C = lines(7); G_ = [.45 .45 .45]; P = revd(); v = @(n) P.nom(strcmp(P.name, n));
R1 = 440e3; C10 = v('C10'); C8 = v('C8'); Gina = P.Gina; R3 = v('R3'); C1 = v('C1'); R4 = v('R4'); C2 = v('C2'); R5 = v('R5'); R6 = v('R6'); R7 = v('R7'); C3 = v('C3'); C4 = v('C4');
C19 = v('C19'); Rin4 = v('R21')*v('R23')/(v('R21') + v('R23')); Rf = v('R26') + v('R27'); C20 = v('C20'); R8 = v('R8'); C5 = v('C5'); R13 = P.drl.R13; R14 = P.drl.R14; C7 = P.drl.C7; R15 = P.drl.R15;
fa = 1/(2*pi*2*R1*(C10 + C8/2)); f1 = 1/(2*pi*R3*C1); f2 = 1/(2*pi*R4*C2); f0 = 1/(2*pi*sqrt(C3*C4*R6*R7)); Q = sqrt(C3*C4*R6*R7)/(C4*(R6 + R7 + R6*R7/R5));
fb = 1/(2*pi*Rin4*C19); fe = 1/(2*pi*Rf*C20); fc = 1/(2*pi*R8*C5); fd = 1/(2*pi*R14*C7);
Hrfi = P.Hrfi; H2 = P.H2; H3 = P.H3; Hdc = P.Hdc; Henv = P.Henv; Hrc = P.Hrc;

%% ===== model 1: one analogue channel, electrodes to the ADC =====
m = 'emg_channel'; newmodel(m); set_param(m, 'StopTime', '0.6', 'MaxStep', '2e-5');
y1 = 110; y2 = 300;
blk(m, 'simulink/Sources/In1', 'EMG in', 20, y1, 30, 14, {});
tfb(m, 'Input RC filter', 85, y1, 165, Hrfi, sprintf('1a  Lead RC filter\nR1, R2 2 x 220k, C10 2 x 100p'), ...
    '1 / (1 + s/\omega_a)', sprintf('f_a = %.0f Hz', fa));
blk(m, 'simulink/Math Operations/Gain', 'In-amp', 285, y1, 135, 56, {'Gain', num2str(Gina, 6)}, ...
    sprintf('1b  In-amp U1 INA129\nRG 10k, REF on GND'), 'G = 1 + 49.4k / R_G', sprintf('= %.2f', Gina));
tfb(m, 'AC gain', 455, y1, 225, H2, sprintf('2  AC gain, U2 half C\nR3 9.1k, C1 1u, R4 120k, C2 2.2n'), ...
    '-K_2 (s/\omega_1) / [(1 + s/\omega_1)(1 + s/\omega_2)]', sprintf('K_2 = %.1f,  f_1 = %.1f Hz,  f_2 = %.0f Hz', R4/R3, f1, f2));
tfb(m, 'Low-pass', 715, y1, 240, H3, sprintf('3  Low-pass (MFB), U2 half D\nR5 10k, R6 120k, R7 15k, C3 47n, C4 1n'), ...
    '-K_3 / (1 + s/(Q\omega_0) + s^2/\omega_0^2)', sprintf('K_3 = %.0f,  f_0 = %.0f Hz,  Q = %.2f', R6/R5, f0, Q));
blk(m, 'simulink/Sinks/Out1', 'LPO', 1000, y1, 30, 14, {});
tfb(m, 'DC block', 85, y2, 150, Hdc, sprintf('4a  DC block C19 1u\ninto R21 10k || R23 220k'), ...
    '(s/\omega_b) / (1 + s/\omega_b)', sprintf('f_b = %.1f Hz', fb));
blk(m, 'simulink/User-Defined Functions/Fcn', 'Rectify', 270, y2, 150, 56, {'Expr', '2*abs(u(1))'}, ...
    sprintf('4b  Full-wave rectifier\nU2 half A (D2, D3, R21, R22)\n+ summer half B (R23 to R25)'), '2 |x|', 'precision, no diode drop');
tfb(m, 'Envelope', 455, y2, 150, Henv, sprintf('4c  Envelope smoothing\nR26 + R27 440k || C20 100n'), ...
    '1 / (1 + s/\omega_e)', sprintf('f_e = %.1f Hz', fe));
tfb(m, 'RC to A0', 640, y2, 130, Hrc, sprintf('5  RC to A0\nR8 33k, C5 10n'), ...
    '1 / (1 + s/\omega_c)', sprintf('f_c = %.0f Hz', fc));
blk(m, 'simulink/Discontinuities/Saturation', 'ADC range', 850, y2, 70, 46, {'UpperLimit', '5', 'LowerLimit', '0'}, ...
    sprintf('Leonardo ADC input\n0 to 5 V'));
blk(m, 'simulink/Discrete/Zero-Order Hold', 'Sample', 960, y2, 70, 46, {'SampleTime', '0.01'}, ...
    sprintf('8 reads averaged\nevery 10 ms'));
blk(m, 'simulink/Discontinuities/Quantizer', 'ADC 10-bit', 1070, y2, 70, 46, {'QuantizationInterval', '5/1024'}, ...
    sprintf('10-bit ADC\n5 V / 1024 = 4.88 mV'));
blk(m, 'simulink/Sinks/Out1', 'A0 counts', 1190, y2, 30, 14, {});
wire(m, 'EMG in', 1, 'Input RC filter', 1);
wire(m, 'Input RC filter', 1, 'In-amp', 1);
wire(m, 'In-amp', 1, 'AC gain', 1, [], 'INA');
wire(m, 'AC gain', 1, 'Low-pass', 1, [], 'S2O');
wire(m, 'Low-pass', 1, 'LPO', 1, [], 'LPO');
D = pp(m, 'DC block', 'i', 1);
twig(m, [975 y1], 'DC block', 1, [975 205; 55 205; 55 D(2)]);
wire(m, 'DC block', 1, 'Rectify', 1, [], 'P');
wire(m, 'Rectify', 1, 'Envelope', 1);
wire(m, 'Envelope', 1, 'RC to A0', 1, [], 'ENV');
wire(m, 'RC to A0', 1, 'ADC range', 1, [], 'A0 volts');
wire(m, 'ADC range', 1, 'Sample', 1);
wire(m, 'Sample', 1, 'ADC 10-bit', 1);
wire(m, 'ADC 10-bit', 1, 'A0 counts', 1);
note(m, sprintf('One of the five EMG channels: electrodes to the Leonardo   (rev D,  %s12 V,  every stage referenced to GND)', char(177)), 20, 25);
note(m, sprintf('Midband gain %.2f x %.1f x %.0f = %.0f to LPO.   A0 = 2 |LPO| smoothed: a slow, positive envelope, 0 V at rest.', Gina, R4/R3, R6/R5, Gina*R4/R3*R6/R5), 20, y2 + 75, 11, 'normal');
tidy(m); save_system(m, fullfile(X, [m '.slx']));


%% ===== model 2: driven right leg. Body values ASSUMED: 3 pF to 230 V mains, 200 pF to circuit common =====
Cp = 3e-12; Cs = P.drl.Cs; Id = 230*2*pi*50*Cp; Hx = 1 - tf(-R14/R13, [R14*C7 1]);
m = 'drl_loop'; newmodel(m);
y1 = 110; y2 = 270;
blk(m, 'simulink/Sources/In1', 'Id', 20, y1, 30, 14, {});
blk(m, 'simulink/Math Operations/Sum', 'body node', 110, y1, 30, 30, {'Inputs', '|+-', 'IconShape', 'round'}, '');
blk(m, 'simulink/Continuous/Transfer Fcn', 'Body', 200, y1, 170, 56, {'Numerator', '1', 'Denominator', mat2str([Cs 0], 4)}, ...
    sprintf('Body to circuit common\nCs = %.0f pF (assumed)', Cs*1e12), '1 / (s C_s)', 'current in, voltage out');
blk(m, 'simulink/Sinks/Out1', 'Vcm', 720, y1, 30, 14, {});
blk(m, 'simulink/Math Operations/Gain', 'CM sense', 560, y2, 100, 50, {'Gain', '1', 'Orientation', 'left'}, ...
    sprintf('CM sense\nR11, R12 4.7M, U3B buffer'), 'x 1', 'input average');
[n_, d_] = tfdata(Hx, 'v');
blk(m, 'simulink/Continuous/Transfer Fcn', 'Across R15', 300, y2, 220, 56, ...
    {'Numerator', mat2str(n_(find(n_, 1):end), 5), 'Denominator', mat2str(d_, 5), 'Orientation', 'left'}, ...
    sprintf('DRL amp U3C, voltage across R15\nR13 100k, R14 10M, C7 2.2n'), ...
    '1 - H_d(s),   H_d = -100 / (1 + s/\omega_d)', sprintf('f_d = %.1f Hz', fd));
blk(m, 'simulink/Math Operations/Gain', 'REF lead', 160, y2, 100, 50, {'Gain', '1/2e6', 'Orientation', 'left'}, ...
    sprintf('REF lead\nR15 + R19 = 1M + 1M'), '1 / R_{15}', 'R_{15} = 2 M\Omega');
wire(m, 'Id', 1, 'body node', 1);
wire(m, 'body node', 1, 'Body', 1);
wire(m, 'Body', 1, 'Vcm', 1, [], 'Vcm');
D = pp(m, 'CM sense', 'i', 1);
twig(m, [690 y1], 'CM sense', 1, [690 D(2)]);
wire(m, 'CM sense', 1, 'Across R15', 1);
wire(m, 'Across R15', 1, 'REF lead', 1);
S = pp(m, 'REF lead', 'o', 1); D = pp(m, 'body node', 'i', 2);
add_line(m, [S; D(1) S(2); D]);
note(m, 'Driven right leg: the body common-mode voltage held down by negative feedback through the REF electrode', 20, 25);
note(m, sprintf('I_d = %.2f \\muA at 50 Hz (Cp 3 pF to 230 V, assumed).   Loop gain L(s) = (1 - H_d(s)) / (s C_s R_{15}).', Id*1e6), 20, 365, 11, 'normal');
tidy(m); save_system(m, fullfile(X, [m '.slx']));

%% ===== model 3: final firmware, one channel (up, pin A3), 100 passes per second =====
m = 'firmware_channel'; newmodel(m); y1 = 110; y2 = 330;
blk(m, 'simulink/Sources/In1', 'A3', 20, y1, 30, 14, {}, 'A3 counts');
blk(m, 'simulink/Math Operations/Bias', 'rest', 95, y1, 95, 50, {'Bias', '-rest'}, sprintf('Subtract rest\nmean of the first 2 s'), 'x - rest', '');
blk(m, 'simulink/Discontinuities/Saturation', 'pos', 235, y1, 55, 46, {'LowerLimit', '0', 'UpperLimit', '1023'}, sprintf('Rise only\nmax(x, 0)'));
blk(m, 'simulink/Math Operations/Gain', 'gain', 340, y1, 60, 46, {'Gain', '1.4'}, sprintf('GAIN\n1.4 (up)'));
blk(m, 'simulink/Discrete/Discrete Transfer Fcn', 'ema', 455, y1, 150, 56, {'Numerator', '[0.08 0]', 'Denominator', '[1 -0.92]', 'SampleTime', '0.01'}, sprintf('Smooth the level\n8 %% per 10 ms, 120 ms'), '0.08 / (1 - 0.92 z^{-1})', 'pole z = 0.92');
blk(m, 'simulink/Signal Routing/Switch', 'rise', 690, y1, 50, 70, {'Criteria', 'u2 > Threshold', 'Threshold', '30'}, sprintf('Above MIN_RISE 30?\nelse 0'));
blk(m, 'simulink/Sources/Constant', 'zero', 640, y1 + 23, 18, 18, {'Value', '0', 'SampleTime', '0.01'}, '');
blk(m, 'simulink/Math Operations/Divide', 'score', 850, y1 + 12, 50, 60, {'Inputs', '*/'}, 'sm / peak');
blk(m, 'simulink/Math Operations/MinMax', 'mx', 560, y2 - 95, 40, 40, {'Function', 'max', 'Inputs', '2'}, '');
blk(m, 'simulink/Discontinuities/Saturation', 'lim', 640, y2 - 95, 60, 40, {'LowerLimit', '120', 'UpperLimit', '600'}, 'Recent best squeeze, 120 to 600');
blk(m, 'simulink/Discrete/Unit Delay', 'dly', 470, y2 - 20, 40, 34, {'SampleTime', '0.01', 'InitialCondition', '120', 'Orientation', 'left'}, '');
blk(m, 'simulink/Math Operations/Gain', 'decay', 390, y2 - 85, 60, 40, {'Gain', '0.9995'}, 'slow decay');
blk(m, 'simulink/Discontinuities/Relay', 'hys', 60, y2 + 65, 120, 44, {'OnSwitchValue', '0.35', 'OffSwitchValue', '0.20', 'OnOutputValue', '1', 'OffOutputValue', '0'}, 'Hysteresis: on 0.35, off 0.20');
blk(m, 'simulink/User-Defined Functions/Fcn', 'law', 60, y2 + 150, 130, 48, {'Expr', '10*(u(1)-0.2)/0.8'}, 'Speed law', '10 (score - 0.2) / 0.8', '');
blk(m, 'simulink/Discontinuities/Saturation', 'cap', 225, y2 + 150, 50, 44, {'LowerLimit', '3', 'UpperLimit', '10'}, '3 to 10 px');
blk(m, 'simulink/Math Operations/Product', 'gate', 330, y2 + 100, 30, 60, {}, '');
blk(m, 'simulink/Discrete/Discrete Transfer Fcn', 'vema', 420, y2 + 100, 150, 56, {'Numerator', '[0.08 0]', 'Denominator', '[1 -0.92]', 'SampleTime', '0.01'}, sprintf('Smooth the speed\n8 %% per 10 ms, 120 ms'), '0.08 / (1 - 0.92 z^{-1})', 'pole z = 0.92');
blk(m, 'simulink/Discrete/Discrete Transfer Fcn', 'acc', 640, y2 + 100, 130, 56, {'Numerator', '[1 0]', 'Denominator', '[1 -1]', 'SampleTime', '0.01'}, sprintf('Moves add up\npole z = 1'), '1 / (1 - z^{-1})', 'integrator');
blk(m, 'simulink/Math Operations/Rounding Function', 'px', 830, y2 + 100, 60, 44, {'Operator', 'fix'}, sprintf('Whole pixels\nMouse.move'));
blk(m, 'simulink/Sinks/Out1', 'cursor', 950, y2 + 100, 30, 14, {}, 'Cursor up (px)');
wire(m, 'A3', 1, 'rest', 1); wire(m, 'rest', 1, 'pos', 1); wire(m, 'pos', 1, 'gain', 1); wire(m, 'gain', 1, 'ema', 1);
D = pp(m, 'rise', 'i', 1); S = pp(m, 'ema', 'o', 1); h = add_line(m, [S; 625 S(2); 625 D(2); D]); set_param(h, 'Name', 'sm');
twig(m, [625 S(2)], 'rise', 2, []); wire(m, 'zero', 1, 'rise', 3); wire(m, 'rise', 1, 'score', 1);
D = pp(m, 'mx', 'i', 1); twig(m, [625 S(2)], 'mx', 1, [625 y2 - 145; 535 y2 - 145; 535 D(2)]);
wire(m, 'decay', 1, 'mx', 2); wire(m, 'mx', 1, 'lim', 1); D = pp(m, 'score', 'i', 2); wire(m, 'lim', 1, 'score', 2, 790, 'peak');
S = pp(m, 'lim', 'o', 1); D = pp(m, 'dly', 'i', 1); add_line(m, [750 S(2); 750 D(2); D]);
S = pp(m, 'dly', 'o', 1); D = pp(m, 'decay', 'i', 1); add_line(m, [S; 365 S(2); 365 D(2); D]);
S = pp(m, 'score', 'o', 1); D = pp(m, 'hys', 'i', 1); h = add_line(m, [S; 1000 S(2); 1000 y2 + 20; 30 y2 + 20; 30 D(2); D]); set_param(h, 'Name', 'score');
D2 = pp(m, 'law', 'i', 1); add_line(m, [30 D(2); 30 D2(2); D2]);
wire(m, 'hys', 1, 'gate', 1, 300, 'active'); wire(m, 'law', 1, 'cap', 1); wire(m, 'cap', 1, 'gate', 2, 300); wire(m, 'gate', 1, 'vema', 1); wire(m, 'vema', 1, 'acc', 1, [], 'speed'); wire(m, 'acc', 1, 'px', 1); wire(m, 'px', 1, 'cursor', 1);
note(m, 'Final firmware, one channel: pin counts to cursor movement, one pass every 10 ms', 20, 20);
tidy(m);
% check: the diagram against the full sketch simulation, on the "up" squeeze of the five-muscle scenario
o = load(fullfile(O, 'firmware_run.mat')).o; k = o.t >= 2 & o.t <= 7.3; tin = o.t(k) - 2; xin = o.raw(k, 4); rest = mean(o.raw(o.t < 2, 4)); assignin('base', 'rest', rest); assignin('base', 'uin', [tin xin]);
set_param(m, 'StopTime', num2str(tin(end)), 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.01');
so = sim(m, 'LoadExternalInput', 'on', 'ExternalInput', 'uin', 'SaveOutput', 'on', 'SaveFormat', 'Dataset', 'ReturnWorkspaceOutputs', 'on'); y = so.yout.get(1).Values; save_system(m, fullfile(X, [m '.slx']));
yf = o.pos(k, 2); fig = newfig(16, 7.5); a = axes(fig); plot(a, tin + 2, yf, 'LineWidth', 2.6, 'Color', [C(1, :) .45]); hold(a, 'on'); plot(a, y.Time + 2, y.Data, '--', 'Color', C(2, :)); grid(a, 'on'); xlim(a, [4.8 7.3]); xlabel(a, 'Time (s)'); ylabel(a, 'Cursor up (px)'); legend(a, 'full sketch, five channels', 'Simulink diagram, this channel only', 'Location', 'southeast'); title(a, 'The block diagram moves the cursor like the sketch', 'FontWeight', 'normal'); save1(fig, F, '14_firmware_check');
rep{end+1} = sprintf('Firmware diagram against the full sketch simulation: final cursor %d and %d px', round(y.Data(end)), yf(end));

%% ===== model 5: all five channels =====
m = 'five_channels'; newmodel(m); y0 = 100; dy = 100; act = {'Click', 'Right', 'Left', 'Up', 'Down'}; mus = {'biceps', 'inner forearm', 'outer forearm', 'side of shoulder', 'triceps'}; brd = [1 2 2 3 3];
for k = 1:5
    y = y0 + (k-1)*dy; t = sprintf(' %d', k);
    sub(m, ['Muscle' t], 20, y, 130, 56, act{k}, mus{k}); sub(m, ['Electrodes' t], 190, y, 130, 56, 'Electrodes', 'one pair, 440k leads'); sub(m, ['Analogue' t], 360, y, 200, 56, sprintf('Analogue channel, board %d', brd(k)), 'x 920, 17 to 486 Hz, 2|x|, 3.6 Hz');
    sub(m, ['Pin' t], 600, y, 100, 56, sprintf('Leonardo A%d', k-1), '10 bit, 10 ms'); sub(m, ['Score' t], 740, y, 180, 56, 'Level to score', 'rest, gain, smooth, own peak');
    for q = {{'Muscle', 'Electrodes'}, {'Electrodes', 'Analogue'}, {'Analogue', 'Pin'}, {'Pin', 'Score'}}, wire(m, [q{1}{1} t], 1, [q{1}{2} t], 1); end
end
ym = y0 + 2*dy; sub(m, 'Winner', 980, ym, 150, 5*dy, 'Strongest wins', 'on 0.35, off 0.20'); for k = 2:5, add_block('simulink/Sources/In1', sprintf('%s/Winner/In%d', m, k)); end
sub(m, 'Speed', 1175, ym, 150, 60, 'Speed law', 'up to 12 px, smoothed'); sub(m, 'USB', 1370, ym, 130, 60, 'USB mouse', 'move, click'); blk(m, 'simulink/Sinks/Out1', 'Cursor', 1545, ym, 30, 14, {}, 'Cursor on screen');
for k = 1:5, wire(m, sprintf('Score %d', k), 1, 'Winner', k); end
wire(m, 'Winner', 1, 'Speed', 1); wire(m, 'Speed', 1, 'USB', 1); wire(m, 'USB', 1, 'Cursor', 1);
note(m, 'Five muscles, five channels, one mouse. The link from D2 to GND arms the output.', 20, 15); tidy(m); save_system(m, fullfile(X, [m '.slx']));

%% ===== model 4: the whole system as a closed loop (user in the loop) =====
m = 'system_loop'; newmodel(m);
y1 = 130; y2 = 245; S_ = 'simulink/Ports & Subsystems/Subsystem';
blk(m, 'simulink/Sources/In1', 'Target', 20, y1, 30, 14, {}, 'Target position');
blk(m, 'simulink/Math Operations/Sum', 'error', 95, y1, 30, 30, {'Inputs', '|+-', 'IconShape', 'round'}, '');
sub(m, 'User', 175, y1, 130, 56, 'User', 'sees the error, decides');
sub(m, 'Muscles', 350, y1, 130, 56, 'Muscles', 'two per axis');
blk(m, 'simulink/Math Operations/Sum', 'electrodes', 545, y1, 30, 30, {'Inputs', '++|', 'IconShape', 'round'}, '');
sub(m, 'Analogue channel', 615, y1, 215, 56, 'H_{ch}(s) + envelope', 'gain 920, 17 to 486 Hz, then 2|x|');
sub(m, 'Firmware', 875, y1, 170, 56, 'Firmware', 'smooth, strongest wins');
blk(m, 'simulink/Discrete/Discrete-Time Integrator', 'Cursor', 1120, y1, 80, 46, ...
    {'IntegratorMethod', 'Accumulation: Forward Euler', 'SampleTime', '0.01'}, sprintf('Cursor\nHID moves add up'));
blk(m, 'simulink/Sinks/Out1', 'Cursor position', 1290, y1, 30, 14, {});
sub(m, 'Eyes', 600, y2, 130, 50, 'Eyes', 'visual feedback', {'Orientation', 'left'});
blk(m, 'simulink/Sources/In1', 'Mains CM', 330, 65, 30, 14, {}, 'Mains pickup');
sub(m, 'DRL loop', 400, 65, 110, 40, 'DRL loop', 'drl\_loop.slx');
wire(m, 'Target', 1, 'error', 1);
wire(m, 'error', 1, 'User', 1, [], 'e');
wire(m, 'User', 1, 'Muscles', 1, [], 'intent');
wire(m, 'Muscles', 1, 'electrodes', 2, [], 'EMG');
wire(m, 'Mains CM', 1, 'DRL loop', 1);
wire(m, 'DRL loop', 1, 'electrodes', 1, [], 'residual Vcm');
wire(m, 'electrodes', 1, 'Analogue channel', 1);
wire(m, 'Analogue channel', 1, 'Firmware', 1, [], 'A0');
wire(m, 'Firmware', 1, 'Cursor', 1, [], 'px / 10 ms');
wire(m, 'Cursor', 1, 'Cursor position', 1, [], 'position');
D = pp(m, 'Eyes', 'i', 1);
twig(m, [1250 y1], 'Eyes', 1, [1250 D(2)]);
S = pp(m, 'Eyes', 'o', 1); D = pp(m, 'error', 'i', 2);
h = add_line(m, [S; D(1) S(2); D]); set_param(h, 'Name', 'seen position');
note(m, 'The whole system: the user closes the loop through the screen', 20, 10);
tidy(m); save_system(m, fullfile(X, [m '.slx']));


%% export the diagrams
nmx = {'five_channels', 'system_loop', 'emg_channel', 'drl_loop', 'firmware_channel'};
for k = 1:numel(nmx), set_param(nmx{k}, 'PaperPositionMode', 'auto', 'ShowPageBoundaries', 'off', 'ZoomFactor', 'FitSystem'); print(['-s' nmx{k}], '-dpng', '-r220', fullfile(X, [nmx{k} '.png'])); end
bdclose all;

%% ===== driven right leg: loop gain, common-mode voltage, root locus =====
d = P.drl; f = logspace(0, 5, 3000); r = drl_eval(d, f); M = drl_zpk(d); S = allmargin(M.L); pm = S.PhaseMargin(1); fpm = S.PMFrequency(1)/2/pi;
fig = newfig(19, 12); tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); semilogx(a, f, 20*log10(abs(r.L))); hold(a, 'on'); yline(a, 0, 'k--'); xline(a, 50, ':', '50 Hz'); plot(a, fpm, 0, 'o', 'Color', C(2, :), 'MarkerFaceColor', C(2, :)); grid(a, 'on'); ylabel(a, 'Loop gain (dB)'); title(a, sprintf('Driven right leg: crosses 0 dB at %.0f Hz with %.0f deg to spare', fpm, pm), 'FontWeight', 'normal');
a = nexttile(tl); ph = unwrap(angle(r.L))*180/pi; semilogx(a, f, ph); hold(a, 'on'); yline(a, -180, 'k--'); plot(a, [fpm fpm], [-180 -180 + pm], 'Color', C(2, :), 'LineWidth', 3); text(a, fpm*1.15, -180 + pm/2, sprintf('phase margin %.0f deg', pm), 'Color', C(2, :)); grid(a, 'on'); ylim(a, [-280 -60]); ylabel(a, 'Phase (deg)'); xlabel(a, 'Frequency (Hz)'); save1(fig, F, '10_drl_loop_gain');
fig = newfig(17, 9); a = axes(fig); loglog(a, f, abs(r.Zref)*Id*1e3, f, abs(r.Zcl)*Id*1e3); hold(a, 'on'); q = drl_eval(d, 50); vr = abs(q.Zref)*Id*1e3; vd = abs(q.Zcl)*Id*1e3; plot(a, [50 50], [vd vr], 'ko', 'MarkerFaceColor', 'k', 'HandleVisibility', 'off'); text(a, 60, vr*1.25, sprintf('%.0f mV', vr)); text(a, 60, vd*.75, sprintf('%.0f mV', vd)); grid(a, 'on'); xlim(a, [1 1e4]); ylim(a, [1 2000]); xlabel(a, 'Frequency of the interference (Hz)'); ylabel(a, 'Body voltage (mV)'); legend(a, 'plain reference electrode', 'driven right leg', 'Location', 'northeast'); title(a, sprintf('Mains on the body at 50 Hz: %.0f times smaller (assumed body values)', vr/vd), 'FontWeight', 'normal'); save1(fig, F, '11_drl_mains_on_body');
g = allmargin(M.T); ok = g.GainMargin > 1; [kc, ii] = min(g.GainMargin(ok)); fk = g.GMFrequency(ok)/2/pi; fcr = fk(ii); kv = logspace(-3, log10(kc*4), 4000); rl = rlocus(M.T, kv); u = 2*pi*1e3;
fig = newfig(19, 10.5); a = axes(fig); hold(a, 'on'); patch(a, [0 1.5 1.5 0], [-4.5 -4.5 4.5 4.5], C(2, :), 'FaceAlpha', .06, 'EdgeColor', 'none', 'HandleVisibility', 'off'); for j = 1:size(rl, 1), h = plot(a, real(rl(j, :))/u, imag(rl(j, :))/u, 'Color', C(1, :), 'HandleVisibility', 'off'); end, h.HandleVisibility = 'on'; h.DisplayName = 'path of the poles as the gain rises';
po = pole(M.T)/u; p1 = pole(feedback(M.T, 1))/u; plot(a, real(po), imag(po), 'x', 'Color', G_, 'MarkerSize', 11, 'LineWidth', 1.6, 'DisplayName', 'no drive'); plot(a, real(p1), imag(p1), 's', 'Color', C(5, :), 'MarkerFaceColor', C(5, :), 'MarkerSize', 7, 'DisplayName', 'as built'); plot(a, [0 0], [fcr -fcr]/1e3, 'kd', 'MarkerFaceColor', 'y', 'MarkerSize', 8, 'DisplayName', sprintf('oscillates at %.1f times the gain', kc)); xline(a, 0, 'k', 'HandleVisibility', 'off'); yline(a, 0, 'k', 'HandleVisibility', 'off'); xlim(a, [-3 1.5]); ylim(a, [-4.5 4.5]); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Real part / 2\pi (kHz)'); ylabel(a, 'Imaginary part / 2\pi (kHz)'); legend(a, 'Location', 'southwest', 'FontSize', 8); title(a, sprintf('Root locus of the driven right leg: %.0f dB of gain in hand', 20*log10(kc)), 'FontWeight', 'normal'); save1(fig, F, '12_drl_root_locus');
rep{end+1} = sprintf('Driven right leg (body and electrodes ASSUMED): crossover %.0f Hz, phase margin %.1f deg, unstable at %.1f times the gain (%.1f dB, %.2f kHz). Body voltage at 50 Hz %.0f mV with a plain reference, %.1f mV driven', fpm, pm, kc, 20*log10(kc), fcr/1e3, vr, vd);

%% ===== the user as part of the loop. Human model ASSUMED: 150 ms reaction, 50 ms muscle lag =====
s = tf('s'); th = .15; tm = .05; tf1 = -P.Ts/log(1 - P.a); [n_, d_] = pade(th, 3); slope = 10/0.8/P.Ts;             % px/s per unit of score
Gu = tf(n_, d_)/(tm*s + 1)*P.Henv/(tf1*s + 1)^2*slope/s; g = allmargin(Gu); [Kc, ii] = min(g.GainMargin(g.GainMargin > 0)); w = g.GMFrequency(g.GainMargin > 0); wc = w(ii); rl = rlocus(Gu, logspace(-6, log10(Kc*5), 3000)); tot = th + tm + 1/(2*pi*fe) + 2*tf1;
fig = newfig(19, 9.5); tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); hold(a, 'on'); patch(a, [0 5 5 0], [-12 -12 12 12], C(2, :), 'FaceAlpha', .06, 'EdgeColor', 'none', 'HandleVisibility', 'off'); for j = 1:size(rl, 1), plot(a, real(rl(j, :)), imag(rl(j, :)), 'Color', C(1, :), 'HandleVisibility', 'off'); end
Kk = Kc*[1/5 1/2 0.95]; nmk = {'calm user', 'eager user', 'over-reacting user'}; pz = pole(Gu); plot(a, real(pz), imag(pz), 'x', 'Color', G_, 'MarkerSize', 10, 'LineWidth', 1.5, 'HandleVisibility', 'off'); cc = C([5 1 2], :); for j = 1:3, pn = pole(feedback(Kk(j)*Gu, 1)); plot(a, real(pn), imag(pn), 's', 'Color', cc(j, :), 'MarkerFaceColor', cc(j, :), 'DisplayName', nmk{j}); end
xline(a, 0, 'k', 'HandleVisibility', 'off'); yline(a, 0, 'k', 'HandleVisibility', 'off'); xlim(a, [-15 5]); ylim(a, [-12 12]); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Real part (1/s)'); ylabel(a, 'Imaginary part (rad/s)'); legend(a, 'Location', 'west', 'FontSize', 8); title(a, 'Poles move right as the user pushes harder', 'FontWeight', 'normal');
a = nexttile(tl); hold(a, 'on'); tt = 0:.02:12; for j = 1:3, plot(a, tt, 200*step(feedback(Kk(j)*Gu, 1), tt), 'Color', cc(j, :), 'DisplayName', nmk{j}); end, yline(a, 200, 'k--', 'target', 'HandleVisibility', 'off'); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Time (s)'); ylabel(a, 'Cursor (px)'); legend(a, 'Location', 'southeast', 'FontSize', 8); title(a, 'Reaching a target 200 px away', 'FontWeight', 'normal'); save1(fig, F, '13_user_in_the_loop');
rep{end+1} = sprintf('User in the loop (human model ASSUMED): lags add up to %.0f ms, cursor wobbles at %.2f Hz if the user reacts at %.4f of full squeeze per px', tot*1e3, wc/2/pi, Kc);
writelines(rep, fullfile(here, 'results_control.txt')); fprintf('%s\n', rep{:});

%% ---------- helpers ----------
function newmodel(m)
    new_system(m); open_system(m, 'loadonly');
    set_param(m, 'ShowPortDataTypes', 'off', 'ShowLineDimensions', 'off');
end

function b = blk(m, lib, name, x, y, w, h, params, label, l1, l2)
    % x = left edge, y = centre line; label = text under the block (block name shown)
    b = [m '/' name];
    add_block(lib, b, 'Position', [x, y - h/2, x + w, y + h/2], params{:});
    if nargin >= 9 && ~isempty(label)
        set_param(b, 'Name', label); b = [m '/' strrep(label, '/', '//')];
        set_param(b, 'Tag', name);
    elseif nargin >= 9
        set_param(b, 'ShowName', 'off');
    end
    if nargin >= 10, icon(b, l1, l2); end
end

function tfb(m, name, x, y, w, H, label, l1, l2)
    [n, d] = tfdata(H, 'v');
    n = n(find(abs(n) > 0, 1):end);
    blk(m, 'simulink/Continuous/Transfer Fcn', name, x, y, w, 56, {'Numerator', mat2str(n, 6), 'Denominator', mat2str(d, 6)}, label, l1, l2);
end

function sub(m, name, x, y, w, h, l1, l2, extra)
    if nargin < 9, extra = {}; end
    blk(m, 'simulink/Ports & Subsystems/Subsystem', name, x, y, w, h, extra, name);
    b = [m '/' name];
    set_param(b, 'ShowName', 'off');
    icon(b, l1, l2);
end

function icon(b, l1, l2)
    try
        mk = Simulink.Mask.get(b);
        if isempty(mk), mk = Simulink.Mask.create(b); end
        mk.IconUnits = 'normalized';
        q = @(s) strrep(s, '''', '''''');
        if isempty(l2)
            mk.Display = sprintf('text(0.5,0.5,''%s'',''horizontalAlignment'',''center'',''texmode'',''on'');', q(l1));
        else
            mk.Display = sprintf(['text(0.5,0.66,''%s'',''horizontalAlignment'',''center'',''texmode'',''on'');' ...
                'text(0.5,0.27,''%s'',''horizontalAlignment'',''center'',''texmode'',''on'');'], q(l1), q(l2));
        end
    catch err
        warning('icon:%s', '%s: %s', b, err.message);
    end
end

function b = find1(m, name)
    % a block by its original short name (Tag) or its displayed name
    hits = find_system(m, 'SearchDepth', 1, 'Tag', name);
    hits = hits(~strcmp(hits, m));
    if isempty(hits), b = [m '/' strrep(name, '/', '//')]; else, b = hits{1}; end
end

function P = pp(m, name, kind, i)
    ph = get_param(find1(m, name), 'PortHandles');
    if kind == 'o', h = ph.Outport(i); else, h = ph.Inport(i); end
    P = get_param(h, 'Position');
end

function s = portside(b, D)
    p = get_param(b, 'Position');
    if abs(D(1) - p(1)) < 3, s = 'left'; elseif abs(D(1) - p(3)) < 3, s = 'right';
    elseif abs(D(2) - p(2)) < 3, s = 'top'; else, s = 'bottom'; end
end

function h = wire(m, a, ap, b, bp, mid, label)
    % straight when aligned; scalar mid = x of the vertical jog; matrix mid = explicit points
    S = pp(m, a, 'o', ap); D = pp(m, b, 'i', bp);
    if nargin < 6, mid = []; end
    if isscalar(mid)
        mid = [mid S(2); mid D(2)];
    elseif isempty(mid) && abs(S(2) - D(2)) > 0.5
        side = portside(find1(m, b), D);
        if any(strcmp(side, {'top', 'bottom'}))
            mid = [D(1) S(2)];
        else
            xm = round((S(1) + D(1))/2); mid = [xm S(2); xm D(2)];
        end
    end
    h = add_line(m, [S; mid; D]);
    if nargin >= 7 && ~isempty(label), set_param(h, 'Name', label); end
end

function twig(m, P0, b, bp, mid)
    % branch from a point on an existing line
    D = pp(m, b, 'i', bp);
    add_line(m, [P0; mid; D]);
end

function note(m, txt, x, y, fsz, fw)
    if nargin < 5, fsz = 14; end
    if nargin < 6, fw = 'bold'; end
    try
        a = Simulink.Annotation(m, txt);
    catch
        a = Simulink.Annotation([m '/' strrep(txt, '/', '//')]);
    end
    try, a.Interpreter = 'tex'; catch, end
    try, a.Position = [x y x + 900 y + 20]; catch, a.Position = [x y]; end
    a.FontSize = fsz; a.FontWeight = fw; a.HorizontalAlignment = 'left'; a.FontName = 'Helvetica';
end

function tidy(m)
    bs = find_system(m, 'SearchDepth', 1, 'Type', 'block');
    for k = 1:numel(bs)
        if strcmp(bs{k}, m), continue; end
        set_param(bs{k}, 'FontName', 'Helvetica', 'FontSize', 11);
    end
    ls = find_system(m, 'SearchDepth', 1, 'FindAll', 'on', 'Type', 'line');
    for k = 1:numel(ls)
        set_param(ls(k), 'FontName', 'Helvetica', 'FontSize', 10);
    end
end
