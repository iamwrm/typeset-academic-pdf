from math import sqrt

def G(eps, n=2000):
    total = 0
    for i in range(n):
        u = (i + 0.5) / n
        p = 1 + eps * (1 - 2*u*u)
        total += sqrt(2*(1+p*p) / (9.81*(1+eps*(1-u*u))))
    return total / n

print(round(G(0), 4), round(G(0.8), 4))
