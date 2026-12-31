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

import matplotlib
matplotlib.use('Agg')  # non-interactive backend, safe for CI

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from uncertaintylib import plot_functions, uncertainty_functions


def _calc_volume(inputs):
    return {
        'volume': inputs['L'] * inputs['W'] * inputs['D'],
        'area': inputs['L'] * inputs['W'],
    }


def test_montecarlo_property_plot_returns_figure():
    np.random.seed(42)
    data = pd.DataFrame({'volume': np.random.normal(8.0, 0.5, 500)})
    fig = plot_functions.montecarlo_property_plot_and_table(data, 'volume')
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_montecarlo_property_plot_with_options():
    np.random.seed(0)
    data = pd.DataFrame({
        'volume': np.random.normal(8.0, 0.5, 500),
        'area': np.random.normal(4.0, 0.2, 500),
    })
    fig = plot_functions.montecarlo_property_plot_and_table(
        data,
        property_id='volume',
        property_name='Volume',
        property_unit='m3',
        xlim=[-10, 10],
    )
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_plot_uncertainty_contribution_returns_figure():
    data = {
        'mean': {'L': 2.0, 'W': 2.0, 'D': 2.0},
        'standard_uncertainty': {'L': 0.3, 'W': 0.1, 'D': 0.2},
    }
    res = uncertainty_functions.calculate_uncertainty(data, _calc_volume)
    fig = plot_functions.plot_uncertainty_contribution(res, 'volume')
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_plot_uncertainty_contribution_with_filter():
    data = {
        'mean': {'L': 2.0, 'W': 2.0, 'D': 2.0},
        'standard_uncertainty': {'L': 0.3, 'W': 0.1, 'D': 0.2},
    }
    res = uncertainty_functions.calculate_uncertainty(data, _calc_volume)
    fig = plot_functions.plot_uncertainty_contribution(res, 'volume', filter_top_x=2)
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_plot_uncertainty_contribution_custom_title():
    data = {
        'mean': {'L': 2.0, 'W': 2.0, 'D': 2.0},
        'standard_uncertainty': {'L': 0.3, 'W': 0.1, 'D': 0.2},
    }
    res = uncertainty_functions.calculate_uncertainty(data, _calc_volume)
    fig = plot_functions.plot_uncertainty_contribution(res, 'area', plot_title='Custom Title')
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_plot_uncertainty_contribution_with_negative_contribution():
    # Correlated inputs: the contributions are 133.3 % (a), -33.3 % (b) and 0 % (c)
    data = {
        'mean': {'c': 1.0, 'a': 10.0, 'b': 10.0},
        'standard_uncertainty': {'c': 0.0, 'a': 1.0, 'b': 1.0},
    }
    res = uncertainty_functions.calculate_uncertainty(
        data, lambda x: {'y': 2*x['a'] - x['b'] + x['c']}, correlation={('a', 'b'): 0.8})
    fig = plot_functions.plot_uncertainty_contribution(res, 'y', filter_top_x=2)
    ax = fig.axes[0]
    assert [label.get_text() for label in ax.get_yticklabels()] == ['a', 'b']
    negative_label = next(text for text in ax.texts if text.get_text() == '-33.3%')
    assert ax.get_xlim()[0] < negative_label.get_position()[0] < -33.3
    plt.close(fig)
