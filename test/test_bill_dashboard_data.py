# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""Data behind the bill dashboard: tariff classes, VAT and weighted means.

An end use's MWh pay the tariffs of the sector TIMES books them in, and PyPSA's
profiles take TIMES's split of the same end use. The residential share pays VAT on
energy and distribution. A group without a price at the connection point must not
pull the volume-weighted price down.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.walloon_scripts.bill_dashboard_data import (
    _wavg,
    pypsa_class_split,
    run_label,
    standalone_html,
    vat,
)


def _tg() -> pd.DataFrame:
    rows = [("RSD", "households_services", 4.0), ("COM", "households_services", 6.0),
            ("RSD", "ev_home_work", 1.0), ("COM", "ev_home_work", 1.0), ("TRA", "ev_road", 2.0),
            ("IND", "industry", 5.0), ("AGR", "agriculture", 0.1),
            ("RSD", "heat_pumps", 3.0), ("COM", "heat_pumps", 1.0)]
    return pd.DataFrame([dict(year=2030, sector=s, end_use=e, twh=v) for s, e, v in rows])


def test_profiles_take_times_split_of_their_end_use():
    sp = _tg().pipe(pypsa_class_split).set_index(["group", "cls"]).share
    assert sp[("households_services", "RSD")] == pytest.approx(0.4)
    # home charging pays residential tariffs; work charging and road charging pay services tariffs
    assert sp[("ev", "RSD")] == pytest.approx(0.25) and sp[("ev", "COM")] == pytest.approx(0.75)
    assert sp[("industry_hv", "IND")] == 1.0 and sp[("agriculture", "COM")] == 1.0
    assert sp[("heat_pumps", "RSD")] == pytest.approx(0.75)


def test_residential_share_pays_vat_on_energy_and_distribution():
    tar = pd.DataFrame({"vat_rate": [0.06, 0.0], "vat_delivery": [8.9, 0.0], "vat_distribution": [5.4, 0.0]},
                       index=["RSD", "COM"])
    shares = pd.Series({"RSD": 0.25, "COM": 0.75})
    # TIMES: the workbook's VAT on the CWaPE components is kept whole
    assert vat(shares, tar, 100.0, None) == pytest.approx(0.25 * (6.0 + 8.9))
    # PyPSA: its own distribution replaces CWaPE's, so the VAT on that part is recomputed
    assert vat(shares, tar, 100.0, 50.0) == pytest.approx(0.25 * (0.06 * 150.0 + 8.9 - 5.4))


def test_a_group_without_a_price_does_not_pull_the_mean_down():
    df = pd.DataFrame({"twh": [3.0, 1.0], "k": [90.0, np.nan], "p_hv": [80.0, 70.0]})
    m = _wavg(df, ["k", "p_hv"])
    assert m.k == pytest.approx(90.0)
    assert m.p_hv == pytest.approx(77.5)


def test_the_file_version_carries_its_tables_intact():
    tables = {"stack": pd.DataFrame({"id": ["TIMES|all|2030|total"], "note": ["ends </script> here"]})}
    html = standalone_html("<p>page</p>", tables, "t")
    payload = html.split('id="dash-data">', 1)[1].split("</script>", 1)[0]
    assert json.loads(payload)["stack"]["rows"][0]["note"] == "ends </script> here"
    assert '<div id="dash-root">\n<p>page</p>' in html


def test_a_run_without_run_json_is_named_after_its_folder(tmp_path):
    run = tmp_path / "scen_x"
    run.mkdir()
    assert run_label(run, Path("t/run_1910.vd")) == "PyPSA run scen_x; TIMES run run_1910."
