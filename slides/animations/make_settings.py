"""Create anim_settings.xlsx: every choice in the plot animations, in one place.

Run once. After that, edit the Excel file, not this script.
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

BLUE = Font(name="Arial", color="0000FF")
BOLD = Font(name="Arial", bold=True)
BASE = Font(name="Arial")

SHEETS = {
    "Global": [
        ("Look", None, None),
        ("font", "Carlito", "Font for all text. Carlito has the same letter widths as Calibri (PowerPoint's default)."),
        ("background", "#FFFFFF", "Video background colour."),
        ("ink", "#1A1A1A", "Main text and axis colour."),
        ("muted", "#6B6B6B", "Colour of axis labels, tick numbers and small notes."),
        ("grid", "#E3E3E3", "Colour of grid lines."),
        ("row_highlight", "#FFF3B0", "Colour of the band that marks the current table row."),
        ("point_neutral", "#3A3A3A", "Colour of points before a hue column is chosen."),
        ("Colours per category (used in every plot)", None, None),
        ("color_Adelie", "#4C72B0", "Adelie penguins."),
        ("color_Chinstrap", "#DD8452", "Chinstrap penguins."),
        ("color_Gentoo", "#55A868", "Gentoo penguins."),
        ("color_female", "#C44E9A", "Female penguins."),
        ("color_male", "#2A9D8F", "Male penguins."),
        ("color_unknown", "#B0B0B0", "Penguins whose sex was not recorded."),
        ("width_date", 1.5, "Width of the date column."),
        ("width_nests", 1.9, "Width of the nests column."),
        ("width_bin", 1.6, "Width of the bin column."),
        ("width_row", 0.9, "Width of the row-number column (box plot)."),
        ("Text sizes (points in the video)", None, None),
        ("size_header", 22, "Table header."),
        ("size_cell", 24, "Table cells."),
        ("size_axis", 20, "Tick numbers on the axes."),
        ("size_axis_label", 22, "Axis titles."),
        ("size_caption", 30, "Caption line at the bottom."),
        ("Table", None, None),
        ("row_height", 0.46, "Height of one table row (manim units; the frame is 8 units high)."),
        ("visible_rows", 9, "How many table rows are visible at once."),
        ("width_species", 1.55, "Width of the species column (manim units; the frame is 14.2 units wide)."),
        ("width_island", 1.45, "Width of the island column."),
        ("width_sex", 1.2, "Width of the sex column."),
        ("width_flipper_length_mm", 1.8, "Width of the flipper column."),
        ("width_body_mass_g", 1.4, "Width of the mass column."),
        ("shuffle_seed", 4, "Rows are shown in a shuffled order. Change the number to get a different order."),
        ("Timing (seconds)", None, None),
        ("slow_rows", 7, "How many rows are animated one by one before the fast part."),
        ("slow_rows_fast_after", 3, "After this many rows, the one-by-one steps speed up."),
        ("step_time_slow", 0.9, "Time for one row to fly into the plot (first rows)."),
        ("step_time_fast", 0.45, "Same, for the faster rows."),
        ("fast_forward_time", 4.5, "Time for the rest of the table to scroll through."),
        ("end_hold", 3, "How long the final picture stays on screen."),
        ("Output", None, None),
        ("fps", 30, "Frames per second."),
        ("resolution", "1920x1080", "Video size in pixels."),
    ],
    "Bar": [
        ("Data", None, None),
        ("category_column", "species", "Column that is counted."),
        ("table_columns", "species, island, flipper_length_mm, body_mass_g", "Columns shown in the table, in this order."),
        ("Axes", None, None),
        ("y_label", "number of penguins", "Y-axis title."),
        ("x_label", "species", "X-axis title."),
        ("y_max_start", 8, "Top of the y-axis while rows are counted one by one."),
        ("y_max_end", 160, "Top of the y-axis at the end."),
        ("Text", None, None),
        ("caption_1", "A bar chart counts one categorical column", "Caption while counting row by row."),
        ("caption_2", "… and so on for all {N} penguins", "Caption during the fast part. {N} = number of rows."),
        ("caption_3", "Bar height = how many rows have that category", "Caption at the end."),
        ("show_n", "yes", "Show 'N = … penguins' at the end (yes/no)."),
    ],
    "Scatter": [
        ("Data", None, None),
        ("x_column", "flipper_length_mm", "Column on the x-axis."),
        ("y_column", "body_mass_g", "Column on the y-axis."),
        ("hue_1", "species", "First column used for colour."),
        ("hue_2", "sex", "Second column used for colour."),
        ("table_columns", "species, sex, flipper_length_mm, body_mass_g", "Columns shown in the table, in this order."),
        ("Axes", None, None),
        ("x_label", "flipper length (mm)", "X-axis title."),
        ("y_label", "body mass (g)", "Y-axis title."),
        ("x_min", 170, "Left end of the x-axis."),
        ("x_max", 235, "Right end of the x-axis."),
        ("x_step", 10, "Distance between x tick numbers."),
        ("y_min", 2500, "Bottom of the y-axis."),
        ("y_max", 6500, "Top of the y-axis."),
        ("y_step", 1000, "Distance between y tick numbers."),
        ("Points", None, None),
        ("point_radius", 0.055, "Point size (manim units). This is the marker size."),
        ("point_opacity", 0.85, "1 = solid, lower = see-through."),
        ("Text", None, None),
        ("caption_1", "Pick two number columns: one for x, one for y", "Caption when the columns are chosen."),
        ("caption_2", "Each row becomes one point", "Caption while rows are placed one by one."),
        ("caption_3", "… and so on for all {N} penguins", "Caption during the fast part."),
        ("caption_4", "Colour can show a third column: {hue}", "Caption when a hue column is chosen. {hue} = its name."),
        ("caption_5", "Same points, different column for colour: {hue}", "Caption for the second hue column."),
    ],
    "Histogram": [
        ("Data", None, None),
        ("value_column", "flipper_length_mm", "The number column that is cut into bins."),
        ("table_columns", "species, flipper_length_mm", "Columns shown in the table (the bin column is added to the right)."),
        ("bar_color", "#5A7D9A", "Colour of all histogram bars (one colour: bins are not categories)."),
        ("Bins", None, None),
        ("bin_widths", "5, 20, 1, 5", "Bin widths shown in turn. The first is used while building; the rest show the effect."),
        ("bin_starts", "170, 160, 170, 170", "Left edge of the first bin, for each width above."),
        ("y_max_build", 8, "Top of the y-axis while rows are counted one by one."),
        ("y_max", "70, 200, 25, 70", "Top of the y-axis for each width above."),
        ("Axes", None, None),
        ("x_label", "flipper length (mm)", "X-axis title."),
        ("y_label", "number of penguins", "Y-axis title."),
        ("x_min", 160, "Left end of the x-axis."),
        ("x_max", 240, "Right end of the x-axis."),
        ("x_step", 10, "Distance between x tick numbers."),
        ("Text", None, None),
        ("caption_1", "A histogram counts one number column: {col}", "Caption when the column is chosen."),
        ("caption_2", "New column: which bin is each value in? Bins {w} mm wide", "Caption while the bin column is filled."),
        ("caption_3", "Each row adds one to its bin", "Caption while rows are counted one by one."),
        ("caption_4", "… and so on for all {N} penguins", "Caption during the fast part."),
        ("caption_5", "Bar height = how many values fall into that bin", "Caption when the histogram is complete."),
        ("caption_width_2", "Bins {w} mm wide: the two peaks merge into one", "Caption for the 2nd bin width."),
        ("caption_width_3", "Bins {w} mm wide: spiky, the shape is hard to see", "Caption for the 3rd bin width."),
        ("caption_width_4", "Back to {w} mm: two peaks. The bin width is your choice", "Caption for the 4th bin width."),
    ],
    "KDE": [
        ("Data", None, None),
        ("value_column", "flipper_length_mm", "The number column."),
        ("table_columns", "species, flipper_length_mm", "Columns shown in the table."),
        ("curve_color", "#5A7D9A", "Colour of the final density curve and its bells."),
        ("Bandwidth", None, None),
        ("bandwidths", "4.4, 1, 10, 4.4", "Bell widths (standard deviation, mm) shown in turn. 4.4 is Scott's rule for these data."),
        ("example_points", 3, "How many example bells stay visible while the bandwidth changes."),
        ("Axes", None, None),
        ("x_label", "flipper length (mm)", "X-axis title."),
        ("y_label_count", "penguins per mm (count)", "Y-axis title when the curve shows counts."),
        ("y_label_density", "density", "Y-axis title when the curve shows density."),
        ("x_min", 160, "Left end of the x-axis."),
        ("x_max", 245, "Right end of the x-axis."),
        ("x_step", 10, "Distance between x tick numbers."),
        ("y_max_build", 0.5, "Top of the y-axis (count) while the first bells are added."),
        ("Text", None, None),
        ("caption_1", "A density plot uses one number column: {col}", "Caption when the column is chosen."),
        ("caption_2", "Each value gets a small bell curve, {bw} mm wide", "Caption while bells are added one by one."),
        ("caption_3", "… one bell for each of the {N} penguins", "Caption during the fast part."),
        ("caption_4", "Add all the bells up: that is the density curve", "Caption while the bells are summed."),
        ("caption_5", "y as count: the area under the curve is {N} penguins", "Caption for the count version."),
        ("caption_6", "y as density: same shape, the area is 1", "Caption for the density version."),
        ("caption_bw", "Bell width {bw} mm: {what}", "Caption for each bandwidth. {what} comes from the next row."),
        ("bw_notes", "two peaks, very noisy, one peak, two peaks again. The width is your choice", "One note per bandwidth, separated by commas, in the same order."),
    ],
    "Box": [
        ("Data", None, None),
        ("value_column", "flipper_length_mm", "The number column."),
        ("group_column", "species", "One box per value of this column."),
        ("first_group", "Adelie", "The group used to build the first box."),
        ("box_fill_opacity", 0.35, "How strongly the box is filled with its colour (0 to 1)."),
        ("whisker_rule", 1.5, "Whiskers reach the furthest value within this many box lengths (IQR)."),
        ("Axes", None, None),
        ("x_label", "flipper length (mm)", "X-axis title."),
        ("y_label", "row (sorted by value)", "Y-axis title while the points are spread out."),
        ("x_min", 165, "Left end of the x-axis."),
        ("x_max", 235, "Right end of the x-axis."),
        ("x_step", 10, "Distance between x tick numbers."),
        ("Text", None, None),
        ("caption_1", "Pick one number column: {col}", "Caption when the column is chosen."),
        ("caption_2", "Each row is a point: x = its value, y = its row", "Caption while the points are placed."),
        ("caption_3", "Sort the rows by value: table and plot together", "Caption while sorting."),
        ("caption_4", "Mark the rows at 25%, 50% and 75% of the way", "Caption for the quartiles."),
        ("caption_5", "Squeeze the points into a box: 25% to 75%, line at 50%", "Caption for the box."),
        ("caption_6", "Whiskers reach the furthest point within {w} box lengths; the rest are outliers", "Caption for whiskers and outliers."),
        ("caption_7", "One box per species: compare them on the same axis", "Caption at the end."),
    ],
    "Violin": [
        ("Data", None, None),
        ("value_column", "flipper_length_mm", "The number column."),
        ("group_column", "species", "One violin per value of this column."),
        ("group_order", "Adelie, Gentoo, Chinstrap", "Order in which the violins are built (left to right)."),
        ("fill_opacity", 0.45, "How strongly each violin is filled (0 to 1)."),
        ("Bandwidth", None, None),
        ("bandwidths", "3, 1, 8, 3", "Bell widths (mm) shown in turn, for all violins together."),
        ("Axes", None, None),
        ("value_label", "flipper length (mm)", "Title of the value axis."),
        ("table_columns", "species, flipper_length_mm", "Columns shown in the table."),
        ("v_min", 165, "Low end of the value axis."),
        ("v_max", 250, "High end of the value axis."),
        ("v_step", 10, "Distance between tick numbers."),
        ("Text", None, None),
        ("caption_1", "Start from the density curve of one group: {g}", "Caption for the first density curve."),
        ("caption_2", "Turn it on its side…", "Caption while rotating."),
        ("caption_3", "… and mirror it: a violin", "Caption while mirroring."),
        ("caption_4", "Add the next group: {g}", "Caption for each further group."),
        ("caption_bw", "Bell width {bw} mm: {what}", "Caption for each bandwidth."),
        ("bw_notes", "the starting violins, bumpy, smooth: detail is gone, back to the start", "One note per bandwidth, in order."),
    ],
    "Line": [
        ("Data", None, None),
        ("year", 2008, "Breeding season shown. Data: penguins_raw.csv, date each nest was first found with an egg."),
        ("x_column", "date", "Column on the x-axis (ordered)."),
        ("y_column", "nests", "Column on the y-axis: nests found so far (running total)."),
        ("group_column", "species", "One line per value of this column."),
        ("first_group", "Adelie", "The group shown on its own first."),
        ("table_columns_first", "date, nests", "Columns of the first table (one group only)."),
        ("table_columns", "date, species, nests", "Columns of the second table (all groups)."),
        ("Axes", None, None),
        ("x_label", "date (November {year})", "X-axis title. {year} = the year above."),
        ("y_label", "nests found so far", "Y-axis title."),
        ("x_min_day", 1, "First day of November on the x-axis."),
        ("x_max_day", 26, "Last day of November on the x-axis."),
        ("x_step_days", 5, "Days between x tick labels."),
        ("y_min", 0, "Bottom of the y-axis."),
        ("y_max", 26, "Top of the y-axis."),
        ("y_step", 5, "Distance between y tick numbers."),
        ("Points and lines", None, None),
        ("point_radius", 0.07, "Point (marker) size."),
        ("line_width", 4, "Line thickness."),
        ("line_style", "straight", "straight = straight lines between points; steps = flat, then jump at each point."),
        ("Text", None, None),
        ("caption_1", "Pick an ordered column for x and a number column for y", "Caption when the columns are chosen."),
        ("caption_2", "Each row becomes one point", "Caption while rows are placed one by one."),
        ("caption_3", "… and so on for all {N} rows", "Caption during the fast part."),
        ("caption_4", "Join the points in x order", "Caption while the line is drawn."),
        ("caption_5", "Add the other species: one line each", "Caption when the full table appears."),
        ("caption_6", "Keep the dots: they are the real measurements", "Caption at the end."),
    ],
}


def build(path):
    wb = Workbook()
    info = wb.active
    info.title = "How to use"
    lines = [
        ("How to use this file", BOLD),
        ("Every choice in the plot animations is listed here, one sheet per plot, plus 'Global' for what all plots share.", BASE),
        ("Change only the blue cells in the 'value' column. Keep the 'setting' names as they are.", BASE),
        ("Colours are hex codes like #4C72B0. Sizes and times are plain numbers.", BASE),
        ("Then ask Claude to re-render: every animation reads this file, so one change updates all plots.", BASE),
        ("Example: to make all Gentoo points and bars darker green, change Global > color_Gentoo to #2E7D4F.", BASE),
    ]
    for i, (t, f) in enumerate(lines, 1):
        info.cell(row=i, column=1, value=t).font = f
    info.column_dimensions["A"].width = 110

    for name, rows in SHEETS.items():
        ws = wb.create_sheet(name)
        for j, h in enumerate(("setting", "value", "what it changes"), 1):
            c = ws.cell(row=1, column=j, value=h)
            c.font = BOLD
            c.fill = PatternFill("solid", fgColor="E8E8E8")
        r = 2
        for key, val, note in rows:
            if val is None and note is None:
                c = ws.cell(row=r, column=1, value=key)
                c.font = Font(name="Arial", bold=True, color="555555")
            else:
                ws.cell(row=r, column=1, value=key).font = BASE
                v = ws.cell(row=r, column=2, value=val)
                v.font = BLUE
                v.alignment = Alignment(horizontal="left")
                ws.cell(row=r, column=3, value=note).font = BASE
            r += 1
        for col, w in zip("ABC", (28, 48, 95)):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = "A2"
    wb.save(path)


if __name__ == "__main__":
    build("anim_settings.xlsx")
    print("written anim_settings.xlsx")
