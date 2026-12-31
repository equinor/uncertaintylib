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
Example 11: Ten resistors calibrated against the same reference

Ten resistors are connected in series. They are all calibrated against the same reference resistor, and their uncertainty is
dominated by the uncertainty of this reference. The case is from GUM (JCGM 100:2008), clause 5.2.2, example.
"""

from itertools import combinations

from uncertaintylib import uncertainty_functions

names = [f'R{i}' for i in range(1, 11)]

indata = {
    'mean': {name: 1000 for name in names},               # ohm
    'standard_uncertainty': {name: 0.1 for name in names}  # ohm
}


def resistance_in_series(inputs):
    return {'R': sum(inputs.values())}


# All pairs of resistors share the same source of uncertainty, so all pairs must be given
correlation = {pair: 1 for pair in combinations(names, 2)}

independent = uncertainty_functions.calculate_uncertainty(indata, resistance_in_series)
correlated = uncertainty_functions.calculate_uncertainty(indata, resistance_in_series, correlation=correlation)

print(f"Total resistance: {correlated['value']['R']:.0f} ohm")
print(f"Number of correlated pairs: {len(correlation)}")
print(f"Standard uncertainty, independent resistors:      {independent['u']['R']:.2f} ohm")
print(f"Standard uncertainty, fully correlated resistors: {correlated['u']['R']:.2f} ohm")
