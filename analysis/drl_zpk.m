function M = drl_zpk(p)
%DRL_ZPK  Driven-right-leg loop as zpk models. p: revd().drl. M.L loop gain, M.T the part scaled by the DRL amplifier, M.Zcl/Zref/Z0 body impedances.
    s = zpk('s'); Ze = p.Re/(1 + s*p.Re*p.Ce); Zf = p.R14/(1 + s*p.R14*p.C7); A = p.A0/(1 + s/p.wp);
    Gc = minreal(-(Zf/p.R13)/(1 + (1 + Zf/p.R13)/A)); Hb = minreal(A/(1 + A));
    Zs = (Ze + p.R1)/2; Rm = p.R11/2; Ycin = s*p.Cin/(1 + s*p.Cin*Rm); den = 1 + Zs*(2*s*p.C8 + Ycin);
    HA = minreal(1/den); HC = minreal(HA/(1 + s*p.Cin*Rm)); Ys1 = minreal((2*p.C8 + p.Cin/(1 + s*p.Cin*Rm))/den);
    integ = zpk([], 0, 1); Yf = minreal(1/(p.R15 + Ze)); Ceff = minreal(p.Cs + Ys1); K = minreal(Gc*Hb*HC);
    M.L = minreal(Yf*(1 - K)/Ceff)*integ; M.T = minreal(-Yf*K/(s*Ceff + Yf));
    M.Zcl = minreal(1/(s*Ceff + Yf*(1 - K))); M.Zref = minreal(1/(s*Ceff + Yf)); M.Z0 = minreal(1/Ceff)*integ;
end
