function H = channel_resp(V, f)
%CHANNEL_RESP  |H| electrodes to LPO for many builds at once. V: builds x parts (order of revd().name), f: row of Hz.
s = 1j*2*pi*f; c = @(k) V(:, k);
ta = (c(1) + c(2) + c(3) + c(4)).*(c(5) + c(6).*c(7)./(c(6) + c(7)));
H = c(9).*(1 + 49.4e3./c(8))./(1 + s.*ta) ...
    .* (-s.*(c(12).*c(11)))./((1 + s.*(c(10).*c(11))).*(1 + s.*(c(12).*c(13)))) ...
    .* (-(c(15)./c(14)))./(1 + s.*(c(18).*(c(15) + c(16) + c(15).*c(16)./c(14))) + s.^2.*(c(17).*c(18).*c(15).*c(16)));
H = abs(H);
end
