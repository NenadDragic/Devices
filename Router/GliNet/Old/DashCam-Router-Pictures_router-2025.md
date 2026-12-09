# DashCam-Router-Pictures_router-2025

The version of `DashCam-Router-Pictures.sh` that ran on the router until 2026-12-09 (file date 2025-05-09, every 5 minutes from cron). It was never in git; git had the rewritten v1.1 (2026-11-13) in the parent folder, which replaced it on the router on 2026-12-09. Saved here so the version that actually ran is kept.

Difference to v1.1: this version downloads with `wget -P` straight into `/mnt/sda1/DCIM/Photo`. If a download fails half-way, the partial file stays there, is never fetched again (the file "exists"), and is copied on to the NAS and the USB disk by `rpi-debs-admin`. v1.1 downloads into `/mnt/sda1/.dashcam-part/Photo` and moves the file into `DCIM/Photo` only when `wget` succeeded and the file is not empty.

See [`../DashCam-Router-Pictures.md`](../DashCam-Router-Pictures.md) for what the script does.
