"""Verify both ingestion routes as well as chart gaps."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from chart import chart
from forecast import load


class InputTests(unittest.TestCase):
    def test_export_matches_raw_and_ignores_weather_and_outcome_components(self):
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / "raw.zip"
            export = Path(tmp) / "clean.csv"
            with ZipFile(archive, "w") as z:
                z.writestr("hour.csv", "dteday,hr,cnt,workingday,casual,registered,temp\n"
                          "2012-01-03,8,6,1,2,4,0.12\n")
            export.write_text("slot,cnt,workingday,revision,batch\n2012-01-03T08:00,6,1,1,1\n")
            self.assertEqual(load(archive), load(export))

    def test_plot_does_not_connect_non_adjacent_observations(self):
        rows = [dict(hour=f"2012-10-30T{h}:00", actual=2, weekly=4, ridge=3) for h in (12, 14)]
        root = ET.fromstring(chart(rows))
        self.assertEqual(len(root.findall(".//{*}circle")), 6)
        self.assertEqual(len(root.findall(".//{*}path[@stroke-width='3']")), 0)
