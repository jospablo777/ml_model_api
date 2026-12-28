# Model card: bike rentals, version 2.0.0

This model predicts how many bikes people rent during one hour in all the stations of Capital Bikeshare, in Washington, D.C.

## Use it for

- Planning the next days: when to move bikes, when to have more servers, and when to do the maintenance.
- Learning how a model lives in production, which is the reason of this project.

## Don't use it for

- One station. The data only has the totals of the whole system.
- Dates far from its data. It learned from 2011-01-01 to 2012-12-31, and the service kept growing. `monitoring/` measures how the predictions get old.

## Data

The model learned from 17,357 hours of the [Bike Sharing](https://doi.org/10.24432/C5W894) data set (Fanaee-T, 2013, license CC BY 4.0). `training/data.py` returns the weather to real units and checks each hour. 22 hours broke a rule and stayed out.

Its inputs are `year`, `month`, `hour`, `day_of_week`, `is_working_day`, `is_holiday`, `weather_code`, `temperature_c`, `humidity_percent`, `wind_kmh`.

## How good it is

We trained the same recipe with the hours before August 2012, and we compared its predictions with the reality of August to December. The table is our baseline, the mean of the last year by hour and type of day.

| In the exam | This model | The table |
| --- | ---: | ---: |
| Error (RMSE), in bikes | 61.8 | 112.8 |
| Mean absolute error, in bikes | 38.7 | 75.6 |
| Mean of prediction minus reality, in bikes | -4.1 | -26.5 |
| Negative predictions | 0 | 0 |

An average hour of those months has 250 rentals. The interval that aims at 90% of the hours had 86% of them.

## Limits

- The holidays have the weakest predictions, because the two years have 21 of them.
- The data has the weather that each hour had. If you send a forecast, its error adds to the error of the model.
- The explanations of the API describe the model. They don't prove what causes the rentals.

## Repeat it

The recipe is `poisson`, in `training/recipes.py`. `metadata.json` has the parameters, the hash of the data, the commit of the code and the versions of the packages.
