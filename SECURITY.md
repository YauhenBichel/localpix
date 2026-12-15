# Security

localpix exists to keep pictures and PDFs on the machine. A fault that breaks
that promise is a security fault. Examples:

- any network connection made by localpix itself;
- text of a picture shown where only counts are promised (`report`, the tool
  results of `picture_report`, error messages);
- a value that stays readable after `cover` while the result says `left: 0`;
- hidden data (EXIF, GPS, comments, a PDF text layer) that stays in an output
  that should not have it;
- an output that replaces the input or another file without `overwrite`.

## How to report

Do not open a public issue. Use **Security → Report a vulnerability** on the
GitHub page of this repository (private vulnerability reporting).

Send made-up pictures only. Never attach a real document.

## What to expect

A first answer within 7 days. A fix or a written limit in the README for every
confirmed fault. The newest release is the supported one.

## Known limits (not faults)

They are listed in the README under "Limits" and "On any system": pattern
finding is weaker with the rapidocr reader; a cover is only as good as the
reader's boxes, so always look at `found` and `left`.
