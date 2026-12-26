import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from linearmodels.panel import PanelOLS

BASE = "https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets"
JEUX = {2021: "fr-esr-parcoursup_2021", 2022: "fr-esr-parcoursup_2022",
        2023: "fr-esr-parcoursup_2023", 2024: "fr-esr-parcoursup_2024",
        2025: "fr-esr-parcoursup"}  # le jeu sans suffixe = 2025
COLS = ["cod_aff_form", "cod_uai", "fili", "capa_fin", "voe_tot", "taux_acces_ens"]

# données brutes, lues directement depuis l'url d'export
def charger(annee, jeu):
    url = f"{BASE}/{jeu}/exports/csv?delimiter=%3B&use_labels=false"
    print(annee, url)
    df = pd.read_csv(url, sep=";", encoding="utf-8-sig", low_memory=False)
    if "taux_acces_ens" not in df.columns:
        df = df.rename(columns={"taux_adm_psup": "taux_acces_ens"})
    manquantes = [c for c in COLS if c not in df.columns]
    if manquantes:
        raise KeyError(f"{annee} : colonnes absentes {manquantes}\n{list(df.columns)}")
    return df[COLS].assign(annee=annee)

brut = pd.concat([charger(a, j) for a, j in JEUX.items()], ignore_index=True)

# nettoyage, avec décompte des pertes
df = brut.copy()
for c in ["capa_fin", "voe_tot", "taux_acces_ens"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
print("\nLignes brutes :", len(df))
for nom, masque in [
    ("identifiant manquant", lambda d: d.cod_aff_form.notna() & d.cod_uai.notna()),
    ("capacité nulle ou manquante", lambda d: d.capa_fin > 0),
    ("vœux nuls ou manquants", lambda d: d.voe_tot > 0),
]:
    avant = len(df)
    df = df[masque(df)]
    print(f"  retirées ({nom}) : {avant - len(df)}")
assert not df.duplicated(["cod_aff_form", "annee"]).any(), "doublons formation-année"

# variables : le retard est pris sur l'année t-1 
retard = df[["cod_aff_form", "annee", "taux_acces_ens"]].copy()
retard["annee"] += 1
retard = retard.rename(columns={"taux_acces_ens": "tx_acces1"})
df = df.merge(retard, on=["cod_aff_form", "annee"], how="left")
df["log_voeux"] = np.log(df.voe_tot)
df["log_capa"] = np.log(df.capa_fin)
panel = df.dropna(subset=["tx_acces1"])
print("Observations utilisables :", len(panel))

# description et graphiques
print("\nVœux médians par filière et par année :")
print(df.pivot_table(index="fili", columns="annee", values="voe_tot", aggfunc="median"))
ecarts = df.groupby("cod_aff_form").taux_acces_ens.std()
print("\nÉcart-type du taux d'accès au sein d'une formation :\n", ecarts.describe())
ecarts.hist(bins=50)
plt.xlabel("Écart-type intra-formation du taux d'accès (points)")
plt.ylabel("Nombre de formations")
plt.savefig("variation_intra.png", dpi=150, bbox_inches="tight")
plt.close()

# modèle : effets fixes formation et année, erreurs groupées par établissement
p = panel.set_index(["cod_aff_form", "annee"])
res = PanelOLS.from_formula(
    "log_voeux ~ tx_acces1 + log_capa + EntityEffects + TimeEffects",
    data=p, drop_absorbed=True,
).fit(cov_type="clustered", clusters=p[["cod_uai"]].apply(lambda s: s.astype("category").cat.codes))
print(res)