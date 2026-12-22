% Monte Carlo on the final Rev D values: 10,000 channels built from real part tolerances, and 10,000 driven-right-leg loops.
here = fileparts(mfilename('fullpath')); cd(here); F = fullfile(here, 'figures'); O = fullfile(here, 'spice', 'out'); p = revd(); N = 10000; rng(2026, 'twister'); C = lines(7); rep = {};
f = logspace(0, 4, 1601); i100 = find(f >= 100, 1); V = p.nom.*(1 + p.tol.*(2*rand(N, numel(p.nom)) - 1));       % uniform inside the tolerance
H = zeros(N, numel(f), 'single'); for k = 1:500:N, H(k:k+499, :) = channel_resp(V(k:k+499, :), f); end, H0 = channel_resp(p.nom, f);
[g, lo, hi] = corners(H, f, i100); [g0, lo0, hi0] = corners(H0, f, i100);
ix = @(n) strcmp(p.name, n); c = @(n) V(:, ix(n)); c0 = @(n) p.nom(ix(n)); fsum = @(q) (q('R26') + q('R27')).*(q('R22')./q('R21').*(1./q('R24') + 1./q('R25')) - 1./q('R23') + 1./q('R23'))/2;
env = g.*fsum(c); env0 = g0*fsum(c0); fe = 1./(2*pi*(c('R26') + c('R27')).*c('C20')); fe0 = 1/(2*pi*(c0('R26') + c0('R27'))*c0('C20'));

%% 1 Bode envelope
fig = newfig(19, 10.5); a = axes(fig); hold(a, 'on'); for k = 1:300, plot(a, f, 20*log10(H(k, :)), 'Color', [C(1, :) .06], 'LineWidth', .5, 'HandleVisibility', 'off'); end
q = 20*log10(double(prctile(H, [.5 99.5]))); patch(a, [f fliplr(f)], [q(1, :) fliplr(q(2, :))], C(1, :), 'FaceAlpha', .25, 'EdgeColor', 'none', 'DisplayName', '99 % of 10,000 builds'); plot(a, f, 20*log10(H0), 'k', 'LineWidth', 1.3, 'DisplayName', 'nominal values');
B = load(fullfile(O, 'check_builds.mat')).B; dmax = 0; for k = 1:25, M = readmatrix(fullfile(O, sprintf('mc_%02d.txt', k))); m = channel_resp(B(k, :), M(:, 1)'); w = M(:, 1) < 1000; dmax = max(dmax, max(abs(20*log10(M(w, 2)'./m(w))))); if k == 1, plot(a, M(1:12:end, 1), 20*log10(M(1:12:end, 2)), 'o', 'MarkerSize', 4, 'Color', C(2, :), 'DisplayName', 'one random build in ngspice'); end, end
set(a, 'XScale', 'log', 'XLim', [1 1e4], 'YLim', [15 63], 'Box', 'on'); grid(a, 'on'); xlabel(a, 'Frequency (Hz)'); ylabel(a, 'Gain, electrodes to LPO (dB)'); legend(a, 'Location', 'south'); title(a, 'Part tolerances barely move the passband', 'FontWeight', 'normal'); save1(fig, F, '20_mc_bode');

%% 2 Histograms
fig = newfig(19, 12); tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); D = {g, lo, hi, fe}; D0 = [g0 lo0 hi0 fe0]; xl = {'Gain at 100 Hz', 'Low corner (Hz)', 'High corner (Hz)', 'Envelope corner (Hz)'}; fm = {'%.0f', '%.1f', '%.0f', '%.2f'};
for k = 1:4, a = nexttile(tl); histogram(a, D{k}, 60, 'FaceColor', C(1, :), 'EdgeColor', 'none'); hold(a, 'on'); r = prctile(D{k}, [.5 99.5]); xline(a, D0(k), 'k', 'LineWidth', 1.5); xline(a, r, '--', 'Color', C(2, :), 'LineWidth', 1.3); grid(a, 'on'); xlabel(a, xl{k}); ylabel(a, 'Builds'); title(a, sprintf(['nominal ' fm{k} ', 99 %% within ' fm{k} ' to ' fm{k}], D0(k), r), 'FontWeight', 'normal', 'FontSize', 9); rep{end+1} = sprintf(['%s: nominal ' fm{k} ', 99%% of builds ' fm{k} ' to ' fm{k}], xl{k}, D0(k), r); end %#ok<SAGROW>
save1(fig, F, '21_mc_histograms');

%% 3 Which part matters most: rank correlation of each part with each result
nm = {'R1a', 'R1b', 'R2a', 'R2b'}; [~, keep] = setdiff(p.name, [nm {'R22', 'R23', 'R24', 'R25', 'R21', 'C19', 'R8', 'C5', 'R26', 'R27', 'C20'}], 'stable'); rho = [corr(V(:, keep), g, 'Type', 'Spearman'), corr(V(:, keep), lo, 'Type', 'Spearman'), corr(V(:, keep), hi, 'Type', 'Spearman')];
fig = newfig(19, 9.5); a = axes(fig); b = bar(a, categorical(p.name(keep), p.name(keep)), rho); for k = 1:3, b(k).FaceColor = C(k, :); end, grid(a, 'on'); ylim(a, [-1 1]); ylabel(a, 'Rank correlation (-1 to 1)'); legend(a, 'gain at 100 Hz', 'low corner', 'high corner', 'Location', 'southwest'); title(a, 'C1 sets the low corner; C4 and C2 set the high corner', 'FontWeight', 'normal'); save1(fig, F, '22_mc_sensitivity');
for k = 1:3, [~, s] = maxk(abs(rho(:, k)), 3); rep{end+1} = sprintf('Most influence on %s: %s', xl{k}, strjoin(compose('%s (%.2f)', string(p.name(keep(s)))', rho(s, k)), ', ')); end %#ok<SAGROW>

%% 4 Do five channels match?
E = reshape(env, 5, []); sp = 100*(max(E)./min(E) - 1); fig = newfig(15, 8.5); a = axes(fig); histogram(a, sp, 45, 'FaceColor', C(5, :), 'EdgeColor', 'none'); hold(a, 'on'); xline(a, prctile(sp, 95), '--', sprintf('95 %% below %.1f %%', prctile(sp, 95)), 'Color', C(2, :), 'LineWidth', 1.4); grid(a, 'on'); xlabel(a, 'Strongest channel above weakest (%)'); ylabel(a, 'Sets of five channels'); title(a, 'Five channels made from the same parts list', 'FontWeight', 'normal'); save1(fig, F, '23_mc_channel_match'); rep{end+1} = sprintf('Five-channel mismatch: median %.1f%%, 95%% of sets below %.1f%%. The firmware divides each channel by its own peak, which removes this.', median(sp), prctile(sp, 95));

%% 5 Driven right leg: is it still stable for every body and every electrode?
d = p.drl; U = @(r, c) 1 + r*(2*rand(N, 1) - 1); L = @(a, b) exp(log(a) + (log(b) - log(a))*rand(N, 1)); q = d; q.R1 = d.R1*U(.01); q.C8 = d.C8*U(.05); q.R11 = d.R11*U(.05); q.R13 = d.R13*U(.01); q.R14 = d.R14*U(.05); q.C7 = d.C7*U(.1); q.R15 = d.R15*U(.01); q.wp = d.wp*L(.6, 1.6); q.A0 = d.A0*ones(N, 1); q.Cs = L(50e-12, 1e-9); q.Cin = d.Cin*L(.5, 2); q.Re = L(5e3, 500e3); q.Ce = L(10e-9, 200e-9);
fr = logspace(0, 5, 1500); pm = zeros(N, 1); fc = pm; sup = pm;
for k = 1:500:N, j = (k:k+499)'; qq = structfun(@(x) x(j), q, 'UniformOutput', false); r = drl_eval(qq, fr); m = abs(r.L); ph = unwrap(angle(r.L), [], 2); r5 = drl_eval(qq, 50);
    sup(j) = 20*log10(abs(r5.Zref./r5.Zcl)); for n = 1:500, z = find(m(n, 1:end-1) >= 1 & m(n, 2:end) < 1, 1, 'last'); w = log(m(n, z))/(log(m(n, z)) - log(m(n, z+1))); fc(j(n)) = fr(z)*(fr(z+1)/fr(z))^w; pm(j(n)) = 180 + 180/pi*(ph(n, z) + w*(ph(n, z+1) - ph(n, z))); end, end
pm = mod(pm + 180, 360) - 180; fig = newfig(19, 8.5); tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); a = nexttile(tl); histogram(a, pm, 60, 'FaceColor', C(4, :), 'EdgeColor', 'none'); xline(a, 0, 'k', 'unstable below 0', 'LineWidth', 1.3); xlim(a, [-5 max(pm) + 5]); grid(a, 'on'); xlabel(a, 'Phase margin (deg)'); ylabel(a, 'Loops'); title(a, sprintf('Lowest of 10,000: %.0f deg', min(pm)), 'FontWeight', 'normal');
a = nexttile(tl); scatter(a, q.Cs*1e12, pm, 4, log10(q.Re), 'filled', 'MarkerFaceAlpha', .35); set(a, 'XScale', 'log'); grid(a, 'on'); box(a, 'on'); xlabel(a, 'Body to circuit capacitance (pF, assumed range)'); ylabel(a, 'Phase margin (deg)'); cb = colorbar(a); cb.Label.String = 'log_{10} electrode resistance (\Omega)'; title(a, 'Margin against body and electrode', 'FontWeight', 'normal'); save1(fig, F, '24_mc_drl_stability');
rep{end+1} = sprintf('Driven right leg over 10,000 loops (body and electrode ranges ASSUMED): phase margin median %.0f, lowest %.0f deg; %d unstable; extra 50 Hz rejection median %.0f dB', median(pm), min(pm), sum(pm <= 0), median(sup));
rep{end+1} = sprintf('Check: 25 random builds in ngspice against the formula, largest difference below 1 kHz %.2f dB', dmax);
save(fullfile(O, 'mc.mat'), 'H', 'f', 'H0', 'g', 'lo', 'hi', 'g0', 'lo0', 'hi0'); writelines(rep, fullfile(here, 'results_monte_carlo.txt')); fprintf('%s\n', rep{:});

function [g, lo, hi] = corners(H, f, i0)
    H = double(H); g = H(:, i0); n = size(H, 1); lo = zeros(n, 1); hi = lo; lf = log(f);
    for k = 1:n
        r = H(k, :)/g(k)*sqrt(2); a = find(r(1:i0) < 1, 1, 'last'); b = i0 - 1 + find(r(i0:end) < 1, 1);
        lo(k) = exp(lf(a) + (lf(a+1) - lf(a))*(1 - r(a))/(r(a+1) - r(a))); hi(k) = exp(lf(b-1) + (lf(b) - lf(b-1))*(1 - r(b-1))/(r(b) - r(b-1)));
    end
end
