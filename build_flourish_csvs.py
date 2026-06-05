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
DATA = os.path.join(HERE, "json", "nba_triple.json")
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
POS_HEATMAP = ["C", "PF", "SF", "SG", "PG"]
SLOPE_YEARS = [2000, 2012, 2024]


def save(df: pd.DataFrame, name: str):
    path = os.path.join(OUT, name)
    df.to_csv(path, index=False, float_format="%.2f")
    print(f"  ✓  {name:<35}  {len(df)} files × {len(df.columns)} col.")
    return path

def main():
    with open(DATA, encoding="utf-8") as f:
        d = json.load(f)

    lg   = pd.DataFrame(d["league"]).sort_values("season")
    bp   = pd.DataFrame(d["by_pos"])
    diet = pd.DataFrame(d["diet"]).sort_values("season")
    h    = pd.DataFrame(d["hierarchy"])
    pl   = pd.DataFrame(d["players"])

    # 01 — Volum de triples  →  Line chart
    df1 = lg[["season", "team_x3pa"]].copy()
    df1.columns = ["Temporada", "Triples per equip i partit"]
    save(df1, "01_volum.csv")

    # 02 — Volum vs encert  →  Scatter
    df2 = lg[["season", "team_x3pa", "x3p_pct"]].copy()
    df2.columns = ["Any", "Triples per equip i part (X)", "Encert de triple % (Y)"]
    save(df2, "02_trajectoria_volum_encert.csv")

    # 03 — Reliance per posició  →  Heatmap
    wide3 = bp.pivot(index="pos", columns="season", values="reliance")
    wide3.index = wide3.index.map(POS_LABEL)          # mapa per valor real (no ordre alfab.)
    wide3 = wide3.loc[[POS_LABEL[p] for p in POS_HEATMAP]]   # reordena: Pivot primer
    wide3.index.name = "Posició"
    wide3.columns = [str(int(c)) for c in wide3.columns]
    wide3 = wide3.reset_index()
    save(wide3, "03_heatmap_posicions.csv")

    # 04 — Dieta de tir  →  Stacked area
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

    # 05 — Explorador  →  Scatter
    players = pd.DataFrame(d["players"]).rename(columns={
        "s": "Temporada", "n": "Jugador", "p": "Posicio",
        "r": "Reliance (%)", "d": "Dist_m", "pts": "Punts/p.", "t3": "Triples/p.",
    })
    players["Posició"] = players["Posicio"].map(POS_LABEL)
    lane = {"PG": 0, "SG": 1, "SF": 2, "PF": 3, "C": 4}
    players["Carril"] = players["Posicio"].map(lane)
    jitter = (players["Jugador"].str.len() * 97 % 100) / 100.0
    players["Carril"] = (players["Carril"] + (jitter - 0.5) * 0.66).round(3)
    df5 = players[["Jugador","Posició","Temporada","Carril","Reliance (%)","Triples/p.","Punts/p."]
                  ].sort_values(["Temporada","Posició"]).reset_index(drop=True)
    save(df5, "05_explorador.csv")

    # 06a — Jerarquia: reliance (%)  →  Slope Chart
    tit = h[h.role == "Titular"][["season","reliance","x3pa"]].set_index("season")
    sup = h[h.role == "Suplent"][["season","reliance","x3pa"]].set_index("season")

    slope_rel = pd.DataFrame({
        "Grup": ["Titulars", "Suplents"],
        **{str(yr): [
            round(tit.loc[yr, "reliance"], 1),
            round(sup.loc[yr, "reliance"], 1)
        ] for yr in SLOPE_YEARS}
    })
    save(slope_rel, "06a_slope_reliance.csv")

    # 06b — Jerarquia: volum (triples/p.)  →  Slope chart
    slope_vol = pd.DataFrame({
        "Grup": ["Titulars", "Suplents"],
        **{str(yr): [
            round(tit.loc[yr, "x3pa"], 2),
            round(sup.loc[yr, "x3pa"], 2)
        ] for yr in SLOPE_YEARS}
    })
    save(slope_vol, "06b_slope_volum.csv")

    print(f"\n✓  Tots els CSVs a: {OUT}/")

if __name__ == "__main__":
    main()
