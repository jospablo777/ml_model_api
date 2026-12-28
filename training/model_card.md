# Model card: bike rentals, version {version}

This model predicts how many bikes people rent during one hour in all the stations of Capital Bikeshare, in Washington, D.C.

## Use it for

- Planning the next days: when to move bikes, when to have more servers, and when to do the maintenance.
- Learning how a model lives in production, which is the reason of this project.

## Don't use it for

- One station. The data only has the totals of the whole system.
- Dates far from its data. It learned from {first_hour:%Y-%m-%d} to {last_hour:%Y-%m-%d}, and the service kept growing. `monitoring/` measures how the predictions get old.

## Data

The model learned from {rows:,} hours of the [Bike Sharing](https://doi.org/10.24432/C5W894) data set (Fanaee-T, 2013, license CC BY 4.0). `training/data.py` returns the weather to real units and checks each hour. {removed_rows} hours broke a rule and stayed out.

Its inputs are {inputs}.

## How good it is

We trained the same recipe with the hours before August 2012, and we compared its predictions with the reality of August to December. The table is our baseline, the mean of the last year by hour and type of day.

| In the exam | This model | The table |
| --- | ---: | ---: |
| Error (RMSE), in bikes | {exam[rmse]} | {exam_of_the_table[rmse]} |
| Mean absolute error, in bikes | {exam[mae]} | {exam_of_the_table[mae]} |
| Mean of prediction minus reality, in bikes | {exam[bias]} | {exam_of_the_table[bias]} |
| Negative predictions | {exam[negatives]} | {exam_of_the_table[negatives]} |

An average hour of those months has 250 rentals. The interval that aims at 90% of the hours had {interval[coverage]:.0%} of them.

## Limits

- The holidays have the weakest predictions, because the two years have 21 of them.
- The data has the weather that each hour had. If you send a forecast, its error adds to the error of the model.
- The explanations of the API describe the model. They don't prove what causes the rentals.

## Repeat it

The recipe is `{recipe}`, in `training/recipes.py`. `metadata.json` has the parameters, the hash of the data, the commit of the code and the versions of the packages.
