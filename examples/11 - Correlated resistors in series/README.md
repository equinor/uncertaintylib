# Example 11: Ten resistors calibrated against the same reference

This example shows how to give the correlation when more than two inputs share a source of
uncertainty.

## Case

Ten resistors of 1000 Ω are connected in series. Each has a standard uncertainty of 0.1 Ω, which
comes from the reference resistor they are all calibrated against. If the reference is wrong, all
ten are wrong in the same direction, so the correlation coefficient is 1 for all pairs. The case is
from GUM (JCGM 100:2008), clause 5.2.2, example.

All pairs must be given, also when there are many. Ten inputs give 45 pairs, which
`itertools.combinations` can make:

```python
correlation = {pair: 1 for pair in combinations(names, 2)}
```

## Results

| Case | Standard uncertainty of the total |
| --- | --- |
| Independent resistors | 0.32 Ω |
| Fully correlated resistors | 1.00 Ω |

With full correlation the uncertainties are added, 10 · 0.1 Ω. Without correlation they are added
as the square root of the sum of squares.

## Files

- `example_11.py`: the example script
