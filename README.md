# Day-ahead bike demand

**A 20.5% drop in mean absolute error came with more overprediction.** A ridge model beat the weekly baseline across 2,168 observed hours, but its average signed error rose from +18.1 to +26.5 rides per hour.

[Forecast code](forecast.py) · [Metrics](metrics.json) · [Leakage tests](test_forecast.py) · [Upstream pipeline](https://github.com/HamzaAkel/bikeflow-sql)

![Observed and predicted hourly bike rentals on October 30. Both methods overestimate the evening peak.](failure.svg)

At 17:00 on October 30, the model predicted 809 rides and the previous week suggested 938. Only 124 were recorded. This was the largest model miss. Several hours were unreported on this date. The plot leaves those gaps blank. These data alone cannot explain the cause of the miss.

## Holdout results

| Group | Hours | Last week MAE | Ridge MAE | Last week P95 error | Ridge P95 error |
|---|---:|---:|---:|---:|---:|
| All observed hours | 2,168 | 70.08 | 55.71 | 267.00 | 210.76 |
| Weekday commute windows on working days | 363 | 123.66 | 94.31 | 430.00 | 296.55 |
| Other | 1,805 | 59.30 | 47.94 | 231.80 | 180.22 |

Commute windows cover 07–09 and 16–18 inclusive. MAE is the mean absolute error in rentals. P95 is the 95th percentile of absolute errors. Bias is prediction minus observed demand. Ridge overpredicted in 1,430 hours against 1,200 for the baseline. If excess inventory is costly, compare asymmetric losses before adopting the model.

## Reproduce

Use Python 3.13 and download the [UCI archive](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip) as `bikes.zip`. Alternatively, pass the hourly.csv produced by [BikeFlow SQL](https://github.com/HamzaAkel/bikeflow-sql). Both inputs produced identical prediction files in the local evaluation.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python forecast.py bikes.zip
python chart.py
```

Inspect `run/predictions.csv` for every scored hour and compare `run/metrics.json` with the checked-in summary. Floating-point details can vary by platform.

## Evaluation contract

| Stage | Date range | Scored rows | Decision |
|---|---|---:|---|
| Fit | Jan 2011 – Jun 2012 | 12,834 | Learn coefficients and scaling |
| Select | Jul – Sep 2012 | 2,208 | Choose the ridge penalty from 1, 10, 100, 1000 by MAE |
| Test | Oct – Dec 2012 | 2,168 | Refit once through September with penalty 1, then freeze weights |

At midnight the model predicts every hour of that date. Prior days' observed counts are available, even during the test quarter. This simulates repeated one-day forecasts. It cannot forecast a whole quarter in advance. The target day's working-day calendar is assumed known. Actual weather and same-day counts are excluded. The model also uses day trend, annual seasonality, yesterday's matching hour, weekly lags and hour-by-workday indicators.

Weekly history uses exact clock slots across the past four weeks. When last week's observation is absent, both methods use the available weekly average for that hour. The 169 observations with no weekly history are excluded equally. Missing target hours cannot be scored. An upstream historical correction can leak future information if a revised dataset is substituted for the original snapshot.

**Next test** — Estimate a bias correction using a fresh rolling validation window. Evaluate it on new dates. The current test quarter has already informed this analysis.

Hadi Fanaee-T, [Bike Sharing](https://doi.org/10.24432/C5W894), UCI, 2013, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The forecast, aggregates and plot are derived from the hourly data. Code, analysis and tests were developed with Codex.
