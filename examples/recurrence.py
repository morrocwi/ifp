from ifp import Series, analyze, recurrence, verify
s = Series((0, 1, 2, 5, 12, 29, 70), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
print(recurrence(s).char_poly)
result = analyze(s)
print(result.value)
print(verify(result, s).windows)
