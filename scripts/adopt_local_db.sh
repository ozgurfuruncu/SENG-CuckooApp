#!/bin/sh
# Run explicitly inside the development db container after backing up the volume.
set -eu
password=$(cat /owner/password)
test "${#password}" -eq 64
printf '%s\n%s\n' "$password" "$password" |
  psql -X -v ON_ERROR_STOP=1 -U cuckoo -d cuckoo -c '\password cuckoo'
