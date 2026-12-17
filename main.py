"""Okno aplikacji (PySide6). Uruchom: python main.py"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ewidencja import Ewidencja, EwidencjaError, JuzWypozyczonyError

KOLUMNY = ["Numer", "Typ", "Status", "Wypożyczający", "Data"]
FILTRY = {"Wszystkie": "wszystkie", "Obecne": "obecne", "Wypożyczone": "wypozyczone"}


class OknoGlowne(QMainWindow):
    def __init__(self, ewidencja: Ewidencja):
        super().__init__()
        self.ew = ewidencja
        self.setWindowTitle("System ewidencji")
        self.resize(760, 480)

        # --- formularz dodawania ---
        self.pole_numer = QLineEdit(placeholderText="Numer, np. LAP-001")
        self.pole_typ = QComboBox(editable=True)
        self.pole_typ.addItems(["MSBS Grot", "VIS-100", "Glauberyt", "Beryl", "M16"])
        btn_dodaj = QPushButton("Dodaj")
        btn_dodaj.clicked.connect(self.dodaj)
        self.pole_numer.returnPressed.connect(self.dodaj)  # Enter = Dodaj

        formularz = QHBoxLayout()
        formularz.addWidget(QLabel("Numer:"))
        formularz.addWidget(self.pole_numer)
        formularz.addWidget(QLabel("Typ:"))
        formularz.addWidget(self.pole_typ)
        formularz.addWidget(btn_dodaj)

        # --- tabela ---
        self.tabela = QTableWidget(0, len(KOLUMNY))
        self.tabela.setHorizontalHeaderLabels(KOLUMNY)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setSelectionMode(QTableWidget.SingleSelection)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)

        # --- przyciski akcji + filtr ---
        self.filtr = QComboBox()
        self.filtr.addItems(FILTRY.keys())
        self.filtr.currentTextChanged.connect(self.odswiez)

        akcje = QHBoxLayout()
        for tekst, slot in (("Wypożycz", self.wypozycz), ("Zwróć", self.zwroc),
                            ("Usuń", self.usun), ("Eksportuj…", self.eksportuj)):
            b = QPushButton(tekst)
            b.clicked.connect(slot)
            akcje.addWidget(b)
        akcje.addStretch()
        akcje.addWidget(QLabel("Pokaż:"))
        akcje.addWidget(self.filtr)

        uklad = QVBoxLayout()
        uklad.addLayout(formularz)
        uklad.addWidget(self.tabela)
        uklad.addLayout(akcje)
        centralny = QWidget()
        centralny.setLayout(uklad)
        self.setCentralWidget(centralny)

        self.odswiez()

    # --- pomocnicze ---
    def odswiez(self):
        przedmioty = self.ew.lista(FILTRY[self.filtr.currentText()])
        self.tabela.setRowCount(len(przedmioty))
        for wiersz, p in enumerate(przedmioty):
            wartosci = [p.numer, p.typ, p.status, p.wypozyczajacy, p.data_wypozyczenia]
            for kol, w in enumerate(wartosci):
                item = QTableWidgetItem(w)
                if p.wypozyczony:
                    item.setBackground(QColor("#fde2e2"))
                self.tabela.setItem(wiersz, kol, item)
        wyp = len(self.ew.lista("wypozyczone"))
        self.statusBar().showMessage(
            f"Przedmiotów: {len(self.ew.lista())}  |  wypożyczonych: {wyp}")

    def zaznaczony_numer(self) -> str | None:
        wiersz = self.tabela.currentRow()
        if wiersz < 0:
            QMessageBox.information(self, "Brak wyboru", "Zaznacz przedmiot w tabeli.")
            return None
        return self.tabela.item(wiersz, 0).text()

    def blad(self, e: Exception, tytul="Błąd"):
        QMessageBox.warning(self, tytul, str(e))

    # --- akcje (sloty) ---
    def dodaj(self):
        try:
            self.ew.dodaj(self.pole_numer.text(), self.pole_typ.currentText())
        except EwidencjaError as e:   # m.in. DuplikatError
            self.blad(e, "Nie dodano")
            return
        self.pole_numer.clear()
        self.pole_numer.setFocus()
        self.odswiez()

    def wypozycz(self):
        numer = self.zaznaczony_numer()
        if not numer:
            return
        p = self.ew._pobierz(numer)
        if p.wypozyczony:  # ostrzeżenie ZANIM zapytamy o osobę
            self.blad(JuzWypozyczonyError(
                f"{p.numer} jest już wypożyczony przez {p.wypozyczajacy}."), "Uwaga")
            return
        osoba, ok = QInputDialog.getText(self, "Wypożycz", f"Kto wypożycza {numer}?")
        if not ok:
            return
        try:
            self.ew.wypozycz(numer, osoba)
        except EwidencjaError as e:
            self.blad(e)
        self.odswiez()

    def zwroc(self):
        numer = self.zaznaczony_numer()
        if numer:
            try:
                self.ew.zwroc(numer)
            except EwidencjaError as e:
                self.blad(e)
            self.odswiez()

    def usun(self):
        numer = self.zaznaczony_numer()
        if not numer:
            return
        if QMessageBox.question(self, "Usuń", f"Usunąć {numer}?") != QMessageBox.Yes:
            return
        self.ew.usun(numer)
        self.odswiez()

    def eksportuj(self):
        sciezka, _ = QFileDialog.getSaveFileName(
            self, "Eksportuj", "raport.csv", "CSV (*.csv);;Tekst (*.txt)")
        if sciezka:
            self.ew.eksportuj(sciezka)
            self.statusBar().showMessage(f"Zapisano: {sciezka}", 5000)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    okno = OknoGlowne(Ewidencja("dane.json"))
    okno.show()
    sys.exit(app.exec())
