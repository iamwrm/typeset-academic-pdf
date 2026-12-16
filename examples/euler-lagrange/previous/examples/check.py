# Run after G from Section 1.2.1
step = 0.0001
slope = (G(step) - G(-step)) / (2*step)
print(round(slope, 6))
