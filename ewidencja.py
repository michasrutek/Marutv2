"""Logika ewidencji - bez Qt, więc łatwo ją testować."""
import csv
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path


class EwidencjaError(Exception):
    """Bazowy wyjątek ewidencji."""


class DuplikatError(EwidencjaError):
    pass


class JuzWypozyczonyError(EwidencjaError):
    pass


class BrakPrzedmiotuError(EwidencjaError):
    pass


@dataclass
class Przedmiot:
    numer: str
    typ: str
    wypozyczajacy: str = ""
    data_wypozyczenia: str = ""

    @property
    def wypozyczony(self) -> bool:
        return bool(self.wypozyczajacy)

    @property
    def status(self) -> str:
        return "wypożyczony" if self.wypozyczony else "obecny"


def normalizuj(numer: str) -> str:
    """' ab-01 ' i 'AB-01' to ten sam numer -> wykrywamy duplikaty."""
    return numer.strip().upper()


class Ewidencja:
    def __init__(self, plik: str | Path | None = None):
        self.plik = Path(plik) if plik else None
        self._przedmioty: dict[str, Przedmiot] = {}
        if self.plik and self.plik.exists():
            self.wczytaj()

    # --- operacje -----------------------------------------------------
    def dodaj(self, numer: str, typ: str) -> Przedmiot:
        klucz = normalizuj(numer)
        if not klucz or not typ.strip():
            raise EwidencjaError("Numer i typ nie mogą być puste.")
        if klucz in self._przedmioty:
            raise DuplikatError(f"Przedmiot o numerze {klucz} już istnieje.")
        p = Przedmiot(klucz, typ.strip())
        self._przedmioty[klucz] = p
        self.zapisz()
        return p

    def usun(self, numer: str) -> None:
        self._pobierz(numer)
        del self._przedmioty[normalizuj(numer)]
        self.zapisz()

    def wypozycz(self, numer: str, osoba: str) -> Przedmiot:
        p = self._pobierz(numer)
        if p.wypozyczony:
            raise JuzWypozyczonyError(
                f"{p.numer} jest już wypożyczony przez {p.wypozyczajacy} "
                f"({p.data_wypozyczenia})."
            )
        if not osoba.strip():
            raise EwidencjaError("Podaj, kto wypożycza.")
        p.wypozyczajacy = osoba.strip()
        p.data_wypozyczenia = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.zapisz()
        return p

    def zwroc(self, numer: str) -> Przedmiot:
        p = self._pobierz(numer)
        if not p.wypozyczony:
            raise EwidencjaError(f"{p.numer} nie jest wypożyczony.")
        p.wypozyczajacy = p.data_wypozyczenia = ""
        self.zapisz()
        return p

    def lista(self, filtr: str = "wszystkie") -> list[Przedmiot]:
        """filtr: 'wszystkie' | 'obecne' | 'wypozyczone'"""
        wszystkie = sorted(self._przedmioty.values(), key=lambda p: p.numer)
        if filtr == "obecne":
            return [p for p in wszystkie if not p.wypozyczony]
        if filtr == "wypozyczone":
            return [p for p in wszystkie if p.wypozyczony]
        return wszystkie

    def _pobierz(self, numer: str) -> Przedmiot:
        try:
            return self._przedmioty[normalizuj(numer)]
        except KeyError:
            raise BrakPrzedmiotuError(f"Brak przedmiotu {numer}.") from None

    # --- zapis / eksport ----------------------------------------------
    def zapisz(self) -> None:
        if self.plik:
            dane = [asdict(p) for p in self._przedmioty.values()]
            self.plik.write_text(json.dumps(dane, ensure_ascii=False, indent=2),
                                 encoding="utf-8")

    def wczytaj(self) -> None:
        dane = json.loads(self.plik.read_text(encoding="utf-8"))
        self._przedmioty = {d["numer"]: Przedmiot(**d) for d in dane}

    def eksportuj(self, sciezka: str | Path) -> None:
        sciezka = Path(sciezka)
        if sciezka.suffix.lower() == ".csv":
            # utf-8-sig -> Excel poprawnie pokaże polskie znaki
            with sciezka.open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Numer", "Typ", "Status", "Wypożyczający", "Data"])
                for p in self.lista():
                    w.writerow([p.numer, p.typ, p.status,
                                p.wypozyczajacy, p.data_wypozyczenia])
        else:
            sciezka.write_text(self.raport(), encoding="utf-8")

    def raport(self) -> str:
        linie = [f"RAPORT EWIDENCJI - {datetime.now():%Y-%m-%d %H:%M}", ""]
        for tytul, filtr in (("WYPOŻYCZONE", "wypozyczone"), ("OBECNE", "obecne")):
            elementy = self.lista(filtr)
            linie.append(f"{tytul} ({len(elementy)}):")
            for p in elementy:
                extra = f"  -> {p.wypozyczajacy}, od {p.data_wypozyczenia}" if p.wypozyczony else ""
                linie.append(f"  {p.numer:<12} {p.typ:<15}{extra}")
            linie.append("")
        return "\n".join(linie)
