"""Native-to-SI scale with an interval error bound, on a small synthetic sample.

The numbers below are made up for this example; they are not measurements.
The native quantity is Hop per Tick squared (a native acceleration), the target
unit is the SI label m/s^2, and the clock is the reader 'demo-clock'.
"""
from ifp import HOP, TICK, Quantity
from ifp.idm_core import Bounds
from ifp.si import Observation, fit, validate

NATIVE = HOP / (TICK * TICK)
CTX = 'synthetic-demo'


def row(event, native, lo, hi, role):
    return Observation(event, 'synthetic sample', CTX, 'm/s^2', Bounds(native, native),
                       Bounds(lo, hi), 'MEASURED', role, NATIVE)


# Two calibration anchors give two intervals for the scale (m/s^2 per native unit);
# the scale is their intersection.
anchors = [row('cal-1', 2, '39/10', '41/10', 'CAL'), row('cal-2', 5, '99/10', '101/10', 'CAL')]
scale = fit(anchors, kind='MEASURED', max_width='1/10', reader='demo-clock')
print('scale [m/s^2 per native unit]:', scale.bounds.lo, scale.bounds.hi)

# A held-out row checks the scale: the enclosure of the absolute error is exact.
held_out = row('val-1', 3, '59/10', '61/10', 'VALIDATE')
check = validate(scale, held_out, tolerance='3/10')
print('error enclosure [m/s^2]:', check.error.value.lo, check.error.value.hi, check.unit)
print('verdict at tolerance 3/10:', check.verdict)

# A converted value is a calibration result with its own interval, never a prediction.
out = scale.convert(Quantity(3, NATIVE, 'demo-clock', 'MEASURED', 'synthetic sample'), context=CTX)
print('3 native units ->', out.value.lo, out.value.hi, out.unit, out.role.value)
