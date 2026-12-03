# DNSSEC Overview

Daily DNS health check of dragic.com and related domains on the Raspberry Pi `admin`: check, turn the result into an HTML page, upload it to dragic.com. Each script has a matching `.md` file (same base name).

The two check scripts are copies of the ones in the `Web_source` repo (`Scripts/Bash/`), so that everything `admin` runs is in this folder.

---

| Script | Doc | Summary |
| --- | --- | --- |
| `Dns_Sundhedstjek.sh` | [Dns_Sundhedstjek.md](Dns_Sundhedstjek.md) | Checks DNSSEC, DMARC, CAA and SPF for seven domains over DNS-over-HTTPS and prints OK / warning / critical per check. |
| `Dns_Sundhedstjek_html.sh` | [Dns_Sundhedstjek_html.md](Dns_Sundhedstjek_html.md) | Turns the text output into a styled HTML status page (`OUTFILE`). |
| `FTP-Upload-Web.sh` | [FTP-Upload-Web.md](FTP-Upload-Web.md) | Uploads `~/DNSSEC/index.html` to dragic.com. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/dnssec.conf`. |

## Crontab (admina)

The working folder `/home/admina/DNSSEC` holds the daily text reports, `index.html` and `Old/`:

```cron
00 02 * * * cd /home/admina/DNSSEC && /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/Dns_Sundhedstjek.sh > "Sundhedscheck-$(date +\%F).txt" 2>&1
05 02 * * * cd /home/admina/DNSSEC && OUTFILE=/home/admina/DNSSEC/index.html /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/Dns_Sundhedstjek_html.sh "Sundhedscheck-$(date +\%F).txt" >> /var/log/DNSSEC_html_job.log 2>&1 && { date; /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/FTP-Upload-Web.sh; } >> /var/log/DNSSEC_ftp_upload.log 2>&1
10 02 * * * cd /home/admina/DNSSEC && mv "Sundhedscheck-$(date +\%F).txt" Old/ >> /var/log/DNSSEC_move_job.log 2>&1
```

---

## Notes

- Until December 2026 `admin` ran an older Danish copy (`Sundhedstjech.sh`). The logic is the same; the English version prints English text, which `Dns_Sundhedstjek_html.sh` also reads.
- A change to the check scripts belongs in both this folder and `Web_source`, or one of the copies should be removed.
