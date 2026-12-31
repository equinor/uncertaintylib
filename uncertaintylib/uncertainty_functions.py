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


import copy
import warnings

import pandas as pd
import numpy as np
import scipy.stats

from collections.abc import Mapping
from typing import Any, Callable, Dict, NamedTuple, Optional, Tuple

#%% Uncertainty functions
def calculate_uncertainty(
    indata: dict,
    function: Callable[[dict], dict],
    *,
    covariance: Optional[Mapping[Tuple[str, str], float]] = None,
    correlation: Optional[Mapping[Tuple[str, str], float]] = None,
    step_percent: Optional[float] = None
) -> dict:
    """
    Analyze the uncertainty of output parameters for a given function and input data.
    The method used is the method described in chapter 5 "Determining combined standard uncertainty" in
    "JCGM 100:2008 Evaluation of measurement data — Guide to the expression of uncertainty in measurement" (GUM).
    For uncorrelated input quantities the equation in use is equation (10) in chapter 5.1.2. If 'covariance' or 'correlation'
    is given, it is equation (13) in chapter 5.2.2, or its equivalent (16) for correlation coefficients.

    Handling of standard uncertainty:
        Both 'standard_uncertainty' and 'standard_uncertainty_percent' can be given. If only one is given, it will use that one. 
        However, If both are given, the code will use the largest of the two (in absolute values). 

        An input with a blank (None or nan) standard uncertainty is held fixed at its mean and does not contribute, with one
        exception: if its distribution is 'uniform' and 'min' and 'max' are given, the standard uncertainty is
        (max - min)/sqrt(12) (GUM 4.3.7).

    Parameters
    ----------
    indata : dict
        A dictionary that holds the following keys. At least one of 'standard_uncertainty' and 'standard_uncertainty_percent' is required:
            'mean' : dict
                A dictionary that holds the mean values for each input parameter.
            'standard_uncertainty' : dict
                A dictionary that holds the standard uncertainty values for each input parameter, in the same unit as the mean.
            'standard_uncertainty_percent': dict
                A dictionary that holds the percentage standard uncertainty for each input parameter.
            'distribution' : dict, optional
                A dictionary that holds the distribution of each input parameter. Parameters set to 'none' are held fixed. A blank
                entry means 'normal' if the parameter has a standard uncertainty; otherwise the parameter is held fixed.
            'min', 'max' : dict, optional
                Limits for each input parameter. Used here only for the standard uncertainty of 'uniform' inputs (see above).
    function : callable
        A function that takes an input dictionary and returns a dictionary of output parameters.
    covariance : dict, optional
        Covariances between input parameters, given only for the pairs that are correlated, for example {('m1', 'm2'): 506.25}.
        The unit is the unit of the first input multiplied by the unit of the second. Default is no covariance.
        Give each pair once; the order of the names in the pair does not matter.
    correlation : dict, optional
        Correlation coefficients (from -1 to 1) between input parameters, given only for the pairs that are correlated, for
        example {('m1', 'm2'): 0.81}. This is an alternative to 'covariance'; only one of them can be given.
        The two are related by covariance = correlation * u1 * u2 (GUM equation (14)).
    step_percent : float, optional
        Fixed perturbation of each input, in % of its mean. By default the perturbation follows the standard uncertainty of
        the input; see calculate_sensitivity_coefficients.

    Returns
    -------
    dict
        A dictionary with the following keys and values:
            'value' : dict
                A dictionary with the value of each output parameter, calculated from the mean values.
            'variance' : dict
                A dictionary of nested dictionaries that holds the variance caused by each input parameter alone, for each output parameter.
            'contribution' : dict
                A dictionary of nested dictionaries that contains the percentage contribution of each input variable to the variance of each
                output variable. The contributions sum to 100 %. With correlated inputs, the covariance term of a pair is divided equally
                between the two inputs, and a contribution can be negative or above 100 %. This division is a convention; it is not
                defined by GUM.
            'u' : dict
                A dictionary of the Combined Standard Uncertainty (u) for each output parameter.
            'U' : dict
                A dictionary of the Expanded Uncertainty (U, k=2) for each output parameter.
            'U_perc' : dict
                A dictionary of the Relative Expanded Uncertainty (U, k=2) for each output parameter, in %.

    Notes
    -----
    k=2 corresponds to a level of confidence of approximately 95 % when the output is approximately normally distributed and its
    standard uncertainty is well determined (GUM 6.3.3).

    'u', 'U', 'U_perc' and 'contribution' are nan for an output that is not a finite number at the mean values, and for an output
    where a sensitivity coefficient cannot be calculated because the function does not return a finite number for perturbed inputs.
    The latter also gives a warning.
    """

    inputs = _resolve_inputs(indata)
    _require_uncertainties(indata, inputs)
    _warn_about_inputs(indata, inputs)
    correlations = _resolve_correlations(covariance, correlation, inputs)

    #Inputs that do not contribute to the uncertainty are not perturbed
    active_inputs = [name for name, item in inputs.items() if item.is_active]
    sensitivity_results = _perturb_inputs(
        mean=indata['mean'],
        inputs=inputs,
        names=active_inputs,
        function=function,
        step_percent=step_percent,
        )
    abs_sensitivity_coefficients = sensitivity_results['absolute_sensitivity_coefficients']
    baseline_results = sensitivity_results['baseline_results']
    
    #Nested dictionary of variance for each input parameter for each output parameter
    variance = {}
    
    #Dictionary of Combined Standard Uncertainty (u) for each output parameter
    u = {}
    
    #Dictionary of Expanded Uncertainty (U,k=2) for each output parameter
    U = {}
    
    #Dictionary of Relative Expanded Uncertainty (U, k=2) for each output parameter, in %
    U_perc = {}
    
    #Dictionary containing the percentage contribution of each input variable to the uncertainty in an output variable
    #The contribution is calculated as the % in variance
    contribution = {}
    
    #With correlated inputs, the variance is calculated as a sum of squares of independent components. This is the same as the sum over
    #pairs in GUM equation (16), but without subtraction of nearly equal numbers
    correlated_names = _names_in_pairs(correlations)
    factor = _correlation_factor(correlations)
    nearly_cancelled_outputs = []

    for output in baseline_results:
        #Effect of one standard uncertainty in each input on the output, with sign. Zero for inputs that are held fixed
        effect = {name : 0.0 for name in inputs}
        for name in active_inputs:
            effect[name] = abs_sensitivity_coefficients[name][output]*inputs[name].u

        output_variance = {name : value*value for name, value in effect.items()}

        #Share of the total variance: the variance of the input alone, and half of each covariance term it is part of
        share = dict(output_variance)
        if correlations:
            correlated_effects = np.array([effect[name] for name in correlated_names])
            components = correlated_effects @ factor
            #Components that cancel within rounding error are zero
            rounding_error = 4*len(correlated_names)*np.finfo(float).eps*(np.abs(correlated_effects) @ np.abs(factor))
            components[np.abs(components) <= rounding_error] = 0.0
            share.update(zip(correlated_names, (correlated_effects*(factor @ components)).tolist()))

        total_variance = sum(share.values())
        if correlations and total_variance < 0.05**2*sum(output_variance.values()):
            nearly_cancelled_outputs.append(output)

        value = _output_number(baseline_results[output])
        if not np.isfinite(value):
            total_variance = np.nan
            output_variance.update({name : np.nan for name in active_inputs})

        variance[output] = output_variance
        #Calculate Combined Standard Uncertainty
        u[output] = np.sqrt(total_variance)
        #Calculate Expanded Uncertainty (U,k=2)
        U[output] = u[output]*2
        #Calculate Relative Expanded Uncertainty (U, k=2)
        if np.isnan(value) or value==0.0:
            U_perc[output] = np.nan
        else:
            U_perc[output] = 100*U[output]/abs(value)
        #Calculate uncertainty contribution using the sigma-normalized derivatives (eq 1.12 in Saltelli, A., et al. (2008). Global sensitivity analysis: the primer, John Wiley & Sons.)
        #The contribution is not defined if the total variance is zero, for example if all sensitivity coefficients are 0
        if total_variance==0 or np.isnan(total_variance):
            contribution[output] = {name : np.nan for name in inputs}
        else:    
            contribution[output] = {name : 100*share[name]/total_variance for name in inputs}

    if nearly_cancelled_outputs:
        warnings.warn(
            'The correlated inputs nearly cancel each other in: ' + _listing(nearly_cancelled_outputs) + '. The combined standard '
            'uncertainty is less than 5 % of what it is without correlation, and can be dominated by errors in the numerical '
            'differentiation. Check it with monte_carlo_simulation, using the same covariance or correlation.',
            stacklevel=2)

    return {'value' : baseline_results,
            'variance' : variance, 
            'contribution' : contribution, 
            'u' : u, 
            'U' : U, 
            'U_perc' : U_perc}



def calculate_sensitivity_coefficients(
    indata: dict,
    function: Callable[[dict], dict],
    *,
    step_percent: Optional[float] = None
) -> dict:
    """
    Calculate the absolute and relative sensitivity coefficients for input parameters to a given function.
    
    If an input parameter is set to distribution = 'none', the sensitivity coefficients will be 0 for this variable. 
    This will for example be the case for settings used as input to the function, where values can be 0,1,2 etc. 

    The derivatives are one-sided: one input at a time is perturbed, and the change in the outputs is divided by the perturbation.
    The perturbation is one standard uncertainty, limited to the range from 0.01 % to 1 % of the mean. If 1 % of the standard
    uncertainty is more than 1 % of the mean (a mean at or near zero), the perturbation is 1 % of the standard uncertainty.
    An input without a standard uncertainty is perturbed by 1 % of its mean (0.0001 if the mean is zero).
    
    Parameters
    ----------
    indata : dict
        A dictionary containing the input parameters, standard uncertainties, distribution, minimum and maximum values.
        The dictionary must have the key 'mean'. The other keys are optional:

        - 'mean' : dict
          A dictionary that holds the mean values for each input parameter.
        - 'standard_uncertainty' : dict
          A dictionary that holds the standard uncertainty values for each input parameter. Used to select the perturbation.
        - 'standard_uncertainty_percent': dict
          A dictionary that holds the percentage standard uncertainty for each input parameter. Used to select the perturbation.
        - 'distribution' : dict, optional 
          A dictionary that holds the distribution used for each parameter. A blank entry for a parameter without a standard
          uncertainty has the same effect as 'none'. Other values have no effect here.
        - 'min': dict, optional
          A dictionary that holds the minimum values for each input parameter. Not specified if missing.
        - 'max': dict, optional
          A dictionary that holds the maximum values for each input parameter. Not specified if missing.
    function : callable
        A function that takes an input dictionary and returns a dictionary of output parameters.
    step_percent : float, optional
        Fixed perturbation of each input, in % of its mean (0.0001 if the mean is zero). It replaces the default perturbation.
        Use for example step_percent=1 for functions with a coarse numerical resolution, such as rounded outputs or iterative
        solvers with a relative tolerance of about 1e-5 or coarser.

    Returns
    -------
    dict
        A dictionary containing three keys:

        - 'absolute_sensitivity_coefficients': dict
          A dictionary of absolute sensitivity coefficients for each input parameter (key) with respect to each output parameter (sub-key).
        - 'relative_sensitivity_coefficients': dict
          A dictionary of relative sensitivity coefficients (percentage change in output / percentage change in input) for each input parameter (key) with respect to each output parameter (sub-key).
        - 'baseline_results': dict
          A dictionary of output values for the original inputs (given by the 'mean' input dictionary)

    Notes
    -----
    If an output is a finite number at the mean values but not for the perturbed input, the function is evaluated once more with the
    perturbation in the opposite direction. If that does not give a finite number either, or the function raises an exception in
    that extra evaluation, the sensitivity coefficient is nan. A warning lists the outputs.

    Give a small difference between two large values (for example a differential pressure) as an input of its own, rather than
    letting the function subtract the two values. The derivative is then more accurate.
    """

    inputs = _resolve_inputs(indata)
    distributions = indata.get('distribution', {})

    def is_held_fixed(name, item):
        has_blank_distribution = name in distributions and not item.has_named_distribution
        return item.distribution == 'none' or (has_blank_distribution and not item.u > 0)

    return _perturb_inputs(
        mean=indata['mean'],
        inputs=inputs,
        names=[name for name, item in inputs.items() if not is_held_fixed(name, item)],
        function=function,
        step_percent=step_percent,
        )



def monte_carlo_simulation(
    mc_input: dict,
    function: Callable[[dict], dict],
    n: int,
    *,
    covariance: Optional[Mapping[Tuple[str, str], float]] = None,
    correlation: Optional[Mapping[Tuple[str, str], float]] = None
) -> pd.DataFrame:
    """
    Runs a Monte Carlo simulation for the given input arguments and the provided function and returns the evaluation of the function 
    with Monte Carlo data as a pandas DataFrame.

    Handling of standard uncertainty:
        The input standard uncertainty is used as standard deviation when generating distributions of the input parameters used in the monte carlo. 
        Both 'standard_uncertainty' and 'standard_uncertainty_percent' can be given. If only one is given, it will use that one. 
        However, If both are given, the code will use the largest of the two (in absolute values). 

        An input with a blank (None or nan) standard uncertainty is held fixed at its mean, unless its distribution is 'uniform'
        and 'min' and 'max' are given.

    Parameters
    ----------
    mc_input : dict
        A nested dictionary containing the following sub-dictionaries. At least one of 'standard_uncertainty' and 'standard_uncertainty_percent' is required:
            'mean' : dict
                A dictionary with input parameter names as keys and mean values as values.
            'standard_uncertainty' : dict
                A dictionary with input parameter names as keys and standard uncertainty values as values. 
            'standard_uncertainty_percent' : dict
                A dictionary with input parameter names as keys and percentages of the standard uncertainty as values. 
            'distribution' : dict, optional
                A dictionary with input parameter names as keys and distribution types ('normal', 'uniform', or 'none') as values. Default is 'normal'.
                    - 'normal': Generates random samples using a normal distribution with input parameter mean and standard uncertainty value.
                    - 'uniform': Generates random samples using a uniform distribution with input parameter minimum and maximum values.
                      The mean and the standard uncertainty are not used, except that a standard uncertainty of 0 holds the parameter fixed at its mean.
                    - 'none': Generates a fixed value with input parameter mean.
                    - blank (None, nan or ''): 'normal' if the parameter has a standard uncertainty, otherwise 'none'.
            'min' : dict, optional
                A dictionary with input parameter names as keys and minimum values for each parameter as values, in the same unit as 'mean'. 
                A value of None or nan means no minimum limit. If not present in 'mc_input', the distribution will not be truncated at a minimum value.
            'max' : dict, optional
                A dictionary with input parameter names as keys and maximum values for each parameter as values, in the same unit as 'mean'. 
                A value of None or nan means no maximum limit. If not present in 'mc_input', the distribution will not be truncated at a maximum value.
    function : callable
        The function to be evaluated
    n : int
        The number of Monte Carlo perturbations to run
    covariance : dict, optional
        Covariances between input parameters, given only for the pairs that are correlated, for example {('m1', 'm2'): 506.25}.
        See calculate_uncertainty. The correlated inputs are sampled from a joint normal distribution, so their distribution must
        be 'normal', and any 'min' and 'max' for them must be at least 5 standard uncertainties from the mean.
    correlation : dict, optional
        Correlation coefficients (from -1 to 1) between input parameters, for example {('m1', 'm2'): 0.81}. This is an alternative
        to 'covariance'; only one of them can be given.

    Returns
    -------
    pd.DataFrame
        A DataFrame of the function evaluations with Monte Carlo data generated from the provided parameters

    Raises
    ------
    ValueError
        If a parameter that is to be sampled has an unknown distribution, or is 'uniform' without valid 'min' and 'max' values.
        If 'covariance' or 'correlation' is not valid.

    """

    inputs = _resolve_inputs(mc_input)
    _require_uncertainties(mc_input, inputs)
    _warn_about_inputs(mc_input, inputs)
    correlations = _resolve_correlations(covariance, correlation, inputs)
    
    # Generate all input data first
    random_input_data = _generate_correlated_normal_distributions(inputs, correlations, n) if correlations else {}
    for input_var, item in inputs.items():
        if input_var in random_input_data:
            continue

        if item.distribution == 'none' or not item.u > 0 or (item.distribution == 'normal' and np.isnan(item.mean)):
            # Held fixed: use the mean value directly (no need to generate a sample)
            random_input_data[input_var] = np.full(n, mc_input['mean'][input_var])
        elif item.distribution == 'normal':
            random_input_data[input_var] = generate_normal_distribution(
                item.mean, 
                item.u, 
                n, 
                lower_boundary=item.lower, 
                upper_boundary=item.upper
                )
            if n > 0 and np.all(np.isnan(random_input_data[input_var])):
                warnings.warn(
                    f"Too few samples of '{input_var}' are within its limits, so all its samples are nan. Check 'min' and 'max' "
                    f"against the mean and the standard uncertainty (mean {item.mean:g}, standard uncertainty {item.u:g}, "
                    f"min {item.lower:g}, max {item.upper:g}).",
                    stacklevel=2)
        elif item.distribution == 'uniform':
            if not item.has_uniform_limits:
                raise ValueError(
                    f"The distribution of '{input_var}' is 'uniform', which requires finite 'min' and 'max' values with min <= max.")
            random_input_data[input_var] = np.random.uniform(low=item.lower, high=item.upper, size=n)
        else:
            raise ValueError(
                f"Unknown distribution '{item.distribution}' for '{input_var}'. Use 'normal', 'uniform' or 'none'.")

    # Loop through all input data and evaluate function
    output_dicts = []
    for i in range(n):
        random_input_dict = {input_var: random_input_data[input_var][i] for input_var in mc_input['mean']}
        output = function(random_input_dict)
        output_dicts.append(_copy_output(output) if isinstance(output, Mapping) else output)

    # Combine output dictionaries into a single dataframe
    output_df = pd.DataFrame(output_dicts)
    return output_df



def combined_standard_uncertainty(u_xi: Dict[str, float], ci: Optional[Dict[str, float]] = None) -> float:
    """
    Calculates the combined standard uncertainty from a dictionary of input uncertainties `u_xi` and a dictionary 
    of sensitivity coefficients `ci`. Both the uncertainties and the sensitivity coefficients can be given either 
    as relative (%) values or absolute values. If relative values are given, the result will also be a relative 
    uncertainty, while if absolute values are used, the uncertainty will also be absolute. The function assumes that 
    all input uncertainties and sensitivity coefficients are given as single standard uncertainties (k=1).
    
    If sensitivity coefficients are not given, sensitivity coefficients of 1 will be used. 
    
    Parameters
    ----------
    u_xi : dict
        Dictionary of input uncertainties, with keys corresponding to variable names and values corresponding
        to the uncertainty values.
    ci : dict, optional
        Dictionary of sensitivity coefficients, with keys corresponding to variable names and values corresponding 
        to the sensitivity coefficient values. Default is None, in which case a sensitivity value of 1.0 is assumed 
        for all input variables.
    
    Returns
    -------
    float
        The combined standard uncertainty, calculated as the square root of the sum of the squares of the 
        product of each input uncertainty with its corresponding sensitivity coefficient.
    
    """
    
    # if 'ci' is not provided, assume it's a dictionary with all values set to 1.0
    if ci is None:
        ci = {key: 1.0 for key in u_xi}
    
    # get the values from the dictionaries and make sure they're in the same order
    values_xi = [u_xi[k] for k in ci.keys()]
    values_ci = [ci[k] for k in ci.keys()]
    
    # convert the values to numpy arrays
    xi = np.array(values_xi)
    c = np.array(values_ci)
    
    # calculate the combined standard uncertainty
    U = np.sqrt(np.sum(c**2 * xi**2))
    
    return U



#%% Helping functions - used by the uncertainty functions
class _Input(NamedTuple):
    """One input parameter, as used by both the conventional and the Monte Carlo calculation."""
    mean: float                  # nan if the mean is missing or not a number
    u: float                     # standard uncertainty in the unit of the mean; nan if it is missing
    distribution: str            # lower case; 'normal' if it is blank or not given
    has_named_distribution: bool # False if the distribution is blank or not given
    has_uncertainty_entry: bool  # False if the parameter is not listed in any of the uncertainty dictionaries
    lower: float                 # -inf if there is no minimum limit
    upper: float                 # inf if there is no maximum limit

    @property
    def is_active(self) -> bool:
        """True if the input contributes to the uncertainty."""
        return self.distribution != 'none' and self.u > 0 and bool(np.isfinite(self.mean))

    @property
    def has_uniform_limits(self) -> bool:
        return bool(np.isfinite(self.lower) and np.isfinite(self.upper) and self.lower <= self.upper)


def _is_blank(value: Any) -> bool:
    """True for None, nan and blank strings, which is what an empty cell in an input table can become."""
    if isinstance(value, str):
        return value.strip() == ''
    return bool(np.isscalar(value) and pd.isna(value)) or value is None or value is pd.NA


def _number(value: Any) -> float:
    return np.nan if _is_blank(value) else float(value)


def _output_number(value: Any) -> Any:
    """
    An output of the function as a Python number; nan if it is missing. The low precision types in numpy (float16, float32), and the
    unsigned integers, would otherwise give wrong differences between two outputs.
    """
    if value is None or value is pd.NA:
        return np.nan
    return value.item() if isinstance(value, np.generic) else value


def _copy_output(output: Mapping) -> dict:
    """Copy of the outputs, since the function can fill and return the same dictionary, or the same arrays, in every call."""
    return {key : value.copy() if isinstance(value, np.ndarray) else value for key, value in output.items()}


def _checked_output(output: Any) -> dict:
    if not isinstance(output, Mapping):
        raise TypeError(f'The function must return a dictionary with output names and values, not {type(output).__name__}.')
    return _copy_output(output)


def _is_text_or_object(value: Any) -> bool:
    """True for settings that are not numbers, for example the name of an equation of state."""
    if _is_blank(value):
        return False
    try:
        float(value)
    except (TypeError, ValueError):
        return True
    return isinstance(value, str)


def _listing(names: Any, limit: int = 10) -> str:
    names = [str(name) for name in names]
    if len(names) > limit:
        return ', '.join(names[:limit]) + f' and {len(names) - limit} more'
    return ', '.join(names)


def _largest_standard_uncertainty(indata: dict, name: str) -> float:
    """Largest of the absolute and the percentage-based standard uncertainty, in the unit of the mean; nan if both are missing."""
    std = abs(_number(indata.get('standard_uncertainty', {}).get(name)))
    percent = _number(indata.get('standard_uncertainty_percent', {}).get(name))
    if np.isnan(percent):
        return std
    return float(np.fmax(std, abs(percent*_number(indata['mean'][name])/100)))


def _resolve_inputs(indata: dict) -> Dict[str, _Input]:
    """Interpret the input dictionaries. The dictionaries are not modified."""
    inputs = {}
    for name, mean in indata['mean'].items():
        distribution = indata.get('distribution', {}).get(name)
        has_named_distribution = not _is_blank(distribution)
        distribution = str(distribution).strip().lower() if has_named_distribution else 'normal'

        if distribution == 'none':
            u = np.nan
            mean = np.nan if _is_text_or_object(mean) else _number(mean)
        elif _is_text_or_object(mean):
            if any(_number(indata.get(key, {}).get(name)) > 0 for key in ('standard_uncertainty', 'standard_uncertainty_percent')):
                raise TypeError(f"The mean of '{name}' is {mean!r}, which is not a number, so it cannot have a standard uncertainty.")
            u, mean = 0.0, np.nan
        else:
            u, mean = _largest_standard_uncertainty(indata, name), _number(mean)

        lower = _number(indata.get('min', {}).get(name))
        upper = _number(indata.get('max', {}).get(name))
        item = _Input(
            mean=mean,
            u=u,
            distribution=distribution,
            has_named_distribution=has_named_distribution,
            has_uncertainty_entry=any(name in indata.get(key, {}) for key in ('standard_uncertainty', 'standard_uncertainty_percent')),
            lower=-np.inf if np.isnan(lower) else lower,
            upper=np.inf if np.isnan(upper) else upper,
            )
        if distribution == 'uniform' and np.isnan(u) and item.has_uniform_limits:
            item = item._replace(u=(item.upper - item.lower)/np.sqrt(12)) #GUM 4.3.7
        inputs[name] = item
    return inputs


def _entries_without_input(indata: dict, inputs: Dict[str, _Input]) -> list:
    """Entries that are not blank, for names that are not in 'mean'. The name can be misspelled."""
    return [f"'{name}' in '{key}'"
            for key in ('standard_uncertainty', 'standard_uncertainty_percent', 'distribution', 'min', 'max')
            for name, value in indata.get(key, {}).items()
            if name not in inputs and not _is_blank(value)]


def _require_uncertainties(indata: dict, inputs: Dict[str, _Input]) -> None:
    """Raise KeyError for inputs that are not listed in any of the uncertainty dictionaries, since the name can be misspelled."""
    missing = [name for name, item in inputs.items()
               if not item.has_uncertainty_entry and item.distribution != 'none'
               and not (item.distribution == 'uniform' and item.has_uniform_limits)]
    if missing:
        unknown = _entries_without_input(indata, inputs)
        raise KeyError(
            "No entry in 'standard_uncertainty' or 'standard_uncertainty_percent' for: " + _listing(missing)
            + ". Use nan for inputs without uncertainty."
            + (" These entries are not in 'mean': " + _listing(unknown) + '.' if unknown else ''))


def _warn_about_inputs(indata: dict, inputs: Dict[str, _Input]) -> None:
    unknown = _entries_without_input(indata, inputs)
    if unknown:
        warnings.warn("These entries are ignored, because the names are not in 'mean': " + _listing(unknown) + '.', stacklevel=3)

    absolute, percent = (indata.get(key, {}) for key in ('standard_uncertainty', 'standard_uncertainty_percent'))
    percent_of_zero = [name for name, item in inputs.items()
                       if item.mean == 0 and item.distribution != 'none' and _is_blank(absolute.get(name))
                       and abs(_number(percent.get(name))) > 0]
    if percent_of_zero:
        warnings.warn(
            'These inputs have a mean of 0 and an uncertainty only in %, so their uncertainty is 0: ' + _listing(percent_of_zero)
            + ". Give a 'standard_uncertainty', which can be 0 if that is intended.",
            stacklevel=3)

    without_u = [name for name, item in inputs.items()
                 if item.has_named_distribution and item.distribution != 'none' and np.isnan(item.u) and not np.isnan(item.mean)]
    if without_u:
        warnings.warn(
            'These inputs have a distribution but no standard uncertainty, and are held fixed: ' + _listing(without_u) + '.',
            stacklevel=3)

    inconsistent = []
    for name, item in inputs.items():
        if item.distribution == 'uniform' and item.u > 0 and item.has_uniform_limits:
            width = item.upper - item.lower
            if abs(item.u - width/np.sqrt(12)) > 0.01*item.u or abs(item.mean - (item.lower + item.upper)/2) > 0.01*width:
                inconsistent.append(name)
    if inconsistent:
        warnings.warn(
            'These uniform inputs have a mean that is not midway between min and max, or a standard uncertainty that is not '
            '(max - min)/sqrt(12): ' + _listing(inconsistent) + '. calculate_uncertainty uses the mean and the standard '
            'uncertainty, while monte_carlo_simulation uses min and max.',
            stacklevel=3)


def _perturbation(mean: float, u: float, step_percent: Optional[float]) -> float:
    """Perturbation of an input used to calculate sensitivity coefficients; see calculate_sensitivity_coefficients."""
    if step_percent is None and np.isfinite(u) and u > 0:
        size = min(max(u, 1e-4*abs(mean)), max(1e-2*abs(mean), u/100))
        return -size if mean < 0 else size
    if mean == 0:
        return 0.0001
    return mean*(1 + (1 if step_percent is None else step_percent)/100) - mean


def _perturb_inputs(
    mean: dict,
    inputs: Dict[str, _Input],
    names: list,
    function: Callable[[dict], dict],
    step_percent: Optional[float]
) -> dict:
    """
    Calculate the sensitivity coefficients of the inputs in 'names'. They are 0 for the other inputs.
    Returns the same dictionary as calculate_sensitivity_coefficients.
    """
    if step_percent is not None and not (np.isfinite(step_percent) and step_percent > 0):
        raise ValueError(f'step_percent must be a positive number, not {step_percent}.')

    # Low precision inputs would give the function a lower precision at the mean values than for the perturbed inputs
    mean = {name : np.float64(value) if isinstance(value, (np.float16, np.float32)) else value for name, value in mean.items()}

    # The function gets a copy of the input dictionary, in case it modifies it
    original_output = _checked_output(function(copy.deepcopy(mean)))
    original_values = {key : _output_number(value) for key, value in original_output.items()}

    abs_sensitivity_coefficients = {name : {key : 0.0 for key in original_output} for name in inputs}
    rel_sensitivity_coefficients = {name : {key : 0.0 for key in original_output} for name in inputs}
    retried = []    # (output, input) where the perturbation was reversed
    unresolved = [] # (output, input) without a sensitivity coefficient

    def evaluate(name, step):
        perturbed_input = copy.deepcopy(mean)
        # A numpy number stays a numpy number, since for example division by zero is handled differently by Python numbers
        number_type = np.float64 if isinstance(mean[name], np.number) else float
        perturbed_input[name] = number_type(inputs[name].mean + step)
        # The difference between the two floating point numbers is not exactly equal to the step
        applied_step = perturbed_input[name] - inputs[name].mean
        output = _checked_output(function(perturbed_input))
        return {key : _output_number(value) for key, value in output.items()}, applied_step

    for name in names:
        if _is_text_or_object(mean[name]):
            raise TypeError(f"The mean of '{name}' is {mean[name]!r}, which cannot be perturbed. Set its distribution to 'none'.")
        if not np.isfinite(inputs[name].mean):
            abs_sensitivity_coefficients[name] = {key : np.nan for key in original_output}
            rel_sensitivity_coefficients[name] = {key : np.nan for key in original_output}
            continue

        step = _perturbation(inputs[name].mean, inputs[name].u, step_percent)
        perturbed_output, applied_step = evaluate(name, step)

        failed = {key for key, value in original_values.items() if np.isfinite(value) and not np.isfinite(perturbed_output[key])}
        reversed_output, reversed_step = {}, np.nan
        if failed:
            try:
                reversed_output, reversed_step = evaluate(name, -step)
            except Exception: # An extra evaluation must not stop a calculation that can be completed without it
                pass

        for key, original in original_values.items():
            output, difference = perturbed_output[key], applied_step
            if key in failed:
                output, difference = reversed_output.get(key, np.nan), reversed_step
                (retried if np.isfinite(output) else unresolved).append((key, name))

            if np.isfinite(output) and np.isfinite(original) and difference != 0:
                abs_sensitivity_coefficients[name][key] = (output - original)/difference
            else:
                abs_sensitivity_coefficients[name][key] = np.nan

            if original==0.0 or inputs[name].mean==0.0:
                rel_sensitivity_coefficients[name][key] = np.nan
            else:
                rel_sensitivity_coefficients[name][key] = abs_sensitivity_coefficients[name][key]*inputs[name].mean/original

    messages = []
    for pairs, explanation in (
        (retried, 'The perturbation was reversed, because the first one did not give a finite number.'),
        (unresolved, 'The sensitivity coefficients are nan, because the perturbed inputs did not give a finite number.')
        ):
        if pairs:
            messages.append(
                explanation + ' Outputs: ' + _listing(dict.fromkeys(key for key, _ in pairs))
                + '. Inputs: ' + _listing(dict.fromkeys(name for _, name in pairs)) + '.')
    if messages:
        warnings.warn(' '.join(messages), stacklevel=3)

    return {
        'absolute_sensitivity_coefficients' : abs_sensitivity_coefficients,
        'relative_sensitivity_coefficients' : rel_sensitivity_coefficients,
        'baseline_results' : original_output        
        }


def _resolve_correlations(
    covariance: Optional[Mapping[Tuple[str, str], float]],
    correlation: Optional[Mapping[Tuple[str, str], float]],
    inputs: Dict[str, _Input]
) -> Dict[Tuple[str, str], float]:
    """
    Check the covariances or correlation coefficients, and return the correlation coefficients of the pairs that contribute to
    the uncertainty (both inputs have an uncertainty, and the correlation coefficient is not zero).
    """
    if covariance is not None and correlation is not None:
        raise ValueError("Give either 'covariance' or 'correlation', not both.")
    argument = 'correlation' if covariance is None else 'covariance'
    given = correlation if covariance is None else covariance
    if not given:
        return {}

    coefficients = {}
    for pair, value in given.items():
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError(f"The keys of '{argument}' must be pairs of input names, for example ('m1', 'm2'), not {pair!r}.")
        unknown = [name for name in pair if name not in inputs]
        if unknown:
            raise ValueError(f"'{argument}' contains names that are not inputs: {_listing(unknown)}.")
        if pair[0] == pair[1]:
            raise ValueError(f"'{argument}' contains the pair {pair}. The uncertainty of an input itself is its standard uncertainty.")
        if pair[::-1] in coefficients:
            raise ValueError(f"'{argument}' contains both {pair[::-1]} and {pair}. Give each pair once.")
        for name in pair:
            if inputs[name].distribution == 'none':
                raise ValueError(f"'{argument}' contains '{name}', which has distribution 'none' and is held fixed.")
        value = _number(value)
        if not np.isfinite(value):
            raise ValueError(f"The {argument} of {pair} is not a finite number.")

        if covariance is not None and value != 0:
            if any(np.isnan(inputs[name].mean) for name in pair):
                continue # An input without a value is held fixed
            u_1, u_2 = (inputs[name].u for name in pair)
            if not (u_1 > 0 and u_2 > 0):
                raise ValueError(f"The covariance of {pair} is {value:g}, but at least one of the inputs has no standard uncertainty.")
            if abs(value) > (1 + 1e-9)*u_1*u_2:
                raise ValueError(
                    f"The covariance of {pair} is {value:g}, but it cannot be larger than the product of the standard uncertainties, "
                    f"{u_1:g} * {u_2:g} = {u_1*u_2:g}.")
            value = value/(u_1*u_2)
        elif abs(value) > 1 + 1e-9:
            raise ValueError(f"The correlation of {pair} is {value:g}. It must be from -1 to 1.")
        coefficients[pair] = float(np.clip(value, -1, 1))

    # Fully correlated inputs give eigenvalues of zero. The tolerance covers rounding errors only
    if coefficients and np.linalg.eigvalsh(_correlation_matrix(coefficients)).min() < -1e-9:
        raise ValueError(
            f"The values in '{argument}' contradict each other: no quantities can be correlated like this (the correlation matrix has "
            "a negative eigenvalue). When three or more inputs share a source of uncertainty, all pairs among them must be given.")

    return {pair : r for pair, r in coefficients.items() if r != 0 and all(inputs[name].is_active for name in pair)}


def _names_in_pairs(coefficients: Dict[Tuple[str, str], float]) -> list:
    return list(dict.fromkeys(name for pair in coefficients for name in pair))


def _correlation_matrix(coefficients: Dict[Tuple[str, str], float]) -> np.ndarray:
    """Correlation matrix with the inputs in the order given by _names_in_pairs."""
    index = {name : i for i, name in enumerate(_names_in_pairs(coefficients))}
    matrix = np.eye(len(index))
    for (name_1, name_2), r in coefficients.items():
        matrix[index[name_1], index[name_2]] = matrix[index[name_2], index[name_1]] = r
    return matrix


def _correlation_factor(coefficients: Dict[Tuple[str, str], float]) -> np.ndarray:
    """
    Matrix F such that F @ F.T is the correlation matrix. An eigenvalue decomposition also handles fully correlated inputs, where a
    Cholesky decomposition fails. Fully correlated inputs give eigenvalues of zero, apart from rounding errors, which are removed.
    """
    eigenvalues, eigenvectors = np.linalg.eigh(_correlation_matrix(coefficients))
    rounding_error = len(eigenvalues)*np.finfo(float).eps*eigenvalues.max(initial=0)
    return eigenvectors*np.sqrt(np.where(eigenvalues < rounding_error, 0, eigenvalues))


def _generate_correlated_normal_distributions(
    inputs: Dict[str, _Input],
    correlations: Dict[Tuple[str, str], float],
    n: int
) -> Dict[str, np.ndarray]:
    """
    Generate samples of the correlated inputs from their joint normal distribution. If a sample of one input is outside its limits,
    the samples of all the correlated inputs are redrawn, so that they stay correlated.
    """
    names = _names_in_pairs(correlations)
    for name in names:
        item = inputs[name]
        if item.distribution != 'normal':
            raise ValueError(f"'{name}' is correlated with another input and must have distribution 'normal', not '{item.distribution}'.")
        if item.lower > item.mean - 5*item.u or item.upper < item.mean + 5*item.u:
            raise ValueError(
                f"'{name}' is correlated with another input, and its 'min' or 'max' is less than 5 standard uncertainties from the mean. "
                "Such a limit changes the uncertainty and the correlation. Remove the limit, or give the shared source of uncertainty as "
                "a separate input to the function instead of a correlation.")

    factor = _correlation_factor(correlations)
    mean, u, lower, upper = (np.array([getattr(inputs[name], key) for name in names]) for key in ('mean', 'u', 'lower', 'upper'))

    samples = np.empty((0, len(names)))
    while len(samples) < n:
        draws = mean + u*(np.random.standard_normal((n - len(samples), len(names))) @ factor.T)
        samples = np.concatenate((samples, draws[np.all((draws >= lower) & (draws <= upper), axis=1)]))
    return {name : samples[:, i] for i, name in enumerate(names)}


def generate_normal_distribution(
    mean: float,
    stddev: float,
    N: int,
    lower_boundary: float = -np.inf,
    upper_boundary: float = np.inf,
    iteration_limit: int = 1000
) -> np.ndarray:
    """
    Generates a random sample from a truncated normal distribution using rejection sampling.
    I.e. values outside the boundaries will be resampled. 
    
    Parameters
    ----------
    mean : float
        Mean of the normal distribution.
    stddev : float
        standard deviation of the normal distribution.
    N : int
        Number of random samples to generate.
    lower_boundary : float, optional
        Lower boundary for the truncated distribution (default is -inf).
    upper_boundary : float, optional
        Upper boundary for the truncated distribution (default is inf).
    iteration_limit : int, optional
        Maximum number of iterations allowed for rejection sampling (default is 1000).
    
    Returns
    -------
    samples : numpy.ndarray
        Array of size N containing the truncated normal distribution.
        
    Raises
    ------
    ValueError
        If lower_boundary is greater than upper_boundary.
    
    Notes
    -----
    This function generates a random sample of size N from a normal distribution with mean and standard deviation
    specified by `mean` and `stddev`, respectively, and removes samples that are outside of the lower and upper
    boundaries specified by `lower_boundary` and `upper_boundary`, respectively. Samples that fall outside of these
    boundaries are removed using rejection sampling. If the total number of samples generated is less than N, the
    function will continue to generate additional samples using rejection sampling until N samples have been
    generated or until the maximum number of iterations (specified by `iteration_limit`) has been reached.
    """
    
    # Check if lower_boundary is greater than upper_boundary
    if lower_boundary > upper_boundary:
        raise ValueError('lower_boundary cannot be greater than upper_boundary.')
    
    # Initialize the number of iterations
    i=0
    
    # Generate an initial set of random samples from a normal distribution
    normal = np.random.normal(mean, stddev, N)
    
    # Remove samples outside of the lower and upper boundaries using rejection sampling
    normal = normal[(normal >= lower_boundary) & (normal<=upper_boundary)]
    
    # If the total number of samples is less than N, add new samples using rejection sampling
    while len(normal) < N and i < iteration_limit:
        
        # Generate additional samples from the normal distribution
        extra = np.random.normal(mean, stddev, N - len(normal))
        
        # Remove samples outside of the lower and upper boundaries using rejection sampling
        extra = extra[(extra >= lower_boundary) & (extra<=upper_boundary)]
        
        # Add the new samples to the original set of samples
        normal = np.concatenate((normal, extra))
        
        # Increment the counter
        i += 1
        
    # If the maximum number of iterations is reached, return an array of NaNs of the requested size
    if len(normal) < N:
        return np.zeros(N) * np.nan
        
    return normal



def standard_uncertainty_selector(indata: dict) -> dict:
    """
    Selects either standard uncertainty or percentage-based standard uncertainty for each
    input parameter in a given dictionary, and returns the largest of the two.
    
    The reason for utilizing a max selector, is because many measurement principle have uncertainties that are given as a percentage in certain ranges
    while in lower ranges the uncertainty is dominated by other factors (such as noise), which is better represented by an absolute uncertainty value
    
    Parameters
    ----------
    indata : dict
        A dictionary that holds the following keys. At least one of the two uncertainty keys is required:

        'mean' : dict
            A dictionary that holds the mean values for each input parameter.
        'standard_uncertainty' : dict
            A dictionary that holds the standard uncertainty values for each input parameter.
        'standard_uncertainty_percent' : dict
            A dictionary that holds the percentage standard uncertainty for each input parameter.
    
    Returns
    -------
    dict
        A dictionary that holds the standard uncertainty used for each input parameter,
        either from the 'standard_uncertainty' column or calculated from the
        'standard_uncertainty_percent' column, whichever is larger.
        This is the standard uncertainty in absolute value (same unit as the mean), not the percentage standard uncertainty. 
        This standard uncertainty is the one being used in uncertainty calculations (such as monte carlo or traditional uncertainty calculation)
    
    Notes
    -----
    Blank values (None, nan or an empty string) are ignored. If both values are blank, the standard uncertainty is nan.
    'distribution', 'min' and 'max' are not used, so an input that calculate_uncertainty holds fixed ('none'), or where it calculates
    the standard uncertainty from the limits ('uniform'), is not treated differently here.
    """
    
    names = dict.fromkeys([*indata.get('standard_uncertainty', {}), *indata.get('standard_uncertainty_percent', {})])
    return {name : _largest_standard_uncertainty(indata, name) for name in names}



#%% Post-analysis functions - Used to post-process results from uncertainty calculations or to filter and compare results
def calculate_percentage_deviation_from_mean(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates the percentage deviation from mean of each column in a given pandas DataFrame. 

    Parameters
    ----------
    dataframe : pandas DataFrame
        The DataFrame to calculate the percentage deviation.

    Returns
    -------
    pandas DataFrame
        A DataFrame where each column contains the percentage deviation from mean of the respective column in the input DataFrame.
        The percentage deviation of each element in a column is calculated as the difference between the value of each element and 
        the mean value of that column, divided by the mean value of that column, and then multiplied by 100. This calculation is 
        commonly used in statistical analysis to understand how much each data point in a column varies from the mean of that column.
    """
    percentage_deviation = pd.DataFrame()

    for column in dataframe.columns:
        mean = dataframe[column].mean()
        deviation = ((dataframe[column] - mean) / mean) * 100
        percentage_deviation[column] = deviation

    return percentage_deviation

def _warn_about_non_finite_results(dataframe: pd.DataFrame) -> None:
    failed, with_nan, with_inf = [], [], []
    for column in dataframe.columns:
        values = pd.to_numeric(dataframe[column], errors='coerce').to_numpy(dtype=float)
        n_nan, n_inf = int(np.isnan(values).sum()), int(np.isinf(values).sum())
        if n_nan and n_nan == len(values):
            failed.append(column)
        elif n_nan:
            with_nan.append(f'{column} ({n_nan} of {len(values)})')
        if n_inf:
            with_inf.append(f'{column} ({n_inf} of {len(values)})')

    messages = []
    if with_nan:
        messages.append('NaN results are left out, so the statistics describe only the remaining simulations: ' + _listing(with_nan) + '.')
    if with_inf:
        messages.append('Infinite results, so the statistics are not valid: ' + _listing(with_inf) + '.')
    if failed:
        messages.append('Only NaN results: ' + _listing(failed) + '.')
    if messages:
        warnings.warn(' '.join(messages), stacklevel=3)


def calculate_monte_carlo_statistics(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates descriptive statistics on a given pandas DataFrame using Monte Carlo simulation.

    Parameters
    ----------
    dataframe : pandas DataFrame
        The DataFrame for which to calculate the Monte Carlo statistics. Each column of the DataFrame should contain a result vector
        from a Monte Carlo simulation.

    Returns
    -------
    pandas DataFrame
        A DataFrame containing the mean, standard deviation (std_dev), standard deviation as a percentage of the mean (std_dev_percent), 
        two times the standard deviation (std_dev_k2), and two times the standard deviation as a percentage of the mean (std_dev_percent_k2)
        for each column of the original DataFrame. If the mean of a column is zero, the standard deviation as a percentage and two times the 
        standard deviation as a percentage are set to NaN because they are not defined.

    Notes
    -----
    A warning lists the columns with results that are not finite numbers. NaN results are left out of the statistics, which then
    describe only the simulations that gave a result. The statistics of columns with infinite results are not valid.
    """
    
    _warn_about_non_finite_results(dataframe)
    statistics = {}

    for column in dataframe.columns:
        
        mean = dataframe[column].mean()
        std_dev = dataframe[column].std()
        std_dev_k2 = 2 * std_dev

        if mean == 0:
            std_dev_percent = np.nan  # Mean is zero, so percentage is not defined
            std_dev_percent_k2 = np.nan
        else:
            std_dev_percent = (std_dev / abs(mean)) * 100
            std_dev_percent_k2 = (std_dev_k2 / abs(mean)) * 100

        #statistics[column] = [mean, std_dev, std_dev_percent, std_dev_k2, std_dev_percent_k2]
        
        stats = {
            'mean'                  : mean, 
            'std_dev'               : std_dev, 
            'std_dev_percent'       : std_dev_percent, 
            'std_dev_k2'            : std_dev_k2, 
            'std_dev_percent_k2'    : std_dev_percent_k2
            }
        
        statistics[column] = stats
    #statistics.index = ['mean', 'std_dev', 'std_dev_percent', 'std_dev_k2', 'std_dev_percent_k2']

    statistics_df = pd.DataFrame(statistics)

    return statistics_df.T


def monte_carlo_output_correlations(outputs: pd.DataFrame, return_as_dataframe: bool = False) -> Any:
    """
    Calculate the Pearson correlation coefficients between each pair of outputs.

    Parameters:
    -----------
    outputs : pandas DataFrame
        A DataFrame containing the output variables.
    return_as_dataframe : boolean, default False
        If True, return the results as a DataFrame.
        If False, return the results as a dictionary.

    Returns:
    --------
    If return_as_dataframe is True:
        correlations : pandas DataFrame
            A DataFrame containing the pairwise correlation coefficients between the output variables.
    If return_as_dataframe is False:
        results : dictionary
            A dictionary containing the pairwise correlation coefficients between the output variables.
            The keys are in the format "output1 and output2".
    """
    # Calculate the correlation coefficients between each pair of outputs
    corr_matrix = outputs.corr()

    # Create an empty dataframe to store the results
    results = pd.DataFrame(columns=corr_matrix.columns, index=corr_matrix.columns)

    # Loop over every pair of outputs and store the correlation coefficient
    for i in range(len(corr_matrix.columns)):
        for j in range(i + 1, len(corr_matrix.columns)):
            output1 = corr_matrix.columns[i]
            output2 = corr_matrix.columns[j]
            corr_coeff, p_value = scipy.stats.pearsonr(outputs[output1], outputs[output2])
            results.loc[output1, output2] = corr_coeff
            results.loc[output2, output1] = corr_coeff # Add symmetry to the dataframe

    if return_as_dataframe:
        return results
    
    # Create a dictionary to store the results
    results_dict = {}
    for i in range(len(results.columns)):
        for j in range(i + 1, len(results.columns)):
            output1 = results.columns[i]
            output2 = results.columns[j]
            results_dict[f"{output1} and {output2}"] = results.loc[output1, output2]

    return results_dict



def filter_uncertainty_results(tag_filter_string: str, uncertainty_results: dict) -> dict:
    """
    Filter uncertainty (from calculate_uncertainty) results by a specific tag.
    This is useful when calculate_uncertainty is applied for functions returning thousands of outputs
    
    Parameters:
    -----------
    tag_filter_string : str
        A string used to filter the uncertainty results based on the key.
    uncertainty_results : dict
        A nested dictionary containing uncertainty results for different parameters.
    
    Returns:
    --------
    filtered_results: dict
        A nested dictionary containing filtered uncertainty results based on the tag filter string.
    """
    
    filtered_results = {key : {} for key in uncertainty_results}
    
    for parameter, value in uncertainty_results.items():
        for key, val in value.items():
            if tag_filter_string in key:
                filtered_results[parameter][key] = val
    
    return filtered_results
  
  
    
def compare_monte_carlo_to_conventional_uncertainty_calculation(MC_results: pd.DataFrame, uncertainty_results: dict) -> pd.DataFrame:
    '''
    Parameters
    ----------
    MC_results : pandas DataFrame
        Dataframe containing results from Monte Carlo simulation (returned by monte_carlo_simulation function)
    uncertainty_results : dict
        Dictionary containing all results from traditional uncertainty calculations (returned by calculate_uncertainty function)

    Returns
    -------
    df : pandas DataFrame
        Dataframe containing comparison between relative uncertainty (k=2) from conventional uncertainty calculations and monte carlo.

    '''    
    #Compare conventional uncertainty analysis to Monte Carlo results

    # Calculate the percentage deviation of Monte Carlo results from the mean value
    MC_results_relative = calculate_percentage_deviation_from_mean(MC_results)
    MC_stats = calculate_monte_carlo_statistics(MC_results)
    # cases[case_name]['Sensitivity_coefficients'] = uncertainty_functions.calculate_sensitivity_coefficients(mc_input_case['mean'], calculate_gas_properties)
    # monte_carlo_output_correlations = monte_carlo_output_correlations(MC_results, True)
    
    res = {'Conventional U [%], k=2' : uncertainty_results['U_perc'],
           'Monte Carlo U [%], k=2' : MC_stats['std_dev_percent_k2'].to_dict()
           }
    
    df = pd.DataFrame(res)
    
    return df