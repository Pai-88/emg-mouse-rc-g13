function save1(fig, F, name)
%SAVE1  Write a figure as PNG and close it.
exportgraphics(fig, fullfile(F, [name '.png']), 'Resolution', 200); close(fig);
end
