<img src="https://raw.githubusercontent.com/equinor/uncertaintylib/main/images/uncertaintylib_klab.png" alt="uncertaintylib logo" width="600"/>

[![PyPI version](https://img.shields.io/pypi/v/uncertaintylib)](https://pypi.org/project/uncertaintylib/)
[![Python versions](https://img.shields.io/pypi/pyversions/uncertaintylib)](https://pypi.org/project/uncertaintylib/)
[![Tests](https://github.com/equinor/uncertaintylib/actions/workflows/tests.yml/badge.svg)](https://github.com/equinor/uncertaintylib/actions/workflows/tests.yml)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue.svg)](https://equinor.github.io/uncertaintylib/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

`uncertaintylib` is a Python library for estimating and propagating uncertainties in engineering and scientific calculations. The library is developed by Equinor K-lab Technology Test Center. It is designed to work with any Python function whose inputs and outputs are flat dictionaries.

## Key Principles

- **Function-agnostic:** You can pass any Python function to the library, as long as its inputs and outputs are flat dictionaries (no nested dicts or lists).
- **Standard-inspired:** Attempts to follow uncertainty propagation principles outlined in JCGM 100:2008 (Guide to the Expression of Uncertainty in Measurement).

## Installation

Install from PyPI:

```bash
pip install uncertaintylib
```

To get a specific release, name its version, for example `pip install uncertaintylib==1.1.2`. The installed version is reported by `uncertaintylib.__version__`. Versions follow semantic versioning and are taken from the git release tags; see [Releases and versions](docs/releasing.md).

## Usage

The main interface is through functions in `uncertaintylib.uncertainty_functions`. You provide:
- A Python function (inputs: flat dict, outputs: flat dict)
- A dictionary containing 'mean' and 'standard_uncertainty' for each variable. These are provided as sub dictionaries. 
- The standard uncertainty can also be given in relative terms (%), using the 'standard_uncertainty_percent' key. An input with a blank (None or nan) standard uncertainty is held fixed
- If both 'standard_uncertainty' and 'standard_uncertainty_percent', the largest of the two will be used. This can be useful for variables where for example noise dominates the uncertainty in the lower region (such as zero stability of a coriolis massflow meter)
- 'distribution' is optional and can be 'normal', 'uniform' or 'none' for each variable. It can be left blank, which means 'normal'. Use 'none' for settings (for example 0 or 1) that should not be perturbed
- 'min' and 'max' are optional limits for the Monte Carlo calculations, to address the issue of non-physical distributions (for example distribution of mole-% of a component going below 0). For 'uniform' variables they define the distribution, and also give the standard uncertainty if it is blank: (max - min)/√12

Example usage (standard uncertainty calculation):

```python
from uncertaintylib import uncertainty_functions

inputs = {
    'mean': {'Q': 370, 'rho': 54},
    'standard_uncertainty': {'Q': 1, 'rho': 0.03},
    'standard_uncertainty_percent': {'Q': 0.25, 'rho': 0.1},
    'distribution': {'Q': 'normal', 'rho': 'normal'},
    'min': {'Q': 0, 'rho': 0},
    'max': {'Q': None, 'rho': None}
}

def calculate_massflow(inputs):
    outputs = {}
    
    outputs['MassFlow'] = inputs['Q']*inputs['rho']

    return outputs

results = uncertainty_functions.calculate_uncertainty(
    indata=inputs, 
    function=calculate_massflow
    )

print(results['value'])         # {'MassFlow': 19980}
print(results['u'])             # Standard uncertainty: 57.6
print(results['U'])             # Expanded uncertainty (k=2): 115.2
print(results['U_perc'])        # Expanded uncertainty (k=2) in %: 0.58
print(results['contribution'])  # Share of the variance in %: Q 88.0, rho 12.0
```

The same input and function can be used in a Monte Carlo simulation. The result is a DataFrame with one row per simulation:

```python
mc_results = uncertainty_functions.monte_carlo_simulation(inputs, calculate_massflow, 10000)

# Mean, standard deviation and two standard deviations
print(uncertainty_functions.calculate_monte_carlo_statistics(mc_results))

# 95 % interval taken directly from the simulations. Use it when the distribution of the output is not symmetric
print(mc_results.quantile([0.025, 0.975]))
```

Another example, [Example 06](examples/06%20-%20Gas%20metering%20station%20%28Jupyter%29), demonstrates uncertainty calculations for a natural gas metering station, demonstrating usage of many of the functions available in this library. 

### Correlated inputs

Inputs are independent of each other by default. If two inputs share a source of uncertainty, for example two meters calibrated at the same laboratory, add either their covariance or their correlation coefficient. The rest of the input stays the same:

```python
inputs = {
    'mean': {'m1': 50000, 'm2': 50000},
    'standard_uncertainty_percent': {'m1': 0.05, 'm2': 0.05}
}

def total_massflow(inputs):
    return {'MassFlow': inputs['m1'] + inputs['m2']}

# Without correlation: U = 71 kg/h
uncertainty_functions.calculate_uncertainty(inputs, total_massflow)

# With correlation: U = 95 kg/h
uncertainty_functions.calculate_uncertainty(inputs, total_massflow, correlation={('m1', 'm2'): 0.81})

# The same, given as a covariance
uncertainty_functions.calculate_uncertainty(inputs, total_massflow, covariance={('m1', 'm2'): 506.25})
```

- `monte_carlo_simulation` takes the same `covariance` or `correlation`. The correlated inputs must then have a normal distribution, and any 'min' and 'max' for them must be at least 5 standard uncertainties from the mean
- If three or more inputs share a source of uncertainty, give all the pairs among them
- The correlation is between the errors of the inputs. Values that vary together because the process changes are not correlated in this sense
- As an alternative, the shared source can be an input of its own to the function

See [Example 10](examples/10%20-%20Correlated%20parallel%20meters), [Example 11](examples/11%20-%20Correlated%20resistors%20in%20series) and [Example 12](examples/12%20-%20Covariance%20from%20repeated%20observations).

### Numerical accuracy

`calculate_uncertainty` finds the sensitivity coefficients by changing one input at a time by about one standard uncertainty, and calling the function again. If the results of the function are rounded or come from an iterative solver with a loose tolerance (about 1e-5 relative or coarser), the change can be too small to be seen. Use a larger change for such functions, for example `step_percent=1` for 1 % of the mean.

The method assumes that the function is close to linear within the uncertainty of the inputs. Compare with `monte_carlo_simulation` when in doubt.

## Uncertainty Models

`uncertaintylib.uncertainty_models` provides specialized uncertainty estimation methods for specific measurement types:

- **Gas Composition Uncertainty** (`gas_composition`): Three methods for estimating GC analysis uncertainties:
  - ASTM D1945 (reproducibility method for pipeline quality gas)
  - NORSOK I-106 (molar mass ratio method)
  - Hagenvik 2024 (empirical power law from parallel gas samples)

See the [uncertainty_models documentation](uncertaintylib/uncertainty_models/README.md) for detailed guidance on method selection and [Example 09](examples/09%20-%20Compositional%20uncertainties) for practical comparison.

## Plotting Functionalities

`uncertaintylib` includes plotting utilities based on matplotlib, available in `uncertaintylib.plot_functions`. These functions help visualize uncertainty propagation and contributions:

- **Monte Carlo Distribution Plots:** Visualize the distribution of output properties from Monte Carlo simulations, including summary tables of mean and uncertainty.
- **Uncertainty Contribution Plots:** Show the percentage contribution of each input variable to the variance (the squared uncertainty) of an output property.

All plots are generated using matplotlib and can be customized or saved using standard matplotlib methods. See the API docstrings in `plot_functions.py` for details.

## Documentation & Examples

- The documentation site, <https://equinor.github.io/uncertaintylib/>, has the API reference (generated from the docstrings) and a page for each example.
- See the [`examples/`](examples) folder for practical scripts and notebooks demonstrating usage.

## Running Tests

Tests are located in the `tests/` folder and are run with [pytest](https://pytest.org). The `test` extra installs the additional packages they need (pytest and pvtlib):

```bash
pip install -e .[test]
pytest
```

## License

MIT License. See `LICENSE` for details.
