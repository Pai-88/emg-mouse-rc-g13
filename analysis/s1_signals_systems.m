% Signals and systems: one EMG channel from the electrodes to the smoothed value inside the firmware.
here = fileparts(mfilename('fullpath')); cd(here); F = fullfile(here, 'figures'); O = fullfile(here, 'spice', 'out'); p = revd(); rep = {};
C = lines(7); G = [.45 .45 .45];

%% 1 Bode plot of each stage: transfer function against the circuit simulation
A = readmatrix(fullfile(O, 'ac_nominal.txt')); f = A(:, 1); H = {p.Hrfi*p.Gina, p.Hrfi*p.Gina*p.H2, p.Hlin}; nm = {'after the in-amp', 'after the gain stage', 'after the low-pass (LPO)'};
fig = newfig(19, 14); tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
a = nexttile(tl); hold(a, 'on'); b = nexttile(tl); hold(b, 'on');
for k = 1:3
    R = squeeze(freqresp(H{k}, f, 'Hz'));
    plot(a, f, 20*log10(abs(R)), 'Color', C(k, :), 'DisplayName', nm{k}); j = 1:18:numel(f);
    plot(a, f(j), 20*log10(A(j, 1 + k)), 'o', 'Color', C(k, :), 'MarkerSize', 4, 'HandleVisibility', 'off');
    plot(b, f, unwrap(angle(R))*180/pi, 'Color', C(k, :));
end
plot(a, NaN, NaN, 'ko', 'MarkerSize', 4, 'DisplayName', 'circles: ngspice circuit simulation');
g = squeeze(abs(freqresp(p.Hlin, f, 'Hz'))); g0 = abs(evalfr(p.Hlin, 2j*pi*100)); ff = logspace(0, 4, 40001); gg = squeeze(abs(freqresp(p.Hlin, ff, 'Hz'))); in = ff(gg >= g0/sqrt(2)); band = [in(1) in(end)];
xline(a, band, ':', compose('%.0f Hz', band), 'LabelVerticalAlignment', 'bottom', 'HandleVisibility', 'off');
set([a b], 'XScale', 'log', 'XLim', [1 1e4], 'Box', 'on'); grid(a, 'on'); grid(b, 'on'); ylim(a, [-10 65]); ylabel(a, 'Gain (dB)'); ylabel(b, 'Phase (deg)'); xlabel(b, 'Frequency (Hz)'); legend(a, 'Location', 'south', 'FontSize', 8);
title(a, sprintf('One channel: gain %.0f at 100 Hz, passband %.0f to %.0f Hz', g0, band), 'FontWeight', 'normal');
save1(fig, F, '01_stage_bode'); gs = interp1(f, A(:, 4), 100); ex = max(abs(20*log10(A(f < 2000, 4)./g(f < 2000))));
rep{end+1} = sprintf('Gain at 100 Hz: H(s) %.1f, ngspice %.1f. Passband (-3 dB re 100 Hz) %.1f to %.0f Hz. Largest H(s) to ngspice difference below 2 kHz: %.2f dB', g0, gs, band, ex);

%% 2 Poles and zeros
P = pole(p.Hlin)/2/pi; Z = zero(p.Hlin)/2/pi; Pe = [pole(p.Hdc); pole(p.Henv); pole(p.Hrc)]/2/pi;
fig = newfig(17, 11.5); a = axes(fig); hold(a, 'on'); grid(a, 'on'); box(a, 'on'); xline(a, 0, 'k'); yline(a, 0, 'k');
patch(a, [0 120 120 0], [-700 -700 700 700], [.85 .325 .098], 'FaceAlpha', .06, 'EdgeColor', 'none');
q1 = plot(a, real(P), imag(P), 'x', 'Color', C(2, :), 'MarkerSize', 12, 'LineWidth', 2); q2 = plot(a, real(Z), imag(Z), 'o', 'Color', C(1, :), 'MarkerSize', 10, 'LineWidth', 1.6); q3 = plot(a, real(Pe), imag(Pe), 'x', 'Color', G, 'MarkerSize', 10, 'LineWidth', 1.6);
w0 = abs(P(imag(P) > 1)); Q = w0/(-2*real(P(imag(P) > 1))); text(a, real(P(imag(P) > 1)) - 25, imag(P(imag(P) > 1)), sprintf('low-pass pair\nf_0 = %.0f Hz, Q = %.2f', w0, Q), 'HorizontalAlignment', 'right');
r = sort(real(P(abs(imag(P)) < 1))); lb = {'electrode lead RC', 'C2 across R4', 'high-pass'}; dy = [85 85 110];
for k = 1:3, text(a, min(r(k), -60), dy(k), sprintf('%s\n%.*f Hz', lb{k}, k == 3, -r(k)), 'HorizontalAlignment', 'center', 'Color', C(2, :), 'FontSize', 9); end
text(a, 60, 560, 'unstable', 'HorizontalAlignment', 'center', 'Color', C(2, :), 'FontSize', 9); xlim(a, [-1000 120]); ylim(a, [-700 700]); xlabel(a, 'Real part / 2\pi (Hz)'); ylabel(a, 'Imaginary part / 2\pi (Hz)');
legend([q1 q2 q3], {'poles, electrodes to LPO', 'zero at DC', 'poles after the rectifier'}, 'Location', 'southwest', 'FontSize', 8); title(a, 'All poles are on the left, so the channel is stable', 'FontWeight', 'normal');
save1(fig, F, '02_poles_zeros'); rep{end+1} = ['Poles (Hz): ' strjoin(compose('%.1f%+.1fj', real(P), imag(P)), ', ')];

%% 3 Impulse and step response
t = (0:2e-5:.08)'; hi = impulse(p.Hlin, t); hs = step(p.Hlin*1e-3, t);
fig = newfig(19, 8.5); tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); plot(a, t(t < .015)*1e3, hi(t < .015)/1e3); grid(a, 'on'); xlabel(a, 'Time (ms)'); ylabel(a, 'h(t) (10^3 / s)'); title(a, 'Impulse response, electrodes to LPO', 'FontWeight', 'normal');
a = nexttile(tl); plot(a, t*1e3, hs); grid(a, 'on'); xlabel(a, 'Time (ms)'); ylabel(a, 'LPO (V)'); title(a, 'A 1 mV step dies away: DC offset is blocked', 'FontWeight', 'normal'); save1(fig, F, '03_impulse_step');

%% 4 One muscle burst at every node (ngspice)
B = readmatrix(fullfile(O, 'burst.txt')); tb = B(:, 1); lab = {'Electrodes (mV)', 'In-amp (mV)', 'Gain stage (V)', 'Low-pass LPO (V)', 'Half-wave (V)', 'Envelope (V)', 'Pin A0 (V)'}; sc = [1e3 1e3 1 1 1 1 1]; col = [1 1 1 1 2 5 5];
fig = newfig(19, 21); tl = tiledlayout(fig, 7, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
for k = 1:7
    a = nexttile(tl); plot(a, tb, B(:, k+1)*sc(k), 'Color', C(col(k), :), 'LineWidth', .5); grid(a, 'on'); xlim(a, [.6 2.6]); ylabel(a, lab{k}, 'FontSize', 9); if k < 7, a.XTickLabel = []; else, xlabel(a, 'Time (s)'); end, if k == 1, title(a, 'Muscle on from 1.0 to 2.0 s', 'FontWeight', 'normal'); end
    z = tb >= 1.5 & tb <= 1.53; a = nexttile(tl); plot(a, (tb(z) - 1.5)*1e3, B(z, k+1)*sc(k), 'Color', C(col(k), :), 'LineWidth', 1); grid(a, 'on'); xlim(a, [0 30]); if k < 7, a.XTickLabel = []; else, xlabel(a, 'Time from 1.5 s (ms)'); end, if k == 1, title(a, 'Zoom: 30 ms', 'FontWeight', 'normal'); end
end
save1(fig, F, '04_burst_every_stage'); on = tb > 1.3 & tb < 2; rep{end+1} = sprintf('Burst: electrodes %.2f mV rms, LPO %.2f V rms, A0 %.2f V mean', rms(B(on, 2))*1e3, rms(B(on, 5)), mean(B(on, 8)));

%% 5 Spectrum in, spectrum out, and the transfer function recovered from the signals alone
fs = 1/(tb(2) - tb(1)); x = B(on, 2); y = B(on, 5); N = 4096; [Px, fp] = pwelch(x, hann(N), N/2, N, fs); Py = pwelch(y, hann(N), N/2, N, fs); [Txy, ft] = tfestimate(x, y, hann(N), N/2, N, fs); cxy = mscohere(x, y, hann(N), N/2, N, fs);
fig = newfig(19, 9); tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); semilogx(a, fp, 10*log10(Px), fp, 10*log10(Py)); grid(a, 'on'); xlim(a, [10 2000]); ylim(a, [-125 -10]); legend(a, 'electrodes', 'LPO', 'Location', 'east'); xlabel(a, 'Frequency (Hz)'); ylabel(a, 'Power density (dB V^2/Hz)'); title(a, 'Spectrum before and after', 'FontWeight', 'normal');
a = nexttile(tl); ok = cxy > .9 & ft > 10 & ft < 2000; semilogx(a, ft(ok), 20*log10(abs(Txy(ok))), 'o', 'MarkerSize', 4, 'Color', C(2, :)); hold(a, 'on'); plot(a, ff, 20*log10(gg), 'Color', C(1, :)); grid(a, 'on'); xlim(a, [10 2000]); ylim(a, [20 65]); legend(a, 'estimated from the burst', 'H(s)', 'Location', 'southwest'); xlabel(a, 'Frequency (Hz)'); ylabel(a, 'Gain (dB)'); title(a, 'System identified from its signals', 'FontWeight', 'normal'); save1(fig, F, '05_spectrum');

%% 6 Sampling and digital smoothing: envelope, 100 Hz loop, exponential average
Fs = 1/p.Ts; fz = linspace(.05, 200, 8000); He = squeeze(abs(freqresp(p.Henv*p.Hrc, fz, 'Hz')))'; Hd = squeeze(abs(freqresp(p.Hz, 2*pi*min(mod(fz, Fs), Fs - mod(fz, Fs)))))';
fig = newfig(19, 9.5); tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); plot(a, fz, 20*log10(He), fz, 20*log10(Hd), fz, 20*log10(He.*Hd)); hold(a, 'on'); xline(a, Fs/2, 'k:', 'Nyquist 50 Hz', 'LabelVerticalAlignment', 'bottom', 'HandleVisibility', 'off'); xline(a, Fs, 'k--', 'f_s 100 Hz', 'LabelVerticalAlignment', 'bottom', 'HandleVisibility', 'off'); grid(a, 'on'); ylim(a, [-85 3]); xlabel(a, 'Ripple frequency at the rectifier (Hz)'); ylabel(a, 'Gain (dB)'); legend(a, {'analogue envelope 3.6 Hz', 'firmware smoothing (repeats every f_s)', 'both'}, 'Location', 'southoutside', 'FontSize', 8); title(a, 'The analogue envelope is the anti-alias filter', 'FontWeight', 'normal');
a = nexttile(tl); th = linspace(0, 2*pi, 400); plot(a, cos(th), sin(th), 'k-', 'LineWidth', 1); hold(a, 'on'); plot(a, 1 - p.a, 0, 'x', 'MarkerSize', 13, 'LineWidth', 2.2, 'Color', C(2, :)); plot(a, 0, 0, 'o', 'MarkerSize', 10, 'LineWidth', 1.6, 'Color', C(1, :)); axis(a, 'equal'); xlim(a, [-1.15 1.15]); ylim(a, [-1.15 1.15]); grid(a, 'on'); text(a, .87, .16, sprintf('pole z = %.2f', 1 - p.a), 'HorizontalAlignment', 'right', 'Color', C(2, :)); text(a, -.08, -.14, 'zero', 'HorizontalAlignment', 'right', 'Color', C(1, :)); xlabel(a, 'Re(z)'); ylabel(a, 'Im(z)'); title(a, 'y[n] = 0.92 y[n-1] + 0.08 x[n]: pole inside the circle', 'FontWeight', 'normal'); save1(fig, F, '06_sampling_zplane');
tau = -p.Ts/log(1 - p.a); at = @(q) 20*log10(squeeze(abs(freqresp(p.Henv*p.Hrc, q, 'Hz')))); rep{end+1} = sprintf('Firmware smoothing: pole z = %.2f, time constant %.0f ms, corner %.2f Hz. Analogue envelope at 50 Hz %.1f dB, at 100 Hz %.1f dB', 1 - p.a, tau*1e3, 1/(2*pi*tau), at(50), at(100));

%% 7 Five muscles through the final firmware (ngspice pins into the simulated sketch)
[tt, V] = load5(O); o = firmware(tt, V); S = load(fullfile(O, 'scenario.mat')); nm5 = {'click (biceps)', 'right (inner forearm)', 'left (outer forearm)', 'up (side of shoulder)', 'down (triceps)'}; save(fullfile(O, 'firmware_run.mat'), 'o');
fig = newfig(19, 19); tl = tiledlayout(fig, 4, 1, 'TileSpacing', 'compact', 'Padding', 'compact'); ax = gobjects(4, 1); for k = 1:4, ax(k) = nexttile(tl); hold(ax(k), 'on'); grid(ax(k), 'on'); box(ax(k), 'on'); end
for k = 1:4, for q = 1:size(S.seq, 1), xregion(ax(k), S.seq{q, 2}, S.seq{q, 3}, 'FaceColor', C(S.seq{q, 1}, :), 'FaceAlpha', .10, 'HandleVisibility', 'off'); end, end
for i = 1:5, plot(ax(1), tt(1:20:end), V(1:20:end, i), 'Color', C(i, :), 'LineWidth', .8, 'DisplayName', nm5{i}); plot(ax(2), o.t, o.score(:, i), 'Color', C(i, :)); end
yline(ax(2), .35, '--', 'on 0.35', 'Color', G); yline(ax(2), .20, ':', 'off 0.20', 'Color', G, 'LabelVerticalAlignment', 'bottom'); stairs(ax(3), o.t, o.active, 'k'); set(ax(3), 'YTick', [-1 1:5], 'YTickLabel', {'none', 'click', 'right', 'left', 'up', 'down'}, 'YLim', [-1.6 5.6]);
plot(ax(4), o.t, o.pos(:, 1), o.t, o.pos(:, 2)); legend(ax(4), 'x', 'y', 'Location', 'northwest'); ylabel(ax(1), 'Pins (V)'); ylabel(ax(2), 'Score'); ylabel(ax(3), 'Winner'); ylabel(ax(4), 'Cursor (px)'); xlabel(ax(4), 'Time (s)'); set(ax, 'XLim', [0 S.Tend]); lg = legend(ax(1), 'Orientation', 'horizontal', 'NumColumns', 3, 'FontSize', 8); lg.Layout.Tile = 'north'; save1(fig, F, '07_five_muscles_to_cursor');
for q = 1:size(S.seq, 1), w = o.t > S.seq{q, 2} & o.t < S.seq{q, 3} + .4; ac = o.active(w); ac = ac(ac > 0); i0 = find(o.t > S.seq{q, 2} & o.active == S.seq{q, 1}, 1); i1 = find(w, 1); i2 = find(w, 1, 'last'); rep{end+1} = sprintf('Firmware: %s squeeze recognised %.0f%% of the active time, after %.0f ms; cursor moved (%+d, %+d) px', nm5{S.seq{q, 1}}, 100*mean(ac == S.seq{q, 1}), (o.t(i0) - S.seq{q, 2})*1e3, o.pos(i2, :) - o.pos(i1, :)); end %#ok<SAGROW>
writelines(rep, fullfile(here, 'results_signals.txt')); fprintf('%s\n', rep{:});
