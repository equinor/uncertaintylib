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
Example 12: Covariance calculated from repeated observations

The power P and the resistance R of an electrical heater are calculated from the voltage V and the current I, which are measured at
the same time in eight repeated observations. Small variations in the supply affect both readings, so they are correlated. The
covariance is calculated from the observations. The method is described in GUM (JCGM 100:2008), 5.2.3. The observations are made up.
"""

import numpy as np
import pandas as pd
from uncertaintylib import uncertainty_functions

np.random.seed(42)  # Fixed seed, so that the Monte Carlo results are reproducible

observations = pd.DataFrame({
    'V': [230.4, 229.7, 230.1, 229.5, 230.6, 229.9, 230.2, 229.6],  # V
    'I': [4.612, 4.595, 4.601, 4.588, 4.611, 4.600, 4.606, 4.593]   # A
})

# The inputs are the means of the observations, so the covariance is that of the means: divide by the number of observations
covariance_of_means = observations.cov()/len(observations)

indata = {
    'mean': observations.mean().to_dict(),
    'standard_uncertainty': {name: np.sqrt(covariance_of_means.loc[name, name]) for name in observations}
}
covariance = {('V', 'I'): covariance_of_means.loc['V', 'I']}


def heater(inputs):
    return {
        'P': inputs['V']*inputs['I'],   # W
        'R': inputs['V']/inputs['I']    # ohm
    }


print(f"Correlation coefficient calculated from the observations: {observations.corr().loc['V', 'I']:.2f}")

without = uncertainty_functions.calculate_uncertainty(indata, heater)
results = uncertainty_functions.calculate_uncertainty(indata, heater, covariance=covariance)
mc_results = uncertainty_functions.monte_carlo_simulation(indata, heater, 20000, covariance=covariance)

print('\nStandard uncertainty of the outputs (P in W, R in ohm):')
print(pd.DataFrame({
    'value': results['value'],
    'u, without covariance': without['u'],
    'u, with covariance': results['u'],
    'u, with covariance (Monte Carlo)': mc_results.std()
}).round(4).to_string())
