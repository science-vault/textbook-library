"""Publish catalogue thumbnails from the library's extracted cover images."""
import base64
import binascii
import json
import re

COVER_CATALOGUES = (
    'covers.json',
    'covers-additional.json',
    'covers-lower-school.json',
    'covers-school-science.json',
    'covers-extracted.json',
)
SITE = 'https://science-vault.github.io/textbook-library/'


def attach_covers(books, site):
    covers = {}
    for name in COVER_CATALOGUES:
        path = site / name
        if path.exists():
            covers.update(json.loads(path.read_text(encoding='utf-8')))

    directory = site / 'assets' / 'textbook-covers'
    directory.mkdir(parents=True, exist_ok=True)
    for book in books:
        book_id = book['id']
        value = covers.get(book_id, '')
        if not re.fullmatch(r'[A-Za-z0-9_-]+', book_id) or not value.startswith('data:image/jpeg;base64,'):
            continue
        try:
            image = base64.b64decode(value.split(',', 1)[1], validate=True)
        except binascii.Error:
            continue
        if not image.startswith(b'\xff\xd8\xff'):
            continue
        (directory / f'{book_id}.jpg').write_bytes(image)
        book['thumbnail'] = f'{SITE}assets/textbook-covers/{book_id}.jpg'
