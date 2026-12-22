function o = firmware(t, A0)
%FIRMWARE  The final sketch (EMG_Mouse.ino) as a simulation, all five channels switched on.
% t: time (s), A0: volts at pins A0..A4 (one column each). Rest is measured over the first 2 s, then one pass every 10 ms.
GAIN = [1.0 1.6 0.7 1.4 1.4]; MIN_RISE = [40 20 40 30 20]; MIN_PEAK = [120 30 120 120 60]; MAX_PEAK = [600 90 600 600 120];
SPEED = [0 12 10 10 10]; ON = 0.35; OFF = 0.20; SMOOTH = 0.08; RIGHT_BIAS = 0.6; MAX_HOLD = 4;
tk = (0:0.01:t(end) - 0.012)'; raw = zeros(numel(tk), 5);
for i = 1:5                                                                  % one throw-away read, then 8 averaged, 10-bit
    for r = 1:8, x = interp1(t, A0(:, i), tk + ((i-1)*9 + r)*112e-6); raw(:, i) = raw(:, i) + floor(min(max(x, 0), 4.999)*1024/5)/8; end
end
rest = mean(raw(tk < 2, :)); sm = zeros(1, 5); pk = MIN_PEAK; act = -1; onFor = 0; clickN = 0; v = [0 0]; fr = [0 0]; pos = [0 0]; held = false;
n = numel(tk); o = struct('t', tk, 'raw', raw, 'sm', zeros(n, 5), 'score', zeros(n, 5), 'active', -ones(n, 1), 'pos', zeros(n, 2), 'click', false(n, 1), 'vel', zeros(n, 2));
for k = find(tk >= 2, 1):n
    x = raw(k, :); score = zeros(1, 5);
    for i = 1:5
        u = max(x(i) - rest(i), 0); sm(i) = sm(i) + 0.08*(u*GAIN(i) - sm(i));
        if act < 0, if x(i) < rest(i), g = 0.02; else, g = 0.0004; end, rest(i) = rest(i) + g*(x(i) - rest(i)); end
        if i == act && onFor > MAX_HOLD*100, rest(i) = rest(i) + 0.01*(x(i) - rest(i)); end
        pk(i) = min(max(max(pk(i)*0.9995, sm(i)), MIN_PEAK(i)), MAX_PEAK(i));
        if sm(i) > MIN_RISE(i), score(i) = sm(i)/pk(i); end
    end
    mR = sm(2) > RIGHT_BIAS*sm(3); if mR, score(3) = 0; end
    if ~mR || sm(2) <= 0.8*sm(1), score(2) = 0; end
    best = -1; top = 0;
    for i = 1:5
        s = score(i) + 0.1*(act == i); if act == i, th = OFF; else, th = ON; end
        if score(i) > th && s > top, top = s; best = i; end
    end
    if best > 0 && best == act, onFor = onFor + 1; else, onFor = 0; end
    act = best; if act == 1, clickN = clickN + 1; else, clickN = 0; end
    held = clickN >= 4; T = [0 0];
    if act > 1
        u = min(max((score(act) - OFF)/(1 - OFF), 0.30), 1)*SPEED(act);
        T = u*[(act == 2) - (act == 3), (act == 4) - (act == 5)];             % y up is positive here
    end
    v = v + SMOOTH*(T - v); if act == 1, v = [0 0]; fr = [0 0]; end
    fr = fr + v; d = fix(fr); fr = fr - d; pos = pos + d;
    o.sm(k, :) = sm; o.score(k, :) = score; o.active(k) = act; o.pos(k, :) = pos; o.click(k) = held; o.vel(k, :) = v;
end
end
