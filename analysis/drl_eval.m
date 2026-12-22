function o = drl_eval(q, f)
%DRL_EVAL  Driven-right-leg loop at frequencies f (Hz). q: struct of scalars or column vectors (one row per build).
s = 1j*2*pi*f; Ze = q.Re./(1 + s.*(q.Re.*q.Ce)); Zf = q.R14./(1 + s.*(q.R14.*q.C7));
A = q.A0./(1 + s./q.wp); Gc = -(Zf./q.R13)./(1 + (1 + Zf./q.R13)./A); Hb = A./(1 + A);
Zs = (Ze + q.R1)/2; Rm = q.R11/2; Yc = s.*q.Cin./(1 + s.*(q.Cin.*Rm));
HA = 1./(1 + Zs.*(2*s.*q.C8 + Yc)); HC = HA./(1 + s.*(q.Cin.*Rm)); Ys = (1 - HA)./Zs;
Yf = 1./(q.R15 + Ze); Yp = s.*q.Cs + Ys; K = Gc.*Hb.*HC;
o.L = Yf.*(1 - K)./Yp;                   % loop gain
o.Zcl = 1./(Yp + Yf.*(1 - K));           % body voltage per amp of mains current, loop closed
o.Zref = 1./(Yp + Yf); o.Z0 = 1./Yp;     % reference electrode only; no reference at all
end
