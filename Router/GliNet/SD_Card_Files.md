# SD_Card_Files - list the photos and RO videos on the SD card

Run by hand on the router. Lists `/mnt/sda1/DCIM/Photo/` and `/mnt/sda1/DCIM/Movie/RO/` with a separator line. Read-only.

```sh
sh /root/Scripts/SD_Card_Files.sh
```

## Script

```shell
#!/bin/sh

ls /mnt/sda1/DCIM/Photo/
echo "----------------------------------------"
ls /mnt/sda1/DCIM/Movie/RO/
```
