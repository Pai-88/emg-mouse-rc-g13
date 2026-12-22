function f = newfig(w, h)
%NEWFIG  White figure of w x h cm.
f = figure('Visible', 'off', 'Units', 'centimeters', 'Position', [1 1 w h], 'Color', 'w');
theme(f, 'light'); set(f, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica', 'DefaultAxesFontSize', 10, 'DefaultLineLineWidth', 1.4);
end
