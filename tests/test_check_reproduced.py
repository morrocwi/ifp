"""The reproduce checker compares every generated output with the committed one, byte for byte."""
import doctest
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _script():
    path = ROOT / 'scripts' / 'check_reproduced.py'
    if not path.exists():  # a mutation or package copy without the scripts
        pytest.skip('scripts/check_reproduced.py is not in this tree')
    spec = importlib.util.spec_from_file_location('scripts.check_reproduced', path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dirs(tmp_path, generated, expected):
    g, e = tmp_path / 'generated', tmp_path / 'expected'
    g.mkdir()
    e.mkdir()
    for name, data in generated.items():
        (g / name).write_bytes(data)
    for name, data in expected.items():
        (e / name).write_bytes(data)
    return g, e


def test_identical_files_are_reproduced(tmp_path, capsys):
    mod = _script()
    g, e = _dirs(tmp_path, {'a.txt': b'1\n', 'b.json': b'{}\n'}, {'a.txt': b'1\n', 'b.json': b'{}\n'})
    assert mod.main([str(g), str(e)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == 'REPRODUCED 2/2'


def test_one_changed_byte_fails_and_names_the_file(tmp_path, capsys):
    mod = _script()
    g, e = _dirs(tmp_path, {'a.txt': b'1\n', 'b.txt': b'2\n'}, {'a.txt': b'1\n', 'b.txt': b'3\n'})
    assert mod.main([str(g), str(e)]) == 1
    out = capsys.readouterr().out.splitlines()
    assert 'DIFFERS        b.txt' in out
    assert out[-1] == 'NOT REPRODUCED 1/2'


def test_a_trailing_newline_is_a_difference(tmp_path):
    mod = _script()
    g, e = _dirs(tmp_path, {'a.txt': b'1'}, {'a.txt': b'1\n'})
    assert mod.compare(g, e, set()) == (0, 1, ['DIFFERS        a.txt'])


def test_a_missing_or_extra_file_fails(tmp_path):
    mod = _script()
    g, e = _dirs(tmp_path, {'a.txt': b'1', 'new.txt': b'x'}, {'a.txt': b'1', 'old.txt': b'y'})
    good, total, problems = mod.compare(g, e, set())
    assert (good, total) == (1, 3)
    assert sorted(problems) == ['NOT COMMITTED  new.txt', 'NOT GENERATED  old.txt']


def test_an_ignored_committed_file_does_not_count(tmp_path, capsys):
    mod = _script()
    g, e = _dirs(tmp_path, {'a.txt': b'1'}, {'a.txt': b'1', 'coverage_map.txt': b'z'})
    assert mod.main([str(g), str(e), '--ignore', 'coverage_map.txt']) == 0
    assert capsys.readouterr().out.splitlines()[-1] == 'REPRODUCED 1/1'
    assert mod.main([str(g), str(e)]) == 1


def test_an_empty_or_missing_directory_is_not_a_pass(tmp_path, capsys):
    mod = _script()
    g, e = _dirs(tmp_path, {}, {'a.txt': b'1'})
    assert mod.main([str(g), str(e)]) == 2
    assert mod.main([str(tmp_path / 'absent'), str(e)]) == 2
    assert mod.main([str(g)]) == 2
    assert 'REPRODUCED' not in capsys.readouterr().out


def test_the_checker_runs_as_a_program(tmp_path):
    script = ROOT / 'scripts' / 'check_reproduced.py'
    if not script.exists():
        pytest.skip('scripts/check_reproduced.py is not in this tree')
    g, e = _dirs(tmp_path, {'a.txt': b'1'}, {'a.txt': b'1'})
    ok = subprocess.run([sys.executable, str(script), str(g), str(e)], capture_output=True, text=True)
    assert (ok.returncode, ok.stdout) == (0, 'REPRODUCED 1/1\n')
    (g / 'a.txt').write_bytes(b'2')
    bad = subprocess.run([sys.executable, str(script), str(g), str(e)], capture_output=True, text=True)
    assert bad.returncode == 1 and bad.stdout.splitlines()[-1] == 'NOT REPRODUCED 0/1'


def test_the_checker_docstring_examples_run():
    mod = _script()
    assert doctest.testmod(mod).failed == 0


def test_the_si_example_matches_its_committed_output():
    example = ROOT / 'examples' / 'si_interval.py'
    committed = ROOT / 'outputs' / 'si_interval.txt'
    if not example.exists() or not committed.exists():
        pytest.skip('the SI example or its output is not in this tree')
    run = subprocess.run([sys.executable, str(example)], capture_output=True, text=True, cwd=ROOT,
                         env={'PYTHONPATH': str(ROOT / 'src')})
    assert run.returncode == 0, run.stderr
    assert run.stdout.encode() == committed.read_bytes()
