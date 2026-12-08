# Pasek postępu

Pasek „zdobyte / wszystkie” w pasku narzędzi nad mapą jednego projektu. Przydaje się na przykład do szczytów
Korony Gór, punktów do odwiedzenia albo obiektów do zinwentaryzowania. Po kliknięciu rozwija listę obiektów
**do zdobycia** i **zdobytych**. Wybrany obiekt otwiera się na mapie w formularzu, gdzie można wpisać datę
zdobycia. Pasek odświeża się od razu po zapisie.

## Konfiguracja

Panel administratora → **Wtyczki** → Pasek postępu: **Włącz**, potem **Ustawienia**.

| Ustawienie | Przykład (Korony Gór) |
|---|---|
| Tytuł paska | `Korony Gór` |
| Projekt mapy | `szczyty-koron-gor-polski-i-czech` |
| Tabela obiektów | `straznicy.korony_gor_szczyty` |
| Pole nazwy | `szczyt` |
| Pole „zdobyty” | `Zdobyty` |
| Pole grupy | `korona` (osobny pasek dla każdej korony) |
| Pole opisu / jednostka | `wysokosc_m` / `m n.p.m.` |
| Sortowanie | `lp` (albo `-wysokosc_m`, czyli malejąco) |

Obiekt jest zdobyty, gdy pole statusu ma wartość: datę, „tak”, true i podobne. Wartości puste, `false`, `0`
i „nie” znaczą „do zdobycia”. Projekt musi mieć warstwę PostGIS z kluczem głównym z tej tabeli.

**Uprawnienia** → „Pasek postępu na mapie”: grupy lub użytkownicy, którzy mają widzieć pasek. Administrator
widzi go zawsze, a jeśli w konfiguracji czegoś brakuje, zamiast paska dostaje komunikat.

Lista pokazuje tylko obiekty widoczne dla użytkownika na mapie. Obowiązują te same prawa warstwy, filtr
warstwy i zakres danych.
