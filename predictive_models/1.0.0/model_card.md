# Model card: bike rentals, version 1.0.0

This is the prototype of [the notebook](../../notebooks/eda_and_toy_model.ipynb). It predicts how many bikes people rent during one hour in all the stations of Capital Bikeshare, in Washington, D.C.

## Use it for

- Comparing. It's the version that a new model has to beat, and the one that we go back to if a new model fails.

## Don't use it for

- Planning. A table with the mean of each hour does better in the exam.

## Data

The model learned from 13,729 hours of the [Bike Sharing](https://doi.org/10.24432/C5W894) data set (Fanaee-T, 2013, license CC BY 4.0), a random 79% of 2011 and 2012.

Its inputs are `season`, `mnth`, `hr`, `holiday`, `weekday`, `workingday`, `weathersit`, `temp`, `atemp`, `hum` and `windspeed`, with the weather in a scale from 0 to 1.

## How good it is

The notebook tested the model with hours that it hadn't seen, chosen at random, and the error (RMSE) was 62.7 bikes. We also trained the same recipe with the hours before August 2012, and we compared its predictions with the reality of August to December. The table is our baseline, the mean of the last year by hour and type of day.

| In the exam | This model | The table |
| --- | ---: | ---: |
| Error (RMSE), in bikes | 128.1 | 112.8 |
| Mean absolute error, in bikes | 92.5 | 75.6 |
| Mean of prediction minus reality, in bikes | -86.5 | -26.5 |
| Negative predictions | 124 | 0 |

An average hour of those months has 250 rentals.

## Limits

- The year isn't one of its inputs, so it predicts something between the rentals of 2011 and the ones of 2012.
- Some predictions are below zero. The API answers zero in their place.
- `season` and `mnth` say almost the same, and so do `temp` and `atemp`. The explanations of the API put them in groups for that reason.

## Repeat it

The last cells of the notebook train the model, and `python -m training.evaluate` repeats the exam.
