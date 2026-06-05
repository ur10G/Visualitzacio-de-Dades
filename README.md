# La revolució del triple i la mort del mig-rang (NBA 2000–2024)

Visualització de dades interactiva per a l'assignatura **M2.959 Visualització de dades** (UOC).
Explora com l'eficiència matemàtica del tir de 3 punts ha reescrit l'arquitectura tàctica de la NBA
entre les temporades 1999-00 i 2023-24: l'explosió del volum de triples, la convergència de les
posicions i la desaparició del tir de mitja distància.

**Autor:** Oriol Garcia Tombas
---

## Preguntes que respon la visualització

1. **Convergència de posicions** — ¿Es comporten els pivots del 2024 com els escortes del 2000 pel que fa al perfil de tir? (gràfic 3 i explorador)
2. **Rendiments decreixents** — ¿L'augment del volum de triples ha fet caure el percentatge d'encert? (gràfic 2)
3. **Jerarquia de l'equip** — ¿Com s'ha repartit la responsabilitat del triple entre titulars i banqueta? (gràfic 6)

I, com a fil narratiu transversal: **la mort del mig-rang** (gràfic 4) i **la metamorfosi del pivot** (gràfic 3).

## Mètriques pròpies (feature engineering)

- **3P Reliance Index** = `x3pa_per_game / fga_per_game` — quina proporció dels tirs de camp d'un jugador són triples.
- **Dieta de tir per zona** — repartiment dels tirs de camp en 5 zones de distància (de `Player Shooting.csv`).
- **Triples per equip i partit** — reconstruït a nivell d'equip per evitar el biaix de la mida de plantilla.

## Estructura del projecte

```
.
├── README.md
├── requirements.txt            # pandas, plotly
├── build_data.py               # pas 1: CSV → json/nba_triple.json
├── build_flourish_csvs.py      # pas 2: JSON → flourish_csv/*.csv
├── data/
│   ├── Player Per Game.csv
│   └── Player Shooting.csv
├── json/
│   └── nba_triple.json
└── flourish_csv/
    ├── 01_volum.csv
    ├── 02_volum_vs_encert.csv
    ├── 03_reliance_posicio.csv
    ├── 04_dieta_tir.csv
    ├── 05_explorador.csv
    └── 06_jerarquia.csv
```

## Com reproduir-ho

1. **Obtenir les dades** — Dataset de Basketball-Reference recopilat per [`sumitrodatta/bball-reference-datasets`](https://github.com/sumitrodatta/bball-reference-datasets),
   equivalent al dataset de Kaggle *NBA All time Stats (1947-Present)*. Calen dos fitxers:
   - `Player Per Game.csv`
   - `Player Shooting.csv`

   ```bash
   git clone https://github.com/sumitrodatta/bball-reference-datasets.git
   mkdir -p data && cp bball-reference-datasets/Data/"Player Per Game.csv" \
                       bball-reference-datasets/Data/"Player Shooting.csv" data/
   ```

2. **Instal·lar dependències:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Generar el JSON intermedi:**
   ```bash
   python build_data.py
   # Sortida: json/nba_triple.json
   ```

4. **Exportar els CSVs per a Flourish:**
   ```bash
   python build_flourish_csvs.py
   # Sortida: flourish_csv/01_volum.csv … 06_jerarquia.csv
   ```

## Eines

Python · pandas · Flourish

## Llicència

Codi sota llicència MIT. Les dades pertanyen a Basketball-Reference / Sports Reference LLC
i s'utilitzen amb finalitats acadèmiques.
