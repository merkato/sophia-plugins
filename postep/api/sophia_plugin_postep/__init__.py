"""Wtyczka „Pasek postępu”: ile obiektów z tabeli projektu już „zdobyto” (np. szczyty Korony Gór).

Konfiguracja (panel administratora → Wtyczki → Ustawienia): projekt mapy, tabela obiektów (schemat.tabela),
pole nazwy, pole „zdobyty” i opcjonalnie pole grupy (osobny pasek dla każdej wartości), pole opisu i sortowanie.
Obiekt jest zdobyty, gdy pole statusu ma wartość inną niż pusta / false / 0 / „nie” (np. data zdobycia).

Dane czytane są przez warstwę projektu z tej tabeli — z tymi samymi warunkami co mapa: prawo podglądu warstwy,
filtr warstwy z projektu QGIS i zakres danych użytkownika (`app.scope.row_filter`).

Endpointy pod /api/plugins/postep/…:
  GET /stan?projekt=   — paski i listy obiektów; {"aktywny": false}, gdy projekt nie jest skonfigurowany
"""
from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, Query
from psycopg import sql

from app.columns import column_info
from app.db import layer_conn
from app.permissions import load_project_context
from app.plugins import get_settings_for, require_plugin
from app.scope import T, col, row_filter, table
from app.security import CurrentUser

log = logging.getLogger("sophia.postep")
router = APIRouter()
PODGLAD = require_plugin("postep", "postep.podglad")
LIMIT = 5000
NIEZDOBYTE = {"", "false", "f", "0", "nie", "n", "no", "brak"}


def zdobyty(wartosc: Any) -> bool:
    """Czy wartość pola statusu oznacza zdobyty obiekt (data, „tak”, true…)."""
    if wartosc is None:
        return False
    return str(wartosc).strip().lower() not in NIEZDOBYTE


def konfiguracja(ust: dict) -> dict:
    """Ustawienia wtyczki po oczyszczeniu; `braki` — czego brakuje do działania."""
    s = {k: (str(v).strip() if v is not None else "") for k, v in (ust or {}).items()}
    sort = s.get("sortowanie", "")
    k = {
        "tytul": s.get("tytul", ""), "projekt": s.get("projekt", ""), "tabela": s.get("tabela", ""),
        "pole_nazwy": s.get("pole_nazwy", ""), "pole_statusu": s.get("pole_statusu", ""),
        "pole_grupy": s.get("pole_grupy", ""), "pole_opisu": s.get("pole_opisu", ""),
        "jednostka_opisu": s.get("jednostka_opisu", ""),
        "sortowanie": sort.lstrip("-").strip(), "malejaco": sort.startswith("-"),
    }
    braki = [t for n, t in (("projekt", "projekt mapy"), ("tabela", "tabela obiektów"),
                            ("pole_nazwy", "pole nazwy"), ("pole_statusu", "pole „zdobyty”")) if not k[n]]
    if k["tabela"] and k["tabela"].count(".") != 1:
        braki.append("tabela w postaci schemat.tabela")
    k["braki"] = braki
    return k


def grupuj(wiersze: list[dict], tytul: str) -> list[dict]:
    """Obiekty w grupach (kolejność pierwszego wystąpienia) z licznikami; bez pola grupy — jedna grupa."""
    grupy: dict[str, dict] = {}
    for w in wiersze:
        nazwa = w.get("grupa") or tytul
        g = grupy.setdefault(nazwa, {"nazwa": nazwa, "razem": 0, "zdobyte": 0, "obiekty": []})
        z = zdobyty(w.get("status"))
        g["razem"] += 1
        g["zdobyte"] += int(z)
        g["obiekty"].append({"pk": w["pk"], "nazwa": w.get("nazwa") or w["pk"], "opis": w.get("opis"),
                             "zdobyty": z, "status": w.get("status") if z else None,
                             "geometry": w.get("geometry")})
    return list(grupy.values())


@router.get("/stan")
async def stan(projekt: str = Query(min_length=1, max_length=100), user: CurrentUser = Depends(PODGLAD)):
    """Postęp w projekcie: grupy z licznikami i obiektami (do zdobycia i zdobyte), które użytkownik może zobaczyć."""
    k = konfiguracja(await get_settings_for("postep"))
    if not k["projekt"] or k["projekt"] != projekt:
        return {"aktywny": False}
    if k["braki"]:
        return {"aktywny": True, "blad": "Wtyczka nie jest skonfigurowana: " + ", ".join(k["braki"])}
    ctx = await load_project_context(projekt, user)
    schemat, tab = k["tabela"].split(".", 1)
    warstwy = [lyr for lyr in ctx.project.layers.values()
               if lyr.pg and lyr.pg.key and lyr.pg.schema == schemat and lyr.pg.table == tab]
    if not warstwy:
        return {"aktywny": True, "blad": f"Projekt nie ma warstwy PostGIS z kluczem z tabeli {k['tabela']}"}
    widoczne = [lyr for lyr in warstwy if ctx.perms(lyr.id).view]
    if not widoczne:
        return {"aktywny": False}
    lyr = widoczne[0]
    istnieja = set((await column_info([lyr])).get((lyr.pg.conninfo, lyr.pg.schema, lyr.pg.table), {}))
    potrzebne = [k["pole_nazwy"], k["pole_statusu"], *(p for p in (k["pole_grupy"], k["pole_opisu"], k["sortowanie"]) if p)]
    brak = [p for p in potrzebne if p not in istnieja]
    if brak:
        return {"aktywny": True, "blad": f"Tabela {k['tabela']} nie ma pól: {', '.join(dict.fromkeys(brak))}"}

    def tekst(pole: str) -> sql.Composable:
        return sql.SQL("{}::text").format(col(T, pole)) if pole else sql.SQL("NULL::text")

    geom = (sql.SQL("ST_AsGeoJSON(ST_Transform(ST_PointOnSurface(ST_Force2D({})), 4326), 7)::json")
            .format(col(T, lyr.pg.geometry_column)) if lyr.pg.geometry_column else sql.SQL("NULL::json"))
    porzadek = [sql.SQL("{} NULLS LAST").format(col(T, k["pole_grupy"]))] if k["pole_grupy"] else []
    if k["sortowanie"]:
        porzadek.append(sql.SQL("{} {} NULLS LAST").format(col(T, k["sortowanie"]),
                                                           sql.SQL("DESC" if k["malejaco"] else "ASC")))
    porzadek.append(sql.SQL("{} NULLS LAST").format(col(T, k["pole_nazwy"])))
    zapytanie = sql.SQL(
        """SELECT {pk}::text AS pk, {nazwa} AS nazwa, {opis} AS opis, {grupa} AS grupa, {status} AS status,
                  {geom} AS geometry
             FROM {tabela} AS {alias}
            WHERE {filtr}
            ORDER BY {porzadek}
            LIMIT {limit}""").format(
        pk=col(T, lyr.pg.key), nazwa=tekst(k["pole_nazwy"]), opis=tekst(k["pole_opisu"]), grupa=tekst(k["pole_grupy"]),
        status=tekst(k["pole_statusu"]), geom=geom, tabela=table(lyr), alias=sql.Identifier(*T),
        filtr=row_filter(ctx, lyr), porzadek=sql.SQL(", ").join(porzadek), limit=sql.Literal(LIMIT))
    try:
        async with layer_conn(lyr.pg.conninfo) as conn, conn.transaction():
            await conn.execute("SET LOCAL statement_timeout = '10s'")
            wiersze = await (await conn.execute(zapytanie)).fetchall()
    except psycopg.Error as e:
        log.warning("Postęp %s/%s: %s", projekt, lyr.id, e)
        return {"aktywny": True, "blad": "Nie udało się odczytać obiektów z warstwy"}
    return {"aktywny": True, "tytul": k["tytul"] or lyr.name, "projekt": projekt, "layer_id": lyr.id,
            "table": f"{lyr.pg.schema}.{lyr.pg.table}", "jednostka": k["jednostka_opisu"],
            "grupy": grupuj(wiersze, k["tytul"] or lyr.name), "obciete": len(wiersze) >= LIMIT}
