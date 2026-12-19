"""Run from the project folder:  python3 -m unittest discover -s tests"""
import io, json, os, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import localpix
from localpix import find, edit, __main__ as cli

FONTS = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "C:/Windows/Fonts/arial.ttf"]
LINES = ["Hello from the walrus team", "Write to anna@example.org today", "Call 020 7946 0958 after lunch",
         "Order 12345678 costs £1,250.00"]


def picture(path, lines=LINES):
    from PIL import Image, ImageDraw, ImageFont
    font = next((ImageFont.truetype(f, 40) for f in FONTS if os.path.exists(f)), None)
    im = Image.new("RGB", (1100, 90 * len(lines) + 60), "white")
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((40, 40 + 90 * i), l, fill="black", font=font)
    exif = Image.Exif()
    exif[0x010E] = "a private note"
    im.save(path, exif=exif)


PAGE = {"width": 100, "height": 50, "lines": [
    {"text": "mail anna@example.org now", "box": [0, 0, 90, 10], "conf": 1.0,
     "words": [{"text": "mail", "box": [0, 0, 20, 10]}, {"text": "anna@example.org", "box": [25, 0, 70, 10]},
               {"text": "now", "box": [75, 0, 90, 10]}]},
    {"text": "card 4111 1111 1111 1111 ok", "box": [0, 20, 90, 30], "conf": 1.0,
     "words": [{"text": t, "box": [i * 15, 20, i * 15 + 12, 30]} for i, t in enumerate("card 4111 1111 1111 1111 ok".split())]}]}


class Find(unittest.TestCase):
    def test_value_over_several_words_gets_every_box(self):
        hits = find.find(PAGE, find.patterns(["all"]))
        self.assertEqual(find.counts(hits), {"email": 1, "card": 1})
        self.assertEqual(len([h for h in hits if h["kind"] == "card"][0]["boxes"]), 4)
        self.assertEqual([h for h in hits if h["kind"] == "email"][0]["boxes"], [[25, 0, 70, 10]])

    def test_covered_text_keeps_the_rest(self):
        t = find.covered_text(PAGE, find.patterns(["all"], words=["mail"]))
        self.assertEqual(t, "[word] [email] now\ncard [card] ok")

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            find.patterns(["passport"])


# Lines as rapidocr gives them (issue #4): one box per line, words joined, signs full-width.
JOINED = ["Order12345678costs£1,250.00", "Total:$99.50due12/03/2026", "Fee€40and15EUR", "Paid1,250.00today",
          "Due：￡75.00", "Writetoanna@example.orgtoday"]


class RapidWords(unittest.TestCase):
    """The rapidocr path with a made-up reader result, so no rapidocr is needed."""
    def setUp(self):
        from localpix import reader
        self.reader, self.was = reader, reader._state.get("rapid", "unset")
        boxes = [[[40, 40 + 90 * i], [1000, 40 + 90 * i], [1000, 90 + 90 * i], [40, 90 + 90 * i]] for i in range(len(JOINED))]
        reader._state["rapid"] = lambda png: ([[b, t, 0.9] for b, t in zip(boxes, JOINED)], 0.1)

    def tearDown(self):
        if self.was == "unset":
            self.reader._state.pop("rapid", None)
        else:
            self.reader._state["rapid"] = self.was

    def test_found_before_and_after_word_splitting(self):
        pats = find.patterns(["all"])
        # before: words cut at spaces only, as localpix 0.1.0 did
        before = {"lines": [{"text": t, "box": [0, 0, 1, 1], "words": [{"text": w, "box": [0, 0, 1, 1]} for w in t.split()]}
                            for t in JOINED]}
        self.assertEqual(find.counts(find.find(before, pats)), {"money": 3, "number": 1, "email": 1})
        after = self.reader._by_rapid(b"", (1100, 600))
        self.assertEqual(find.counts(find.find(after, pats)), {"money": 6, "number": 1, "date": 1, "email": 1})
        self.assertEqual([w["text"] for w in after["lines"][1]["words"]], ["Total:", "$99.50", "due", "12/03/2026"])
        self.assertEqual(after["lines"][4]["text"], "Due:£75.00")

    def test_word_boxes_stay_inside_the_line_and_in_order(self):
        for line in self.reader._by_rapid(b"", (1100, 600))["lines"]:
            l, t, r, b = line["box"]
            lefts = [w["box"][0] for w in line["words"]]
            self.assertEqual(lefts, sorted(lefts))
            for w in line["words"]:
                self.assertTrue(l <= w["box"][0] < w["box"][2] <= r and w["box"][1] == t and w["box"][3] == b)

    def test_emails_links_and_capitals_with_digits_stay_whole(self):
        for w in ["anna@example.org", "https://example.org/a1b2", "www.example.org", "GB29NWBK60161331926819",
                  "SW1A1AA", "QQ123456C", "40€"]:
            self.assertEqual(self.reader._pieces(w), [w])

    def test_money_with_sign_after_or_missed(self):
        pats = find.patterns(["money"])
        page = {"lines": [{"text": t, "box": [0, 0, 1, 1]} for t in ["40 €", "1,250.00", "3.14", "1,250", "2026"]]}
        self.assertEqual([h["text"] for h in find.find(page, pats)], ["40 €", "1,250.00"])


class Files(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "in.png")
        picture(self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_strip_drops_hidden_data_and_keeps_pixels(self):
        from PIL import Image
        self.assertEqual(edit.hidden(self.p)["exif"], 1)
        out = os.path.join(self.d, "out.png")
        edit.strip(self.p, out)
        self.assertEqual(edit.hidden(out)["exif"], 0)
        self.assertEqual(Image.open(out).tobytes(), Image.open(self.p).convert("RGB").tobytes())

    def test_box_is_black_after_cover_and_crop_has_the_size(self):
        from PIL import Image
        out = os.path.join(self.d, "out.png")
        r = edit.cover(self.p, out, boxes=[(40, 40, 300, 80)], pad=0)
        self.assertEqual((r["boxes"], r["left"]), (1, None))
        self.assertEqual(Image.open(out).crop((40, 40, 300, 80)).getextrema(), ((0, 0),) * 3)
        edit.crop(self.p, out, (0, 0, 200, 100))
        with Image.open(out) as im:
            self.assertEqual(im.size, (200, 100))

    def test_pdf_has_one_page_per_picture(self):
        out = os.path.join(self.d, "out.pdf")
        edit.to_pdf([self.p, self.p], out)
        with open(out, "rb") as fh:
            data = fh.read()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertNotIn(b"walrus", data)
        self.assertNotIn(b"private note", data)

    @unittest.skipUnless(localpix.backend(), "no on-device reader on this machine")
    def test_read_report_and_cover_with_the_real_reader(self):
        page = localpix.read(self.p)
        self.assertIn("walrus", localpix.text(page))
        rep = localpix.report(self.p)
        self.assertNotIn("anna", json.dumps(rep))
        exact = localpix.backend() != "rapidocr"  # that reader can join words (see RapidWords)
        for k in ("email", "phone", "money", "number") if exact else ("email", "money"):
            self.assertEqual(rep["found"].get(k), 1, (k, rep["found"]))
        out = os.path.join(self.d, "safe.png")
        r = localpix.cover(self.p, out, kinds=["all"])
        self.assertEqual(r["left"], 0)
        after = localpix.text(localpix.read(out))
        self.assertIn("walrus", after)
        for gone in ("anna@example.org", "7946", "12345678", "1,250") if exact else ("anna@example.org", "12345678"):
            self.assertNotIn(gone, after)

    @unittest.skipUnless(localpix.backend(), "no on-device reader on this machine")
    def test_command_line_report_shows_no_text(self):
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(cli.main(["report", self.p]), 0)
        self.assertNotIn("walrus", buf.getvalue())
        self.assertEqual(json.loads(buf.getvalue())["lines"], 4)



class Server(unittest.TestCase):
    """The tool server, driven as an assistant would drive it."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "in.png")
        picture(self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def ask(self, *msgs):
        import subprocess
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        r = subprocess.run([sys.executable, "-m", "localpix.mcp"], cwd=root, capture_output=True, timeout=120,
                           input="".join(json.dumps(m) + "\n" for m in msgs).encode())
        return [json.loads(l) for l in r.stdout.decode().splitlines()]

    def test_handshake_and_tool_list(self):
        out = self.ask({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                       {"jsonrpc": "2.0", "method": "notifications/initialized"},
                       {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual([m["id"] for m in out], [1, 2])
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(len(out[1]["result"]["tools"]), 6)

    def test_existing_output_and_input_are_not_replaced(self):
        def call(out):
            return self.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                             "params": {"name": "picture_strip", "arguments": {"path": self.p, "out": out}}})[0]["result"]
        self.assertTrue(call(self.p)["isError"])
        self.assertNotIn("isError", call(os.path.join(self.d, "o.png")))
        self.assertTrue(call(os.path.join(self.d, "o.png"))["isError"])

    @unittest.skipUnless(localpix.backend(), "no on-device reader on this machine")
    def test_read_is_covered_by_default(self):
        t = self.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "picture_read", "arguments": {"path": self.p}}})[0]["result"]["content"][0]["text"]
        self.assertIn("walrus", t)
        self.assertIn("[email]", t)
        self.assertNotIn("anna", t)


@unittest.skipUnless(localpix.backend(), "no on-device reader on this machine")
class Pdf(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        a, b = os.path.join(self.d, "a.png"), os.path.join(self.d, "b.png")
        picture(a)
        picture(b, ["Second page about otters", "Nothing private here"])
        self.p = os.path.join(self.d, "in.pdf")
        edit.to_pdf([a, b], self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_report_counts_by_page_and_shows_no_text(self):
        rep = localpix.report(self.p)
        self.assertEqual((rep["pages"], rep["text_layer"]), (2, False))
        self.assertEqual(rep["by_page"][0]["found"].get("email"), 1)
        self.assertEqual(rep["by_page"][1]["found"], {})
        self.assertNotIn("walrus", json.dumps(rep))

    def test_read_one_page_and_page_list(self):
        self.assertIn("otters", localpix.text(localpix.read(self.p, page=2)))
        self.assertEqual([g["page"] for g in localpix.read_pages(self.p, "2,1")], [2, 1])
        with self.assertRaises(ValueError):
            localpix.read_pages(self.p, "3")

    def test_cover_gives_a_picture_only_pdf_without_the_values(self):
        out = os.path.join(self.d, "safe.pdf")
        r = localpix.cover(self.p, out, kinds=["all"])
        self.assertEqual((r["left"], r["pages"]), (0, 2))
        self.assertEqual(localpix.report(out)["found"], {})
        self.assertFalse(localpix.pdf.info(out)["text"] and any(localpix.pdf.info(out)["text"]))
        self.assertIn("alrus", localpix.text(localpix.read(out, page=1)))
        with self.assertRaises(ValueError):
            localpix.cover(self.p, os.path.join(self.d, "x.png"), kinds=["all"])

    def test_cover_reads_the_saved_pdf_again_page_by_page(self):
        out = os.path.join(self.d, "safe.pdf")
        r = localpix.cover(self.p, out, kinds=["all"])
        self.assertEqual(r["text_layer"], False)
        self.assertEqual([(g["page"], g["left"]) for g in r["by_page"]], [(1, 0), (2, 0)])
        self.assertEqual(r["by_page"][0]["covered"].get("email"), 1)
        self.assertEqual(r["by_page"][1]["covered"], {})
        r = localpix.cover(self.p, os.path.join(self.d, "two.pdf"), kinds=["all"], pages="2")
        self.assertEqual(([g["page"] for g in r["by_page"]], r["pages"]), ([2], 1))

    def test_command_line_cover_pdf_prints_counts_per_page_only(self):
        import contextlib
        buf, out = io.StringIO(), os.path.join(self.d, "safe.pdf")
        with contextlib.redirect_stdout(buf):
            self.assertEqual(cli.main(["cover", self.p, out, "--kind", "all"]), 0)
        got = json.loads(buf.getvalue())
        self.assertEqual((got["left"], got["text_layer"], len(got["by_page"])), (0, False, 2))
        self.assertNotIn("anna", buf.getvalue())
        self.assertTrue(localpix.pdf.is_pdf(out))


def text_pdf(path, line):
    """A made-up one-page PDF with a real text layer (Helvetica), written by hand."""
    body = ("BT /F1 24 Tf 40 700 Td (%s) Tj ET" % line).encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    with open(path, "wb") as fh:
        fh.write(out)


def pdf_reader():
    """True when PDF pages can be made into pictures and the text layer can be counted."""
    return bool(localpix.reader.helper("pdfpage") or localpix.pdf._pdfium()
                or (shutil.which("pdftoppm") and shutil.which("pdftotext")))


@unittest.skipUnless(pdf_reader(), "no PDF reader on this machine")
class PdfTextLayer(unittest.TestCase):
    """A PDF with a text layer comes out as pictures only; works without a picture reader (--box)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "text.pdf")
        text_pdf(self.p, "Card 4111 1111 1111 1111 for Walrus Ltd")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_text_layer_is_gone_after_cover(self):
        self.assertTrue(any(localpix.pdf.info(self.p)["text"]))
        out = os.path.join(self.d, "safe.pdf")
        r = localpix.cover(self.p, out, boxes=[(0, 0, 1700, 400)])
        self.assertEqual((r["text_layer"], r["left"], r["pages"], r["boxes"]), (False, None, 1, 1))
        self.assertFalse(any(localpix.pdf.info(out)["text"]))
        with open(out, "rb") as fh:
            self.assertNotIn(b"4111", fh.read())


class AnyProvider(unittest.TestCase):
    def test_three_forms_hold_the_same_tools(self):
        from localpix import tools
        names = [t["name"] for t in tools.schemas("mcp")]
        self.assertEqual([t["function"]["name"] for t in tools.schemas("openai")], names)
        self.assertEqual([t["name"] for t in tools.schemas("anthropic")], names)
        self.assertEqual(tools.schemas("openai")[0]["function"]["parameters"]["type"], "object")

    def test_call_takes_json_text_and_never_raises(self):
        from localpix import tools
        self.assertEqual(tools.call_text("picture_strip", "{not json")[1], False)
        self.assertEqual(tools.call_text("no_such_tool", "{}")[1], False)
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "a.png")
            picture(p)
            text, ok = tools.call_text("picture_strip", json.dumps({"path": p, "out": os.path.join(d, "b.png")}))
            self.assertTrue(ok, text)
        finally:
            shutil.rmtree(d)


FAKE = """#!%s
import sys
sys.stdin.buffer.read()
rows = [(1, 1, "Hello", 10, 10, 50, 20), (1, 2, "anna@example.org", 70, 10, 160, 20), (2, 1, "bye", 10, 50, 30, 20)]
print("level\\tpage_num\\tblock_num\\tpar_num\\tline_num\\tword_num\\tleft\\ttop\\twidth\\theight\\tconf\\ttext")
for line, word, text, x, y, w, h in rows:
    print("\\t".join(str(v) for v in (5, 1, 1, 1, line, word, x, y, w, h, 96.0, text)))
"""


@unittest.skipIf(os.name == "nt", "the stand-in program is a script with a #! line")
class OtherSystems(unittest.TestCase):
    """The path used on Linux and Windows, with the Apple helpers turned off and a stand-in for tesseract."""

    def run_py(self, code, d):
        import subprocess
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = dict(os.environ, LOCALPIX_NATIVE="0", PATH=d + os.pathsep + os.environ.get("PATH", ""), PYTHONPATH=root)
        r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return json.loads(r.stdout.decode())

    def test_tesseract_words_boxes_and_pdf_by_poppler(self):
        d = tempfile.mkdtemp()
        try:
            exe = os.path.join(d, "tesseract")
            with open(exe, "w") as fh:
                fh.write(FAKE % sys.executable)
            os.chmod(exe, 0o755)
            p = os.path.join(d, "a.png")
            picture(p)
            page = self.run_py("import json,localpix;print(json.dumps(localpix.read(%r)))" % p, d)
            self.assertEqual(page["reader"], "tesseract")
            self.assertEqual([l["text"] for l in page["lines"]], ["Hello anna@example.org", "bye"])
            self.assertEqual(page["lines"][0]["words"][1]["box"], [70, 10, 230, 30])
            rep = self.run_py("import json,localpix;print(json.dumps(localpix.report(%r)))" % p, d)
            self.assertEqual(rep["found"], {"email": 1})
            if shutil.which("pdftoppm") and shutil.which("pdfinfo"):
                pdf = os.path.join(d, "a.pdf")
                edit.to_pdf([p], pdf)
                rep = self.run_py("import json,localpix;print(json.dumps(localpix.report(%r)))" % pdf, d)
                self.assertEqual((rep["pages"], rep["by_page"][0]["size"][0] > 0, rep["found"]), (1, True, {"email": 1}))
        finally:
            shutil.rmtree(d)


class PlainOutputAndHelp(unittest.TestCase):
    def test_help_has_descriptions_and_plain_text(self):
        r = subprocess.run([sys.executable, "-m", "localpix", "--help"], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0)
        out = r.stdout
        self.assertNotIn("\x1b[", out)
        for ch in "┌┐└┘│─╔╗╚╝║═":
            self.assertNotIn(ch, out)
        for flag in ("--kind", "--word", "--regex", "--box", "--lang", "--covered", "--pages"):
            line = next((l for l in out.splitlines() if flag in l), "")
            self.assertTrue(len(line.strip()) > len(flag) + 6, f"missing help text for {flag}: {line!r}")

    def test_errors_are_plain_text_and_say_what_to_do(self):
        for args, expected in (
            (["report"], "--help"),
            (["cover", "in.png", "out.png"], "--kind"),
            (["cover", "in.png", "out.png", "--box", "1,2,3"], "four integers"),
        ):
            r = subprocess.run([sys.executable, "-m", "localpix", *args], capture_output=True, text=True, timeout=30)
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn("\x1b[", r.stderr)
            self.assertIn(expected, r.stderr)


if __name__ == "__main__":
    unittest.main()
