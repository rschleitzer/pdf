# pdf

A package for [Scaly](https://scaly.io) that writes PDF files: a document of
pages carrying text, rules, shapes, paths and images, with named
destinations, links, an outline and page labels.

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
by its `hhea` table (`line_height`, `descent`). Images are JPEG and PNG,
and the first page of a PDF. The package needs no library.

No call stops a program for what it is handed. A file that cannot be taken
is refused with -1; a call that names a font, an image or a page there is
not does nothing, and a question about one answers 0, false, nothing or a
default (`line_height`: 1.15 times the size).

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
| `PdfFont.text_width`, `width`, `ascender`, `descender`, `encode`, `names`, `base_name` | measure in a standard font without a document; its code for a character; whether a family's name has a word in it; its name in the file |
| `PdfFont.decode`, `decoded`, `append` | read a character of UTF-8 and the bytes it takes; write one |
| `PdfFontFiles.scan`, `add_file`, `count`, `find` | the font files of a directory; one file more; how many there are; the file of a family and style |
| `add_font` | take a TrueType or OpenType file's bytes |
| `text_width`, `unkerned_width`, `kern`, `advance`, `units` | measure text in a font, with its kerning or without; the kerning of a pair and the advance of a character in the font's own units |
| `line_height`, `descent`, `underline`, `score_thickness`, `strike`, `cap_height` | the line of a font and where its scores go, at a size |
| `has_character`, `has_math`, `math_value` | ask whether a font has a character; whether it is made for formulas, and a constant of its MATH table |
| `begin_page`, `end_page`, `page_count` | a page of a width and height; how many there are |
| `set_title` | the title in the document's information |
| `set_color`, `text`, `spaced_text`, `unkerned_text` | the colour of what follows; a run of text, with space after every character, with none of its pairs kerned |
| `line`, `dashed_line`, `fill_rectangle`, `circle`, `fill_circle` | rules and shapes on the open page |
| `begin_path`, `move_to`, `line_to`, `curve_to`, `close_path`, `end_path` | a path of straight lines and cubic curves, filled by the nonzero or the even-odd rule, its line drawn with ends and corners of a kind, or both |
| `save`, `restore`, `clip`, `turn` | keep the graphics state and bring it back; in between, draw inside a rectangle only, and scaled and turned by quarter turns about a point |
| `add_jpeg`, `add_png`, `add_pdf`, `image` | take an image file's bytes, or the first page of a PDF; place the image |
| `image_count`, `image_width`, `image_height` | the images taken; the size of one in its pixels |
| `probe`, `pdf_size`, `resolution` | the size and the resolution a file states, without taking it |
| `is_form`, `form_x`, `form_y`, `form_turn`, `form_content` | of an image that is a PDF's page: its box, the degrees it is shown turned by, its content |
| `add_destination`, `destination_page` | a named place; the page it lies on |
| `add_link`, `add_goto` | a rectangle of the open page that opens a URI; that goes to a named place |
| `add_outline`, `set_outline_open` | an entry of the outline a reader shows beside the pages, under one added before; how many of its levels show opened |
| `add_page_label` | how a reader numbers the pages from a page on |
| `clear` | forget the pages and what was said with them -- images, destinations, links, labels, the outline -- and keep the fonts, the title and how the outline opens, to set the pages again |
| `finish`, `write` | the bytes of the file; the file |

The file is PDF 1.4, or 1.6 as soon as an OpenType font with PostScript
outlines was given to the document, and carries no date and no identifier:
the same calls write the same bytes. A document without a page is no file:
`finish` answers no bytes for it, and `write` false.

The outline is a tree of entries, each with a title and the named
destination it goes to; the destination may be added before the entry or
after it. Page labels are written in the order of their pages, whatever
order they were given in, and where there are any the first page has one.

A font with TrueType outlines is embedded with the outlines of the glyphs
used only, keeping every glyph's number; of a collection (`.ttc`) the first
font is taken. A font with PostScript outlines (`OTTO`, a CFF table) is
embedded whole, as the OpenType file it is -- of a collection, as the file
the first font's tables make. A font is taken only if every table it cannot
do without lies whole in its file -- with PostScript outlines every table
the file lists that is not empty --, and the outlines written of a font are
together no longer than the outlines it has, though it may say of many
glyphs that they are the same long one. A glyph its character map names
beyond the glyphs it counts is the glyph for what a font does not have. A
font with PostScript outlines that is keyed by CIDs is written with the
numbers of its glyphs, which a reader takes for the CIDs: right where the
two are the same, as in many such fonts, and other glyphs where not. There
is no shaping: a character is its glyph, placed left to right.
`PdfFontFiles` reads `.ttf` and `.otf` files, keeps a family's name as UTF-8
and finds it by that name, its letters from A to Z in any case.

A JPEG and a PNG without alpha channel go into the file as they are. A
JPEG is one a PDF reader decodes -- baseline, extended sequential or
progressive, eight bits a component, of one, three or four components --
with a scan, and is followed, undecoded, to its end mark; four components
are written as inverted where the file has the segment of Adobe's programs,
which write them so. A PNG is read to its end chunk. A file that ends before
that is refused. A PNG with an alpha channel is decoded, and its transparency
becomes a soft mask; it is written run-length coded, which is the only
compression here. It is decoded when the document is written, not when it
is taken: a document that is laid out with and never written decodes none.
One whose rows cannot be decoded is set as nothing, and one whose head
counts more rows than its compressed bytes can hold is refused when it is
taken, so what an image costs goes by its bytes. An interlaced PNG is
refused, and one of sixteen bits with an alpha channel. A PDF goes in as a
form XObject of its first page, as a reader shows it: its MediaBox cut down
to its CropBox, turned as its Rotate says; its content decoded (none or
FlateDecode, without a predictor), its resources copied as direct objects.
Of an object the file has twice, the later counts, as in a file that was
changed by appending. A PDF whose objects lie in object streams, or whose
page's resources hold a stream of their own (a font, an image), is refused.

## Build and test

Install Scaly and declare the package with where it comes from:

```scaly
package pdf 0.2.0 "github.com/rschleitzer/pdf"
```

`scaly build`, `run` and `test` fetch it with git the first time. (The tool
looks first among the packages of the installation and in the directory
`packages` of the directory it is started in: a copy or a link
`packages/pdf` there is taken before anything is fetched, and a declaration
without the address is satisfied by those two alone.)

**A published version does not change.** `packages/pdf/published` names
the published versions, each with the commit and the git tree of its
directory; `scaly publish` writes the lines. Whoever fetched such a version
has exactly those files. `scaly publish --check`, which the tests run
(`tests/published.sh`), says so when a published directory or a line is not
what it was, and when a new version's number understates what it changed;
either fails the tests. Where it cannot ask -- no network, a copy of the
tree that is no git repository -- a line that begins with `SKIP` says so. A
change to a published version goes into a new version directory.

```sh
tests/run.sh
```

It builds and runs the twenty programs of `tests/`, each of which prints
one line that is held against the line in its head, and three checks.

`packages/pdf/0.2.0/pdf/Metrics.scaly` is generated by `tools/metrics.py`
from the Adobe Font Metrics files of the eight proportional standard fonts
in `tools/afm`. The nine fonts of the tests -- `tests/data/tiny*.ttf`,
`tests/data/tiny-ps.otf` and `tests/data/names/tiny-name.ttf` -- are written
by `tools/tinyfont.py`; their glyphs are rectangles.

## The books

*The pdf Book* is three books in one DocBook set, `book/pdf-book.xml`, and
the same three in German, `book/pdf-book.de.xml`:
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
book/tools/set.sh pdf  <out-dir> de  # the German books, into <out-dir>/de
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
