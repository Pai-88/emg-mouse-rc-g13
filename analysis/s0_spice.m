% Circuit simulation in ngspice: AC response, one EMG burst at every node, a five-muscle scenario, and 25 random builds.
here = fileparts(mfilename('fullpath')); addpath(here); cd(fullfile(here, 'spice')); if ~isfolder('out'), mkdir('out'); end
[st, ng] = system('command -v ngspice || ls /opt/homebrew/bin/ngspice'); ng = strtrim(ng); assert(st == 0, 'ngspice not found');
p = revd(); rng(2026, 'twister');
deck('ac_nominal', p.nom, p, ["Vsig ep_e em_e DC 0 AC 1", "Vcm em_e 0 0", ".ac dec 100 0.5 100k"], "wrdata out/ac_nominal.txt vm(ina) vm(s2o) vm(lpo)", '0', '');
deck('burst', p.nom, p, ["Vnoise nz 0 DC 0 TRNOISE(1m 0.5m 0 0)", "Vgate g 0 PULSE(0 1 1.0 5m 5m 1.0 10)", "Bsig ep_e em_e V = v(nz)*v(g)", "Vcm em_e 0 0", ".tran 50u 2.6 0 50u"], ...
    "linearize" + newline + "wrdata out/burst.txt v(ep_e,em_e) v(ina) v(s2o) v(lpo) v(v1) v(env) v(a0)", '3m', 'set rndseed=11');
% five muscles, one after another. Level 1 = 1 mV rms before band limiting (ASSUMED); rest 0.12; neighbours pick up 0.25 (ASSUMED crosstalk)
seq = {2, 3.0, 4.2; 4, 5.2, 6.4; 3, 7.4, 8.6; 5, 9.6, 10.8; 1, 11.8, 12.6}; near = {[], 3, 2, [], []}; Tend = 14;
save out/scenario.mat seq Tend
for c = 1:5
    g = [0 0.12];
    for q = 1:size(seq, 1)
        lv = 0.12; if seq{q, 1} == c, lv = 1; elseif any(near{seq{q, 1}} == c), lv = 0.25; end
        if lv > 0.12, g = [g; seq{q, 2} 0.12; seq{q, 2} + 0.15 lv; seq{q, 3} lv; seq{q, 3} + 0.15 0.12]; end %#ok<AGROW>
    end
    build = p.nom.*(1 + p.tol.*(2*rand(1, numel(p.nom)) - 1));
    deck(sprintf('five_%d', c), build, p, ["Vnoise nz 0 DC 0 TRNOISE(1m 0.5m 0 0)", "Vgate g 0 PWL(" + strjoin(compose("%g %g", g), ' ') + ")", ...
        "Bsig ep_e em_e V = v(nz)*v(g)", "Vcm em_e 0 0", sprintf(".tran 100u %g 0 100u", Tend)], "linearize v(a0)" + newline + sprintf("wrdata out/five_%d.txt v(a0)", c), '3m', sprintf('set rndseed=%d', 100 + c));
end
B = p.nom.*(1 + p.tol.*(2*rand(25, numel(p.nom)) - 1)); save out/check_builds.mat B
for k = 1:25
    deck(sprintf('mc_%02d', k), B(k, :), p, ["Vsig ep_e em_e DC 0 AC 1", "Vcm em_e 0 0", ".ac dec 100 1 10k"], sprintf("wrdata out/mc_%02d.txt vm(lpo)", k), '0', '');
end
system(sprintf('ls gen_*.cir | xargs -n 1 -P 6 %s -b > out/log.txt 2>&1', ng)); delete('gen_mc_*.cir'); cd(here);
fprintf('ngspice outputs: %d files\n', numel(dir(fullfile(here, 'spice', 'out', '*.txt'))) - 1);

function deck(nm, v, p, src, wr, vos, pre)
    q = containers.Map(p.name, v); g = q('kINA')*(1 + 49.4e3/q('RG')); L = "* " + nm + ": one channel, Rev D";
    for n = setdiff(p.name, {'kINA', 'RG'}), L(end+1) = sprintf('.param v%s=%.8g', n{1}, q(n{1})); end %#ok<AGROW>
    L = [L, sprintf('.param gina=%.8g cstray=10p vos2=%s vos3=%s vos4=%s vos5=%s', g, vos, strrep(['-' vos], '-0', '0'), vos, vos), ".include channel_revD.inc", src, ...
        ".control", "set wr_singlescale", string(pre), "run", wr, "quit", ".endc", ".end"];
    fid = fopen(sprintf('gen_%s.cir', nm), 'w'); fprintf(fid, '%s\n', L(L ~= "")); fclose(fid);
end
