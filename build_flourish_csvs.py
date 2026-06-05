"""
build_flourish_csvs.py — Exporta els CSVs per a Flourish.

Llegeix: web/data/nba_triple.json  (generat per build_data.py)
Escriu:  flourish_csv/
    01_volum.csv
    02_volum_vs_encert.csv
    03_reliance_posicio.csv
    04_dieta_tir.csv
    05_explorador.csv     
    06_jerarquia.csv

Ús:
    pip install pandas
    python build_flourish_csvs.py

Autor: Oriol Garcia Tombas · UOC M2.959 · Llicència MIT
"""

import json
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "web", "data", "nba_triple.json")
OUT = os.path.join(HERE, "flourish_csv")

SEASONS = list(range(2000, 2024))

POS_LABEL = {
    "PG": "Base",
    "SG": "Escorta",
    "SF": "Aler",
    "PF": "Ala-pivot",
    "C":  "Pivot",
}
POS_ORDER = ["PG", "SG", "SF", "PF", "C"]
POS_LANE  = {"PG": 0, "SG": 1, "SF": 2, "PF": 3, "C": 4}


def save(df: pd.DataFrame, name: str):
    path = os.path.join(OUT, name)
    df.to_csv(path, index=False, float_format="%.2f")
    print(f"  ✓ {name}  ({len(df)} files × {len(df.columns)} columnes)")
    return path


def main():
    with open(DATA, encoding="utf-8") as f:
        d = json.load(f)

    # ------------------------------------------------------------------ #
    # 01 — Volum: triples per equip i partit
    # Plantilla Flourish: Line, Bar, Pie → Line chart  (sèrie única)
    # ------------------------------------------------------------------ #
    lg = pd.DataFrame(d["league"])
    df1 = lg[["season", "team_x3pa"]].copy()
    df1.columns = ["Temporada", "Triples per equip i partit"]
    save(df1, "01_volum.csv")

    # ------------------------------------------------------------------ #
    # 02 — Volum vs encert
    # Plantilla Flourish: Line, Bar, Pie → Line chart (2 columnes de valor)
    # Nota: activa «Dual Y axes» a la pestanya de configuració.
    # ------------------------------------------------------------------ #
    df2 = lg[["season", "team_x3pa", "x3p_pct"]].copy()
    df2.columns = [
        "Temporada",
        "Triples per equip i partit  [eix esq.]",
        "Encert de triple (%)  [eix dret]",
    ]
    save(df2, "02_volum_vs_encert.csv")

    # ------------------------------------------------------------------ #
    # 03 — Dependència del triple per posició + casos de pivots concrets
    # Plantilla Flourish: Line, Bar, Pie → Line chart (format ample)
    # ------------------------------------------------------------------ #
    bp = pd.DataFrame(d["by_pos"])
    wide3 = bp.pivot(index="season", columns="pos", values="reliance").reset_index()
    wide3 = wide3.rename(columns={"season": "Temporada"})
    # Reordena les posicions i posa-hi noms llegibles
    for pos in POS_ORDER:
        wide3 = wide3.rename(columns={pos: POS_LABEL[pos]})
    wide3 = wide3[["Temporada"] + [POS_LABEL[p] for p in POS_ORDER]]

    # Afegeix els casos de pivots concrets
    spotlight_cfg = [
        ("shaq",   "▸ Shaquille O'Neal"),
        ("duncan", "▸ Tim Duncan"),
        ("dirk",   "▸ Dirk Nowitzki"),
        ("kp",     "▸ Kristaps Porziņģis"),
        ("embiid", "▸ Joel Embiid"),
        ("jokic",  "▸ Nikola Jokić"),
        ("towns",  "▸ Karl-Anthony Towns"),
    ]
    for key, col_name in spotlight_cfg:
        sp = d["spotlight"].get(key, {})
        series = {r["s"]: r["r"] for r in sp.get("series", [])}
        wide3[col_name] = wide3["Temporada"].map(series)   # NaN si manca la temporada

    save(wide3, "03_reliance_posicio.csv")

    # ------------------------------------------------------------------ #
    # 04 — Dieta de tir: mort del mig-rang
    # Plantilla Flourish: Line, Bar, Pie → Stacked area
    # ------------------------------------------------------------------ #
    diet = pd.DataFrame(d["diet"])
    df4 = diet[["season", "rim", "short", "longmid", "deepmid", "three"]].copy()
    df4.columns = [
        "Temporada",
        "Prop del cèrcol",
        "Curt (0–3 m)",
        "Mig curt (3–5 m)",
        "Mig-rang llarg (5 m – línia)",
        "Triple",
    ]
    save(df4, "04_dieta_tir.csv")

    # ------------------------------------------------------------------ #
    # 05 — Explorador: scatter animat jugador × temporada
    # Plantilla Flourish: Scatter
    # ------------------------------------------------------------------ #
    players = pd.DataFrame(d["players"]).rename(columns={
        "s": "Temporada", "n": "Jugador", "p": "Posicio",
        "r": "Reliance (%)", "d": "Dist. mitj. (m)", "pts": "Punts/p.", "t3": "Triples/p.",
    })
    players["Posició"] = players["Posicio"].map(POS_LABEL)

    # Carril Y numèric per posició + jitter determinista
    players["Carril"] = players["Posicio"].map(POS_LANE)
    jitter = (players["Jugador"].str.len() * 97 % 100) / 100.0  # [0, 1)
    players["Carril"] = (players["Carril"] + (jitter - 0.5) * 0.66).round(3)

    df5 = players[[
        "Jugador", "Posició", "Temporada",
        "Carril", "Reliance (%)", "Triples/p.", "Punts/p.",
    ]].sort_values(["Temporada", "Posició"]).reset_index(drop=True)
    save(df5, "05_explorador.csv")

    # ------------------------------------------------------------------ #
    # 06 — Jerarquia: titulars vs banqueta
    # Plantilla Flourish: Line, Bar, Pie → Line chart (4 sèries)
    # ------------------------------------------------------------------ #
    h = pd.DataFrame(d["hierarchy"])
    tit = h[h.role == "Titular"][["season", "x3pa", "reliance"]].rename(
        columns={"season": "Temporada",
                 "x3pa": "Titulars – triples/p.",
                 "reliance": "Titulars – reliance (%)"})
    sup = h[h.role == "Suplent"][["season", "x3pa", "reliance"]].rename(
        columns={"season": "Temporada",
                 "x3pa": "Suplents – triples/p.",
                 "reliance": "Suplents – reliance (%)"})
    df6 = tit.merge(sup, on="Temporada").sort_values("Temporada")
    df6 = df6[["Temporada",
               "Titulars – triples/p.", "Suplents – triples/p.",
               "Titulars – reliance (%)", "Suplents – reliance (%)"]]
    save(df6, "06_jerarquia.csv")

    print(f"\n✓ Tots els CSVs a: {OUT}/")

if __name__ == "__main__":
    main()
