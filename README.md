# MO2 Readme License Cleaner

A Mod Organizer 2 plugin that finds LICENSE, README and COPYING files in your installed mods (including hidden `.mohidden` ones) and moves the ones you select to the Recycle Bin, so they no longer clutter the conflict list.

## Installation

Download the plugin from [Nexus Mods](https://www.nexusmods.com/skyrimspecialedition/mods/205199) or from this repository, then copy `ReadmeLicenseCleaner.py` into Mod Organizer 2's `plugins` folder and restart MO2. Written for MO2 2.5.2 (Python 3.12, PyQt6).

## Usage

Open **Tools → Clean LICENSE / README files**, uncheck anything you want to keep, and click **Move to Recycle Bin**. Nothing is removed until you confirm.

After installing or updating mods, run it again to clean up new files.

## What it leaves alone

- Files that are not documents, such as `license.dds` or `License.json`
- `Interface\Translations`
- The game folder and `overwrite`
- Mod folders that are links (junctions or symlinks)

## License

[MIT](LICENSE)
