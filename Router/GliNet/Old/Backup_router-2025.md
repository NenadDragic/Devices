# Backup_router-2025

The version of `Backup.sh` that was on the router until 2026-12-09 (file date 2025-07-08). It was never in git; git only had the rewritten v1.1 in the parent folder. Saved here before the file was deleted from the router.

It pushed the router's home folder to the NAS with `sshpass`, reading the NAS password from `/root/Adm/pw_nas.txt` through a named pipe `/tmp/pw_pipe`:

```sh
mkfifo /tmp/pw_pipe
cat ../root/Adm/pw_nas.txt > /tmp/pw_pipe & sudo sshpass -f /tmp/pw_pipe sudo rsync -av ~ -e "ssh -l Debian_Backup" nas.dragic.com::NetBackup/Muddi-E750/$(date +%Y-%m-%d)
rm /tmp/pw_pipe
exit
```

## Notes

- Not used: its cron line (Fridays 12:00) was commented out, and removed from the crontab on 2026-12-09. The router backup is now pulled by `rpi-debs-admin` (`RaspberryPi/Admin/Router/Backup_Router.sh`) and the router makes its own config backup with `sysupgrade -b`.
- The fixed pipe name and the missing error handling are what v1.1 in the parent folder fixes.
