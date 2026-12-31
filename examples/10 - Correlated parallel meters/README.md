# Example 10: Correlation between two parallel flow meters

This example shows how a common uncertainty in two inputs affects the uncertainty of their sum.

## Case

Two parallel Coriolis meters measure 50 000 kg/h each, and the total mass flow is `m1 + m2`. Each
meter has a standard uncertainty of 0.05 % (25 kg/h), including the calibration. Both meters are
calibrated at the same laboratory. An estimated 0.045 % (22.5 kg/h) of the 0.05 % comes from the
laboratory and is the same for both meters; the rest is independent.

The input and the function are the same in all the cases. Only the correlation is added:

- **Covariance:** the product of the common part in the two meters, 22.5 · 22.5 = 506.25 (kg/h)²
- **Correlation coefficient:** the covariance divided by the product of the two total standard
  uncertainties, 506.25 / (25 · 25) = 0.81

Give one of them; they contain the same information.

```python
uncertainty_functions.calculate_uncertainty(indata, total_massflow, covariance={('m1', 'm2'): 506.25})
uncertainty_functions.calculate_uncertainty(indata, total_massflow, correlation={('m1', 'm2'): 0.81})
```

## Results

| Case | Expanded uncertainty (k=2) of the total |
| --- | --- |
| Without correlation | 70.7 kg/h (0.071 %) |
| With covariance or correlation coefficient | 95.1 kg/h (0.095 %) |
| Fully correlated | 100.0 kg/h (0.100 %) |

Independent errors partly cancel in a sum; common errors do not. In a difference between the two
meters it is the other way around: common errors cancel.

A correlation describes a common source of uncertainty. Two flow rates that go up and down together
because the process changes are not correlated in this sense.

## Files

- `example_10.py`: the example script
