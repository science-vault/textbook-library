"""Build one catalogue entry and chapter page per split textbook folder."""
import re
from html import escape
from pathlib import PurePosixPath

GROUPS = {
    **{
        f'Maths/Year 7 - 10 Dwyer/Year {year}': (
            f'dwyer-mathematics-year-{year}', f'Dwyer Mathematics · Year {year}', year
        )
        for year in range(7, 11)
    },
    'Maths/Nelson Senior Maths General 11': (
        'nelson-senior-maths-general-year-11', 'Nelson Senior Maths General · Year 11', 11
    ),
}
CHAPTER = re.compile(r'^ch(?:apter)?[ ._-]*(\d+)[ ._:-]*(.*)$', re.I)


def entry_label(part, year):
    title = PurePosixPath(part['sourcePath']).stem
    match = CHAPTER.match(title)
    if match:
        number, topic = match.groups()
        return f'Chapter {int(number)}' + (f' · {topic}' if topic else '')
    if re.fullmatch(r'Year\s*\d+\s*Maths', title, re.I):
        return f'Year {year} mathematics · Full textbook'
    return title


def natural_key(value):
    return [int(chunk) if index % 2 else chunk.casefold()
            for index, chunk in enumerate(re.split(r'(\d+)', value))]


def write_contents(site, slug, title, chapters, extras):
    sections = []
    for heading, entries in [('Chapters', chapters), ('Other textbook files', extras)]:
        if not entries:
            continue
        links = '\n'.join(
            f'<li><a href="{escape(entry["url"])}" target="_blank" rel="noopener">'
            f'{escape(entry["title"])}</a></li>' for entry in entries
        )
        sections.append(f'<section><h2>{heading}</h2><ul>{links}</ul></section>')
    directory = site / 'chapters'
    directory.mkdir(exist_ok=True)
    (directory / f'{slug}.html').write_text(
        (site / 'contents-template.html').read_text()
        .replace('{{title}}', escape(title))
        .replace('{{sections}}', '\n'.join(sections)),
        encoding='utf-8',
    )


def group_split_books(books, site):
    grouped = {folder: [] for folder in GROUPS}
    standalone = []
    for book in books:
        folder = str(PurePosixPath(book.get('sourcePath') or '').parent)
        if folder in grouped:
            grouped[folder].append(book)
        else:
            standalone.append(book)

    for folder, parts in grouped.items():
        if not parts:
            continue
        slug, title, year = GROUPS[folder]
        chapters, extras = [], []
        for part in sorted(parts, key=lambda part: natural_key(entry_label(part, year))):
            entry = {**part, 'title': entry_label(part, year)}
            (chapters if CHAPTER.match(entry['title']) else extras).append(entry)
        write_contents(site, slug, title, chapters, extras)
        count = len(chapters)
        standalone.append(dict(
            id=slug, title=title, subject='Mathematics', subjectGroup='Mathematics',
            author='Not specified', years=[year], added=max(part.get('added', '') for part in parts),
            format=f'{count} chapters' if count else 'Textbook files',
            description=f'{count} chapter files and {len(extras)} other textbook files.'
            if count else f'{len(extras)} available textbook files.',
            url=f'https://science-vault.github.io/textbook-library/chapters/{slug}.html',
            partIds=sorted(part['id'] for part in parts), relatedResources=chapters + extras,
        ))
    return standalone
