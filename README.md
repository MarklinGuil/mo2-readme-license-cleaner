# MO2 Readme License Cleaner

A Mod Organizer 2 plugin that finds LICENSE, README, COPYING, NOTICE and license EXCEPTIONS files in your installed mods (including hidden `.mohidden` ones) and hides the ones you select under unique names, so they no longer clutter the conflict list. The files stay in their mod folders. Moving them to the Recycle Bin is available as an option.

## Installation

Download the plugin from [Nexus Mods](https://www.nexusmods.com/skyrimspecialedition/mods/205199) or from this repository, then copy `ReadmeLicenseCleaner.py` into Mod Organizer 2's `plugins` folder and restart MO2. For a translated interface, also copy the `.qm` file for your language from `translations` into MO2's `translations` folder. Written for MO2 2.5.2 (Python 3.12, PyQt6).

## Usage

Open **Tools → Clean LICENSE / README files**, uncheck anything you want to leave as it is, choose a mode and confirm. Nothing is changed before that. The chosen mode is remembered.

- **Rename and hide** (default): `LICENSE` becomes `LICENSE.<mod name>.mohidden`. The name is different in every mod, so hidden files do not conflict with each other. To undo, rename the file back.
- **Move to Recycle Bin**: also offers files that were renamed earlier.

MO2 marks mods that contain hidden files with an icon. If you redistribute mods or a modpack, keep the license files and restore their original names.

After installing or updating mods, run it again to clean up new files.

## Translations

Available: English, Russian (by subirs). More translations are welcome as pull requests:

1. Copy `translations/ReadmeLicenseCleaner.ts` to `translations/ReadmeLicenseCleaner_<language>.ts`, for example `ReadmeLicenseCleaner_ru.ts`.
2. Translate it in Qt Linguist or a text editor. Keep placeholders such as `{count}` unchanged.
3. Compile it with `lrelease` and include both the `.ts` and `.qm` files.

To use or test a translation, copy the `.qm` file into the `translations` folder of Mod Organizer 2 and restart MO2. The plugin follows the language selected in MO2. The option description in MO2's plugin settings always stays in English, because MO2 reads it before loading translations.

## What it leaves alone

- Files that are not documents, such as `license.dds` or `License.json`
- `Interface\Translations`
- The game folder and `overwrite`
- Mod folders that are links (junctions or symlinks)

## Credits

- **subirs** ([64Saratov](https://github.com/64Saratov)): Russian translation, testing and the performance report

## License

[MIT](LICENSE)
