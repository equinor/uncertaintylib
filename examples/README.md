# Examples Overview

Each example is a folder with a script or a Jupyter notebook and a README. The input is in a CSV file in the same folder or in the script.

## 01 - Simple uncertainty with multiple outputs
Two inputs, several outputs, and a setting that is held fixed. A good place to start.

## 02 - Mass flow with inline parameters
Mass flow from two inputs, with the input parameters given as a dictionary in the script.

## 03 - Orifice meter with visualization
Mass flow from an orifice meter, with plots of the Monte Carlo distribution and the uncertainty contributions.

## 04 - Combined uncertainty calculation
Combined standard uncertainty directly from given uncertainties and sensitivity coefficients. The results are compared with Example 03 and with the NFOGM Fiscal Gas Metering Station Uncertainty (GasMet) tool.

## 05 - Gas composition molar mass
Uncertainty of the molar mass calculated from a gas composition.

## 06 - Gas metering station (Jupyter)
Mass flow and standard volume flow from a metering station with an ultrasonic meter, a gas chromatograph and dual pressure and temperature measurements. Includes interpolation in the calibration curve and gas properties from GERG-2008.

## 07 - Gas properties from speed of sound (Jupyter)
Density and molar mass from a measured speed of sound. Shows how the uncertainty of a model can be included as separate inputs.

## 08 - Parallel Monte Carlo processing
Monte Carlo simulation of Example 03 split between several processes. Useful for slow functions or a large number of simulations; the gain depends on the computer.

## 09 - Compositional uncertainties
Compares three methods for the uncertainty of a gas composition (ASTM D1945, NORSOK I-106 and Hagenvik 2024), and their effect on the density of a rich and a lean gas.

## 10 - Correlated parallel meters
The sum of two meters calibrated at the same laboratory, with and without the correlation between them. Shows how the covariance is found from the common part of the uncertainty.

## 11 - Correlated resistors in series
How to give the correlation when more than two inputs share a source of uncertainty. The case is from GUM 5.2.2.

## 12 - Covariance from repeated observations
How to calculate the covariance of inputs that are measured at the same time.
