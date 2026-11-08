"""Day-ahead hourly demand. Train, select once, refit, then walk forward."""
import argparse
import csv
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

VALID = datetime(2012, 7, 1)
TEST = datetime(2012, 10, 1)
DAY = timedelta(days=1)


def load(path):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            text = archive.read("hour.csv").decode("utf-8-sig")
    else:
        text = path.read_text(encoding="utf-8-sig")
    data = {}
    for row in csv.DictReader(io.StringIO(text)):
        t = (datetime.fromisoformat(row["slot"]) if "slot" in row else
             datetime.fromisoformat(row["dteday"]).replace(hour=int(row["hr"])))
        y, work = int(row["cnt"]), int(row["workingday"])
        if t in data or y < 0 or work not in (0, 1) or t.minute or t.second or t.microsecond or t.tzinfo:
            raise ValueError(f"Bad or duplicate local observation at {t}")
        data[t] = (y, work)
    return data


def features(t, work, data):
    # Forecast issued at midnight. Every lag points to a previous calendar day.
    weeks = [data[t - DAY * k][0] for k in (7, 14, 21, 28) if t - DAY * k in data]
    if not weeks:
        return None
    typical = sum(weeks) / len(weeks)
    weekly = data.get(t - DAY * 7, (typical,))[0]
    yesterday = data.get(t - DAY, (typical,))[0]
    angle = t.timetuple().tm_yday * 2 * np.pi / 365.25
    slot = [0.] * 48
    slot[24 * work + t.hour] = 1.
    return weekly, [weekly, typical, yesterday, len(weeks), np.sin(angle), np.cos(angle),
                    (t - datetime(2011, 1, 1)).days, *slot]


def design(data):
    times, rows, y, baseline = [], [], [], []
    for t, (count, work) in sorted(data.items()):
        pair = features(t, work, data)
        if pair is None:
            continue
        naive, x = pair
        times.append(t)
        rows.append(x)
        y.append(count)
        baseline.append(naive)
    return np.array(times, dtype=object), np.array(rows), np.array(y), np.array(baseline)


def ridge(x, y, future, alpha):
    # Center target separately so that the intercept isn't penalized.
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1
    z = (x - mean) / scale
    weights = np.linalg.solve(z.T @ z + alpha * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return np.maximum(0, y.mean() + ((future - mean) / scale) @ weights)


def metrics(y, predicted):
    err = np.abs(y - predicted)
    return dict(n=len(y), mae=round(float(err.mean()), 3),
                p95=round(float(np.percentile(err, 95)), 3),
                bias=round(float((predicted - y).mean()), 3))


def run(data):
    times, x, y, baseline = design(data)
    train = times < VALID
    valid = (times >= VALID) & (times < TEST)
    test = times >= TEST
    if not all(mask.any() for mask in (train, valid, test)):
        raise ValueError("Missing temporal partition. Use the complete 2011-2012 dataset.")
    scores = {}
    for a in (1, 10, 100, 1000):
        pred = ridge(x[train], y[train], x[valid], a)
        scores[a] = float(np.mean(np.abs(pred - y[valid])))
    best = min(scores, key=scores.get)
    pred = ridge(x[~test], y[~test], x[test], best)
    actual, naive, dates = y[test], baseline[test], times[test]
    rush = np.array([t.hour in (7, 8, 9, 16, 17, 18) and data[t][1] == 1 for t in dates])
    segments = {}
    for name, mask in (("all", np.ones(len(dates), dtype=bool)), ("commute", rush), ("other", ~rush)):
        if mask.any():
            segments[name] = dict(weekly=metrics(actual[mask], naive[mask]),
                                  ridge=metrics(actual[mask], pred[mask]))
    info = dict(train=int(train.sum()), validation=int(valid.sum()), test=int(test.sum()),
                excluded=len(data) - len(times), validation_mae=scores, alpha=best, segments=segments)
    predictions = [(t.isoformat(timespec="minutes"), int(v), round(float(n), 3),
                    round(float(p), 3), round(float(abs(v - p)), 3))
                   for t, v, n, p in zip(dates, actual, naive, pred)]
    return info, predictions


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="UCI bike sharing ZIP or BikeFlow hourly CSV")
    cli.add_argument("--out", type=Path, default=Path("run"))
    args = cli.parse_args()
    info, rows = run(load(args.input))
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out / "metrics.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    with (args.out / "predictions.csv").open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([("hour", "actual", "weekly", "ridge", "absolute_error"), *rows])
    print(json.dumps(info, indent=2))
