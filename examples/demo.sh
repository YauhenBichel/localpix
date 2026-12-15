#!/bin/sh
# Demo with a made-up picture. Run from the top folder of the repository.
set -e
out="${TMPDIR:-/tmp}/localpix-demo.png"
rm -f "$out"
echo "1. What does the picture hold? (counts only, no text)"
python3 -m localpix report examples/sample.png
echo
echo "2. Its text, with private values covered"
python3 -m localpix read examples/sample.png --covered
echo
echo "3. Save a covered copy and check it"
python3 -m localpix cover examples/sample.png "$out" --kind all
echo "Covered copy: $out"
