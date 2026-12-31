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

Example of input data format. Some of the inputs are only used in Monte Carlo. 
    data = {
        "mean": {
            "L": 2.0,
            "W": 2.0,
            "D": 2.0
        },
        "standard_uncertainty": {
            "L": 0.3,
            "W": 0.1,
            "D": 0.2
        },
        # "standard_uncertainty_percent": {
        #     "L": np.nan,
        #     "W": np.nan,
        #     "D": np.nan
        # },
        # "distribution": {
        #     "L": "normal",
        #     "W": "normal",
        #     "D": "normal"
        # },
        # "min": {
        #     "L": np.nan,
        #     "W": np.nan,
        #     "D": np.nan
        # },
        # "max": {
        #     "L": np.nan,
        #     "W": np.nan,
        #     "D": np.nan
        # }
    }

"""

import copy
import itertools
import warnings

import pytest
import pandas as pd
from uncertaintylib import uncertainty_functions
import numpy as np


def _calculate_volume(inputs):
    outputs = {}
    outputs['volume'] = inputs['L']*inputs['W']*inputs['D']
    outputs['area'] = inputs['L']*inputs['W']

    return outputs

def test_calculate_uncertainty_01():
    # Test case where standard uncertainties are given
    data = {
        "mean": {
            "L": 2.0,
            "W": 2.0,
            "D": 2.0
        },
        "standard_uncertainty": {
            "L": 0.3,
            "W": 0.1,
            "D": 0.2
        }
    }

    # Calculate the uncertainty
    result = uncertainty_functions.calculate_uncertainty(data,_calculate_volume)

    assert np.isclose(result['u']['volume'], 1.4967, rtol=1e-4), 'Error in volume standard uncertainty'
    assert np.isclose(result['U_perc']['volume'], 37.42, rtol=1e-3), 'Error in volume relative expanded standard uncertainty'
    assert np.isclose(result['u']['area'], 0.6325, rtol=1e-4), 'Error in area standard uncertainty'
    assert np.isclose(result['U_perc']['area'], 31.62, rtol=1e-3), 'Error in area relative expanded standard uncertainty'


def test_calculate_uncertainty_02():
    # Test case where standard uncertainties are given as a percentage
    data = {
        "mean": {
            "L": 2.0,
            "W": 2.0,
            "D": 2.0
        },
        "standard_uncertainty": {
            "L": np.nan,
            "W": np.nan,
            "D": np.nan
        },
        "standard_uncertainty_percent": {
            "L": 15,
            "W": 5,
            "D": 10
        },
    }

    # Calculate the uncertainty
    result = uncertainty_functions.calculate_uncertainty(data,_calculate_volume)

    assert np.isclose(result['u']['volume'], 1.4967, rtol=1e-4), 'Error in volume standard uncertainty'
    assert np.isclose(result['U_perc']['volume'], 37.42, rtol=1e-3), 'Error in volume relative expanded standard uncertainty'
    assert np.isclose(result['u']['area'], 0.6325, rtol=1e-4), 'Error in area standard uncertainty'
    assert np.isclose(result['U_perc']['area'], 31.62, rtol=1e-3), 'Error in area relative expanded standard uncertainty'


def test_calculate_uncertainty_03():
    # Test case where both standard uncertainties and standard uncertainties as a percentage, in which the code will use the larger of the two
    data = {
        "mean": {
            "L": 2.0,
            "W": 2.0,
            "D": 2.0
        },
        "standard_uncertainty": {
            "L": 0.3,
            "W": 0.001,
            "D": 0.2
        },
        "standard_uncertainty_percent": {
            "L": 1,
            "W": 5,
            "D": 10
        },
    }

    # Calculate the uncertainty
    result = uncertainty_functions.calculate_uncertainty(data,_calculate_volume)

    assert np.isclose(result['u']['volume'], 1.4967, rtol=1e-4), 'Error in volume standard uncertainty'
    assert np.isclose(result['U_perc']['volume'], 37.42, rtol=1e-3), 'Error in volume relative expanded standard uncertainty'
    assert np.isclose(result['u']['area'], 0.6325, rtol=1e-4), 'Error in area standard uncertainty'
    assert np.isclose(result['U_perc']['area'], 31.62, rtol=1e-3), 'Error in area relative expanded standard uncertainty'


def _orifice_calculation(inputs):
    # Used for testing uncertainty calculation for orifice against data from NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool    
    from pvtlib.metering.differential_pressure_flowmeters import _calculate_flow_DP_meter

    outputs = _calculate_flow_DP_meter(
        C=inputs['C'],
        D=inputs['D'],
        d=inputs['d'],
        epsilon= inputs['epsilon'],
        dP=inputs['dP'],
        rho1=inputs['rho'],        
        )

    return outputs


def test_calculate_uncertainty_04():
    # Test case for orifice calculation with standard uncertainties
    # The case is retrieved from the NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool https://gasmetapp.web.norce.cloud/flowmeas (2025)
    # Uses the default setup with single meter, orifice, single pressure and temperature, single densitometer (has temperature). Using default values and input uncertainties. 
    
    data = {
        "mean": {
            "C": 0.6021,
            "D": 0.3,
            "d": 0.15,
            "epsilon": 0.9993,
            "dP": 249.5,
            "rho": 86.376
        },
        "standard_uncertainty": {
            "C": 0.00151,
            "D": 0.0006,
            "d": 0.0000525,
            "epsilon": 0.0000309783,
            "dP": 0.075,
            "rho": 0.13
        }
    }

    # Calculate the uncertainty
    result = uncertainty_functions.calculate_uncertainty(data,_orifice_calculation)

    # The value given by the NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool is 0.546%. Assert the test results with 2 decimals
    assert np.isclose(result['U_perc']['MassFlow'], 0.55, rtol=1e-2), 'Error in orifice mass flow rate standard uncertainty'


def _usm_metering_station(inputs):
    """
    Calculates gas properties and mass flowrate for a USM (Ultrasonic Flow Meter) 
    based on input gas composition (GC), pressure, temperature, and volumetric flowrate (USM).
    Parameters:
        inputs (dict): Dictionary containing gas composition fractions (N2, CO2, C1, C2, C3, iC4, nC4, iC5, nC5, C6),
                       pressure in bara ('pressure_bara'), temperature in Celsius ('temperature_C'),
                       and volumetric flowrate ('Qv').
    Returns:
        dict: Dictionary with calculated gas density ('rho'), molecular weight over compressibility ('m/Z'),
              and mass flowrate ('Qm').
    """

    outputs = {}

    if not hasattr(_usm_metering_station, "_cached_data"):
        
        # Only run once, as it is time consuming
        import pvtlib
        gerg = pvtlib.AGA8('GERG-2008')

        _usm_metering_station._cached_data = gerg

    gerg = _usm_metering_station._cached_data

    # Set up composition
    composition = {
        'N2' : inputs['N2'],
        'CO2' : inputs['CO2'],
        'C1' : inputs['C1'],
        'C2' : inputs['C2'],
        'C3' : inputs['C3'],
        'iC4' : inputs['iC4'],
        'nC4' : inputs['nC4'],
        'iC5' : inputs['iC5'],
        'nC5' : inputs['nC5'],
        'C6' : inputs['C6'],
    }

    # Calculate gas properties
    gas_properties = gerg.calculate_from_PT(
        composition=composition,
        pressure=inputs['pressure_bara'],
        temperature=inputs['temperature_C'],
    )

    # Get selected gas properties
    outputs['rho'] = gas_properties['rho']
    outputs['m/Z'] = gas_properties['mm']/gas_properties['z']

    # Calculate mass flowrate from ultrasonic flowmeter
    outputs['Qm'] = outputs['rho'] * inputs['Qv'] # kg/h

    return outputs

def test_calculate_uncertainty_05():
    '''
    Calculates relative expanded uncertainty in mass flow rate calculated from an ultrasonic flowmeter, composition from a GC and pressure and temperature measurements

    The test is based on example from NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool (https://gasmetapp.web.norce.cloud/)
    using a single ultrasonic flowmeter with online GC, single P&T.
    Compositional uncertainties are set to NORSOK I-106
    '''

    # Define input data for uncertainty analysis
    data = {
        "mean": {
            "pressure_bara": 100.0,
            "temperature_C": 50.0,
            "N2": 1.0,
            "CO2": 1.0,
            "C1": 86.3,
            "C2": 6.01,
            "C3": 3.0,
            "iC4": 1.1,
            "nC4": 0.9,
            "iC5": 0.35,
            "nC5": 0.25,
            "C6": 0.1,
            "Qv": 1000.0
        },
        "standard_uncertainty": {
            "pressure_bara": np.nan,
            "temperature_C": np.nan,
            "N2": 0.066/2,
            "CO2": 0.104/2,
            "C1": 0.725/2,
            "C2": 0.0967/2,
            "C3": 0.0659/2,
            "iC4": 0.05/2,
            "nC4": 0.05/2,
            "iC5": 0.0403/2,
            "nC5": 0.0403/2,
            "C6": 0.0,
            'Qv': np.nan
        },
        "standard_uncertainty_percent": {
            "pressure_bara": 0.15,
            "temperature_C": 0.0464,
            "N2": np.nan,
            "CO2": np.nan,
            "C1": np.nan,
            "C2": np.nan,
            "C3": np.nan,
            "iC4": np.nan,
            "nC4": np.nan,
            "iC5": np.nan,
            "nC5": np.nan,
            "C6": np.nan,
            "Qv": 0.2  # Volume flowrate is given as a relative uncertainty
        }
    }

    # Define uncertainties for ultrasonic flowmeter, including sensitivity coefficients
    u = {
        'Calib. Reference' : 0.2/2, #%
        'Calib. Repeatability' : 0.1/2, #%
        'Calib. Deviation' : 0.289/2, #% 
    }

    # Calculate combined standard uncertainty for volume flowrate (sensitivity coefficients are not provided, using default value of 1 on all of them)
    data['standard_uncertainty_percent']['Qv'] = uncertainty_functions.combined_standard_uncertainty(u)

    # Calculate the uncertainty using standard method
    result = uncertainty_functions.calculate_uncertainty(data,_usm_metering_station)

    # Calculate the uncertainty using the Monte Carlo method
    mc_result = uncertainty_functions.monte_carlo_simulation(data, _usm_metering_station, 5000)
    mc_stats = uncertainty_functions.calculate_monte_carlo_statistics(mc_result) # Retrieve mean, standard deviations etc from the output distributions

    # Compare Monte Carlo results to conventional uncertainty results
    comparison = uncertainty_functions.compare_monte_carlo_to_conventional_uncertainty_calculation(
        uncertainty_results=result,
        MC_results=mc_result,
    )

    # Print comparison results
    print(comparison)

    # Target uncertainties from NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool
    target_uncertainties = {
        'rho' : 0.534,
        'm/Z' : 0.432,
        'Qm' : 0.647
    }

    CRITERIA_CONVENTIONAL = 0.01 # Conventional uncertainty criteria
    CRITERIA_MONTE_CARLO = 0.04 # Monte Carlo uncertainty criteria. Use higher criteria, because of randomness in Monte Carlo

    for key in target_uncertainties.keys():
        # Check that both "Conventional U [%], k=2" and "Monte Carlo U [%], k=2" are within +-CRITERIA % of target
        conventional = comparison['Conventional U [%], k=2'][key]
        monte_carlo = comparison['Monte Carlo U [%], k=2'][key]
        target = target_uncertainties[key]

        assert target - CRITERIA_CONVENTIONAL <= conventional <= target + CRITERIA_CONVENTIONAL, f"Conventional uncertainty for {key} is out of bounds: {conventional}"
        assert target - CRITERIA_MONTE_CARLO <= monte_carlo <= target + CRITERIA_MONTE_CARLO, f"Monte Carlo uncertainty for {key} is out of bounds: {monte_carlo}"


# --- Task 2: Tests for generate_normal_distribution() ---

def test_generate_normal_distribution_typical():
    np.random.seed(42)
    n = 10000
    mean = 5.0
    stddev = 1.0
    samples = uncertainty_functions.generate_normal_distribution(mean, stddev, n)
    assert len(samples) == n
    assert np.isclose(np.mean(samples), mean, rtol=0.05), 'Sample mean deviates too much from input mean'
    assert np.isclose(np.std(samples), stddev, rtol=0.05), 'Sample std deviates too much from input stddev'


def test_generate_normal_distribution_truncated():
    np.random.seed(42)
    n = 10000
    mean = 5.0
    stddev = 1.0
    lower = 3.0
    upper = 7.0
    samples = uncertainty_functions.generate_normal_distribution(mean, stddev, n, lower_boundary=lower, upper_boundary=upper)
    assert len(samples) == n
    assert np.all(samples >= lower), 'Some samples below lower_boundary'
    assert np.all(samples <= upper), 'Some samples above upper_boundary'


def test_generate_normal_distribution_zero_stddev():
    n = 200
    mean = 42.0
    samples = uncertainty_functions.generate_normal_distribution(mean, 0.0, n)
    assert len(samples) == n
    assert np.all(samples == mean), 'All samples should equal mean when stddev is 0'


# --- Task 3: Tests for standard_uncertainty_selector() ---

def test_standard_uncertainty_selector_only_standard():
    indata = {
        'mean': {'a': 10.0, 'b': 5.0},
        'standard_uncertainty': {'a': 0.5, 'b': 0.2},
    }
    result = uncertainty_functions.standard_uncertainty_selector(indata)
    assert np.isclose(result['a'], 0.5), 'Expected a=0.5'
    assert np.isclose(result['b'], 0.2), 'Expected b=0.2'


def test_standard_uncertainty_selector_only_percent():
    indata = {
        'mean': {'a': 10.0, 'b': 5.0},
        'standard_uncertainty': {'a': np.nan, 'b': np.nan},
        'standard_uncertainty_percent': {'a': 5.0, 'b': 4.0},
    }
    result = uncertainty_functions.standard_uncertainty_selector(indata)
    # a: 5.0% of 10.0 = 0.5, b: 4.0% of 5.0 = 0.2
    assert np.isclose(result['a'], 0.5), 'Expected a=0.5 from percent'
    assert np.isclose(result['b'], 0.2), 'Expected b=0.2 from percent'


def test_standard_uncertainty_selector_both_returns_larger():
    indata = {
        'mean': {'a': 10.0, 'b': 5.0},
        # a: absolute=0.8, from_percent=2%*10=0.2 → max=0.8
        # b: absolute=0.05, from_percent=10%*5=0.5 → max=0.5
        'standard_uncertainty': {'a': 0.8, 'b': 0.05},
        'standard_uncertainty_percent': {'a': 2.0, 'b': 10.0},
    }
    result = uncertainty_functions.standard_uncertainty_selector(indata)
    assert np.isclose(result['a'], 0.8), 'Expected a=0.8 (absolute wins)'
    assert np.isclose(result['b'], 0.5), 'Expected b=0.5 (percent wins)'


def test_standard_uncertainty_selector_both_nan():
    indata = {
        'mean': {'a': 10.0},
        'standard_uncertainty': {'a': np.nan},
        'standard_uncertainty_percent': {'a': np.nan},
    }
    result = uncertainty_functions.standard_uncertainty_selector(indata)
    assert np.isnan(result['a']), 'Expected NaN when both uncertainties are NaN'


# --- Tests for None/NaN 'min' and 'max' in monte_carlo_simulation() ---
# A limit given as None or nan means "no limit". The normal distribution is truncated
# by rejection sampling, so samples outside a limit are redrawn (never clipped).

def _identity_xy(inputs):
    return {'x': inputs['x'], 'y': inputs['y']}


def _mc_samples(min_limits, max_limits, seed=1, n=2000):
    mc_input = {
        'mean': {'x': 0.0, 'y': 0.0},
        'standard_uncertainty': {'x': 1.0, 'y': 1.0},
        'standard_uncertainty_percent': {'x': np.nan, 'y': np.nan},
        'distribution': {'x': 'normal', 'y': 'normal'},
        'min': min_limits,
        'max': max_limits,
    }
    np.random.seed(seed)
    return uncertainty_functions.monte_carlo_simulation(mc_input, _identity_xy, n)


def test_monte_carlo_none_max_is_no_upper_limit():
    result = _mc_samples({'x': 0.0, 'y': 0.0}, {'x': None, 'y': None})
    reference = _mc_samples({'x': 0.0, 'y': 0.0}, {'x': np.inf, 'y': np.inf})
    assert len(result) == 2000
    assert result['x'].min() >= 0.0
    assert result['x'].max() > 2.0
    assert np.array_equal(result['x'].values, reference['x'].values)
    assert np.array_equal(result['y'].values, reference['y'].values)


def test_monte_carlo_none_min_is_no_lower_limit():
    result = _mc_samples({'x': None, 'y': None}, {'x': 0.0, 'y': 0.0})
    reference = _mc_samples({'x': -np.inf, 'y': -np.inf}, {'x': 0.0, 'y': 0.0})
    assert result['x'].max() <= 0.0
    assert result['x'].min() < -2.0
    assert np.array_equal(result['x'].values, reference['x'].values)
    assert np.array_equal(result['y'].values, reference['y'].values)


def test_monte_carlo_none_min_and_max_is_untruncated():
    result = _mc_samples({'x': None, 'y': None}, {'x': None, 'y': None})
    reference = _mc_samples({'x': -np.inf, 'y': -np.inf}, {'x': np.inf, 'y': np.inf})
    assert result['x'].min() < -2.0
    assert result['x'].max() > 2.0
    assert np.array_equal(result['x'].values, reference['x'].values)
    assert np.array_equal(result['y'].values, reference['y'].values)


def test_monte_carlo_mixed_none_and_numeric_limits():
    result = _mc_samples({'x': None, 'y': -0.5}, {'x': 0.5, 'y': None})
    reference = _mc_samples({'x': -np.inf, 'y': -0.5}, {'x': 0.5, 'y': np.inf})
    assert result['x'].max() <= 0.5
    assert result['x'].min() < -2.0
    assert result['y'].min() >= -0.5
    assert result['y'].max() > 2.0
    assert np.array_equal(result['x'].values, reference['x'].values)
    assert np.array_equal(result['y'].values, reference['y'].values)


def test_monte_carlo_nan_limits_unchanged():
    result = _mc_samples({'x': np.nan, 'y': 0.0}, {'x': np.nan, 'y': np.nan})
    reference = _mc_samples({'x': -np.inf, 'y': 0.0}, {'x': np.inf, 'y': np.inf})
    assert result['x'].min() < -2.0
    assert result['x'].max() > 2.0
    assert result['y'].min() >= 0.0
    assert np.array_equal(result['x'].values, reference['x'].values)
    assert np.array_equal(result['y'].values, reference['y'].values)


#%% Perturbation used for the sensitivity coefficients
def _single_input(mean, u, **other):
    indata = {'mean' : {'x' : mean}, 'standard_uncertainty' : {'x' : u}}
    indata.update({key : {'x' : value} for key, value in other.items()})
    return indata


def test_perturbation_follows_small_standard_uncertainty():
    # u of sqrt(P1 - P2) = sqrt(2)*u/(2*sqrt(P1 - P2)). A 1 % perturbation of P1 doubles the pressure difference
    indata = {
        'mean' : {'P1' : 100, 'P2' : 99},
        'standard_uncertainty' : {'P1' : 0.01, 'P2' : 0.01},
        }
    results = uncertainty_functions.calculate_uncertainty(indata, lambda x : {'y' : np.sqrt(x['P1'] - x['P2'])})
    assert np.isclose(results['u']['y'], 0.01/np.sqrt(2), rtol=0.01)


@pytest.mark.parametrize('mean, u, expected', [
    (100, 0.5, 0.5),       # one standard uncertainty
    (-100, 0.5, -0.5),     # away from zero for negative values
    (100, 1e-6, 0.01),     # not less than 0.01 % of the mean
    (100, 20, 1),          # not more than 1 % of the mean
    (0.001, 1, 0.01),      # mean near zero: 1 % of the standard uncertainty
    (0, 1, 0.01),
    (100, np.nan, 1),      # no standard uncertainty: 1 % of the mean
    (0, np.nan, 0.0001),
    ])
def test_perturbation_size(mean, u, expected):
    calls = []

    def function(x):
        calls.append(x['x'])
        return {'y' : 3*x['x']}

    results = uncertainty_functions.calculate_sensitivity_coefficients(_single_input(mean, u), function)
    assert np.isclose(calls[1] - calls[0], expected)
    assert np.isclose(results['absolute_sensitivity_coefficients']['x']['y'], 3)


def test_step_percent_sets_perturbation():
    # The output is rounded, so the default perturbation is too small to change it
    function = lambda x : {'y' : round(x['x'], 1)}
    indata = _single_input(100, 0.01)
    assert uncertainty_functions.calculate_uncertainty(indata, function)['u']['y'] == 0
    assert np.isclose(uncertainty_functions.calculate_uncertainty(indata, function, step_percent=1)['u']['y'], 0.01)
    with pytest.raises(ValueError):
        uncertainty_functions.calculate_uncertainty(indata, function, step_percent=0)


#%% Results that are not finite numbers
def test_perturbation_is_reversed_at_the_edge_of_the_valid_range():
    # A fraction of 1 cannot be increased
    function = lambda x : {'y' : 2*x['x'] if x['x'] <= 1 else np.nan, 'z' : x['x']}
    with pytest.warns(UserWarning, match='reversed.*Outputs: y. Inputs: x'):
        results = uncertainty_functions.calculate_uncertainty(_single_input(1.0, 0.01), function)
    assert np.isclose(results['u']['y'], 0.02)
    assert np.isclose(results['u']['z'], 0.01)


def test_unresolved_sensitivity_gives_nan_and_warning():
    def function(x):
        if x['x'] < 1:
            raise ZeroDivisionError
        return {'y' : 1.0 if x['x'] == 1 else np.nan, 'z' : x['x']}

    with pytest.warns(UserWarning, match='are nan.*Outputs: y. Inputs: x'):
        results = uncertainty_functions.calculate_uncertainty(_single_input(1.0, 0.01), function)
    assert np.isnan([results[key]['y'] for key in ('u', 'U', 'U_perc')]).all()
    assert np.isnan(results['contribution']['y']['x'])
    assert np.isclose(results['u']['z'], 0.01)


def test_exception_for_perturbed_input_is_not_hidden():
    def function(x):
        if x['x'] > 1:
            raise ZeroDivisionError
        return {'y' : x['x']}

    with pytest.raises(ZeroDivisionError):
        uncertainty_functions.calculate_uncertainty(_single_input(1.0, 0.01), function)


@pytest.mark.parametrize('value', [np.nan, np.inf])
def test_output_that_is_not_finite_has_no_uncertainty(value):
    results = uncertainty_functions.calculate_uncertainty(_single_input(1.0, 0.01), lambda x : {'y' : value})
    assert np.isnan(results['u']['y'])


def test_missing_input_value_does_not_affect_other_outputs():
    indata = {
        'mean' : {'a' : 1.0, 'b' : np.nan},
        'standard_uncertainty' : {'a' : 0.1, 'b' : 0.1},
        }
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        results = uncertainty_functions.calculate_uncertainty(indata, lambda x : {'a' : x['a'], 'sum' : x['a'] + x['b']})
    assert np.isclose(results['u']['a'], 0.1)
    assert np.isnan(results['u']['sum'])


def test_monte_carlo_statistics_warn_about_results_that_are_not_finite():
    dataframe = pd.DataFrame({'a' : [1.0, 3.0, np.nan], 'b' : [np.nan]*3, 'c' : [1.0, np.inf, 1.0], 'd' : [1.0, 2.0, 3.0]})
    with pytest.warns(UserWarning) as record:
        statistics = uncertainty_functions.calculate_monte_carlo_statistics(dataframe)
    messages = [str(warning.message) for warning in record if warning.category is UserWarning]
    assert len(messages) == 1
    message = messages[0]
    assert 'a (1 of 3)' in message and 'c (1 of 3)' in message and 'Only NaN results: b' in message and 'd (' not in message
    assert statistics.loc['a', 'mean'] == 2


#%% Interpretation of the input table, which is the same for both methods
def _both_methods(indata, function, n=20000, **correlation):
    np.random.seed(1)
    conventional = uncertainty_functions.calculate_uncertainty(indata, function, **correlation)['u']
    monte_carlo = uncertainty_functions.monte_carlo_simulation(indata, function, n, **correlation).std()
    return conventional, monte_carlo


@pytest.mark.parametrize('mean, u, percent, expected', [
    (-5, 0, 5, 0.25),              # negative mean, absolute uncertainty filled in with 0
    (-5, np.nan, 5, 0.25),
    (-5, 0.1, 5, 0.25),
    (100, -2, 1, 2),
    (100, None, None, np.nan),
    ])
def test_standard_uncertainty_selector_uses_absolute_values(mean, u, percent, expected):
    indata = _single_input(mean, u, standard_uncertainty_percent=percent)
    assert np.isclose(uncertainty_functions.standard_uncertainty_selector(indata)['x'], expected, equal_nan=True)


def test_only_percent_standard_uncertainty():
    indata = {'mean' : {'x' : 200}, 'standard_uncertainty_percent' : {'x' : 1}}
    conventional, monte_carlo = _both_methods(indata, lambda x : {'y' : x['x']})
    assert np.isclose(conventional['y'], 2)
    assert np.isclose(monte_carlo['y'], 2, rtol=0.03)


@pytest.mark.parametrize('blank', [None, np.nan, '', ' '])
def test_blank_distribution_is_normal_if_the_input_has_an_uncertainty(blank):
    indata = {
        'mean' : {'a' : 10, 'b' : 20, 'c' : 30, 'model' : 'GERG'},
        'standard_uncertainty' : {'a' : 1, 'b' : 2, 'c' : np.nan, 'model' : np.nan},
        'distribution' : {'a' : 'Normal ', 'b' : blank, 'c' : blank, 'model' : blank},
        }
    original = copy.deepcopy(indata)
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        conventional, monte_carlo = _both_methods(indata, lambda x : {'y' : x['a'] + x['b'] + x['c']})
    assert np.isclose(conventional['y'], np.sqrt(5))
    assert np.isclose(monte_carlo['y'], np.sqrt(5), rtol=0.03)
    assert str(indata) == str(original)


def test_named_distribution_without_uncertainty_is_held_fixed_with_warning():
    indata = _single_input(10, np.nan, distribution='normal')
    with pytest.warns(UserWarning, match='held fixed: x'):
        conventional, monte_carlo = _both_methods(indata, lambda x : {'y' : x['x']}, n=10)
    assert conventional['y'] == 0
    assert monte_carlo['y'] == 0


def test_input_without_uncertainty_entry_raises():
    indata = {'mean' : {'a' : 1, 'b' : 2}, 'standard_uncertainty' : {'a' : 0.1, 'B' : 0.1}}
    for function in (uncertainty_functions.calculate_uncertainty, lambda *args : uncertainty_functions.monte_carlo_simulation(*args, 10)):
        with pytest.raises(KeyError, match='for: b'):
            function(indata, lambda x : {'y' : x['a'] + x['b']})


def test_unknown_distribution_raises_in_monte_carlo():
    with pytest.raises(ValueError, match="'triangular' for 'x'"):
        uncertainty_functions.monte_carlo_simulation(_single_input(10, 1, distribution='triangular'), lambda x : {'y' : x['x']}, 10)


def test_uniform_distribution_without_standard_uncertainty_uses_limits():
    indata = _single_input(10, np.nan, distribution='uniform', min=7, max=13)
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        conventional, monte_carlo = _both_methods(indata, lambda x : {'y' : x['x']})
    assert np.isclose(conventional['y'], np.sqrt(3))
    assert np.isclose(monte_carlo['y'], np.sqrt(3), rtol=0.03)


def test_uniform_distribution_with_zero_uncertainty_is_held_fixed():
    conventional, monte_carlo = _both_methods(
        _single_input(10, 0, distribution='uniform', min=7, max=13), lambda x : {'y' : x['x']}, n=10)
    assert conventional['y'] == 0
    assert monte_carlo['y'] == 0


@pytest.mark.parametrize('mean, u', [(10, 1), (12, np.sqrt(3))])
def test_uniform_distribution_that_does_not_match_its_limits_gives_warning(mean, u):
    with pytest.warns(UserWarning, match='uniform inputs.*: x'):
        results = uncertainty_functions.calculate_uncertainty(
            _single_input(mean, u, distribution='uniform', min=7, max=13), lambda x : {'y' : x['x']})
    assert np.isclose(results['u']['y'], u)


@pytest.mark.parametrize('limits', [{}, {'min' : 7}, {'min' : 13, 'max' : 7}])
def test_uniform_distribution_without_valid_limits_raises_in_monte_carlo(limits):
    with pytest.raises(ValueError, match="'uniform', which requires"):
        uncertainty_functions.monte_carlo_simulation(
            _single_input(10, 1, distribution='uniform', **limits), lambda x : {'y' : x['x']}, 10)


#%% Correlated inputs
PARALLEL_METERS = {
    'mean' : {'m1' : 50000, 'm2' : 50000},
    'standard_uncertainty_percent' : {'m1' : 0.05, 'm2' : 0.05},
    }


@pytest.mark.parametrize('correlation, expected_sum, expected_difference', [
    ({}, np.sqrt(2)*25, np.sqrt(2)*25),
    ({'covariance' : {('m1', 'm2') : 506.25}}, np.sqrt(2262.5), np.sqrt(237.5)),
    ({'correlation' : {('m2', 'm1') : 0.81}}, np.sqrt(2262.5), np.sqrt(237.5)),
    ({'correlation' : {('m1', 'm2') : -0.81}}, np.sqrt(237.5), np.sqrt(2262.5)),
    ])
def test_correlated_parallel_meters(correlation, expected_sum, expected_difference):
    function = lambda x : {'sum' : x['m1'] + x['m2'], 'difference' : x['m1'] - x['m2']}
    conventional, monte_carlo = _both_methods(PARALLEL_METERS, function, **correlation)
    assert np.isclose(conventional['sum'], expected_sum)
    assert np.isclose(conventional['difference'], expected_difference)
    assert np.isclose(monte_carlo['sum'], expected_sum, rtol=0.03)
    assert np.isclose(monte_carlo['difference'], expected_difference, rtol=0.03)


def test_fully_correlated_resistors():
    # Ten resistors of 1000 ohm, each with a standard uncertainty of 0.1 ohm, connected in series. GUM 5.2.2, example
    names = [f'R{i}' for i in range(1, 11)]
    indata = {'mean' : {name : 1000 for name in names}, 'standard_uncertainty' : {name : 0.1 for name in names}}
    function = lambda x : {'R' : sum(x.values())}
    correlation = {pair : 1 for pair in itertools.combinations(names, 2)}

    assert np.isclose(uncertainty_functions.calculate_uncertainty(indata, function)['u']['R'], 0.316, atol=0.001)
    conventional, monte_carlo = _both_methods(indata, function, correlation=correlation)
    assert np.isclose(conventional['R'], 1)
    assert np.isclose(monte_carlo['R'], 1, rtol=0.03)


def test_resistance_and_reactance_with_published_correlations():
    # Voltage (V), current (A) and phase angle (rad), with the standard uncertainties and correlation coefficients in GUM H.2.
    # The published inputs are rounded, so the last digit of the results can differ
    indata = {
        'mean' : {'V' : 4.9990, 'I' : 19.6610e-3, 'phi' : 1.04446},
        'standard_uncertainty' : {'V' : 0.0032, 'I' : 0.0095e-3, 'phi' : 0.00075},
        }
    correlation = {('V', 'I') : -0.36, ('V', 'phi') : 0.86, ('I', 'phi') : -0.65}
    function = lambda x : {
        'R' : x['V']/x['I']*np.cos(x['phi']),
        'X' : x['V']/x['I']*np.sin(x['phi']),
        'Z' : x['V']/x['I'],
        }

    results = uncertainty_functions.calculate_uncertainty(indata, function, correlation=correlation)
    for output, value, u in (('R', 127.732, 0.071), ('X', 219.847, 0.295), ('Z', 254.260, 0.236)):
        assert np.isclose(results['value'][output], value, rtol=0, atol=0.002)
        assert np.isclose(results['u'][output], u, rtol=0, atol=0.002)
        assert np.isclose(sum(results['contribution'][output].values()), 100)

    _, monte_carlo = _both_methods(indata, function, correlation=correlation)
    assert np.allclose([monte_carlo[key] for key in 'RXZ'], [0.071, 0.295, 0.236], rtol=0.04)


def test_covariance_from_repeated_observations():
    # The uncertainty is the same as when the outputs are calculated for each observation (GUM 4.1.4 and 5.2.3)
    a = np.array([10.02, 9.97, 10.05, 9.99, 10.01])
    b = np.array([5.013, 4.989, 5.017, 4.996, 4.998])
    covariance_of_means = np.cov(a, b)/len(a)
    indata = {
        'mean' : {'a' : a.mean(), 'b' : b.mean()},
        'standard_uncertainty' : {'a' : np.sqrt(covariance_of_means[0, 0]), 'b' : np.sqrt(covariance_of_means[1, 1])},
        }
    results = uncertainty_functions.calculate_uncertainty(
        indata, lambda x : {'product' : x['a']*x['b'], 'ratio' : x['a']/x['b']}, covariance={('a', 'b') : covariance_of_means[0, 1]})
    for output, values in (('product', a*b), ('ratio', a/b)):
        assert np.isclose(results['u'][output], values.std(ddof=1)/np.sqrt(len(a)), rtol=0.01)


def test_fully_correlated_inputs_can_cancel():
    correlation = {('m1', 'm2') : 1}
    function = lambda x : {'ratio' : x['m1']/x['m2'], 'difference' : x['m1'] - x['m2']}
    with pytest.warns(UserWarning, match='nearly cancel.*ratio, difference'):
        results = uncertainty_functions.calculate_uncertainty(PARALLEL_METERS, function, correlation=correlation)
    assert np.isclose(results['u']['ratio'], 0, atol=1e-6)
    assert np.isclose(results['u']['difference'], 0, atol=1e-6)


def test_contribution_with_correlated_inputs():
    # y = 2a - b with u = 1 for both and r = 0.8: u^2 = 4 + 1 - 2*0.8*2 = 1.8
    indata = {'mean' : {'a' : 10, 'b' : 10}, 'standard_uncertainty' : {'a' : 1, 'b' : 1}}
    results = uncertainty_functions.calculate_uncertainty(
        indata, lambda x : {'y' : 2*x['a'] - x['b']}, correlation={('a', 'b') : 0.8})
    assert np.isclose(results['u']['y'], np.sqrt(1.8))
    assert np.allclose([results['variance']['y'][key] for key in 'ab'], [4, 1])
    assert np.allclose([results['contribution']['y'][key] for key in 'ab'], [100*2.4/1.8, -100*0.6/1.8])


@pytest.mark.parametrize('correlation, message', [
    ({'covariance' : {('a', 'b') : 1}, 'correlation' : {('a', 'b') : 1}}, 'not both'),
    ({'correlation' : {'ab' : 1}}, 'must be pairs'),
    ({'correlation' : {('a', 'q') : 1}}, 'not inputs: q'),
    ({'correlation' : {('a', 'a') : 1}}, 'input itself'),
    ({'correlation' : {('a', 'b') : 1, ('b', 'a') : 1}}, 'each pair once'),
    ({'correlation' : {('a', 'setting') : 1}}, "distribution 'none'"),
    ({'correlation' : {('a', 'b') : np.nan}}, 'not a finite number'),
    ({'correlation' : {('a', 'b') : 1.1}}, 'from -1 to 1'),
    ({'covariance' : {('a', 'b') : 2.1}}, 'cannot be larger'),
    ({'covariance' : {('a', 'fixed') : 1}}, 'no standard uncertainty'),
    ({'correlation' : {('a', 'b') : 0.9, ('b', 'c') : 0.9}}, 'all pairs among them'),
    ])
def test_invalid_correlation_raises(correlation, message):
    indata = {
        'mean' : {'a' : 10, 'b' : 10, 'c' : 10, 'fixed' : 10, 'setting' : 1},
        'standard_uncertainty' : {'a' : 1, 'b' : 2, 'c' : 1, 'fixed' : 0, 'setting' : np.nan},
        'distribution' : {'a' : 'normal', 'b' : 'normal', 'c' : 'normal', 'fixed' : 'normal', 'setting' : 'none'},
        }
    function = lambda x : {'y' : sum(x.values())}
    with pytest.raises(ValueError, match=message):
        uncertainty_functions.calculate_uncertainty(indata, function, **correlation)
    with pytest.raises(ValueError, match=message):
        uncertainty_functions.monte_carlo_simulation(indata, function, 10, **correlation)


def test_correlation_with_input_without_uncertainty_has_no_effect():
    indata = {'mean' : {'a' : 10, 'b' : 10}, 'standard_uncertainty' : {'a' : 1, 'b' : np.nan}}
    conventional, _ = _both_methods(indata, lambda x : {'y' : x['a'] + x['b']}, n=10, correlation={('a', 'b') : 0.5})
    assert np.isclose(conventional['y'], 1)


@pytest.mark.parametrize('settings, message', [
    ({'distribution' : {'a' : 'normal', 'b' : 'uniform'}, 'min' : {'b' : 5}, 'max' : {'b' : 15}}, "must have distribution 'normal'"),
    ({'min' : {'a' : 6}}, 'less than 5 standard uncertainties'),
    ])
def test_monte_carlo_with_correlated_inputs_requires_normal_distribution(settings, message):
    indata = {'mean' : {'a' : 10, 'b' : 10}, 'standard_uncertainty' : {'a' : 1, 'b' : 10/np.sqrt(12)}, **settings}
    with pytest.raises(ValueError, match=message):
        uncertainty_functions.monte_carlo_simulation(indata, lambda x : {'y' : x['a'] + x['b']}, 10, correlation={('a', 'b') : 0.5})


def test_correlation_does_not_change_samples_of_other_monte_carlo_simulations():
    indata = {'mean' : {'a' : 10, 'b' : 10}, 'standard_uncertainty' : {'a' : 1, 'b' : 2}}
    samples = []
    for correlation in (None, {}, {('a', 'b') : 0}):
        np.random.seed(1)
        samples.append(uncertainty_functions.monte_carlo_simulation(indata, dict, 5, correlation=correlation))
    np.random.seed(1)
    expected = pd.DataFrame({'a' : np.random.normal(10, 1, 5), 'b' : np.random.normal(10, 2, 5)})
    for sample in samples:
        pd.testing.assert_frame_equal(sample, expected)


# %% Functions that modify their input, and outputs that are not Python floats

def test_function_that_modifies_its_input():
    def double(x):
        return {'y': 2*x.pop('x')}

    indata = {'mean': {'x': 100.0}, 'standard_uncertainty': {'x': 1.0}}
    assert uncertainty_functions.calculate_uncertainty(indata, double)['u']['y'] == pytest.approx(2.0)


@pytest.mark.parametrize('function', [
    lambda x: {'y': np.float16(x['x'])},
    lambda x: {'y': np.uint8(200 - x['x'])},
])
def test_numpy_output_types(function):
    indata = {'mean': {'x': 100.0}, 'standard_uncertainty': {'x': 1.0}}
    assert uncertainty_functions.calculate_uncertainty(indata, function)['u']['y'] == pytest.approx(1.0)


@pytest.mark.parametrize('missing', [None, pd.NA])
def test_missing_output_does_not_affect_other_outputs(missing):
    indata = {'mean': {'x': 3.0}, 'standard_uncertainty': {'x': 1.0}}
    res = uncertainty_functions.calculate_uncertainty(indata, lambda x: {'a': missing, 'b': x['x']})
    assert np.isnan(res['u']['a'])
    assert res['u']['b'] == pytest.approx(1.0)


def test_uniform_distribution_with_equal_limits_is_held_fixed():
    indata = {'mean': {'x': 5.0}, 'standard_uncertainty': {}, 'distribution': {'x': 'uniform'}, 'min': {'x': 5.0}, 'max': {'x': 5.0}}
    assert uncertainty_functions.calculate_uncertainty(indata, dict)['u']['x'] == 0
    assert (uncertainty_functions.monte_carlo_simulation(indata, dict, 5)['x'] == 5.0).all()


# %% Full correlation

def test_small_independent_uncertainty_remains_when_correlated_inputs_cancel():
    indata = {'mean': {'a': 0.0, 'b': 0.0, 'c': 0.0}, 'standard_uncertainty': {'a': 1.0, 'b': 1.0, 'c': 1e-7}}
    with pytest.warns(UserWarning, match='nearly cancel'):
        res = uncertainty_functions.calculate_uncertainty(
            indata, lambda x: {'y': x['a'] - x['b'] + x['c']}, correlation={('a', 'b'): 1})
    assert res['u']['y'] == pytest.approx(1e-7, rel=1e-6)
    assert res['contribution']['y']['c'] == pytest.approx(100)


def test_monte_carlo_with_full_correlation_has_no_independent_noise():
    names = [f'x{i}' for i in range(10)]
    indata = {'mean': dict.fromkeys(names, 0.0), 'standard_uncertainty': dict.fromkeys(names, 1.0)}
    np.random.seed(123)
    res = uncertainty_functions.monte_carlo_simulation(
        indata, lambda x: {'y': x['x0'] - x['x1']}, 200, correlation=dict.fromkeys(itertools.combinations(names, 2), 1.0))
    assert res['y'].abs().max() < 1e-13


def test_correlation_close_to_one_is_not_full_correlation():
    indata = {'mean': {'a': 0.0, 'b': 0.0}, 'standard_uncertainty': {'a': 1.0, 'b': 1.0}}
    with pytest.warns(UserWarning, match='nearly cancel'):
        res = uncertainty_functions.calculate_uncertainty(
            indata, lambda x: {'y': x['a'] - x['b']}, correlation={('a', 'b'): 1 - 5e-13})
    assert res['u']['y'] == pytest.approx(1e-6, rel=1e-3)


# %% Inputs that are numpy numbers

def test_low_precision_input():
    indata = {'mean': {'x': np.float32(100.0525)}, 'standard_uncertainty': {'x': 0.01}}
    res = uncertainty_functions.calculate_uncertainty(indata, lambda x: {'y': x['x'] + 1e6})
    assert res['u']['y'] == pytest.approx(0.01, rel=1e-4)


def test_numpy_input_is_still_a_numpy_number_when_it_is_perturbed():
    indata = {'mean': {'x': np.float64(2.0)}, 'standard_uncertainty': {'x': 0.01}}
    types = []
    uncertainty_functions.calculate_uncertainty(indata, lambda x: types.append(type(x['x'])) or {'y': x['x']})
    assert types == [np.float64, np.float64]


#%% Functions that reuse their output, and input that can be a mistake
def _one_input(mean=10, **entries):
    return {'mean' : {'x' : mean}, **{key : {'x' : value} for key, value in entries.items()}}


@pytest.mark.parametrize('as_array', [False, True])
def test_function_that_returns_the_same_object_in_every_call(as_array):
    output = {'y' : np.zeros(1) if as_array else 0.0}

    def function(x):
        if as_array:
            output['y'][0] = x['x']
        else:
            output['y'] = x['x']
        return output

    indata = _one_input(standard_uncertainty=1)
    results = uncertainty_functions.calculate_uncertainty(indata, function)
    assert np.allclose([np.asarray(results[key]['y'], dtype=float).item() for key in ('value', 'u', 'U_perc')], [10, 1, 20])

    np.random.seed(1)
    draws = uncertainty_functions.monte_carlo_simulation(indata, function, 1000)
    assert np.isclose(np.std([np.asarray(value).item() for value in draws['y']]), 1, rtol=0.1)


@pytest.mark.parametrize('calculate', [
    uncertainty_functions.calculate_uncertainty,
    lambda indata, function : uncertainty_functions.monte_carlo_simulation(indata, function, 3),
    ])
def test_warning_for_input_that_can_be_a_mistake(calculate):
    function = lambda x : {'y' : x['x']}

    indata = _one_input(standard_uncertainty=0.5)
    indata['standard_uncertainty_percent'] = {'X' : 20}
    indata['distribution'] = {'Y' : 'none'}
    indata['min'] = {'Z' : None}
    with pytest.warns(UserWarning, match="not in 'mean': 'X' in 'standard_uncertainty_percent', 'Y' in 'distribution'.$"):
        calculate(indata, function)

    with pytest.warns(UserWarning, match='mean of 0 and an uncertainty only in %.*: x'):
        calculate(_one_input(mean=0, standard_uncertainty_percent=20), function)

    with warnings.catch_warnings():
        warnings.simplefilter('error')
        calculate(_one_input(mean=0, standard_uncertainty_percent=20, standard_uncertainty=0), function)
        calculate(_one_input(mean=0, standard_uncertainty_percent=20, distribution='none'), function)
        calculate(_one_input(mean=0, standard_uncertainty_percent=0), function)


def test_misspelled_name_is_shown_when_the_uncertainty_is_missing():
    indata = {'mean' : {'x' : 10}, 'standard_uncertainty' : {'X' : 1}}
    with pytest.raises(KeyError, match="for: x.*'X' in 'standard_uncertainty'"):
        uncertainty_functions.calculate_uncertainty(indata, lambda x : {'y' : x['x']})


def test_monte_carlo_limits_that_cannot_be_met():
    with pytest.warns(UserWarning, match="Too few samples of 'x'.*min 20"):
        draws = uncertainty_functions.monte_carlo_simulation(
            _one_input(standard_uncertainty=0.5, min=20), lambda x : {'y' : x['x']}, 3)
    assert draws['y'].isna().all()


def test_function_that_does_not_return_a_dictionary():
    indata = _one_input(standard_uncertainty=1)
    with pytest.raises(TypeError, match='must return a dictionary.*not int'):
        uncertainty_functions.calculate_uncertainty(indata, lambda x : x['x'])
    assert uncertainty_functions.monte_carlo_simulation(indata, lambda x : x['x'], 3).shape == (3, 1)


def test_sensitivity_of_setting_with_blank_distribution():
    def function(x):
        if x['setting'] not in (0, 1):
            raise ValueError('The setting must be 0 or 1')
        return {'y' : 2*x['x']}

    indata = {
        'mean' : {'x' : 10, 'setting' : 1},
        'standard_uncertainty' : {'x' : 1, 'setting' : np.nan},
        'distribution' : {'x' : 'normal', 'setting' : np.nan},
        }
    results = uncertainty_functions.calculate_sensitivity_coefficients(indata, function)['absolute_sensitivity_coefficients']
    assert np.isclose(results['x']['y'], 2)
    assert results['setting']['y'] == 0
