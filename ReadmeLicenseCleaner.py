"""MO2 plugin: keeps LICENSE / README files of installed mods out of the conflict list.

Files are renamed to "<name>.<mod>.mohidden" or, optionally, moved to the Recycle Bin.
"""

import os
import re

import mobase
from PyQt6.QtCore import QCoreApplication, QFile, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QLabel, QMessageBox,
    QRadioButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)

HIDDEN_EXT = ".mohidden"
TRASH_SETTING = "use_recycle_bin"

# MO2 loads translations/ReadmeLicenseCleaner_<language>.qm by itself.
# The context is spelled out in every call because pylupdate6 needs a literal.
translate = QCoreApplication.translate

# Documents only: license.dds, readme.nif, License.json etc. are left alone.
DOC_EXTS = {
    "", ".txt", ".md", ".rst", ".rtf", ".pdf", ".doc", ".docx", ".odt",
    ".htm", ".html", ".license", ".licence", ".readme", ".mit",
}

# A whole word or a CamelCase part (SKSEMenuFrameworkLicense),
# but not an accidental match inside a word (BreadMerchant).
NAME_RE = re.compile(
    r"(?:(?<![A-Za-z])(?i:licen[sc]e|lisence|read[ _-]?me)"
    r"|Licen[sc]e|LICEN[SC]E|Lisence|LISENCE|Read[ _-]?[Mm]e|README)"
    r"(?:[sS](?![a-z])|(?![a-z]))"
)

# Common words, so only at the edge of the name: THIRD_PARTY_NOTICES.md and
# CommonLibSSE-NG-EXCEPTIONS.md, but not "Notice Board.txt".
NOTICE_RE = re.compile(
    r"^NOTICES?(?![A-Za-z])"
    r"|(?:(?<![A-Za-z])(?i:notices?)|Notices?|NOTICES?)$"
    r"|(?<![A-Za-z])EXCEPTIONS$"
)



def title():
    # Not a constant: MO2 installs translations after importing the plugin
    return translate("ReadmeLicenseCleaner", "Clean LICENSE / README files")


def strip_suffix(name, suffix):
    if name.lower().endswith(suffix.lower()):
        return name[:-len(suffix)]
    return name


def is_renamed(name, mod):
    """True if this plugin has already given the file its unique hidden name."""
    return name.lower().endswith(f".{mod}{HIDDEN_EXT}".lower())


def is_doc(name):
    name = strip_suffix(name, HIDDEN_EXT)
    ext = os.path.splitext(name)[1].lower()
    # LICENSE-GPL-3.0: ".0" is a version, not an extension
    if ext not in DOC_EXTS and not ext[1:].isdigit():
        return False
    stem = os.path.splitext(name)[0]
    return (
        NAME_RE.search(name) is not None
        or NOTICE_RE.search(stem) is not None
        or stem.lower() == "copying"
    )


def find_docs(mods_path):
    """Return {mod name: [relative paths]}. Does not follow links."""
    result = {}
    with os.scandir(mods_path) as entries:
        mods = sorted(
            (e for e in entries
             if e.is_dir(follow_symlinks=False) and not e.is_junction()),
            key=lambda e: e.name.lower(),
        )
    for mod in mods:
        found = []
        for root, _dirs, files in os.walk(mod.path):
            rel_root = os.path.relpath(root, mod.path)
            # .txt files here are interface translations, not documentation
            if rel_root.lower() == os.path.join("interface", "translations"):
                continue
            found += [
                os.path.normpath(os.path.join(rel_root, f))
                for f in files
                if is_doc(strip_suffix(f, f".{mod.name}{HIDDEN_EXT}"))
            ]
        if found:
            result[mod.name] = sorted(found, key=str.lower)
    return result


def hide(path, mod):
    """Rename to a hidden name that no other mod has. Never overwrites a file."""
    folder, name = os.path.split(path)
    base = strip_suffix(name, HIDDEN_EXT)
    number = 1
    while True:
        # LICENSE and LICENSE.mohidden may sit side by side in one mod
        unique = base if number == 1 else f"{base}.{number}"
        target = os.path.join(folder, f"{unique}.{mod}{HIDDEN_EXT}")
        if not os.path.lexists(target):
            break
        number += 1
    try:
        os.rename(path, target)
    except OSError:
        return False
    return True


def trash(path):
    """Move to the Recycle Bin; never deletes permanently."""
    QFile.moveToTrash(path)
    return not os.path.lexists(path)


class CleanerDialog(QDialog):
    def __init__(self, docs, use_trash=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title())
        self.resize(800, 600)

        self.summary = QLabel()
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        checkable = Qt.ItemFlag.ItemIsUserCheckable
        for mod, files in docs.items():
            parent_item = QTreeWidgetItem(self.tree, [mod])
            parent_item.setFlags(
                parent_item.flags() | checkable | Qt.ItemFlag.ItemIsAutoTristate
            )
            for rel in files:
                item = QTreeWidgetItem(parent_item, [rel])
                item.setFlags(item.flags() | checkable)
                item.setCheckState(0, Qt.CheckState.Checked)
        self.tree.expandAll()

        self.rename_button = QRadioButton(
            translate(
                "ReadmeLicenseCleaner",
                "Rename and hide (files stay in the mod folders)",
            )
        )
        self.trash_button = QRadioButton(
            translate("ReadmeLicenseCleaner", "Move to Recycle Bin")
        )
        (self.trash_button if use_trash else self.rename_button).setChecked(True)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.run_button = buttons.addButton(
            "", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.run_button.setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.tree)
        layout.addWidget(self.rename_button)
        layout.addWidget(self.trash_button)
        layout.addWidget(buttons)

        self.trash_button.toggled.connect(self.update_mode)
        self.update_mode()

    def use_trash(self):
        return self.trash_button.isChecked()

    def update_mode(self):
        """Files that are already renamed are only offered for the Recycle Bin."""
        total = mods = 0
        for i in range(self.tree.topLevelItemCount()):
            mod = self.tree.topLevelItem(i)
            visible = 0
            for j in range(mod.childCount()):
                item = mod.child(j)
                hidden = not self.use_trash() and is_renamed(item.text(0), mod.text(0))
                item.setHidden(hidden)
                visible += not hidden
            mod.setHidden(visible == 0)
            total += visible
            mods += visible > 0
        self.summary.setText(
            translate(
                "ReadmeLicenseCleaner",
                "Files found: {files}, in mods: {mods}. "
                "Uncheck anything you want to leave as it is.",
            ).format(files=total, mods=mods)
        )
        self.run_button.setText(
            translate("ReadmeLicenseCleaner", "Move to Recycle Bin")
            if self.use_trash()
            else translate("ReadmeLicenseCleaner", "Rename and hide")
        )
        self.run_button.setEnabled(total > 0)

    def selected(self):
        for i in range(self.tree.topLevelItemCount()):
            mod = self.tree.topLevelItem(i)
            for j in range(mod.childCount()):
                item = mod.child(j)
                if (not item.isHidden()
                        and item.checkState(0) == Qt.CheckState.Checked):
                    yield mod.text(0), item.text(0)


class ReadmeLicenseCleaner(mobase.IPluginTool):
    def __init__(self):
        super().__init__()
        self._organizer = None
        self._parent = None

    def init(self, organizer):
        self._organizer = organizer
        return True

    def name(self):
        return "Readme License Cleaner"

    def author(self):
        return "Marklin"

    def description(self):
        return translate(
            "ReadmeLicenseCleaner",
            "Hides LICENSE and README files of installed mods under unique names "
            "(or moves them to the Recycle Bin) to keep the conflict list clean.",
        )

    def version(self):
        return mobase.VersionInfo(1, 2, 0)

    def settings(self):
        return [mobase.PluginSetting(
            TRASH_SETTING,
            translate(
                "ReadmeLicenseCleaner",
                "Move files to the Recycle Bin instead of renaming them",
            ),
            False,
        )]

    def displayName(self):
        return title()

    def tooltip(self):
        return self.description()

    def icon(self):
        return QIcon()

    def setParentWidget(self, widget):
        self._parent = widget

    def display(self):
        mods_path = self._organizer.modsPath()

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            docs = find_docs(mods_path)
        finally:
            QApplication.restoreOverrideCursor()

        if not docs:
            QMessageBox.information(
                self._parent,
                title(),
                translate("ReadmeLicenseCleaner", "No files found."),
            )
            return

        saved = bool(self._organizer.pluginSetting(self.name(), TRASH_SETTING))
        dialog = CleanerDialog(docs, saved, self._parent)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        use_trash = dialog.use_trash()
        if use_trash != saved:
            self._organizer.setPluginSetting(self.name(), TRASH_SETTING, use_trash)
        selected = list(dialog.selected())
        if not selected:
            return

        failed, changed = [], set()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for mod, rel in selected:
                path = os.path.join(mods_path, mod, rel)
                if trash(path) if use_trash else hide(path, mod):
                    changed.add(mod)
                else:
                    failed.append(f"{mod}\\{rel}")
        finally:
            QApplication.restoreOverrideCursor()

        for name in changed:
            mod = self._organizer.modList().getMod(name)
            if mod is not None:
                self._organizer.modDataChanged(mod)
        self._organizer.refresh()

        if use_trash:
            text = translate("ReadmeLicenseCleaner", "Moved to Recycle Bin: {count}.")
        else:
            text = translate("ReadmeLicenseCleaner", "Renamed and hidden: {count}.")
        text = text.format(count=len(selected) - len(failed))
        if failed:
            error = translate("ReadmeLicenseCleaner", "Could not process: {count}")
            text += "\n\n" + error.format(count=len(failed))
            text += "\n" + "\n".join(failed[:20])
            QMessageBox.warning(self._parent, title(), text)
        else:
            QMessageBox.information(self._parent, title(), text)


def createPlugin():
    return ReadmeLicenseCleaner()
