# Charts and data visualization

- Categorical series: `chart` from `wada.palette.json` (`wada.py export chart`), in order.
  If a chart needs more series than the plate has, do not invent colors: group the
  smallest categories into "Other" in `muted_text`, or use one series color with labels.
- Sequential (one measure, low to high): ramp from `roles.surface` to `roles.primary`.
- Diverging: `chart[0]` to `roles.surface` to `chart[1]`.
- Axes, gridlines, labels: `roles.muted_text` and `roles.border`; titles in `roles.text`.
- Background: `roles.background`.
- matplotlib: `exec` the output of `wada.py export matplotlib`, or paste it at the top of
  the script.
