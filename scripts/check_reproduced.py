"""Compare freshly generated outputs with the committed ones, byte for byte.

Usage::

    python scripts/check_reproduced.py GENERATED_DIR EXPECTED_DIR [--ignore NAME ...]

Every file of GENERATED_DIR must exist in EXPECTED_DIR with identical bytes,
and every file of EXPECTED_DIR must have been generated, except the names given
with ``--ignore`` (outputs of another make target). The last line is
``REPRODUCED k/n`` and the exit code is 0 only when k equals n. Exit code 2
means there was nothing to compare.
"""
import sys
from pathlib import Path
from typing import List, Sequence, Set, Tuple


def compare(generated: Path, expected: Path, ignore: Set[str]) -> Tuple[int, int, List[str]]:
    """Count the files that match byte for byte.

    Parameters
    ----------
    generated : Path
        Directory written by the reproduce run.
    expected : Path
        Directory of committed files.
    ignore : set of str
        File names of ``expected`` that this run does not generate.

    Returns
    -------
    tuple
        ``(matching, total, problems)``; ``problems`` has one line per file
        that differs or is missing on either side.

    Examples
    --------
    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as d:
    ...     a, b = Path(d, 'a'), Path(d, 'b')
    ...     a.mkdir(); b.mkdir()
    ...     _ = (a / 'x.txt').write_bytes(b'1'); _ = (b / 'x.txt').write_bytes(b'1')
    ...     compare(a, b, set())
    (1, 1, [])
    """
    gen = {p.name for p in generated.iterdir() if p.is_file()}
    exp = {p.name for p in expected.iterdir() if p.is_file()} - ignore
    problems: List[str] = []
    good = 0
    for name in sorted(gen | exp):
        if name not in gen:
            problems.append('NOT GENERATED  %s' % name)
        elif name not in exp:
            problems.append('NOT COMMITTED  %s' % name)
        elif (generated / name).read_bytes() != (expected / name).read_bytes():
            problems.append('DIFFERS        %s' % name)
        else:
            good += 1
    return good, len(gen | exp), problems


def main(argv: Sequence[str]) -> int:
    """Run the comparison and print the verdict line.

    Parameters
    ----------
    argv : sequence of str
        ``GENERATED_DIR EXPECTED_DIR`` and optional ``--ignore NAME`` pairs.

    Returns
    -------
    int
        0 when every file matches, 1 when any differs, 2 on a usage error or
        an empty generated directory.

    Examples
    --------
    >>> main([])
    usage: check_reproduced.py GENERATED_DIR EXPECTED_DIR [--ignore NAME ...]
    2
    """
    args = list(argv)
    ignore: Set[str] = set()
    while '--ignore' in args:
        i = args.index('--ignore')
        if i + 1 >= len(args):
            args = []
            break
        ignore.add(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        print('usage: check_reproduced.py GENERATED_DIR EXPECTED_DIR [--ignore NAME ...]')
        return 2
    generated, expected = Path(args[0]), Path(args[1])
    if not generated.is_dir() or not expected.is_dir() or not any(generated.iterdir()):
        print('nothing to compare: %s or %s is missing or empty' % (generated, expected))
        return 2
    good, total, problems = compare(generated, expected, ignore)
    for line in problems:
        print(line)
    if good == total:
        print('REPRODUCED %d/%d' % (good, total))
        return 0
    print('NOT REPRODUCED %d/%d' % (good, total))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
