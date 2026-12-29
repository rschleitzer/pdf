#!/usr/bin/env python3
"""pdfcheck.py <file.pdf> ... -- a PDF this package wrote, read again: is
it the file it says it is, and what is in it.

The package writes one kind of file -- a head, the objects one after the
other, each `n 0 obj ... endobj`, a cross-reference table, a trailer --,
and this reads exactly that, with nothing but the standard library. Held,
of each file:

  the head      %PDF-1.4 or %PDF-1.6
  the table     `startxref` names where `xref` stands; the table has an
                entry for every object from 1 on, and the trailer's /Size
                is one more; every entry names the place where the object
                of its number begins
  the streams   a stream is as long as its /Length says: `endstream`
                follows it
  the pages     the page tree counts as many pages as there are page
                objects, and names each
  what is named every `n 0 R` names an object that is there

What it found is then said, a line each -- the facts the examples of the
books are held against (book/examples/run.sh): the version, the length of
the file and the sum of its bytes as the tests of the package count it,
the pages with their sizes in points, the fonts, the images, the links,
the destinations, the entries of the outline, the page labels, the title.

Status 1 with what is wrong where a file does not hold; 2 asked wrongly."""
import re
import sys


class Wrong(Exception):
    pass


def facts(data):
    out = []
    head = re.match(rb'%PDF-(1\.[46])\n', data)
    if not head:
        raise Wrong('does not begin as a PDF of version 1.4 or 1.6')
    out.append('version %s' % head.group(1).decode())
    out.append('bytes %d sum %d' % (len(data), sum(data) % 65521))
    tail = re.search(rb'startxref\n(\d+)\n%%EOF\n$', data)
    if not tail:
        raise Wrong('does not end with startxref, a number and %%EOF')
    at = int(tail.group(1))
    table = re.compile(rb'xref\n0 (\d+)\n0000000000 65535 f \n').match(data, at)
    if not table:
        raise Wrong('no cross-reference table where startxref says (%d)' % at)
    count = int(table.group(1))
    rows = data[table.end():table.end() + (count - 1) * 20]
    trailer = re.compile(rb'trailer\n<< /Size (\d+) /Root (\d+) 0 R /Info (\d+) 0 R >>\n').match(data, table.end() + len(rows))
    if not trailer:
        raise Wrong('no trailer behind %d entries of the table' % (count - 1))
    if int(trailer.group(1)) != count:
        raise Wrong('the trailer says /Size %s, the table %d' % (trailer.group(1).decode(), count))
    objects = {}
    for n in range(1, count):
        row = rows[(n - 1) * 20:n * 20]
        entry = re.fullmatch(rb'(\d{10}) 00000 n \n', row)
        if not entry:
            raise Wrong('entry %d of the table is not ten digits, 00000 n' % n)
        offset = int(entry.group(1))
        begin = b'%d 0 obj\n' % n
        if data[offset:offset + len(begin)] != begin:
            raise Wrong('object %d does not begin where the table says (%d)' % (n, offset))
        end = data.find(b'endobj\n', offset)
        if end < 0:
            raise Wrong('object %d does not end' % n)
        body = data[offset + len(begin):end]
        stream = re.match(rb'<<.*? /Length (\d+)[^\n]*>>\nstream\n', body, re.S)
        if stream:
            length = int(stream.group(1))
            # (an object's end is looked for behind its stream, whose bytes may hold anything)
            after = offset + len(begin) + stream.end() + length
            if data[after:after + 9] != b'endstream' and data[after:after + 10] != b'\nendstream':
                raise Wrong('the stream of object %d is not %d bytes long' % (n, length))
            end = data.find(b'endobj\n', after)
            body = data[offset + len(begin):offset + len(begin) + stream.end()]
            objects[n] = (body, data[offset + len(begin) + stream.end():after])
        else:
            objects[n] = (body, None)
    for n, (body, stream) in objects.items():
        for ref in re.finditer(rb'(\d+) 0 R', body):
            if int(ref.group(1)) not in objects:
                raise Wrong('object %d names object %s, which is not there' % (n, ref.group(1).decode()))
    root = objects[int(trailer.group(2))][0]
    if b'/Type /Catalog' not in root:
        raise Wrong('the trailer\'s /Root is no catalog')
    tree = re.search(rb'/Pages (\d+) 0 R', root)
    pages = objects[int(tree.group(1))][0]
    counted = int(re.search(rb'/Count (\d+)', pages).group(1))
    kids = [int(k) for k in re.findall(rb'(\d+) 0 R', pages[pages.index(b'/Kids'):])]
    are = [n for n, (body, stream) in objects.items() if re.match(rb'<< /Type /Page ', body)]
    if counted != len(are) or kids != are:
        raise Wrong('the page tree counts %d pages and names %d; there are %d page objects' % (counted, len(kids), len(are)))
    out.append('pages %d' % counted)
    for k, n in enumerate(are):
        body = objects[n][0]
        box = re.search(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', body)
        content = objects[int(re.search(rb'/Contents (\d+) 0 R', body).group(1))]
        if content[1] is None:
            raise Wrong('the content of page %d is no stream' % (k + 1))
        links = len(re.findall(rb'\d+ 0 R', body[body.index(b'/Annots'):])) if b'/Annots' in body else 0
        out.append('page %d: %s x %s points, %d bytes of content, %d links' % (
            k + 1, box.group(1).decode(), box.group(2).decode(), len(content[1]), links))
    for n, (body, stream) in objects.items():
        font = re.match(rb'<< /Type /Font /Subtype /(\w+) /BaseFont /([^ ]+)', body)
        if font and font.group(1) != b'CIDFontType2' and font.group(1) != b'CIDFontType0':
            kind = {b'Type1': 'standard', b'Type0': 'embedded'}.get(font.group(1), font.group(1).decode())
            out.append('font %s (%s)' % (font.group(2).decode(), kind))
        if re.match(rb'<< /Length \d+ /Length1 \d+ >>', body):
            out.append('font file: TrueType, %d bytes' % len(stream))
        if re.match(rb'<< /Length \d+ /Subtype /OpenType >>', body):
            out.append('font file: OpenType, %d bytes' % len(stream))
        image = re.match(rb'<< /Type /XObject /Subtype /Image /Width (\d+) /Height (\d+) /BitsPerComponent (\d+) /ColorSpace (\[?/\w+)', body)
        if image:
            filter_ = re.search(rb'/Filter /(\w+)', body)
            mask = ', soft mask in object %s' % re.search(rb'/SMask (\d+)', body).group(1).decode() if b'/SMask' in body else ''
            out.append('image in object %d: %s x %s, %s bits, %s, %s, %d bytes%s' % (
                n, image.group(1).decode(), image.group(2).decode(), image.group(3).decode(),
                image.group(4).decode().lstrip('[/'), filter_.group(1).decode(), len(stream), mask))
        form = re.match(rb'<< /Type /XObject /Subtype /Form /BBox \[([^\]]*)\]', body)
        if form:
            out.append('form in object %d: box %s, %d bytes of content' % (n, form.group(1).decode(), len(stream)))
        link = re.match(rb'<< /Type /Annot /Subtype /Link /Rect \[([^\]]*)\] /Border \[0 0 0\] (.*) >>$', body.strip(), re.S)
        if link:
            to = link.group(2)
            uri = re.match(rb'/A << /S /URI /URI \((.*)\) >>$', to, re.S)
            out.append('link at %s %s' % (link.group(1).decode(), 'opens ' + re.sub(rb'\\(.)', rb'\1', uri.group(1)).decode('latin-1') if uri
                                           else 'goes to ' + to.decode('latin-1').replace('/Dest /', '')))
        if re.match(rb'<< /Title ', body) and b' /Parent ' in body:
            title = re.match(rb'<< /Title (\((?:[^()\\]|\\.)*\)|<[0-9A-F]*>)', body).group(1)
            dest = re.search(rb'/Dest /([^ ]+) >>', body).group(1)
            under = len(re.findall(rb'/First', body))
            out.append('outline entry %s -> %s%s' % (text_of(title), dest.decode(),
                                                     ' (entries under it)' if under else ''))
    if b'/Dests' in root:
        dests = objects[int(re.search(rb'/Dests (\d+) 0 R', root).group(1))][0]
        for name, page, top in re.findall(rb'\n/([^ ]+) \[(\d+) 0 R /XYZ 0 ([\d.-]+) null\]', dests):
            out.append('destination %s: page %d, %s points from the bottom' % (name.decode(), are.index(int(page)) + 1, top.decode()))
    labels = re.search(rb'/PageLabels << /Nums \[(.*?) \] >>', root)
    if labels:
        for page, style, first in re.findall(rb'(\d+) << /S /(\w) /St (\d+) >>', labels.group(1)):
            out.append('page labels from page %d: style %s, beginning at %s' % (int(page) + 1, style.decode(), first.decode()))
    info = objects[int(trailer.group(3))][0]
    title = re.search(rb'/Title (\((?:[^()\\]|\\.)*\)|<[0-9A-F]*>)', info)
    if title:
        out.append('title %s' % text_of(title.group(1)))
    return out


def text_of(value):
    """A text string of the file as it is read: a literal string, or the
    hexadecimal one in UTF-16 behind its byte order mark."""
    if value.startswith(b'<'):
        return '"%s"' % bytes.fromhex(value[1:-1].decode()).decode('utf-16')
    return '"%s"' % re.sub(rb'\\(.)', rb'\1', value[1:-1]).decode('latin-1')


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        sys.stderr.write(__doc__)
        return 2
    status = 0
    for path in sys.argv[1:]:
        try:
            with open(path, 'rb') as f:
                said = facts(f.read())
        except OSError as error:
            print('pdfcheck: %s: is not read: %s' % (path, error))
            status = 1
            continue
        except Wrong as wrong:
            print('pdfcheck: %s: %s' % (path, wrong))
            status = 1
            continue
        if len(sys.argv) > 2:
            print(path + ':')
        for line in said:
            print(line)
    return status


if __name__ == '__main__':
    sys.exit(main())
