# Example 12: Covariance calculated from repeated observations

This example shows how to calculate the covariance from inputs that are measured at the same time.

## Case

The power P and the resistance R of an electrical heater are calculated from the voltage V and the
current I:

- P = V · I
- R = V/I

The two inputs are measured together in eight repeated observations. Small variations in the supply
affect both readings, so they are correlated (correlation coefficient 0.97). The observations are
made up.

The inputs are the means of the observations. The covariance of the means is the covariance of the
observations divided by the number of observations (GUM, JCGM 100:2008, 5.2.3):

```python
covariance_of_means = observations.cov()/len(observations)
```

The diagonal gives the squared standard uncertainties, and the other values the covariances.

## Results

| Output | Value | u without covariance | u with covariance |
| --- | --- | --- | --- |
| P | 1058.17 W | 0.95 W | 1.33 W |
| R | 49.992 Ω | 0.045 Ω | 0.008 Ω |

The uncertainty of P is higher with covariance and the uncertainty of R is lower, because the common
variations add up in the product and cancel in the ratio.

With few observations the covariance is itself uncertain. The example does not include this, or the
calibration uncertainty of the two instruments.

This method applies when repeated observations of a constant condition show the uncertainty. In a
process that varies, the observations also contain the variation of the process, which is not
uncertainty in the measurement.

## Files

- `example_12.py`: the example script
