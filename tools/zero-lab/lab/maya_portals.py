"""Build the Maya route overlay without changing OpenKore's tables."""
import re


ARRIVALS = (
    ('prontera 289 203 prt_fild06', 'prontera 289 203 prt_fild06 27 193'),
    ('prt_fild05 373 205 prontera', 'prt_fild05 373 205 prontera 26 203'),
)
ENTRANCE = 'prt_fild06 42 197 prt_fild06 42 197'


def render(text):
    lines = text.splitlines()
    for prefix, replacement in ARRIVALS:
        pattern = re.compile(r'^' + re.escape(prefix) + r'\s+\d+\s+\d+\s*$')
        matches = [i for i, line in enumerate(lines) if pattern.match(line)]
        if len(matches) != 1:
            raise ValueError(f'Expected one OpenKore portal route for {prefix}; found {len(matches)}.')
        lines[matches[0]] = replacement
    if ENTRANCE not in lines:
        lines.append(ENTRANCE)
    return '\n'.join(lines) + '\n'


def prepare(source, destination):
    result = render(source.read_text(encoding='utf8'))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(result, encoding='utf8')
    return destination
