function [t, V] = load5(O)
%LOAD5  The five simulated Arduino pins, one column per channel A0 to A4.
for c = 1:5, M = readmatrix(fullfile(O, sprintf('five_%d.txt', c))); if c == 1, t = M(:, 1); V = zeros(numel(t), 5); end, V(:, c) = interp1(M(:, 1), M(:, 2), t); end
end
