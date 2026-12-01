# Documents, reports and PDFs

`wada.py export docx` prints document roles: page, body_text, heading_1, heading_2, caption,
link, rule_line, table_header_fill/text, table_stripe, callout_fill/border, chart_series.

- **Page:** white unless the brief asks for a tinted page; tinted pages waste ink when
  printed.
- **Headings:** heading_1 in the plate's primary color; heading_2 and body in body_text.
- **Tables:** header row in table_header_fill with table_header_text; stripes in
  table_stripe; thin rules in rule_line.
- **Callouts:** callout_fill with a left border in callout_border.
- **Charts and figures:** chart_series in order.

python-docx: set colors on styles (`Heading 1`, `Normal`, `Caption`, the table style), not
on individual runs, so the user's later edits keep the palette. For HTML-to-PDF reports, use
`wada.py export css` and the web mapping instead.

For print, the plate also carries the book's original CMYK values (`plate[].cmyk`); give
them to the printer alongside the hexes.

Put `credit` in document properties (Comments) or a colophon line if the document has one.

Run `wada.py lint report.docx` before delivering.
