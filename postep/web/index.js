// Wtyczka „Pasek postępu” — element w pasku narzędzi nad mapą skonfigurowanego projektu: pasek „zdobyte / wszystkie”
// (osobno dla każdej grupy, np. korony), po kliknięciu lista obiektów do zdobycia i zdobytych z przejściem do mapy.
// Moduł ES bez budowania; React z Sophii (host.React).

const CSS = `
.postep-btn { display: flex; align-items: center; gap: 10px; height: 30px; padding: 2px 10px; border-radius: 15px;
  border: 1px solid var(--line); background: var(--surface); color: var(--ink); cursor: pointer; font-size: 12px; white-space: nowrap; }
.postep-btn:hover, .postep-btn.otwarty { border-color: var(--accent); }
.postep-grupa { display: inline-flex; align-items: center; gap: 6px; }
.postep-nazwa { color: var(--muted); max-width: 140px; overflow: hidden; text-overflow: ellipsis; }
.postep-tor { width: 84px; height: 8px; border-radius: 4px; background: color-mix(in srgb, var(--ink) 12%, transparent); overflow: hidden; }
.postep-tor > div { height: 100%; background: var(--accent); border-radius: 4px; transition: width .4s; }
.postep-licz { font-variant-numeric: tabular-nums; font-weight: 600; }
.postep-blad { font-size: 12px; color: var(--danger); border: 1px dashed var(--danger); border-radius: 15px; padding: 3px 10px; white-space: nowrap; }
.postep-pop { position: fixed; z-index: 1200; width: 330px; max-height: 65vh; display: flex; flex-direction: column;
  background: var(--surface); color: var(--ink); border: 1px solid var(--line); border-radius: 8px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, .18); font-size: 13px; }
.postep-pop header { padding: 8px 10px 6px; border-bottom: 1px solid var(--line); }
.postep-pop header b { display: block; margin-bottom: 6px; }
.postep-zakladki { display: flex; gap: 4px; }
.postep-zakladki button { flex: 1; height: 28px; font-size: 12px; }
.postep-zakladki button.wybrana { background: color-mix(in srgb, var(--accent) 18%, transparent); border-color: var(--accent); }
.postep-lista { overflow: auto; padding: 4px 10px 8px; }
.postep-lista h4 { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); margin: 10px 0 4px;
  display: flex; justify-content: space-between; gap: 8px; }
.postep-lista ul { list-style: none; margin: 0; padding: 0; }
.postep-lista li button { display: flex; width: 100%; justify-content: space-between; gap: 8px; text-align: left;
  padding: 3px 4px; border: none; background: none; color: var(--ink); border-radius: 4px; cursor: pointer; font-size: 13px; }
.postep-lista li button:hover { background: color-mix(in srgb, var(--accent) 10%, transparent); }
.postep-lista li .postep-opis { color: var(--muted); font-size: 12px; white-space: nowrap; }
.postep-lista li.zdobyty button > span:first-child::before { content: "✓ "; color: var(--accent); font-weight: 700; }
@media (max-width: 800px) { .postep-nazwa { display: none; } .postep-tor { width: 48px; } }
`;

export function register(host) {
  const { React } = host;
  const h = React.createElement;
  const { useEffect, useState, useRef, useCallback } = React;

  if (!document.getElementById("postep-css")) {
    const st = document.createElement("style");
    st.id = "postep-css";
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  const proc = (g) => (g.razem ? Math.round((100 * g.zdobyte) / g.razem) : 0);
  const data = (s) => {
    if (!s) return "";
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    return m ? `${m[3]}.${m[2]}.${m[1]}` : s;
  };

  function Lista({ stan, zakladka, wybierz }) {
    const zdobyte = zakladka === "zdobyte";
    const grupy = stan.grupy.map((g) => ({ ...g, pozycje: g.obiekty.filter((o) => o.zdobyty === zdobyte) }));
    const wszystkie = grupy.reduce((n, g) => n + g.pozycje.length, 0);
    if (!wszystkie) {
      return h("p", { className: "muted", style: { margin: "10px 0" } },
        zdobyte ? "Jeszcze nic nie zdobyto — pierwszy szczyt czeka." : "Wszystko zdobyte. Gratulacje!");
    }
    return grupy.filter((g) => g.pozycje.length).map((g) => h("div", { key: g.nazwa },
      stan.grupy.length > 1 && h("h4", null, h("span", null, g.nazwa), h("span", null, g.pozycje.length)),
      h("ul", null, g.pozycje.map((o) => h("li", { key: o.pk, className: o.zdobyty ? "zdobyty" : "" },
        h("button", { title: "Pokaż na mapie", onClick: () => wybierz(o) },
          h("span", null, o.nazwa),
          h("span", { className: "postep-opis" },
            o.zdobyty ? data(o.status) : o.opis ? `${o.opis}${stan.jednostka ? ` ${stan.jednostka}` : ""}` : "")))))));
  }

  function Pasek() {
    const [projekt, setProjekt] = useState(host.currentProject());
    const [stan, setStan] = useState(null);
    const [otwarty, setOtwarty] = useState(false);
    const [zakladka, setZakladka] = useState("do");
    const [poz, setPoz] = useState(null);
    const btn = useRef(null);
    const pop = useRef(null);
    const nr = useRef(0);
    const mozna = host.can("postep.podglad");

    // projekt mapy może się zmienić (Sophia nie zgłasza tego zdarzeniem)
    useEffect(() => {
      const t = setInterval(() => setProjekt(host.currentProject()), 1000);
      return () => clearInterval(t);
    }, []);

    const wczytaj = useCallback(() => {
      const p = host.currentProject();
      const moje = ++nr.current;
      if (!p || !mozna) { setStan(null); return; }
      host.api(`/stan?${new URLSearchParams({ projekt: p })}`)
        .then((r) => { if (moje === nr.current) setStan(r); })
        .catch(() => { if (moje === nr.current) setStan(null); });
    }, [mozna]);
    useEffect(() => { setOtwarty(false); wczytaj(); }, [projekt, wczytaj]);

    // zapis obiektu z tej tabeli (np. data zdobycia w formularzu) — odśwież pasek
    const tabela = stan && stan.table;
    useEffect(() => host.onFeatureChange((e) => {
      if (tabela && e.table === tabela && e.project === host.currentProject()) wczytaj();
    }), [tabela, wczytaj]);

    // położenie listy pod przyciskiem; zamykanie kliknięciem obok i klawiszem Esc
    useEffect(() => {
      if (!otwarty) return undefined;
      const ustaw = () => {
        if (!btn.current) return;
        const r = btn.current.getBoundingClientRect();
        const szer = Math.min(330, window.innerWidth - 16);
        setPoz({ top: r.bottom + 6, left: Math.max(8, Math.min(r.right - szer, window.innerWidth - szer - 8)), width: szer });
      };
      ustaw();
      const obok = (e) => {
        if (pop.current && pop.current.contains(e.target)) return;
        if (btn.current && btn.current.contains(e.target)) return;
        setOtwarty(false);
      };
      const esc = (e) => { if (e.key === "Escape") setOtwarty(false); };
      window.addEventListener("resize", ustaw);
      document.addEventListener("mousedown", obok);
      document.addEventListener("keydown", esc);
      return () => {
        window.removeEventListener("resize", ustaw);
        document.removeEventListener("mousedown", obok);
        document.removeEventListener("keydown", esc);
      };
    }, [otwarty]);

    if (!mozna || !stan || !stan.aktywny) return null;
    if (stan.blad) {
      return host.user.is_admin ? h("span", { className: "postep-blad", title: stan.blad }, `Pasek postępu: ${stan.blad}`) : null;
    }

    const razem = stan.grupy.reduce((n, g) => n + g.razem, 0);
    const zdobyte = stan.grupy.reduce((n, g) => n + g.zdobyte, 0);
    const wybierz = (o) => {
      setOtwarty(false);
      host.showOnMap({ project: stan.projekt, targets: [{ table: stan.table, pk: o.pk }], geometry: o.geometry, label: o.nazwa });
    };
    const opis = stan.grupy.map((g) => `${g.nazwa}: ${g.zdobyte} z ${g.razem} (${proc(g)}%)`).join("\n");

    return h(React.Fragment, null,
      h("button", { ref: btn, type: "button", className: `postep-btn${otwarty ? " otwarty" : ""}`,
        title: `${stan.tytul}\n${opis}\nKliknij, aby zobaczyć listę`, "aria-expanded": otwarty,
        onClick: () => setOtwarty((x) => !x) },
        stan.grupy.map((g) => h("span", { key: g.nazwa, className: "postep-grupa" },
          h("span", { className: "postep-nazwa" }, g.nazwa),
          h("span", { className: "postep-tor", role: "progressbar", "aria-valuemin": 0, "aria-valuemax": g.razem,
            "aria-valuenow": g.zdobyte, "aria-label": g.nazwa }, h("div", { style: { width: `${proc(g)}%` } })),
          h("span", { className: "postep-licz" }, `${g.zdobyte}/${g.razem}`)))),
      otwarty && poz && h("div", { ref: pop, className: "postep-pop", style: { top: poz.top, left: poz.left, width: poz.width } },
        h("header", null,
          h("b", null, `${stan.tytul} — ${zdobyte} z ${razem}`),
          h("div", { className: "postep-zakladki" },
            h("button", { className: zakladka === "do" ? "wybrana" : "", onClick: () => setZakladka("do") },
              `Do zdobycia (${razem - zdobyte})`),
            h("button", { className: zakladka === "zdobyte" ? "wybrana" : "", onClick: () => setZakladka("zdobyte") },
              `Zdobyte (${zdobyte})`))),
        h("div", { className: "postep-lista" }, h(Lista, { stan, zakladka, wybierz }),
          stan.obciete && h("p", { className: "muted", style: { fontSize: 12 } }, "Pokazano pierwsze 5000 obiektów."))));
  }

  return { toolbar: Pasek };
}
