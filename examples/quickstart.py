from ifp import Quantity, HOP, TICK
from ifp.cone import in_cone
x, t = Quantity(3, HOP, 'A', 'PREDICTION', 'demo'), Quantity(2, TICK, 'A', 'PREDICTION', 'demo')
print(in_cone(x, t, Quantity(4, HOP * HOP / (TICK * TICK), 'A', 'PREDICTION', 'demo')))
