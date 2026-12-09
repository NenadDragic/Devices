# Copy Loppe Files To Nas

DSM task (disabled) that fetches the Loppe `.csv` files and then the `.txt` files (including `status.txt`) from the Loppe host with `rsync`, using a dedicated SSH key. It is kept here as it exists in DSM; it was not in git until 2026-12-09.

## Command

```bash
set -e
rsync -rtvm \
  --exclude='.*/' --include='*/' --include='*.csv' --exclude='*' \
  -e "ssh -i /var/services/homes/ElBosso/.ssh/id_ed25519_loppe -o IdentitiesOnly=yes -o BatchMode=yes" \
  admina@192.168.1.215:./ /volume1/Dragic/Rap/Loppe/

rsync -rtvm --include='*/' --include='*.txt' --exclude='*' -e "ssh -i ... (same)" \
  admina@192.168.1.215:./ /volume1/Dragic/Rap/Loppe/
```

## Notes

- Runs as `ElBosso`, daily 09:06, **disabled** in DSM.
- Uses the old address `192.168.1.215` and the key `id_ed25519_loppe`. The source is `./`, i.e. whatever directory the key's account lands in on the remote host.
- Replaced by [`../Hent - Loppe.sh`](../Hent%20-%20Loppe.md) (`10.0.0.215`, ElBosso's normal key), which is in git but not set up as a DSM task.
