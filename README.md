# pdf

A package for [Scaly](https://scaly.io) that writes PDF files: a document of
pages carrying text, rules, filled rectangles and images, with named
destinations, links and page labels.

It is small on purpose. Text is UTF-8, set in one of two kinds of font:

- the standard fonts every PDF reader brings along — Helvetica, Times and
  Courier, each upright and italic, medium and bold. Nothing is embedded;
  they have the characters of Windows code page 1252 and print `?` for any
  other;
- TrueType and OpenType fonts the document is given. Such a font is
  embedded, and the text may be any Unicode the font has.
  `PdfFontFiles` finds the file of a family and style among the fonts of a
  directory.

Either way a program can measure a run before it places it. A font given
kerns its pairs, as its GPOS table's feature `kern` says, or else its
`kern` table, in what it measures and in what it sets -- or sets and
measures every character by its own advance where a program asks for that
(`unkerned_text`, `unkerned_width`). A line of a font given is as high as
applications on Windows make it: by its OS/2 table where it has one, else
by its `hhea` table (`line_height`, `descent`). Images are JPEG and PNG.
The package needs no library.

It places marks where it is told to; it does not break lines or pages. The
PDF backend of [dazzle](https://github.com/rschleitzer/dazzle) is built on
it and does.

## Use

```scaly
package scaly 0.2.0
package pdf 0.2.0

use pdf.Font.PdfFont
use pdf.Document.PdfDocument

var doc PdfDocument()
doc.begin_page(595276, 841890)                  ; A4
let font PdfFont.select("Times", true, false)   ; bold, upright
doc.text(font, 24000, 72000, 100000, "Hello")
doc.line(72000, 110000, 523000, 110000, 500)
doc.end_page()
doc.write(String("hello.pdf"))
```

Lengths are integers in thousandths of a point, and a position is measured
from the top left corner of the page, y downwards. Text is placed at its
baseline.

A font of the system, by its family name:

```scaly
use pdf.FontFiles.PdfFontFiles

var files PdfFontFiles()
files.scan(String("/usr/share/fonts"), 3)       ; three levels down
let path files.find("DejaVu Serif", false, true)   ; italic
let serif doc.add_font(File.read_to_string(path).as_slice())
doc.text(serif, 12000, 72000, 140000, "Ελληνικά, Кириллица, 中文")
```

| | |
|---|---|
| `PdfFont.select` | a standard font by family name, weight and posture |
| `PdfFontFiles.scan`, `find` | the font files of a directory; the file of a family and style |
| `add_font`, `text_width`, `has_character` | take a TrueType or OpenType file's bytes; measure text in a font; ask whether it has a character |
| `begin_page`, `end_page` | a page of a width and height |
| `set_color`, `text`, `line`, `fill_rectangle`, `circle`, `fill_circle` | marks on the open page |
| `add_jpeg`, `add_png`, `image` | take an image file's bytes, place the image |
| `begin_path`, `move_to`, `line_to`, `curve_to`, `close_path`, `end_path` | a path of straight lines and cubic curves, filled by the nonzero or the even-odd rule, its line drawn with ends and corners of a kind, or both |
| `save`, `restore`, `clip`, `turn` | keep the graphics state and bring it back; in between, draw inside a rectangle only, and scaled and turned by quarter turns about a point |
| `add_destination`, `add_page_label` | a named place; how a reader numbers the pages |
| `add_link`, `add_goto` | a rectangle of the open page that opens a URI; that goes to a named place |
| `clear` | forget the pages and keep the fonts, to set the pages again |
| `finish`, `write` | the bytes of the file; the file |

The file is PDF 1.4, or 1.6 when it embeds an OpenType font with PostScript
outlines, and carries no date and no identifier: the same calls write the
same bytes.

A font with TrueType outlines is embedded with the outlines of the glyphs
used only, keeping every glyph's number; of a collection (`.ttc`) the first
font is taken. A font with PostScript outlines (`OTTO`, a CFF table) is
embedded whole, as the OpenType file it is. There is no shaping: a character is its glyph, placed left to right.

A JPEG and a PNG without alpha channel go into the file as they are. A PNG
with an alpha channel is decoded, and its transparency becomes a soft mask;
it is written run-length coded, which is the only compression here. It is
decoded when the document is written, not when it is taken: a document
that is laid out with and never written decodes none. One whose rows
cannot be decoded is set as nothing. An interlaced PNG is refused. A PDF goes in as a form XObject of its first
page: its content decoded (none or FlateDecode), its resources copied as
direct objects. A PDF whose objects lie in object streams, or whose page's
resources hold a stream of their own (a font, an image), is refused.

## Build and test

Install Scaly and declare the package with where it comes from:

```scaly
package pdf 0.2.0 "github.com/rschleitzer/pdf"
```

`scaly build`, `run` and `test` fetch it with git the first time. (Without
the address the compiler looks for `packages/pdf` in the `packages` directory
of the program that uses it, or of the installation.)

**A published version does not change.** `packages/pdf/published` names
the published versions, each with the commit and the git tree of its
directory; `scaly publish` writes the lines. Whoever fetched such a version
has exactly those files. `scaly publish --check`, which the tests run, says
so when a published directory or a line is not what it was, and when a new
version's number understates what it changed. A change to the package goes
into a new version directory.

```sh
tests/run.sh
```

`packages/pdf/0.2.0/pdf/Metrics.scaly` is generated by `tools/metrics.py`
from the Adobe Font Metrics files of the standard fonts in `tools/afm`. The
two fonts the tests embed, `tests/data/tiny*.ttf`, are written by
`tools/tinyfont.py`; their glyphs are rectangles.

## The books

*The pdf Book* is three books in one DocBook set, `book/pdf-book.xml`:
*Installation* (the package in a project, its versions, the tests),
the *User's Guide* (a tour from a first page to fonts, images, links and an
outline, then every type and procedure with what it takes and gives, and
what is not here) and the *Developer's Guide* (how the file is written, how
fonts and images are read, the tests and tools, and what must hold when the
package is changed). Every program they show lies under `book/examples` and
is compiled and run by `book/examples/run.sh`, which also reads each PDF
they write again (`book/tools/pdfcheck.py`); `python3 book/tools/build.py
--check` holds the chapters against their templates and every file, name
and declaration they quote against the sources.

```sh
book/tools/set.sh pdf  <out-dir>     # pdf-install.pdf, pdf-user.pdf, pdf-developer.pdf
book/tools/set.sh html <out-dir>     # the pages of all three, with a search
```

They are set by [dazzle](https://github.com/rschleitzer/dazzle) (`DAZZLE`
names the program) with the outfit for DocBook of
[dazy](https://github.com/rschleitzer/dazy), which is not in this
repository: `book/tools/set.sh` lays the outfit whose script `OUTFIT` names
(`docbook/outfit.py` of a dazy checkout), else takes a copy laid in
`book/docbook`. `book/README.md` says more.

## License

MIT, see `LICENSE`. The font metrics files in `tools/afm` and the widths
derived from them are Adobe's: Copyright (c) 1985, 1987, 1989, 1990, 1997
Adobe Systems Incorporated, to be used, copied and distributed for any
purpose provided their notices stay (`tools/afm/MustRead.html`).
