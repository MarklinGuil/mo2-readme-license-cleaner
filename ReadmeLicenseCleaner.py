"""MO2 plugin: moves LICENSE / README files from installed mods to the Recycle Bin."""

import os
import re

import mobase
from PyQt6.QtCore import QFile, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QLabel, QMessageBox,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)

TITLE = "Clean LICENSE / README files"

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


def is_doc(name):
    if name.lower().endswith(".mohidden"):
        name = name[:-len(".mohidden")]
    ext = os.path.splitext(name)[1].lower()
    # LICENSE-GPL-3.0: ".0" is a version, not an extension
    if ext not in DOC_EXTS and not ext[1:].isdigit():
        return False
    return (
        NAME_RE.search(name) is not None
        or os.path.splitext(name)[0].lower() == "copying"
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
                for f in files if is_doc(f)
            ]
        if found:
            result[mod.name] = sorted(found, key=str.lower)
    return result


def trash(path):
    """Move to the Recycle Bin; never deletes permanently."""
    QFile.moveToTrash(path)
    return not os.path.lexists(path)


class CleanerDialog(QDialog):
    def __init__(self, docs, parent=None):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        self.resize(800, 600)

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

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        delete = buttons.addButton(
            "Move to Recycle Bin", QDialogButtonBox.ButtonRole.AcceptRole
        )
        delete.setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        total = sum(map(len, docs.values()))
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            f"Files found: {total}, in mods: {len(docs)}. "
            "Uncheck anything you want to keep."
        ))
        layout.addWidget(self.tree)
        layout.addWidget(buttons)

    def selected(self):
        for i in range(self.tree.topLevelItemCount()):
            mod = self.tree.topLevelItem(i)
            for j in range(mod.childCount()):
                item = mod.child(j)
                if item.checkState(0) == Qt.CheckState.Checked:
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
        return "Moves LICENSE and README files from installed mods to the Recycle Bin."

    def version(self):
        return mobase.VersionInfo(1, 0, 0)

    def settings(self):
        return []

    def displayName(self):
        return TITLE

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
            QMessageBox.information(self._parent, TITLE, "No files found.")
            return

        dialog = CleanerDialog(docs, self._parent)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        selected = list(dialog.selected())
        if not selected:
            return

        failed, changed = [], set()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for mod, rel in selected:
                if trash(os.path.join(mods_path, mod, rel)):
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

        text = f"Moved to Recycle Bin: {len(selected) - len(failed)}."
        if failed:
            text += f"\n\nCould not remove: {len(failed)}\n" + "\n".join(failed[:20])
            QMessageBox.warning(self._parent, TITLE, text)
        else:
            QMessageBox.information(self._parent, TITLE, text)


def createPlugin():
    return ReadmeLicenseCleaner()
