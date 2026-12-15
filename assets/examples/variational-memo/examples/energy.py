import numpy as np

x = np.linspace(0.0, 1.0, 101)
y = x.copy()
dx = x[1] - x[0]
energy = 0.5 * np.sum(np.diff(y)**2) / dx
print(energy)  # Expected: 0.5
