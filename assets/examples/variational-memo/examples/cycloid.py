import numpy as np
from scipy.optimize import brentq

X, Y, g = 4.0, 2.0, 9.81

def F(theta):
    return ((theta - np.sin(theta))
            / (1 - np.cos(theta)) - X / Y)

theta_B = brentq(F, 1e-4, 2*np.pi - 1e-4)
R = Y / (1 - np.cos(theta_B))
T = np.sqrt(R / g) * theta_B
T_line = np.sqrt(2*(X**2 + Y**2)/(g*Y))
print(theta_B, R, T, T_line)
