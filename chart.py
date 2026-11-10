"""Plot an observed failure case with plain SVG. Run after forecast.py."""
import csv
from pathlib import Path


def chart(rows):
    hours = {int(r["hour"][11:13]): r for r in rows if r["hour"].startswith("2012-10-30T")}
    if not hours:
        raise ValueError("Selected case is absent")
    x = lambda h: 64 + 36 * h
    y = lambda n: 330 - 0.225 * n
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 936 416" role="img">',
           '<title>October 30, 2012. Both methods overestimate the evening peak.</title>',
           '<rect width="936" height="416" rx="14" fill="#101d2c"/>',
           '<g font-family="system-ui,sans-serif" fill="#dae6f1" font-size="14">',
           '<text x="34" y="40" font-weight="700" font-size="23">The commute that never peaked</text>',
           '<text x="34" y="68">30 Oct 2012   /   rentals per hour</text>']
    for n in range(0, 1001, 200):
        out.append(f'<path d="M64 {y(n)}H892" stroke="#304254"/>')
        out.append(f'<text x="52" y="{y(n)+5}" text-anchor="end">{n}</text>')
    for h in range(0, 24, 3):
        out.append(f'<text x="{x(h)}" y="355" text-anchor="middle">{h:02d}:00</text>')
    for i, (key, label, color) in enumerate([
        ("weekly", "Last week", "#a9bace"), ("ridge", "Ridge", "#ffae6c"), ("actual", "Observed", "#64e8cf")
    ]):
        out.append(f'<text x="{548+122*i}" y="48" fill="{color}" font-weight="600">{label}</text>')
        for h in sorted(hours):
            v = y(float(hours[h][key]))
            if h-1 in hours:
                prev = y(float(hours[h-1][key]))
                out.append(f'<path d="M{x(h-1)} {prev:.2f}L{x(h)} {v:.2f}" stroke="{color}" stroke-width="3"/>')
            out.append(f'<circle cx="{x(h)}" cy="{v:.2f}" r="3" fill="{color}"/>')
    out.append('<text x="34" y="394" fill="#b4c6da">Gaps indicate unreported hours. Source: UCI Bike Sharing, H. Fanaee-T (CC BY 4.0).</text></g></svg>')
    return "\n".join(out)


if __name__ == "__main__":
    with open("run/predictions.csv", encoding="utf-8") as file:
        Path("failure.svg").write_text(chart(csv.DictReader(file)), encoding="utf-8")
