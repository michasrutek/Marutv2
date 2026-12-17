"""Testy logiki. Uruchom: python -m pytest -q"""
import pytest

from ewidencja import (BrakPrzedmiotuError, DuplikatError, Ewidencja,
                       JuzWypozyczonyError)


@pytest.fixture
def ew(tmp_path):
    return Ewidencja(tmp_path / "dane.json")


def test_dodaj_i_duplikat(ew):
    ew.dodaj("lap-001", "Laptop")
    with pytest.raises(DuplikatError):
        ew.dodaj(" LAP-001 ", "Laptop")   # inna pisownia = ten sam numer


def test_wypozycz_dwa_razy(ew):
    ew.dodaj("LAP-001", "Laptop")
    ew.wypozycz("LAP-001", "Anna")
    with pytest.raises(JuzWypozyczonyError):
        ew.wypozycz("LAP-001", "Jan")


def test_listy_i_zwrot(ew):
    ew.dodaj("A", "Laptop")
    ew.dodaj("B", "Monitor")
    ew.wypozycz("A", "Anna")
    assert [p.numer for p in ew.lista("wypozyczone")] == ["A"]
    assert [p.numer for p in ew.lista("obecne")] == ["B"]
    ew.zwroc("A")
    assert len(ew.lista("obecne")) == 2


def test_usun(ew):
    ew.dodaj("A", "Laptop")
    ew.usun("A")
    with pytest.raises(BrakPrzedmiotuError):
        ew.usun("A")


def test_zapis_i_odczyt(tmp_path):
    plik = tmp_path / "dane.json"
    Ewidencja(plik).dodaj("A", "Książka")
    assert Ewidencja(plik).lista()[0].typ == "Książka"


def test_eksport(ew, tmp_path):
    ew.dodaj("A", "Laptop")
    ew.wypozycz("A", "Anna")
    ew.eksportuj(tmp_path / "r.csv")
    ew.eksportuj(tmp_path / "r.txt")
    assert "Anna" in (tmp_path / "r.csv").read_text(encoding="utf-8-sig")
    assert "WYPOŻYCZONE (1)" in (tmp_path / "r.txt").read_text(encoding="utf-8")
