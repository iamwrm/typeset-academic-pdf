from math import hypot
for n in (4, 16, 64, 256):
    x = y = total = 0
    for i in range(1, n+1):
        t = i * theta / n
        X, Y = R*(t-sin(t)), R*(1-cos(t))
        total += sqrt(2/9.81)*hypot(X-x,Y-y)/(sqrt(y)+sqrt(Y))
        x, y = X, Y
    print(n, round(total, 6))
