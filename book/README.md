# The pdf Book

Three books in one DocBook 5.2 set, `pdf-book.xml`:

| book | ID | chapters |
|---|---|---|
| Installation | `book-install` | `install-*` |
| User's Guide | `book-user` | the tour (`first` to `twice`), the reference (`ref-*`), `not-here` |
| Developer's Guide | `book-developer` | `dev-*` |

- `chapters/` -- a file for each chapter, named after its ID. These are what
  is set.
- `src/` -- the templates of the chapters that show programs. Such a chapter
  is changed HERE and built: `python3 book/tools/build.py`.
- `examples/` -- every program the books show, a directory for a chapter,
  with what each printed and the facts of the PDFs it wrote in `expected/`.
  `examples/run.sh` compiles and runs them all and compares; `--record`
  writes what they give now.
- `tools/` -- `build.py` (chapters from templates; `--check` runs the checks),
  `names.py` (every file, name, variable, listing and ID of the chapters held
  against the repository), `languages.py` (a set in another language held
  against this one; there is none yet), `pdfcheck.py` (reads a PDF the package
  wrote and says what is in it), `set.sh` (sets the books).
- `style/` -- the stylesheets of the books, a few lines each over those of
  the outfit.

## Checking

```sh
python3 book/tools/build.py --check      # templates, names, IDs
book/examples/run.sh                     # the programs (needs scaly)
xmllint --noout --valid book/pdf-book.xml    # needs the outfit in book/docbook
```

## Setting

```sh
DAZZLE=<dazzle> book/tools/set.sh pdf  <out-dir>
DAZZLE=<dazzle> SET_PDFS=. book/tools/set.sh html <out-dir>
```

The books are set by dazzle with the outfit for DocBook that dazy brings.
The outfit is not in this repository. Lay a copy with

```sh
python3 <dazy>/docbook/outfit.py book/docbook
```

(`.gitignore` keeps it out), or let `set.sh` lay one for a run: it takes
the script the variable `OUTFIT` names where that is set, else
`book/docbook` where that is there, else `../dazy/docbook/outfit.py`
beside this repository. The head of
`tools/set.sh` says the rest: a language, `-V`, `SET_PDF_PREFIX`,
`SET_FONTS`.

The last chapter of the Developer's Guide, `chapters/dev-books.xml`, says
all of this in full, with the rules a chapter keeps.
