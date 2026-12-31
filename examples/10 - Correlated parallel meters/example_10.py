"""MIT License

Copyright (c) 2025 Equinor

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

"""
Example 10: Correlation between two parallel flow meters

The mass flow in a metering station is the sum of two parallel Coriolis meters. The meters are calibrated at the same laboratory,
so a part of their uncertainty is common to both of them. The same input and the same function are used with and without this
correlation.
"""

import numpy as np
from uncertaintylib import uncertainty_functions

np.random.seed(42)  # Fixed seed, so that the Monte Carlo results are reproducible

# The standard uncertainty of 0.05 % is the total for each meter, including the calibration
indata = {
    'mean': {'m1': 50000, 'm2': 50000},                      # kg/h
    'standard_uncertainty_percent': {'m1': 0.05, 'm2': 0.05}
}


def total_massflow(inputs):
    return {'MassFlow': inputs['m1'] + inputs['m2']}


# The part of the 0.05 % that comes from the laboratory, and is common to both meters, is estimated to 0.045 %.
# The covariance is the product of the common part in the two meters
u_common_m1 = 50000*0.045/100  # 22.5 kg/h
u_common_m2 = 50000*0.045/100  # 22.5 kg/h
covariance = {('m1', 'm2'): u_common_m1*u_common_m2}

# The same information as a correlation coefficient: covariance divided by the product of the total standard uncertainties
u_m1 = 50000*0.05/100  # 25 kg/h
u_m2 = 50000*0.05/100  # 25 kg/h
correlation = {('m1', 'm2'): covariance['m1', 'm2']/(u_m1*u_m2)}

cases = {
    'Without correlation': {},
    'With covariance': {'covariance': covariance},
    'With correlation coefficient': {'correlation': correlation},
    'Fully correlated': {'correlation': {('m1', 'm2'): 1}}
}

print(f"Covariance: {covariance['m1', 'm2']:.2f} (kg/h)^2, correlation coefficient: {correlation['m1', 'm2']:.2f}\n")
print(f"{'Expanded uncertainty (k=2) of the total':<42}{'Conventional':>22}{'Monte Carlo':>16}")
for case, arguments in cases.items():
    results = uncertainty_functions.calculate_uncertainty(indata, total_massflow, **arguments)
    mc_results = uncertainty_functions.monte_carlo_simulation(indata, total_massflow, 20000, **arguments)
    mc_stats = uncertainty_functions.calculate_monte_carlo_statistics(mc_results)
    print(f"{case:<42}{results['U']['MassFlow']:>8.1f} kg/h {results['U_perc']['MassFlow']:.3f} %"
          f"{mc_stats.loc['MassFlow', 'std_dev_k2']:>11.1f} kg/h")
