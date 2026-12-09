"""A bare number on the left of an operator is refused with the library's own message.

The message names the operation and the unit. ``sum`` starts from a bare ``0``,
which is refused too: it has no unit, so a sum is written with ``qsum``.
"""
from fractions import Fraction

import pytest

from ifp import HOP, TICK, Bounds, Hold, Quantity, landscape
from ifp.cone import in_cone
from ifp.quantity import qsum


def Qt(value=1, dim=TICK):
    return Quantity(value, dim, 'r', 'MEASURED', 's')


def _msg(op, left, right, hint):
    return 'bare number refused for %s: cannot apply %s to %s and %s; %s' % (op, op, left, right, hint)


BARES = [(1, 'a bare int (no unit)'), (Fraction(1), 'a bare Fraction (no unit)'),
         (1.5, 'a bare float (no unit)')]


@pytest.mark.parametrize('bare,shown', BARES)
def test_reflected_add_sub_div_name_the_operation_and_the_unit(bare, shown):
    q = Qt()
    with pytest.raises(TypeError) as e:
        bare + q  # type: ignore[operator]
    assert str(e.value) == _msg('+', shown, 'Tick',
                                'a Quantity with a unit is required (use qsum to add a list)')
    with pytest.raises(TypeError) as e:
        bare - q  # type: ignore[operator]
    assert str(e.value) == _msg('-', shown, 'Tick', 'a Quantity with a unit is required')
    with pytest.raises(TypeError) as e:
        bare / q  # type: ignore[operator]
    assert str(e.value) == _msg('/', shown, 'Tick', 'divide a Quantity by a Quantity or an exact scalar, '
                                'and write an inverse as a Quantity of the inverse unit')


def test_reflected_operators_name_the_unit_of_other_dimensions():
    with pytest.raises(TypeError) as e:
        1 + Qt(1, HOP)  # type: ignore[operator]
    assert str(e.value).startswith('bare number refused for +: cannot apply + to a bare int (no unit) and Hop;')
    with pytest.raises(TypeError) as e:
        1 + Qt(1, TICK * TICK)  # type: ignore[operator]
    assert 'and Tick^2;' in str(e.value)


def test_power_with_a_quantity_exponent_is_refused():
    with pytest.raises(TypeError) as e:
        2 ** Qt()  # type: ignore[operator]
    assert str(e.value) == _msg('**', 'a bare int (no unit)', 'Tick', 'an exponent must be an int, not a Quantity')


def test_abs_is_refused_and_names_the_unit():
    with pytest.raises(TypeError) as e:
        abs(Qt())
    assert str(e.value) == 'cannot apply abs to Tick: not supported for a Quantity'


def test_sum_is_refused_including_the_bare_zero_start():
    """``sum`` starts from 0, a bare number with no unit; the decision is to refuse it (use qsum)."""
    with pytest.raises(TypeError) as e:
        sum([Qt(), Qt()])
    assert str(e.value) == _msg('+', 'a bare int (no unit)', 'Tick',
                                'a Quantity with a unit is required (use qsum to add a list)')
    assert sum([Qt(), Qt()], Qt(0)).value == 2  # a Quantity start is fine: it has a unit
    assert qsum([Qt(), Qt()]).value == 2


def test_forward_operators_with_a_quantity_still_work():
    assert (Qt(2) + Qt(3)).value == 5
    assert (Qt(2) - Qt(3)).value == -1
    assert (2 * Qt(3)).value == 6
    assert (Qt(6) / 3).value == 2


def test_qsum_names_only_the_offending_item():
    with pytest.raises(TypeError) as e:
        qsum([2, Qt()])  # type: ignore[list-item]
    assert str(e.value) == ('bare number refused for qsum: item 0 is a bare int (no unit); '
                            'a Quantity with a unit is required')
    with pytest.raises(TypeError) as e:
        qsum([Qt(), Qt(), 'x'])  # type: ignore[list-item]
    assert str(e.value) == ('bare number refused for qsum: item 2 is a bare str (no unit); '
                            'a Quantity with a unit is required')


def test_laplacian_point_unit_message_is_pinned():
    g = landscape.Graph(2, ((0, 1, 1),))
    with pytest.raises(Hold) as e:
        landscape.laplacian(g, (3, 1), unit='Tick[point]', reader_id='r')
    assert str(e.value) == ('HOLD POINT_ARITHMETIC: a Laplacian is a sum of differences, which is a '
                            'duration; label the node values Tick, not Tick[point]')


def test_cone_negative_squared_speed_message_is_pinned():
    v2 = HOP * HOP / (TICK * TICK)
    x, t = Qt(1, HOP), Qt(1, TICK)
    with pytest.raises(Hold) as e:
        in_cone(x, t, Quantity(-1, v2, 'r', 'MEASURED', 's'))
    assert str(e.value) == ('HOLD NEGATIVE_SQUARED_SPEED: v2 = -1 Tick^-2*Hop^2 may be negative: '
                            'a squared speed is not below zero')
    with pytest.raises(Hold) as e:
        in_cone(x, t, Quantity(Bounds(-1, 1), v2, 'r', 'MEASURED', 's'))
    assert str(e.value).startswith('HOLD NEGATIVE_SQUARED_SPEED: v2 = ')
