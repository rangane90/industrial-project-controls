# P06 | A real road-project cost signal

[Live case](https://rangane90.github.io/rangane90/project-controls/real-data/) · [Original fictional PO-017 demo](https://rangane90.github.io/rangane90/project-controls/)

**Decision:** When does spending below plan hide unfavorable cost performance? At the May 2012 checkpoint for P06 Urban Road Reconstruction, actual cost was **$395,290.99 below** the time-phased spending plan, but **$451,913.87 above** the value earned. That points to a cost-performance issue worth investigating, not to an automatic allocation or recovery decision.

| May 2012 cumulative measures | Source dollars ($) |
|---|---:|
| Planned value (PV) | 1,937,707.82 |
| Earned value (EV) | 1,090,502.95 |
| Actual cost (AC) | 1,542,416.82 |
| Spend versus plan (AC − PV) | −395,290.99 |
| Cost variance (EV − AC) | −451,913.87 |
| Schedule variance (EV − PV) | −847,204.87 |
| CPI / SPI, dimensionless | 0.707 / 0.563 |

## Source and claims

- The primary dataset is Brett Thiele, Michael Ryan, and Alireza Abbasi, [Project Portfolio Dataset v2](https://doi.org/10.6084/m9.figshare.12998822.v2), described in the [data paper](https://doi.org/10.1016/j.dib.2020.106659). The immediate source is the **processed**, 76-project-month panel `code/evm_monthly_summary.xlsx` in the [Sancho Val, Cajal Hernando, and Martínez de Baños research supplement](https://doi.org/10.5281/zenodo.23033890). The supplement identifies its raw input as Thiele et al. v2 and licenses code and derived files [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original contractor workbook was unavailable for direct inspection from this environment; this analysis reconciles to the processed panel, not the contractor ledger.
- **Observed in the published panel:** P06, 14 reporting months from October 2011 to November 2012, with monthly cumulative PV, EV, AC, and a $3,194,691.68 BAC. Monthly date cells are bucket labels, not exact event times. Amounts retain the source’s dollar notation; no currency conversion or currency-code inference.
- **Derived here:** The three gaps and two ratios above. The dollar-valued schedule variance is not a time delay; EV/BAC is not physical completion. There is no measured cause, delay recovery, intervention, or savings claim. Do not mix the supplement's processed figures with separate project summary totals from the original publication.
- **Verification:** All 42 period increments reconcile to changes in cumulative amounts within $0.01 (maximum absolute residual $0.0000000007); panel CPI and SPI match recomputed values within one part per million; final cumulative PV equals the panel BAC. Numeric columns are preserved through analysis; displayed money rounds independently. The final row is not assumed to be financial close-out. The only changes to the data are project selection, ratio and variance calculation, and publishing this small presentation.

## Reproduce

From the repository root with Python 3.12:

```sh
python3 -m pip install -r real_data/requirements.txt
python3 real_data/analyze.py --download --output /tmp/project-controls-real-data.html
python3 -m unittest discover -s real_data -p 'test_analyze.py' -v
```

For offline use download [the public supplement archive](https://zenodo.org/records/23033890/files/code.zip?download=1), then use `--archive /path/to/code.zip` instead of `--download`. Both archive and workbook SHA-256 digests are pinned in `analyze.py`. The optional source test uses `CONTROLS_ARCHIVE=/path/to/code.zip python3 -m unittest discover -s real_data -p 'test_analyze.py' -v`. The workbook is not bundled. The generated site runs without network dependencies; outbound navigation requires internet.

[Inventory real-data case](https://rangane90.github.io/rangane90/inventory/real-data/) · [Backlog real-data case](https://rangane90.github.io/rangane90/backlog/real-data/). These are independent datasets, not one observed purchase-order chain.
