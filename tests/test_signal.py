"""Golden and property tests for ifp.io, ifp.signal and ifp.verify."""
from fractions import Fraction as F
from itertools import combinations
import pytest
from hypothesis import given, settings, strategies as st
from ifp.idm_core import Hold
from ifp.io import Series, read_csv, parse_lexeme
from ifp.quantity import RD, TICK
from ifp.signal import recurrence, hankel_decode, analyze
from ifp.verify import verify, series_hash
from ifp.result import Result
from ifp._cite import NG2_CITATION


def S(vals):
    return Series(tuple(vals), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'test')


def P(*c):
    return tuple(F(x) for x in c)


def test_citation_constant():
    assert NG2_CITATION == 'NG2 (Lahtee 2026), not yet public, no DOI'


# ---- golden cases ------------------------------------------------------
def test_a_geometric_order1():
    s = S([3 * F(2, 3) ** k for k in range(6)])
    r = analyze(s)
    assert r.status == 'OK' and r.value == P(F(-2, 3), 1) and r.error == 0
    assert r.unit == '1' and r.exactness == 'EXACT'
    assert any('berlekamp' in p for p in r.provenance)
    assert recurrence(s).length == 1


def test_b_repeated_root():
    s = S([k * 2 ** k for k in range(8)])
    assert analyze(s).value == P(4, -4, 1)  # (t-2)^2


def test_c_pell_exact_not_sqrt():
    # roots 1 +- sqrt2 are carried only as the minimal polynomial t^2-2t-1.
    s = S([0, 1, 2, 5, 12, 29, 70, 169])
    r = analyze(s)
    assert r.value == P(-1, -2, 1)
    assert recurrence(s).companion == ((F(0), F(1)), (F(1), F(2)))
    assert 'not yet public' in NG2_CITATION


def test_d_leading_minor_zero_bm_succeeds_naive_fails():
    recs = [0, 1, 0, 1, 0, 1, 0, 1]
    assert analyze(S(recs)).value == P(-1, 0, 1)
    assert hankel_decode(recs, 4).dimension == 0  # naive Hankel stops at m_0 = 0


def test_e_too_short_hold():
    for vals in ([1, 2], [1, 2, 5, 12], [0, 1, 2, 5]):
        r = analyze(S(vals))
        assert r.status == 'HOLD' and r.reason == 'INSUFFICIENT_RECORDS' and r.value is None
    assert recurrence(S([1, 2, 5, 12])).length is None


def test_f_noisy_decimal_hold(tmp_path):
    p = tmp_path / 'n.csv'
    xs = ['0.3141', '0.2718', '0.1618', '0.5772', '0.6931', '0.4142', '0.7071',
          '0.1234', '0.9876', '0.5555', '0.2024', '0.8086']
    p.write_text('t,x\n' + ''.join('%d,%s\n' % (i, x) for i, x in enumerate(xs)))
    s = read_csv(p, time_col='t', value_col='x', time_unit='Tick', value_unit='1', reader_id='r')
    r = analyze(s)
    assert r.status == 'HOLD' and r.reason == 'NO_EXACT_RECURRENCE'


def test_constant_zero_and_nilpotent():
    assert analyze(S([0] * 5)).value == P(1)
    assert analyze(S([5, 0, 0, 0, 0])).value == P(0, 1)


# ---- NG2 results (check/ng2_check.py, MIT) -----------------------------
P4 = (1, 1, 2, 5, 14, 42, 132, 428)


def test_ng2_p4():
    d = hankel_decode(P4, 4)
    assert d.dimension == 4
    assert d.char_poly == P(0, -4, 10, -6, 1)  # t(t-2)(t^2-4t+2)
    assert _det(d.gram) == 1
    # BM needs one extra record to confirm: 8 records are exactly 2L, hence HOLD.
    assert recurrence(S(P4)).reason == 'INSUFFICIENT_RECORDS'
    nxt = -sum(c * x for c, x in zip(d.char_poly, P4[-4:]))
    ext = P4 + (int(nxt),)
    assert analyze(S(ext)).value == d.char_poly


def _det(a):
    from ifp.signal import _det as det
    return det(a)


def test_ng2_order_collision_and_zero_seed_and_skew_spoof():
    a = hankel_decode((1, 0, 1, 2), 2)
    b = hankel_decode((1, 1, 2, 0), 2)
    assert a.char_poly == P(-1, -2, 1) and b.char_poly == P(-4, 2, 1)
    assert sum((1, 0, 1, 2)) == sum((1, 1, 2, 0)) == 4
    assert hankel_decode((0, 0, 0, 0), 2).char_poly == P(1)
    # skew spoof: J^k e0 gives 1,0,-1,0 but records 1,0,1,0 (skew) decode as symmetric t^2-1;
    # the decode is documented valid only for symmetric moments.
    assert hankel_decode((1, 0, 1, 0), 2).char_poly == P(-1, 0, 1)


def _laplacian(n, es):
    L = [[0] * n for _ in range(n)]
    for i, j in es:
        L[i][i] += 1; L[j][j] += 1; L[i][j] -= 1; L[j][i] -= 1
    return L


def test_ng2_connected_graph_counts_small():
    counts = []
    for n in range(2, 5):
        edges = list(combinations(range(n), 2))
        c = 0
        for mask in range(1 << len(edges)):
            es = [e for k, e in enumerate(edges) if mask >> k & 1]
            seen = {0}
            for _ in range(n):
                for i, j in es:
                    if i in seen or j in seen:
                        seen.update((i, j))
            if len(seen) != n:
                continue
            L = _laplacian(n, es)
            v = [1] + [0] * (n - 1)
            m = []
            for _ in range(2 * n):
                m.append(v[0])
                v = [sum(L[i][j] * v[j] for j in range(n)) for i in range(n)]
            d = hankel_decode(m, n)
            ann = [F(0)] * n
            w = [F(1)] + [F(0)] * (n - 1)
            for k in range(d.dimension + 1):
                ann = [a + d.char_poly[k] * x for a, x in zip(ann, w)]
                w = [sum(L[i][j] * w[j] for j in range(n)) for i in range(n)]
            assert not any(ann)
            c += 1
        counts.append(c)
    assert counts == [1, 4, 38]  # NG2 results.json "graphs" prefix


# ---- io ----------------------------------------------------------------
@pytest.mark.parametrize('bad,code', [
    ('nan', 'NONFINITE_LEXEME'), ('-Inf', 'NONFINITE_LEXEME'),
    ('1e3', 'EXPONENT_LEXEME'), ('2.5E-1', 'EXPONENT_LEXEME'),
    ('abc', 'BAD_LEXEME'), ('', 'BAD_LEXEME'), ('1/3', 'BAD_LEXEME'), ('0x10', 'BAD_LEXEME'),
    ('1,5', 'BAD_LEXEME')])
def test_lexeme_rejects(bad, code):
    with pytest.raises(Hold) as e:
        parse_lexeme(bad, dim=TICK, reader_id='r')
    assert e.value.code == code


def test_lexeme_exact_and_no_float():
    def lex(text, **kw):
        return parse_lexeme(text, dim=TICK, reader_id='r', **kw)
    assert lex('0.1').value == F(1, 10) and lex(' -.5 ').value == F(-1, 2)
    assert lex('+7.').value == 7
    with pytest.raises(TypeError):
        lex(0.1)  # type: ignore[arg-type]
    q = lex('2.5', role='PREDICTION', source='csv')
    assert (q.unit, q.reader_id, q.role.value, q.exactness, q.provenance) == (
        'Tick', 'r', 'PREDICTION', 'EXACT', ('PREDICTION:csv',))
    assert parse_lexeme('3', dim=RD * TICK ** -1, reader_id='b').unit == 'RD*Tick^-1'
    with pytest.raises(ValueError):
        parse_lexeme('3', dim=TICK, reader_id=' ')


def test_csv_errors(tmp_path):
    def mk(txt):
        p = tmp_path / 'x.csv'
        p.write_text(txt)
        return p
    kw = dict(time_col='t', value_col='x', time_unit='Tick', value_unit='1', reader_id='r')
    with pytest.raises(Hold) as e:
        read_csv(mk('t,x\n0,1\n1,2\n3,4\n'), **kw)
    assert e.value.code == 'NONUNIFORM_TIME'
    with pytest.raises(Hold) as e:
        read_csv(mk('t,x\n1,1\n0,2\n'), **kw)
    assert e.value.code == 'NONUNIFORM_TIME'
    with pytest.raises(Hold) as e:
        read_csv(mk('t,x\n0,1\n'), **kw)
    assert e.value.code == 'TOO_FEW_ROWS'
    with pytest.raises(Hold) as e:
        read_csv(mk('t,x\n'), **kw)
    assert e.value.code == 'EMPTY_SERIES'
    with pytest.raises(Hold) as e:
        read_csv(mk('t,y\n0,1\n'), **kw)
    assert e.value.code == 'MISSING_COLUMN'
    with pytest.raises(Hold) as e:
        read_csv(mk('t,x\n0,1\n1,1e2\n'), **kw)
    assert e.value.code == 'EXPONENT_LEXEME'
    s = read_csv(mk('t,x\n0.5,1\n1,2\n1.5,3\n'), **kw)
    assert s.t0 == F(1, 2) and s.dt == F(1, 2) and s.time_unit == 'Tick'
    assert s.role.value == 'MEASURED' and s.provenance[0].startswith('MEASURED:')


def test_series_validation():
    with pytest.raises(TypeError):
        Series((0.5, 1), 0, 1, 'Tick', '1', 'r', 'MEASURED', 's')
    for kw in (dict(dt=0), dict(values=()), dict(reader_id=' '), dict(source='')):
        args = dict(values=(1, 2), t0=0, dt=1, time_unit='Tick', value_unit='1',
                    reader_id='r', role='MEASURED', source='s')
        args.update(kw)
        with pytest.raises(ValueError):
            Series(**args)
    with pytest.raises(Hold):
        Series((1,), 0, 1, 'Furlong', '1', 'r', 'MEASURED', 's')


# ---- analyze / verify api ---------------------------------------------
def test_api_guards():
    with pytest.raises(TypeError):
        recurrence([1, 2])
    with pytest.raises(TypeError):
        analyze([1, 2])
    with pytest.raises(ValueError):
        analyze(S([1, 2, 4, 8, 16]), arithmetic='float')
    with pytest.raises(ValueError):
        hankel_decode([1, 2], 0)
    with pytest.raises(Hold) as e:
        hankel_decode([1, 2], 2)
    assert e.value.code == 'INSUFFICIENT_RECORDS'
    with pytest.raises(TypeError):
        hankel_decode([1.0, 2.0], 1)
    with pytest.raises(TypeError):
        series_hash([1])
    with pytest.raises(TypeError):
        verify(1, S([1, 2]))


def test_hankel_not_symmetric_refused():
    with pytest.raises(Hold) as e:
        hankel_decode((1, 0, 1, 0, 1, 1), 3)
    assert e.value.code == 'RECORDS_NOT_RECURRENT'


def test_verify_receipt_and_rejections():
    s = S([1, 2, 4, 8, 16, 32])
    r = analyze(s, verify=False)
    rc = verify(r, s)
    assert rc.input_hash == series_hash(s) and rc.windows == 5
    assert rc.algorithm_version == '1' and len(rc.result_hash) == 64
    assert any(p.startswith('RECEIPT:') for p in analyze(s).provenance)
    bad = S([1, 2, 4, 9, 16, 32])
    with pytest.raises(Hold) as e:
        verify(r, bad)
    assert e.value.code == 'RESIDUAL_NONZERO'
    with pytest.raises(Hold) as e:
        verify(Result.hold('X', unit='1', role='MEASURED'), s)
    assert e.value.code == 'CANNOT_VERIFY_HOLD'
    with pytest.raises(Hold) as e:
        verify(Result((F(1), F(2)), '1', F(0), 'OK', 'MEASURED'), s)
    assert e.value.code == 'BAD_POLYNOMIAL'
    with pytest.raises(Hold) as e:
        verify(r, S([1, 2]))
    assert e.value.code == 'UNDERDETERMINED'
    assert series_hash(s) != series_hash(bad)


def test_analyze_verify_failure_is_hold_error(monkeypatch):
    import importlib
    v = importlib.import_module('ifp.verify')  # ifp.verify (attribute) is the function
    def boom(res, ser):
        raise Hold('RESIDUAL_NONZERO', 'x')
    monkeypatch.setattr(v, 'verify', boom)
    with pytest.raises(Hold) as e:
        analyze(S([1, 2, 4, 8, 16]))
    assert e.value.code == 'VERIFY_FAILED'


# ---- Hypothesis --------------------------------------------------------
def _polydivides(num, den):
    num = list(num)
    while len(num) >= len(den):
        q = num[-1] / den[-1]
        for i, d in enumerate(den):
            num[len(num) - len(den) + i] -= q * d
        num.pop()
    return not any(num)


@settings(max_examples=300, deadline=None)
@given(st.data(), st.integers(1, 4))
def test_prop_bm_recovers_random_recurrence(data, order):
    coef = [F(data.draw(st.integers(-5, 5)), data.draw(st.integers(1, 4))) for _ in range(order)]
    init = [F(data.draw(st.integers(-5, 5)), data.draw(st.integers(1, 3))) for _ in range(order)]
    s = list(init)
    n = 2 * order + 3
    while len(s) < n:
        s.append(sum(c * x for c, x in zip(coef, reversed(s[-order:]))))
    ser = S(s)
    rec = recurrence(ser)
    assert rec.status == 'OK' and rec.length <= order
    chosen = tuple(-c for c in reversed(coef)) + (F(1),)  # t^L - c1 t^(L-1) - ...
    assert _polydivides(chosen, rec.char_poly)
    if rec.length == order:
        assert rec.char_poly == chosen
    verify(Result(rec.char_poly, '1', F(0), 'OK', 'MEASURED'), ser)


@settings(max_examples=300, deadline=None)
@given(st.data(), st.integers(1, 4))
def test_prop_verify_rejects_tampered(data, order):
    coef = [F(data.draw(st.integers(-4, 4))) for _ in range(order)]
    init = [F(data.draw(st.integers(-4, 4))) for _ in range(order)]
    s = list(init)
    n = 2 * order + 3
    while len(s) < n:
        s.append(sum(c * x for c, x in zip(coef, reversed(s[-order:]))))
    ser = S(s)
    rec = recurrence(ser)
    assert rec.status == 'OK'
    res = Result(rec.char_poly, '1', F(0), 'OK', 'MEASURED')
    k = data.draw(st.integers(rec.length, n - 1))
    t = list(s)
    t[k] += F(data.draw(st.integers(1, 7)), data.draw(st.integers(1, 3)))
    with pytest.raises(Hold) as e:
        verify(res, S(t))
    assert e.value.code == 'RESIDUAL_NONZERO'


@settings(max_examples=200, deadline=None)
@given(st.lists(st.integers(-9, 9), min_size=10, max_size=14))
def test_prop_analyze_never_wrong(vals):
    r = analyze(S(vals))
    if r.status == 'OK':
        L = len(r.value) - 1
        assert 2 * L + 1 <= len(vals)
        verify(r, S(vals))
    else:
        assert r.reason in ('INSUFFICIENT_RECORDS', 'NO_EXACT_RECURRENCE')


def test_det_pivot_swap():
    assert _det(((F(0), F(1)), (F(1), F(0)))) == -1
