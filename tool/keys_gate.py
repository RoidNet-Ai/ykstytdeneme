#!/usr/bin/env python3
"""Every key the code asks for must exist in the source table.

The completeness test in test/string_table_complete_test.dart checks that ar and
en cover tr, which assumes every key is in some table. A key the code invents is
in none of them, so it passes that test and shows its own name to the user:
"gun_seri_k" printed on a stats screen, or a raw "{t}" placeholder. This gate
closes that hole. It reads the keys out of lib/core/l10n/strings.dart and every
t('key') and f('key', ...) call under lib/, then fails on any key that is not in
the table it is asked of.

Usage, from the package root:
    python3 tool/keys_gate.py            # this package
    python3 tool/keys_gate.py --root DIR # another package

Exit 0 when every key resolves, 1 when one does not, so CI and Codemagic can
gate on it without parsing output.
"""
import argparse
import re
import sys
from pathlib import Path

TABLE_FILE = 'lib/core/l10n/strings.dart'
# The tables a plain t() may read, and the tables an f() may read.
PLAIN_TABLES = ('kTr',)
FMT_TABLES = ('kTrFmt',)
# .t('key') / .f('key', ...) as they are written in the app: tx.t(...),
# _tx(context).t(...), S(lang).t(...). A key is lowercase, digits and underscore.
CALL = re.compile(r"\.\s*([tf])\(\s*'([^']*)'")
KEY_LINE = re.compile(r"^\s*'([^']+)'\s*:")
# f('key', {'a': x, 'b': y}) on one line, so the supplied argument names can be
# compared with the placeholders the source value declares.
FMT_CALL = re.compile(r"\.\s*f\(\s*'([^']*)'\s*,\s*\{(.*)\}")
INTERP = re.compile(r"\$\{[^{}]*\}")
ARG_NAME = re.compile(r"'([^']*)'\s*:")
PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_]+)\}")


def table_keys(source: str, name: str):
    """The keys of one `const name = <String, String>{ ... }` block."""
    start = re.search(r'const\s+' + name + r'\s*=\s*<String,\s*String>\s*\{', source)
    if not start:
        return None
    keys = set()
    for line in source[start.end():].splitlines():
        if line.strip() == '};':
            break
        m = KEY_LINE.match(line)
        if m:
            keys.add(m.group(1))
    return keys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    args = ap.parse_args()
    root = Path(args.root)
    table_path = root / TABLE_FILE
    if not table_path.is_file():
        print(f'keys gate: no {TABLE_FILE} under {root}', file=sys.stderr)
        return 2
    source = table_path.read_text(encoding='utf-8')

    values = {}
    tables = {}
    for name in PLAIN_TABLES + FMT_TABLES:
        keys = table_keys(source, name)
        if keys is None:
            print(f'keys gate: table {name} not found in {TABLE_FILE}', file=sys.stderr)
            return 2
        tables[name] = keys
        if name == 'kTrFmt':
            # A value may wrap onto following lines, so an entry runs from its
            # key line to the next key line. Reading only the key line would see
            # no placeholders at all for a wrapped value and blame the call site
            # for an argument the value really does use.
            body = re.search(r'const\s+kTrFmt\s*=\s*<String,\s*String>\s*\{(.*?)\n\};',
                             source, re.S)
            entry, name = [], None
            for line in body.group(1).splitlines():
                m = KEY_LINE.match(line)
                if m:
                    if name is not None:
                        values[name] = '\n'.join(entry)
                    name, entry = m.group(1), [line]
                elif name is not None:
                    entry.append(line)
            if name is not None:
                values[name] = '\n'.join(entry)

    # A key defined in both the plain and the formatted table is ambiguous: t()
    # reads one and f() the other, so the same key can show two different strings
    # and one of the two callers is wrong. A duplicate inside one table is a
    # compile error and the analyzer already reports it.
    overlap = sorted(tables['kTr'] & tables['kTrFmt'])

    missing = []
    asked = 0
    for path in sorted((root / 'lib').rglob('*.dart')):
        rel = path.relative_to(root).as_posix()
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            for kind, key in CALL.findall(line):
                if not key:
                    continue
                asked += 1
                known = tables['kTr'] if kind == 't' else tables['kTrFmt']
                if key not in known:
                    missing.append((rel, number, kind, key))

    # Placeholders: an f() call must supply exactly the names its value declares.
    # A wrong name leaves the raw {t} on screen and an extra arg is dead weight.
    placeholder = []
    unused = []
    unchecked = 0
    for path in sorted((root / 'lib').rglob('*.dart')):
        rel = path.relative_to(root).as_posix()
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            for key, args in FMT_CALL.findall(INTERP.sub('X', line)):
                if key not in values:
                    continue
                declared = set(PLACEHOLDER.findall(values[key]))
                supplied = set(ARG_NAME.findall(args))
                for name in sorted(declared - supplied):
                    placeholder.append((rel, number, key, f'{{{name}}} never supplied'))
                for name in sorted(supplied - declared):
                    unused.append((rel, number, key, f'argument {name!r} not used by the value'))
            if '.f(' in line and not FMT_CALL.search(line):
                unchecked += 1

    for key in overlap:
        print(f'{TABLE_FILE}: {key!r} is in both kTr and kTrFmt; t() and f() would '
              f'read different values for it')
    for rel, number, kind, key in missing:
        print(f'{rel}:{number}: {kind}(\'{key}\') has no entry in '
              f'{"kTr" if kind == "t" else "kTrFmt"}')
    for rel, number, key, why in placeholder:
        print(f'{rel}:{number}: f(\'{key}\'): {why}')
    for rel, number, key, why in unused:
        print(f'note {rel}:{number}: f(\'{key}\'): {why}')
    if missing or placeholder or overlap:
        print(f'\nkeys gate: {len(missing)} key(s) missing, '
              f'{len(placeholder)} placeholder problem(s), '
              f'{len(overlap)} key(s) in both tables, {asked} call(s) checked')
        return 1
    print(f'keys gate: {asked} call(s) checked, every key resolves, '
          f'placeholders match ({unchecked} f() call(s) span lines, not checked)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
