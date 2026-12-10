# jatak_watch.py

Watches the JaTak offers at DetFisk (https://detfisk.dk/jatak) and sends a mail when a new offer appears. Runs from cron every 5 minutes on `rpi-debs-admin`. There is no web page; the only output is the mail and a log line when something changes.

## Usage

```console
python3 jatak_watch.py                  # normal run (cron)
python3 jatak_watch.py --dry-run        # print the mail instead of sending it; state is not saved
python3 jatak_watch.py --file page.html # parse a saved page instead of fetching
python3 jatak_watch.py --test-mail      # send a test mail and stop
```

Prerequisites:

- Python 3, standard library only.
- `msmtp` with a working `~/.msmtprc` (on Admin a copy of the GPS Pi's Gmail setup, log in `~/.msmtp.log`).
- `~/.config/jatak/jatak.conf` (mode 600), made from `jatak.conf.example`. It is outside Git because the repo is public.

### Configuration (`~/.config/jatak/jatak.conf`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `MAIL_TO` | – (required) | Recipient |
| `MAIL_FROM` | msmtp's own `from` | Optional `From` header |
| `URL` | `https://detfisk.dk/jatak` | Page to watch |

The config path can be changed with the environment variable `JATAK_CONFIG`. Data goes to `~/JaTak/state.json`.

## What the Script Does

### Step 1 – Fetch

Fetches the page with `urllib` (30 s timeout, `Accept-Language: da`). One request per run.

If the fetch fails, the run counts consecutive failures in the state file and exits 1. After 12 failures in a row (about one hour) it sends one mail "siden kan ikke hentes", and one "siden virker igen" when a fetch works again.

### Step 2 – Parse

An `HTMLParser` collects every `<div data-entity-type="Product">` on the page: `data-entity-id`, `data-url`, the text of `h3.title`, `.eyecatcher`, `.description` and the first `span.value` (the price). This is the markup of DetFisk's shop platform (Piranya); it was checked on a catalog page with real products, because the JaTak page had no offers when the script was written.

DetFisk sets the shop price of JaTak offers to `0 kr.` and writes the real price in the title (for example `1 x tapas til 2 pers. 275,-`). Since v1.1 a price without any digit other than 0 is ignored, and an amount from the title (`275,-`, `99 kr`, `12,50 kr.`) is shown as `Pris: 275 kr.` instead. If the title has no amount, no price line is shown.

The result is one of:

| Status | When |
| --- | --- |
| `tilbud` | One or more products were found |
| `ingen` | No products, and the page contains "Der blev ikke fundet nogen produkter" |
| `ukendt` | Neither. The page has probably changed. One mail "siden har ændret udseende" is sent (not repeated until the page is readable again), and the run exits 2 |

### Step 3 – Compare and mail

The current products are compared with `active` in the state file, using the product id (or the title if there is no id).

- **New offers** (not active last time) give one mail. The subject is the first new offer's title and price, plus "(+N mere)" if there are more. The body lists each new offer with price, eyecatcher, description and link, then any offers that were already active.
- **Offers that are gone** are only logged ("tilbud slut"). If the same offer comes back later, it counts as new and is mailed again.
- **Unchanged offers** give no mail and no log line, so the log only grows when something happens.

If sending fails, the new offers are not saved as seen, so the next run tries again.

### Step 4 – Save state

`~/JaTak/state.json` is written atomically (temp file + `os.replace`). It holds the active offers, the failure counter, the two "already mailed" flags and the time and status of the last good run. `--dry-run` never writes it.

## Notes

- The log is cron's output (`~/JaTak/jatak.log`), one line per event, so it stays small.
- Tested on 2026-12-09 with the real (empty) JaTak page and with a catalog page standing in for offers, through these steps: no offer, offer appears (1 mail), same offer again (no mail), offer gone, offer back (mail), unknown layout twice (1 warning), msmtp missing (logged, offer not marked as seen).
- When the first real JaTak offer appears, check that the mail looks right; the JaTak page could in theory use slightly different markup than the catalog pages.
- Output and mails are in Danish.
