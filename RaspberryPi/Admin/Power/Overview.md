# Power Overview

Scrapers for Power.dk that track outlet and clearance products and show what is new since the last run. Each script has a matching `.md` file (same base name).

---

| Script | Doc | Summary |
| --- | --- | --- |
| `Outlet.py` | [Outlet.md](Outlet.md) | Outlet products in POWER Lyngby and POWER Vesterport (mobile phones, laptops, desktop PCs). Output: `power_outlet_varer.csv`, `power_outlet_set.json`. |
| `power_report.py` | [power_report.md](power_report.md) | Runs both scrapers every two hours from cron, builds an HTML page (current products, new in the last 24 hours) and uploads it to dragic.com. |
| `ftp-upload.conf.example` | – | Template for `~/.config/ftp-upload/power.conf` (account `power@dragic.com`). |
| `Restsalg.py` | [Restsalg.md](Restsalg.md) | Products in the clearance campaign "PC, tablet og gaming" (laptops, desktop PCs, business PCs, RePOWER laptops), with a count per category. Output: `power_restsalg_varer.csv`, `power_restsalg_set.json`. |

---

## Notes

- **Run as a normal user, no sudo.** Needs Python 3 and `requests` (`sudo apt install python3-requests` on Raspberry Pi OS).
- **Output in `~/Power`:** the CSV/JSON files are written to `~/Power` (`BASE_DIR` at the top of each script) wherever the script is run from (cron included), so data stays out of the Git clone. `.gitignore` still ignores them in case an older copy writes here.
- The two scripts share most of their code (copied, not imported), so a fix in one usually belongs in the other too.
