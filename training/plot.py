import matplotlib.pyplot as plt
from pathlib import Path
from re import findall
import numpy as np

values = []
for line in open(Path(__file__).parent / "results.log").readlines():
    s = findall(r"=> (.*)",line.strip())
    if s:
        values.append(float(s[0]))

# plt.scatter([n+1 for n in range(len(values))], values)
x = np.arange(len(values))
y = np.array(values)

coeffs = np.polyfit(x, y, deg=1)  # deg=1 -> straight line
fit = np.poly1d(coeffs)

plt.plot(x, y, 'o', label='data')
plt.plot(x, fit(x), '-', label=f'fit: y={coeffs[0]:.3f}x+{coeffs[1]:.3f}')
plt.legend()
plt.show()
plt.show()