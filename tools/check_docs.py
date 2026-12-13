"""Check both editions, local Markdown links and the generated Chinese book."""
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from build_deployment_book import BOOK, ROOT, render_book, slug


def check():
    md = MarkdownIt('commonmark', {'html': False}).enable('table')
    links = []
    headings = {}
    errors = []
    paths = [ROOT / 'README.md', ROOT / 'README.en.md']
    for folder in ('docs', 'cases', 'tools'):
        paths.extend(p for p in (ROOT / folder).rglob('*.md')
                     if not {'.runtime', 'output', 'cache', 'models-cache'} & set(p.parts))
    for source in paths:
        tokens = md.parse(source.read_text(encoding='utf-8'))
        anchors = headings[source] = set()
        for i, token in enumerate(tokens):
            if token.type == 'heading_open':
                key = slug(tokens[i + 1].content)
                anchor = key
                n = 0
                while anchor in anchors:
                    n += 1
                    anchor = f'{key}-{n}'
                anchors.add(anchor)
            for item in token.children or ():
                if item.type in ('link_open', 'image'):
                    raw = item.attrGet('href') or item.attrGet('src') or ''
                    url = urlsplit(raw)
                    if not url.scheme and not url.netloc:
                        links.append((source, raw, url))
    # Windows resolves case-insensitively. GitHub and Linux require the exact spelling.
    spelling = {p.relative_to(ROOT).as_posix() for p in paths}
    summaries = {}
    for source, raw, url in links:
        target = (source.parent / unquote(url.path)).resolve() if url.path else source
        if not target.is_relative_to(ROOT) or not target.exists():
            errors.append(f'{source.relative_to(ROOT)}: missing local target {raw}')
            continue
        relative = target.relative_to(ROOT).as_posix()
        if target.suffix == '.md' and relative not in spelling:
            errors.append(f'{source.relative_to(ROOT)}: check target case {raw}')
        if url.fragment and target in headings and unquote(url.fragment) not in headings[target]:
            errors.append(f'{source.relative_to(ROOT)}: missing heading {raw}')
        if source.name == 'SUMMARY.md' and target.suffix == '.md':
            summaries.setdefault(source.parent, set()).add(target)
    editions = []
    for base in (BOOK, ROOT / 'docs/en'):
        pages = {p for p in paths if p.is_relative_to(base)
                 and p not in (base / 'SUMMARY.md', base / 'assets/README.md')}
        for path in sorted(pages - summaries.get(base, set())):
            errors.append(f'Not in contents: {path.relative_to(ROOT)}')
        editions.append({p.relative_to(base).as_posix() for p in pages})
    if editions[0] != editions[1]:
        errors.append(f'Edition mismatch: {sorted(editions[0] ^ editions[1])}')
    result, count = render_book()
    anchors = re.findall(r' id="([^"]+)"', result)
    if len(set(anchors)) != len(anchors):
        errors.append('Duplicate IDs in offline reader')
    for fragment in set(re.findall(r'href="#([^"]+)"', result)) - set(anchors):
        if unquote(fragment) not in anchors:
            errors.append(f'Missing offline target: {fragment}')

    if (BOOK / 'book.html').read_text(encoding='utf-8') != result:
        errors.append('Stale book.html. Run python tools/build_deployment_book.py')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'OK: {len(paths)} Markdown files, {len(links)} local links, {count} offline chapters.')


if __name__ == '__main__':
    check()
