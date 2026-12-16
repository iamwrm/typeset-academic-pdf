import sympy as sp
y, p, g = sp.symbols("y p g", positive=True)
F = sp.sqrt(1+p**2) / sp.sqrt(2*g*y)
A, B = sp.diff(F, y), sp.diff(F, p)
print(sp.simplify(F - p*B))
