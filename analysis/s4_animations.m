% Animations. Every curve comes from the circuit simulation or the models of the other scripts; nothing here is a recording.
here = fileparts(mfilename('fullpath')); cd(here); O = fullfile(here, 'spice', 'out'); A = fullfile(here, 'animations'); C = lines(7); G = [.45 .45 .45]; p = revd();
if ~exist('which_', 'var'), which_ = 1:6; end

%% 1 One squeeze through the channel
if any(which_ == 1)
B = readmatrix(fullfile(O, 'burst.txt')); t = B(:, 1); sig = {B(:, 2)*1e3, B(:, 3)*1e3, B(:, 5), 2*abs(B(:, 5) - mean(B(t < .9, 5))), B(:, 8)}; nm = {'Electrodes (mV)', 'In-amp x 5.94 (mV)', 'Filtered x 920 (V)', 'Rectified (V)', 'Envelope, pin A0 (V)'}; cl = C([1 1 1 2 5], :); yl = [2.6 15 2 4 1.2];
[fg, vw] = open_(A, '01_signal_path', 24); tl = tiledlayout(fg, 5, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); W = .12; h1 = gobjects(5, 1); h2 = h1; ax = h1; ln = h1;
for k = 1:5
    lo = -yl(k)*(k < 4) - .04*yl(k)*(k > 3); bx = nexttile(tl); plot(bx, t(1:10:end), sig{k}(1:10:end), 'Color', [.85 .85 .85]); hold(bx, 'on'); h1(k) = plot(bx, NaN, NaN, 'Color', cl(k, :), 'LineWidth', .7); ln(k) = xline(bx, .8, 'k'); xlim(bx, [.8 2.6]); ylim(bx, [lo yl(k)]); grid(bx, 'on'); ylabel(bx, nm{k}, 'FontSize', 8);
    ax(k) = nexttile(tl); h2(k) = plot(ax(k), t, sig{k}, 'Color', cl(k, :), 'LineWidth', 1.2); ylim(ax(k), [lo yl(k)]); grid(ax(k), 'on');
    if k < 5, bx.XTickLabel = []; ax(k).XTickLabel = []; else, xlabel(bx, 'Time (s)'); xlabel(ax(k), 'The last 0.12 s'); end, if k == 1, title(bx, 'One squeeze, 1.0 to 2.0 s', 'FontWeight', 'normal'); title(ax(k), 'Close up', 'FontWeight', 'normal'); end
end
for T = linspace(.9, 2.55, 200), s = t <= T & t > .8; for k = 1:5, set(h1(k), 'XData', t(s), 'YData', sig{k}(s)); ln(k).Value = T; xlim(ax(k), [T - W, T]); end, grab(fg, vw); end
close(vw); close(fg); end

%% 2 Monte Carlo builds piling up
if any(which_ == 2)
M = load(fullfile(O, 'mc.mat')); [fg, vw] = open_(A, '02_monte_carlo', 20); tl = tiledlayout(fg, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl, 1, [2 2]); hold(a, 'on'); set(a, 'XScale', 'log'); xlim(a, [1 1e4]); ylim(a, [20 62]); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Frequency (Hz)'); ylabel(a, 'Gain, electrodes to filter output (dB)'); n0 = plot(a, M.f, 20*log10(M.H0), 'k', 'LineWidth', 1.6);
b = nexttile(tl); hb = histogram(b, NaN, linspace(870, 970, 41), 'FaceColor', C(1, :), 'EdgeColor', 'none'); xline(b, M.g0, 'k'); xlabel(b, 'Gain at 100 Hz'); grid(b, 'on'); c = nexttile(tl); hc = histogram(c, NaN, linspace(440, 530, 41), 'FaceColor', C(5, :), 'EdgeColor', 'none'); xline(c, M.hi0, 'k'); xlabel(c, 'High corner (Hz)'); grid(c, 'on');
N = unique(round(logspace(0, 4, 130))); dr = 0;
for n = N, m = min(n, 400); if m > dr, plot(a, M.f, 20*log10(M.H(dr+1:m, :)), 'Color', [C(1, :) .13], 'LineWidth', .6); dr = m; uistack(n0, 'top'); end, hb.Data = M.g(1:n); hc.Data = M.hi(1:n); title(a, sprintf('%d random builds (first 400 drawn as curves)', n), 'FontWeight', 'normal'); grab(fg, vw); end
for k = 1:30, grab(fg, vw); end, close(vw); close(fg); end

%% 3 Driven right leg: turning the gain up until it oscillates
if any(which_ == 3)
M = drl_zpk(p.drl); u = 2*pi*1e3; g = allmargin(M.T); kc = min(g.GainMargin(g.GainMargin > 1)); rl = rlocus(M.T, logspace(-3, log10(kc*2.2), 2500)); tt = (0:2e-5:.012)';
[fg, vw] = open_(A, '03_driven_right_leg_gain', 20); tl = tiledlayout(fg, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); hold(a, 'on'); patch(a, [0 1 1 0], [-3.2 -3.2 3.2 3.2], C(2, :), 'FaceAlpha', .07, 'EdgeColor', 'none'); for j = 1:size(rl, 1), plot(a, real(rl(j, :))/u, imag(rl(j, :))/u, 'Color', [.75 .82 .9]); end, xline(a, 0, 'k'); hp = plot(a, NaN, NaN, 's', 'MarkerSize', 9, 'MarkerFaceColor', C(5, :), 'Color', C(5, :)); xlim(a, [-1 1]); ylim(a, [-3.2 3.2]); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Real part / 2\pi (kHz)'); ylabel(a, 'Imaginary part / 2\pi (kHz)'); text(a, .5, 2.9, 'unstable', 'HorizontalAlignment', 'center', 'Color', C(2, :));
b = nexttile(tl); hs = plot(b, tt*1e3, tt*0, 'Color', C(1, :)); xlim(b, [0 12]); ylim(b, [-.5 2.5]); grid(b, 'on'); xlabel(b, 'Time (ms)'); ylabel(b, 'Loop step response'); title(b, 'Body and electrode values assumed', 'FontWeight', 'normal');
K = [ones(1, 25), logspace(0, log10(kc*1.25), 130), repmat(kc*1.25, 1, 20)];
for k = K, S = feedback(k*M.T, 1); r = pole(S)/u; q = max(real(r)) < 0; hp.XData = real(r); hp.YData = imag(r); cc = C(2 + 3*q, :); set(hp, 'Color', cc, 'MarkerFaceColor', cc); hs.YData = step(S, tt); if q, w = 'stable'; else, w = 'oscillates'; end, title(a, sprintf('%.1f times the built gain: %s', k, w), 'FontWeight', 'normal'); grab(fg, vw); end
close(vw); close(fg); end

%% 4 Five muscles move the cursor
if any(which_ == 4)
[t5, V] = load5(O); o = load(fullfile(O, 'firmware_run.mat')).o; nm = {'click: biceps', 'right: inner forearm', 'left: outer forearm', 'up: side of shoulder', 'down: triceps'}; [fg, vw] = open_(A, '04_five_muscles_cursor', 20); tl = tiledlayout(fg, 5, 5, 'TileSpacing', 'compact', 'Padding', 'compact'); ax = gobjects(5, 1); h = ax; ht = ax;
for k = 1:5, ax(k) = nexttile(tl, (k-1)*5 + 1, [1 2]); h(k) = area(ax(k), t5(1:50:end), V(1:50:end, k), 'FaceColor', C(k, :), 'FaceAlpha', .35, 'EdgeColor', C(k, :)); ylim(ax(k), [0 1.25]); ax(k).YTick = [0 1]; grid(ax(k), 'on'); ht(k) = title(ax(k), nm{k}, 'FontWeight', 'normal', 'FontSize', 9); if k < 5, ax(k).XTickLabel = []; else, xlabel(ax(k), 'Time (s), pins in volts'); end, end
s = nexttile(tl, 3, [5 3]); hold(s, 'on'); q = o.pos + [-900 -550]; tr = plot(s, NaN, NaN, 'Color', [.6 .75 .9], 'LineWidth', 2); rg = plot(s, NaN, NaN, 'o', 'MarkerSize', 34, 'LineWidth', 2, 'Color', C(1, :)); cu = patch(s, NaN, NaN, 'k'); xlim(s, [-1100 1100]); ylim(s, [-900 900]); box(s, 'on'); s.XTick = []; s.YTick = []; set(s, 'Color', [.96 .97 .99]); axis(s, 'equal'); xlim(s, [-1100 1100]); ylim(s, [-900 900]); cx = [0 0 28 46 70 48 82]*1.5; cy = [0 -118 -92 -134 -122 -82 -80]*1.5; an = {'none', 'click', 'right', 'left', 'up', 'down'};
for T = 2.2:.05:13.8, [~, i] = min(abs(o.t - T)); j = o.t <= T & o.t >= 2; set(tr, 'XData', q(j, 1), 'YData', q(j, 2)); set(cu, 'XData', q(i, 1) + cx, 'YData', q(i, 2) + cy); if o.click(i), set(rg, 'XData', q(i, 1), 'YData', q(i, 2)); else, set(rg, 'XData', NaN, 'YData', NaN); end
    ac = o.active(i); title(s, ['Firmware output: ' an{max(ac, 0) + 1}], 'FontWeight', 'normal'); for k = 1:5, xlim(ax(k), [T - 2.2, T]); if k == ac, ht(k).FontWeight = 'bold'; ht(k).Color = C(k, :); else, ht(k).FontWeight = 'normal'; ht(k).Color = [.15 .15 .15]; end, end, grab(fg, vw); end
close(vw); close(fg); end

%% 5 Firmware smoothing drawn as a convolution
if any(which_ == 5)
o = load(fullfile(O, 'firmware_run.mat')).o; k0 = find(o.t >= 5, 1); k1 = find(o.t >= 7.2, 1); x = max(o.raw(:, 4) - mean(o.raw(o.t < 2, 4)), 0)*1.4; n = numel(x); y = filter(p.a, [1 -(1 - p.a)], x);
[fg, vw] = open_(A, '05_smoothing_convolution', 20); tl = tiledlayout(fg, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); stem(a, o.t, x, 'Marker', '.', 'Color', [.6 .6 .6]); xlim(a, [4.9 7.2]); ylim(a, [0 330]); grid(a, 'on'); ylabel(a, 'x[n], counts'); title(a, 'New level every 10 ms', 'FontWeight', 'normal');
b = nexttile(tl); hw = stem(b, o.t, x*0, 'Marker', '.', 'Color', C(2, :)); xlim(b, [4.9 7.2]); ylim(b, [0 .09]); grid(b, 'on'); ylabel(b, 'weight'); title(b, 'Weights 0.08 x 0.92^k: newest counts most', 'FontWeight', 'normal'); c = nexttile(tl); hy = plot(c, NaN, NaN, 'Color', C(5, :), 'LineWidth', 2); hold(c, 'on'); hd = plot(c, NaN, NaN, 'o', 'Color', C(5, :), 'MarkerFaceColor', C(5, :)); xlim(c, [4.9 7.2]); ylim(c, [0 330]); grid(c, 'on'); ylabel(c, 'y[n]'); xlabel(c, 'Time (s)'); title(c, 'Sum of weight x level = smooth level', 'FontWeight', 'normal');
for i = k0:k1, w = zeros(n, 1); w(1:i) = p.a*(1 - p.a).^(i - (1:i)'); hw.YData = w; set(hy, 'XData', o.t(1:i), 'YData', y(1:i)); set(hd, 'XData', o.t(i), 'YData', w'*x); assert(abs(w'*x - y(i)) < 1e-6*max(1, y(i))); grab(fg, vw); end
close(vw); close(fg); end

%% 6 The user in the loop: reacting harder and harder (human model ASSUMED: 150 ms reaction, 50 ms muscle)
if any(which_ == 6)
s = tf('s'); tf1 = -p.Ts/log(1 - p.a); [nn, dd] = pade(.15, 3); L = tf(nn, dd)/(.05*s + 1)*p.Henv/(tf1*s + 1)^2*(10/0.8/p.Ts)/s; g = allmargin(L); Kc = min(g.GainMargin(g.GainMargin > 0)); rl = rlocus(L, logspace(-6, log10(Kc*3), 2500)); tt = (0:.03:10)';
[fg, vw] = open_(A, '06_user_in_the_loop', 20); tl = tiledlayout(fg, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); hold(a, 'on'); patch(a, [0 3 3 0], [-6 -6 6 6], C(2, :), 'FaceAlpha', .07, 'EdgeColor', 'none'); for j = 1:size(rl, 1), plot(a, real(rl(j, :)), imag(rl(j, :)), 'Color', [.75 .82 .9]); end, xline(a, 0, 'k'); hp = plot(a, NaN, NaN, 's', 'MarkerSize', 9); xlim(a, [-9 3]); ylim(a, [-6 6]); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Real part (1/s)'); ylabel(a, 'Imaginary part (rad/s)');
b = nexttile(tl); hs = plot(b, tt, tt*0, 'Color', C(1, :)); hold(b, 'on'); yline(b, 200, 'k--', 'target'); xlim(b, [0 10]); ylim(b, [-150 550]); grid(b, 'on'); xlabel(b, 'Time (s)'); ylabel(b, 'Cursor (px)'); title(b, 'Reaching 200 px away (human model assumed)', 'FontWeight', 'normal');
for r = [repmat(.12, 1, 15), linspace(.12, 1.12, 140), repmat(1.12, 1, 20)], S = feedback(r*Kc*L, 1); z = pole(S); q = max(real(z)) < 0; hp.XData = real(z); hp.YData = imag(z); cc = C(2 + 3*q, :); set(hp, 'Color', cc, 'MarkerFaceColor', cc); hs.YData = 200*step(S, tt); if ~q, w = 'never settles'; elseif r > .4, w = 'overshoots'; else, w = 'settles'; end, title(a, sprintf('Reaction strength %.0f%% of the limit: %s', r*100, w), 'FontWeight', 'normal'); grab(fg, vw); end
close(vw); close(fg); end

function [fg, vw] = open_(A, name, fps)
    fg = newfig(25.4, 14.2875); vw = VideoWriter(fullfile(A, [name '.mp4']), 'MPEG-4'); vw.FrameRate = fps; vw.Quality = 92; open(vw);
end
function grab(fg, vw)
    I = print(fg, '-RGBImage', '-r128'); I = I(1:2*floor(end/2), 1:2*floor(end/2), :); if vw.FrameCount > 0, I = imresize_(I, [vw.Height vw.Width]); end, writeVideo(vw, I);
end
function J = imresize_(I, s)
    J = 255*ones([s 3], 'uint8'); a = min(s(1), size(I, 1)); b = min(s(2), size(I, 2)); J(1:a, 1:b, :) = I(1:a, 1:b, :);
end
