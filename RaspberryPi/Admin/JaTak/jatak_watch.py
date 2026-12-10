#!/usr/bin/env python3
# Version:      1.1
# Date:         2026-12-10
# Test Run:     2026-12-10 lap-debd-daily-lap (--file --dry-run)
# Developper:   Nenad(a)dragic(.)com
"""
jatak_watch.py - holder øje med JaTak-tilbud hos DetFisk og sender en mail,
når der kommer et nyt tilbud.

Køres fra cron hvert 5. minut. Henter https://detfisk.dk/jatak, finder
produkterne på siden og sammenligner med sidste kørsel (~/JaTak/state.json).
Der sendes kun mail, når et tilbud dukker op, som ikke var der ved sidste
kørsel - ikke hvert 5. minut, så længe det samme tilbud står der.

Der sendes også én advarsel, hvis siden ikke kan hentes i en time, eller hvis
siden har skiftet udseende, så scriptet ikke længere kan se, om der er tilbud.

Mail sendes med msmtp (~/.msmtprc). Modtageren står i en fil uden for Git:
    mkdir -p ~/.config/jatak
    cp jatak.conf.example ~/.config/jatak/jatak.conf
    chmod 600 ~/.config/jatak/jatak.conf      # og udfyld MAIL_TO

Brug:
    jatak_watch.py                  # normal kørsel (cron)
    jatak_watch.py --dry-run        # vis mailen i stedet for at sende den
    jatak_watch.py --file side.html # læs en gemt side i stedet for at hente
    jatak_watch.py --test-mail      # send en testmail og stop

Kun Pythons standardbibliotek bruges.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from html.parser import HTMLParser

URL_DEFAULT = "https://detfisk.dk/jatak"
BASE_URL = "https://detfisk.dk"
CONFIG = os.path.expanduser(os.environ.get("JATAK_CONFIG", "~/.config/jatak/jatak.conf"))
DATA_DIR = os.path.expanduser("~/JaTak")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
EMPTY_MARKER = "Der blev ikke fundet nogen produkter"
FETCH_TIMEOUT = 30
FAIL_MAIL_AFTER = 12          # 12 fejl i træk á 5 min = 1 time
USER_AGENT = "Mozilla/5.0 (X11; Linux aarch64) jatak-watch/1.0"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    print(f"[{now()}] {msg}", flush=True)


# ------------------------------------------------------------------ config
def read_config(path):
    """Læser KEY=VALUE-linjer (shell-stil, valgfrie anførselstegn)."""
    cfg = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip("'\"")
    except FileNotFoundError:
        sys.exit(f"FEJL: mangler {path} – kopiér jatak.conf.example dertil, "
                 f"udfyld MAIL_TO og kør: chmod 600 {path}")
    if not cfg.get("MAIL_TO"):
        sys.exit(f"FEJL: MAIL_TO mangler i {path}")
    return cfg


# ------------------------------------------------------------------ parsing
class ProductParser(HTMLParser):
    """Finder produkter: <div data-entity-type="Product" data-entity-id=…>
    med h3.title, .eyecatcher, .description og p.price (.value)."""

    FIELDS = ("title", "eyecatcher", "description", "price")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.products = []
        self.cur = None           # produktet vi er inde i
        self.depth = 0            # div-dybde inde i produktet
        self.field = None         # felt vi samler tekst til
        self.field_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if self.cur is None:
            if tag == "div" and a.get("data-entity-type") == "Product":
                self.cur = {"id": a.get("data-entity-id", ""),
                            "url": a.get("data-url", ""),
                            "title": "", "eyecatcher": "", "description": "", "price": ""}
                self.depth = 1
            return
        if tag == "div":
            self.depth += 1
        if self.field:
            self.field_depth += 1
            return
        if tag == "h3" and "title" in classes:
            self.field, self.field_depth = "title", 1
        elif tag == "div" and "eyecatcher" in classes:
            self.field, self.field_depth = "eyecatcher", 1
        elif tag == "div" and "description" in classes:
            self.field, self.field_depth = "description", 1
        elif tag == "span" and "value" in classes and not self.cur["price"]:
            self.field, self.field_depth = "price", 1

    def handle_endtag(self, tag):
        if self.cur is None:
            return
        if self.field:
            self.field_depth -= 1
            if self.field_depth == 0:
                self.field = None
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                for k in self.FIELDS:
                    self.cur[k] = " ".join(self.cur[k].split())
                if self.cur["id"] or self.cur["title"]:
                    self.products.append(self.cur)
                self.cur = None

    def handle_data(self, data):
        if self.cur is not None and self.field:
            self.cur[self.field] += " " + data


def parse(html):
    """Returnerer (produkter, status). status: 'tilbud', 'ingen' eller 'ukendt'."""
    p = ProductParser()
    p.feed(html)
    if p.products:
        return p.products, "tilbud"
    if EMPTY_MARKER in html:
        return [], "ingen"
    return [], "ukendt"


def key(prod):
    return prod["id"] or prod["title"]


# ------------------------------------------------------------------ hent / state / mail
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept-Language": "da"})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"active": {}, "fails": 0, "fail_mailed": False, "layout_mailed": False}


def save_state(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_FILE)


def send_mail(cfg, subject, body, dry_run):
    msg = EmailMessage()
    msg["To"] = cfg["MAIL_TO"]
    if cfg.get("MAIL_FROM"):
        msg["From"] = cfg["MAIL_FROM"]
    msg["Subject"] = subject
    msg.set_content(body)
    if dry_run:
        print("----- DRY RUN: mail der ville blive sendt -----")
        print(f"Til: {cfg['MAIL_TO']}\nEmne: {subject}\n\n{body}")
        print("-----------------------------------------------")
        return True
    try:
        r = subprocess.run(["msmtp", "-t"], input=msg.as_bytes(), timeout=120,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"FEJL: kunne ikke køre msmtp: {e}")
        return False
    if r.returncode != 0:
        log(f"FEJL: msmtp exit {r.returncode}: {r.stdout.decode(errors='replace').strip()}")
        return False
    return True


# v1.1: DetFisk sætter shop-prisen til 0 kr. på JaTak-tilbud og skriver den rigtige
# pris i titlen (fx "1 x tapas til 2 pers. 275,-"). En pris på 0 vises derfor ikke;
# i stedet bruges et beløb fra titlen, hvis der er et.
TITLE_PRICE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:,-|kr\.?)", re.I)


def price_of(prod):
    p = (prod.get("price") or "").strip()
    if p and re.search(r"[1-9]", p):
        return p
    m = TITLE_PRICE.search(prod.get("title") or "")
    return f"{m.group(1)} kr." if m else ""


def describe(prod):
    lines = [f"• {prod['title'] or '(uden titel)'}"]
    if price_of(prod):
        lines.append(f"  Pris: {price_of(prod)}")
    if prod["eyecatcher"]:
        lines.append(f"  {prod['eyecatcher']}")
    if prod["description"]:
        lines.append(f"  {prod['description']}")
    if prod["url"]:
        lines.append(f"  {BASE_URL}{prod['url']}" if prod["url"].startswith("/") else f"  {prod['url']}")
    return "\n".join(lines)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description="Mail ved nye JaTak-tilbud hos DetFisk")
    ap.add_argument("--dry-run", action="store_true", help="vis mail i stedet for at sende")
    ap.add_argument("--file", help="læs en gemt HTML-side i stedet for at hente")
    ap.add_argument("--test-mail", action="store_true", help="send en testmail og stop")
    args = ap.parse_args()

    cfg = read_config(CONFIG)
    url = cfg.get("URL", URL_DEFAULT)

    if args.test_mail:
        ok = send_mail(cfg, "JaTak-overvågning: testmail",
                       f"Testmail fra jatak_watch.py ({now()}).\nOvervåger: {url}\n",
                       args.dry_run)
        log("testmail sendt" if ok else "testmail fejlede")
        return 0 if ok else 1

    state = load_state()

    # --- hent
    try:
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                html = f.read()
        else:
            html = fetch(url)
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        state["fails"] = state.get("fails", 0) + 1
        log(f"kunne ikke hente {url} ({state['fails']} gang(e) i træk): {e}")
        if state["fails"] >= FAIL_MAIL_AFTER and not state.get("fail_mailed"):
            if send_mail(cfg, "JaTak-overvågning: siden kan ikke hentes",
                         f"{url} har ikke kunnet hentes i {state['fails']} forsøg i træk "
                         f"(ca. {state['fails'] * 5} min).\nSidste fejl: {e}\n\n"
                         "Du får besked igen, når den virker.", args.dry_run):
                state["fail_mailed"] = True
        if not args.dry_run:
            save_state(state)
        return 1

    if state.get("fail_mailed"):
        send_mail(cfg, "JaTak-overvågning: siden virker igen",
                  f"{url} kan hentes igen efter {state.get('fails', 0)} fejl.", args.dry_run)
    state["fails"], state["fail_mailed"] = 0, False

    # --- fortolk
    products, status = parse(html)
    if status == "ukendt":
        log("siden har hverken produkter eller 'ingen produkter'-teksten – layout ændret?")
        if not state.get("layout_mailed"):
            if send_mail(cfg, "JaTak-overvågning: siden har ændret udseende",
                         f"{url} kunne hentes, men scriptet kan ikke se, om der er tilbud.\n"
                         "Hverken produkter eller teksten 'Der blev ikke fundet nogen "
                         "produkter' blev fundet. Scriptet skal nok rettes.", args.dry_run):
                state["layout_mailed"] = True
        if not args.dry_run:
            save_state(state)
        return 2
    state["layout_mailed"] = False

    # --- sammenlign
    old = state.get("active", {})
    current = {key(p): p for p in products}
    new = [p for k, p in current.items() if k not in old]
    gone = [old[k] for k in old if k not in current]

    for p in gone:
        log(f"tilbud slut: {p.get('title')}")
    if new:
        titles = ", ".join(p["title"] for p in new)
        subject = (f"JaTak hos DetFisk: {new[0]['title']}"
                   + (f" – {price_of(new[0])}" if price_of(new[0]) and price_of(new[0]) not in new[0]["title"] else "")
                   + (f" (+{len(new) - 1} mere)" if len(new) > 1 else ""))
        body = ("Nyt JaTak-tilbud hos DetFisk:\n\n"
                + "\n\n".join(describe(p) for p in new)
                + f"\n\nSe tilbuddet: {url}\n")
        others = [p for k, p in current.items() if k in old]
        if others:
            body += "\nOgså stadig aktive:\n" + "\n".join(f"• {p['title']}" for p in others) + "\n"
        if send_mail(cfg, subject, body, args.dry_run):
            log(f"mail sendt – nye tilbud: {titles}")
        else:
            # ikke gemt som set, så der prøves igen om 5 min
            for p in new:
                current.pop(key(p), None)

    state["active"] = current
    state["last_ok"] = now()
    state["last_status"] = status
    if not args.dry_run:
        save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
