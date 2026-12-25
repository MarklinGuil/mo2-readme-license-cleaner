# MO2 Readme License Cleaner

Плагин для Mod Organizer 2: находит в установленных модах файлы LICENSE, README и COPYING (в том числе скрытые `.mohidden`) и перемещает выбранные в Корзину, чтобы они не засоряли список конфликтов.

## Установка

Скопируйте `ReadmeLicenseCleaner.py` в папку `plugins` Mod Organizer 2 и перезапустите MO2. Плагин написан под MO2 2.5.2 (Python 3.12, PyQt6).

## Использование

«Инструменты» (Tools) → «Очистка LICENSE / README». Снимите галочки с файлов, которые нужно оставить, и нажмите «Удалить в Корзину».

Не затрагиваются: файлы, не являющиеся документами (`license.dds`, `License.json`), `Interface\Translations`, папка игры, `overwrite` и моды-ссылки (junction).
