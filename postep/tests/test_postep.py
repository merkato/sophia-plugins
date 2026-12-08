"""Pasek postępu: rozpoznawanie „zdobytych”, ustawienia i grupowanie obiektów."""
from sophia_plugin_postep import grupuj, konfiguracja, zdobyty


def test_zdobyty():
    for z in ("2026-08-14 10:00:00", "tak", "true", "1", "x"):
        assert zdobyty(z)
    for n in (None, "", "  ", "false", "f", "0", "Nie", "brak"):
        assert not zdobyty(n)


def test_konfiguracja():
    k = konfiguracja({"projekt": " korona ", "tabela": "straznicy.szczyty", "pole_nazwy": "szczyt",
                      "pole_statusu": "Zdobyty", "sortowanie": "-wysokosc_m", "pole_grupy": None})
    assert k["projekt"] == "korona" and k["braki"] == []
    assert k["sortowanie"] == "wysokosc_m" and k["malejaco"] and k["pole_grupy"] == ""
    assert konfiguracja({"sortowanie": "lp"})["malejaco"] is False
    braki = konfiguracja({"tabela": "bez_schematu"})["braki"]
    assert "projekt mapy" in braki and "pole „zdobyty”" in braki and "tabela w postaci schemat.tabela" in braki


def test_grupuj():
    wiersze = [
        {"pk": "1", "nazwa": "Rysy", "grupa": "KGP", "status": "2026-07-01 00:00:00", "opis": "2499"},
        {"pk": "2", "nazwa": "Babia Góra", "grupa": "KGP", "status": None, "opis": "1725"},
        {"pk": "3", "nazwa": "Sněžka", "grupa": "KHČ", "status": "", "opis": "1603"},
    ]
    g = grupuj(wiersze, "Korona")
    assert [x["nazwa"] for x in g] == ["KGP", "KHČ"]
    assert (g[0]["razem"], g[0]["zdobyte"], g[1]["zdobyte"]) == (2, 1, 0)
    assert g[0]["obiekty"][0]["zdobyty"] and g[0]["obiekty"][0]["status"].startswith("2026-07-01")
    assert g[1]["obiekty"][0]["status"] is None
    assert grupuj([{"pk": "9", "nazwa": None, "status": None}], "Korona")[0]["nazwa"] == "Korona"
    assert grupuj([{"pk": "9", "nazwa": None, "status": None}], "Korona")[0]["obiekty"][0]["nazwa"] == "9"
