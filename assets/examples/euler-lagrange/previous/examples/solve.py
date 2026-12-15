from math import sin, cos, sqrt
lo, hi = 2.0, 3.0
for _ in range(50):
    t = (lo + hi) / 2
    if t - sin(t) < 1 - cos(t):
        lo = t
    else:
        hi = t
theta = (lo + hi) / 2
R = 1 / (1 - cos(theta))
print(round(theta, 4), round(R, 4))
print(round(theta * sqrt(R / 9.81), 4))
