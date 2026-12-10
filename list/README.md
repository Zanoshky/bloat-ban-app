# The Bloat Ban app list

This folder holds the list of preinstalled apps that ships inside Bloat Ban, and the script that builds it.

## Where it comes from

The list and its advice come from
[Universal Android Debloater Next Generation](https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation)
(`resources/assets/uad_lists.json`), by the Universal Debloater Alliance and its contributors. That list is free
software under the GNU General Public License, version 3. This edited copy is under the same licence: see `COPYING`.

## What Bloat Ban changed

- `build_list.py` turns UAD-ng's list into the short form the app reads: Recommended becomes Safe, Advanced becomes
  Careful, Expert stays Expert, Unsafe becomes Keep, and "REMINDER:" in a description becomes "Note:".
- `overrides.json` adds a few packages and makes some labels more careful (Careful, Expert or Keep), with the reason.
  Entries it sets carry `"o": 1` in `packages.json`.
- Since 2026-12-10 the script also reads each Safe entry: when its own text says that removing it breaks a feature,
  the entry becomes Careful and keeps that sentence as the reason. Since 2026-12-11 a Safe entry about the SIM, the
  modem or calling becomes Careful too. `reviewed_safe` in `overrides.json` names the entries a person read and
  left Safe. The script stops if a label would get less careful than before.
- `packages.json` is the result, exactly as the app ships it.

To build it again, put UAD-ng's `uad_lists.json` at `research/data/uad_lists.json` beside a `data` folder holding
`overrides.json` and `build_list.py`, then run `python3 -I data/build_list.py`.

## The daily update

Once a day, unless it is turned off, the app downloads UAD-ng's list and
[MuntashirAkon's android-debloat-list](https://github.com/MuntashirAkon/android-debloat-list) (GNU AGPL, version 3)
straight from their own pages, and merges them on the phone. It adds packages it does not know and can only make a
label more careful. Nothing about the phone is sent anywhere.

## Fixes

If a label or a description is wrong, please fix it upstream in UAD-ng so every tool gets it, or
[report it here](https://zanoshky.github.io/bloat-ban-app/report.html).
