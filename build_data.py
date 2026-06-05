"""
build_data.py
=============
Pipeline de preparació de dades per a la visualització
"La revolució del triple i la mort del mig-rang a la NBA (2000-2024)".

Entrada (dataset de Basketball-Reference, recopilat per Sumitro Datta;
és el mateix dataset publicat a Kaggle: "NBA All time Stats (1947-Present)"):
  - data/Player Per Game.csv
  - data/Player Shooting.csv

Sortida:
  - json/nba_triple.json

Autor: Oriol Garcia Tombas — M2.959 Visualització de dades (UOC)
Llicència: MIT
"""

import json
import os
import numpy as np
import pandas as pd

DATA_DIR = os.environ.get("NBA_DATA_DIR", "data")
OUT_DIR = "json"
SEASON_MIN, SEASON_MAX = 2000, 2024          # temporades 1999-00 .. 2023-24
POSITIONS = ["PG", "SG", "SF", "PF", "C"]     # 5 posicions tàctiques canòniques
MULTI_TEAM = {"2TM", "3TM", "4TM", "5TM"}      # marques de jugador traspassat

# 1. Càrrega
print("1. Carregant fitxers...")
pg = pd.read_csv(os.path.join(DATA_DIR, "Player Per Game.csv"))
sh = pd.read_csv(os.path.join(DATA_DIR, "Player Shooting.csv"))
print(f"   Player Per Game : {len(pg):,} files")
print(f"   Player Shooting : {len(sh):,} files")

# 2. Filtratge temporal i de lliga
print("2. Filtrant temporades 1999-00 a 2023-24 (NBA)...")
pg = pg[(pg.season.between(SEASON_MIN, SEASON_MAX)) & (pg.lg == "NBA")].copy()
sh = sh[(sh.season.between(SEASON_MIN, SEASON_MAX)) & (sh.lg == "NBA")].copy()


# 3. Duplicació: una sola fila per jugador, temporada
print("3. Duplicant jugadors traspassats...")
def dedupe(df):
    df = df.copy()
    df["is_multi"] = df.team.isin(MULTI_TEAM)
    grp = df.groupby(["player_id", "season"])
    df["n_rows"] = grp.team.transform("size")
    keep = (df.n_rows == 1) | (df.is_multi)
    out = df[keep].drop_duplicates(["player_id", "season"]).copy()
    return out

pg = dedupe(pg)
sh = dedupe(sh)
print(f"   Player Per Game : {len(pg):,} files (1 per jugador-temporada)")

# Normalitzem la posició a una de les 5 canòniques
def norm_pos(p):
    if not isinstance(p, str):
        return None
    p = p.split("-")[0].strip()
    return p if p in POSITIONS else None

pg["pos5"] = pg.pos.map(norm_pos)
sh["pos5"] = sh.pos.map(norm_pos)

# 4. Mètriques noves: 3P Reliance Index, rol titular/suplent, etc.
print("4. Generant mètriques noves...")
# 3P Reliance Index = % de tirs de camp que són triples
pg["fga_per_game"] = pg.fga_per_game.replace(0, np.nan)
pg["reliance"] = (pg.x3pa_per_game / pg.fga_per_game)

# Filtre de minutatge per a les anàlisis a nivell de jugador: mínim 20 partits i 10 min/partit.
pg["qualified"] = (pg.g >= 20) & (pg.mp_per_game >= 10)

# Marcador titular/suplent: titular si va començar >= 50% dels partits que va jugar
pg["role"] = np.where(pg.gs / pg.g.replace(0, np.nan) >= 0.5, "Titular", "Suplent")

# 5. Agregats a nivell de lliga
print("5. Agregats de lliga per temporada...")
def wmean(s, w):
    s, w = pd.to_numeric(s, errors="coerce"), pd.to_numeric(w, errors="coerce")
    m = s.notna() & w.notna() & (w > 0)
    return float(np.average(s[m], weights=w[m])) if m.any() else None

raw = pd.read_csv(os.path.join(DATA_DIR, "Player Per Game.csv"))
raw = raw[(raw.season.between(SEASON_MIN, SEASON_MAX)) & (raw.lg == "NBA")].copy()
single = raw[~raw.team.isin(MULTI_TEAM)].copy()
team_3pa_by_season = {}
for season, d in single.groupby("season"):
    season_len = d.g.max()  # l'"iron-man" de la lliga ~ partits del calendari
    tot_3pa = (d.x3pa_per_game.fillna(0) * d.g).sum()
    n_teams = d.team.nunique()
    team_3pa_by_season[int(season)] = round(tot_3pa / (n_teams * season_len), 1)

league = []
for season, d in pg.groupby("season"):
    league.append({
        "season": int(season),
        "fga": round(wmean(d.fga_per_game, d.g), 2),
        "team_x3pa": team_3pa_by_season.get(int(season)),  # triples/equip/partit (canònic)
        "x3pa": round(wmean(d.x3pa_per_game, d.g), 2),     # intents de triple/jugador/partit
        "x3p_pct": round(wmean(d.x3p_percent, d.x3pa_per_game * d.g) * 100, 1),
        "efg": round(wmean(d.e_fg_percent, d.fga_per_game * d.g) * 100, 1),
        "reliance": round(wmean(d.x3pa_per_game, d.g) / wmean(d.fga_per_game, d.g) * 100, 1),
        "pts": round(wmean(d.pts_per_game, d.g), 1),
    })
league = sorted(league, key=lambda x: x["season"])

# 6. Convergència per posició
print("6. Convergència per posició...")
sh_small = sh[["player_id", "season", "avg_dist_fga"]]
pgq = pg[pg.qualified].merge(sh_small, on=["player_id", "season"], how="left")

by_pos = []
for (season, pos), d in pgq.groupby(["season", "pos5"]):
    if pos is None:
        continue
    by_pos.append({
        "season": int(season),
        "pos": pos,
        "reliance": round(wmean(d.x3pa_per_game, d.g) / max(wmean(d.fga_per_game, d.g), 1e-9) * 100, 1),
        "x3pa": round(wmean(d.x3pa_per_game, d.g), 2),
        "avg_dist": round(wmean(d.avg_dist_fga, d.g), 1) if d.avg_dist_fga.notna().any() else None,
        "n": int(len(d)),
    })

# 7. Mort del mig-rang: repartiment de tirs per zona (Player Shooting)
#    Zones: 0-3ft (cèrcol), 3-10ft, 10-16ft, 16ft-línia de 3 (mig llarg), triple
print("7. Dieta de tir per zona (death of mid-range)...")
shq = dedupe(sh)  # ja filtrat; assegurem 1/jugador-temporada
zone_cols = {
    "rim":      "percent_fga_from_x0_3_range",
    "short":    "percent_fga_from_x3_10_range",
    "longmid":  "percent_fga_from_x10_16_range",
    "deepmid":  "percent_fga_from_x16_3p_range",
    "three":    "percent_fga_from_x3p_range",
}
shq = sh.copy()
# pes = nombre aproximat de tirs de camp de cada jugador
diet = []
for season, d in shq.groupby("season"):
    row = {"season": int(season)}
    for key, col in zone_cols.items():
        row[key] = round(wmean(d[col], d.g) * 100, 1)
    diet.append(row)
diet = sorted(diet, key=lambda x: x["season"])

# 8. Jerarquia: titulars vs suplents
print("8. Titulars vs suplents...")
hierarchy = []
for (season, role), d in pg[pg.qualified].groupby(["season", "role"]):
    hierarchy.append({
        "season": int(season),
        "role": role,
        "x3pa": round(wmean(d.x3pa_per_game, d.g), 2),
        "reliance": round(wmean(d.x3pa_per_game, d.g) / max(wmean(d.fga_per_game, d.g), 1e-9) * 100, 1),
    })

# 9. Explorador de jugadors: núvol de punts per temporada
#    x = 3P Reliance, y = avg shot distance, mida = punts, color = posició
print("9. Núvol de jugadors per a l'explorador interactiu...")
players = []
for _, r in pgq.iterrows():
    if r.pos5 is None or pd.isna(r.reliance):
        continue
    players.append({
        "s": int(r.season),
        "n": r.player,
        "p": r.pos5,
        "r": round(float(r.reliance) * 100, 1),                       # 3P reliance %
        "d": round(float(r.avg_dist_fga), 1) if pd.notna(r.avg_dist_fga) else None,
        "pts": round(float(r.pts_per_game), 1),
        "t3": round(float(r.x3pa_per_game), 1),                       # triples intentats/partit
    })
print(f"   {len(players):,} punts (jugador-temporada qualificats)")

# 10. Casos destacats de pivots...
print("10. Casos destacats de pivots...")
spotlight_ids = {
    "shaq":  ("onealsh01", "Shaquille O'Neal"),
    "duncan":("duncati01", "Tim Duncan"),
    "dirk":  ("nowitdi01", "Dirk Nowitzki"),
    "kp":    ("porzikr01", "Kristaps Porziņģis"),
    "embiid":("embiijo01", "Joel Embiid"),
    "jokic": ("jokicni01", "Nikola Jokić"),
    "towns": ("townska01", "Karl-Anthony Towns"),
}
spotlight = {}
for key, (pid, name) in spotlight_ids.items():
    sub = pg[(pg.player_id == pid)].sort_values("season")
    pts = [{"s": int(x.season), "r": round(float(x.reliance) * 100, 1) if pd.notna(x.reliance) else 0,
            "t3": round(float(x.x3pa_per_game), 1)} for x in sub.itertuples() if x.season <= SEASON_MAX]
    if pts:
        spotlight[key] = {"name": name, "series": pts}

# 11. Exportació
os.makedirs(OUT_DIR, exist_ok=True)
payload = {
    "meta": {
        "title": "La revolució del triple i la mort del mig-rang (2000-2024)",
        "source": "Basketball-Reference via sumitrodatta/bball-reference-datasets (= Kaggle NBA All-time Stats)",
        "season_range": [SEASON_MIN, SEASON_MAX],
        "positions": POSITIONS,
        "n_players": len(players),
    },
    "league": league,
    "by_pos": sorted(by_pos, key=lambda x: (x["pos"], x["season"])),
    "diet": diet,
    "hierarchy": sorted(hierarchy, key=lambda x: (x["role"], x["season"])),
    "players": players,
    "spotlight": spotlight,
}
out_path = os.path.join(OUT_DIR, "nba_triple.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
print(f"\nFet. JSON escrit a {out_path} ({os.path.getsize(out_path)/1024:.0f} KB)")

# ----- petit informe de control a stdout -----
print("\n--- CONTROL ---")
print("Triples/EQUIP/partit (lliga):", league[0]["season"], league[0]["team_x3pa"], "->",
      league[-1]["season"], league[-1]["team_x3pa"])
print("Triples/jugador/partit:", league[0]["x3pa"], "->", league[-1]["x3pa"])
print("3P% (lliga):", league[0]["x3p_pct"], "->", league[-1]["x3p_pct"])
c2000 = next(x for x in by_pos if x["pos"] == "C" and x["season"] == 2000)
c2024 = next(x for x in by_pos if x["pos"] == "C" and x["season"] == 2024)
sg2000 = next(x for x in by_pos if x["pos"] == "SG" and x["season"] == 2000)
print(f"3P Reliance Centers: 2000={c2000['reliance']}%  2024={c2024['reliance']}%")
print(f"3P Reliance SG 2000 = {sg2000['reliance']}%  (compara amb C 2024)")
print("Dieta mig-rang (16-3p) :", diet[0]["deepmid"], "->", diet[-1]["deepmid"])
print("Dieta triple           :", diet[0]["three"], "->", diet[-1]["three"])
