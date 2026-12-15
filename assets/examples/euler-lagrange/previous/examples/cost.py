from math import sqrt, hypot
def cost(y):
    h = 1 / (len(y) - 1)
    def L(a, b):
        s = hypot(h, b-a)
        v = sqrt(a) + sqrt(b)
        return sqrt(2/9.81)*s/v
    return sum(map(L, y, y[1:]))

for b in (0.5, 0.7):
    print(round(cost([0,b,1]), 4))
