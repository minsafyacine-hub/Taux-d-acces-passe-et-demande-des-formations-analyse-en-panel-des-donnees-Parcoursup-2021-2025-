# Taux d’accès passé et demande des formations sur Parcoursup (2021-2025)
 
Je cherche à déterminer si, à capacité donnée, le taux d’accès d’une formation à l’année n-1 est associé à la pression de la demande de l’année n sur Parcoursup.
 
**Résultat principal :** un point de taux d’accès en plus l’année précédente est associé à environ 0,21 % de vœux en plus. Il s’agit d’une association, pas d’un effet causal.
 
## Données
 
J’utilise la base de données publique du gouvernement sous forme d’API, pour 2021, 2022, 2023, 2024 et 2025 :
 
`https://data.enseignementsup-recherche.gouv.fr/api/explore/v2.1/catalog/datasets/<identifiant>/exports/csv`
 
Identifiants : `fr-esr-parcoursup_2021` à `fr-esr-parcoursup_2024`, et `fr-esr-parcoursup` pour 2025.
 
Chaque fichier contient entre autres les variables que je retiens (`colonnes_retenues` dans le code) :
 
| Variable | Description |
|---|---|
| `cod_aff_form` | Code identifiant la formation dans Parcoursup |
| `cod_uai` | Code officiel de l’établissement |
| `fili` | Grandes filières, pour comparer les types de formations (Licences, BTS, BUT, CPGE…) |
| `capa_fin` | Capacité de la formation |
| `voe_tot` | Nombre de candidats ayant formulé un vœu |
| `taux_acces_ens` | Taux d’accès (utilisé en n-1) |
 
## Préparation des données
 
À la lecture, je précise le séparateur (`;`) et l’encodage (`utf-8-sig`). En 2021, le taux d’accès s’appelle `taux_adm_psup` : je le renomme `taux_acces_ens` pour conformer le nommage sur toutes les années.
 
Je transforme `capa_fin`, `voe_tot` et `taux_acces_ens` en variables numériques.
 
Je réalise ensuite un nettoyage qui décompte les pertes :
 
| Étape | Lignes retirées |
|---|---|
| Identifiants manquants (repérés avec `notna()`) | 0 |
| Capacités nulles ou manquantes (on garde `capa_fin > 0`) | 10 |
| Vœux nuls ou manquants (on garde `voe_tot > 0`) | 273 |
 
Le tableau passe de 69 240 à 68 957 lignes. Je vérifie enfin qu’il n’y a pas de doublons formation-année.
 
### Variable retard
 
Je dois faire attention à comparer l’année n à n-1. Je copie les colonnes `cod_aff_form`, `annee` et `taux_acces_ens`, **ajoute 1 à l’année**, puis renomme le taux d’accès en `tx_acces1`. Je fusionne ensuite cette copie avec le tableau principal sur le code de la formation et l’année (jointure à gauche).
 
Les vœux et les capacités sont transformés en logarithmes népériens, pour raisonner en variations relatives et retirer les valeurs nulles (passer de 100 à 1 000 n’est pas la même chose que passer de 4 000 à 4 030 par exemple).
 
Je retire les lignes sans `tx_acces1` et nomme ce sous-ensemble `panel` : il contient **52 526 observations**.
 
## Statistiques descriptives
 
### Vœux médians par filière et par année
 
| Filière | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Autre formation | 201 | 197 | 216,5 | 184 | 202,5 |
| BTS | 332,5 | 313 | 323 | 240 | 240 |
| BUT | 1021 | 979 | 961 | 927 | 1013 |
| CPGE | 668 | 716,5 | 767 | 1007 | 960 |
| EFTS | 195 | 151 | 128 | 132 | 132 |
| École d'ingénieur | 380 | 587 | 682,5 | 477 | 461 |
| École de commerce | 748 | 685 | 650,5 | 637 | 438,5 |
| IFSI | 4280 | 3992 | 3501,5 | 2317,5 | 3685,5 |
| Licence | 528,5 | 509 | 549 | 546 | 585 |
| Licence LAS | 489 | 433 | 462 | 548 | 577 |
| PASS | 2520 | 2496 | 2450,5 | 2570 | 2842 |
 
- Les IFSI (soins infirmiers) ont le plus de vœux médians. Ils baissent de 4 280 en 2021 à 2 317,5 en 2024, puis remontent à 3 685,5 en 2025.
- Les vœux médians des écoles de commerce ont fortement diminué (748 en 2021, 637 en 2024 et 438,5 en 2025).
- Ceux des écoles d’ingénieurs ont augmenté jusqu’en 2023 puis diminué (380 ; 587 ; 682,5 ; 477 ; 461).
- Les parcours PASS sont les 2es plus demandés après les IFSI, avec une forte augmentation en 2025 (+272).
- Les BUT ont baissé entre 2021 et 2024 puis sont remontés à 1 013 en 2025. Les CPGE les ont dépassés en 2024 (1 007 contre 927).
 
### Variation du taux d’accès au sein d’une formation
 
Je calcule pour chaque formation l’écart-type de son taux d’accès au fil des années. Sur 14 708 formations, cet écart-type vaut en moyenne 9,51 points (dispersion entre formations : 7,45).

| Statistique | Écart-type du taux d’accès (points) |
|---|---|
| Nombre de formations | 14 708 |
| Moyenne | 9,51 |
| Écart-type | 7,45 |
| Minimum | 0,00 |
| 1er quartile (25 %) | 4,04 |
| Médiane (50 %) | 8,11 |
| 3e quartile (75 %) | 13,44 |
| Maximum | 70,71 |
 
![Distribution de l’écart-type intra-formation du taux d’accès](Figure_1.png)
 
La distribution est asymétrique à droite : pour la plupart des formations, le taux d’accès varie modérément d’une année à l’autre, et une minorité affiche de fortes variations. Environ 1 600 formations ont un écart-type proche de 0, et quelques dizaines dépassent 35 points.
 
## Modèle économétrique
 
J’estime un modèle à effets fixes formation et année :
 
`log(vœux)_it = β · tx_acces1_it + γ · log(capacité)_it + α_i + δ_t + ε_it`
 
où `α_i` est l’effet fixe formation et `δ_t` l’effet fixe année. Les erreurs-types sont groupées par établissement (`cov_type="clustered"`) : elles restent valables en présence d’hétéroscédasticité et de corrélation entre observations d’un même établissement. L’option `drop_absorbed=True` retire les variables absorbées par les effets fixes.
 
## Résultats
 
| Parameter Estimates | Parameter | Std. Err. | T-stat | P-value | Lower CI | Upper CI |
|---|---|---|---|---|---|---|
| tx_acces1 | 0.0021 | 0.0002 | 9.1002 | 0.0000 | 0.0016 | 0.0025 |
| log_capa | 0.2751 | 0.0254 | 10.812 | 0.0000 | 0.2252 | 0.3249 |
 
- **Taux d’accès en n-1 :** une hausse de 1 point est associée à une hausse d’environ 0,21 % des vœux. Le coefficient est statistiquement significatif au seuil de 5 %.
- **Capacité :** une hausse de 1 % des places est associée à une hausse d’environ 0,275 % des vœux, significative au seuil de 5 %.
 
| PanelOLS Estimation Summary | | | |
|---|---|---|---|
| Dep. Variable: | log_voeux | R-squared: | 0.0203 |
| Estimator: | PanelOLS | R-squared (Between): | 0.3231 |
| No. Observations: | 52526 | R-squared (Within): | 0.0164 |
| Date: | Sat, Jan 02 2027 | R-squared (Overall): | 0.3227 |
| Time: | 02:20:00 | Log-likelihood | 4886.8 |
| Cov. Estimator: | Clustered | | |
| | | F-statistic: | 392.93 |
| Entities: | 14688 | P-value | 0.0000 |
| Avg Obs: | 3.5761 | Distribution: | F(2,37833) |
| Min Obs: | 1.0000 | | |
| Max Obs: | 4.0000 | F-statistic (robust): | 99.408 |
| | | P-value | 0.0000 |
| Time periods: | 4 | Distribution: | F(2,37833) |
| Avg Obs: | 1.313e+04 | | |
| Min Obs: | 1.27e+04 | | |
| Max Obs: | 1.351e+04 | | |
 
Le R² le plus pertinent pour moi est celui de 0,0203 : une fois les différences entre formations et entre années retirées, les variables explicatives expliquent environ 2 % de la variation restante de `log(vœux)`.
 
Le test de poolabilité rejette l’hypothèse d’absence d’effets fixes : ils sont conjointement significatifs.
F-test for Poolability: 28.680
P-value: 0.0000
Distribution: F(14690,37833)

## Limites
 
- Mon modèle mesure une association entre `log(vœux)`, `log(capacité)` et le taux d’accès en n-1, avec effets fixes. On ne peut donc pas conclure à une relation causale.
- Une forte demande en n-1 fait baisser le taux d’accès de n-1, puis la demande peut retomber en n. Cela produit un coefficient positif même si les candidats ne réagissent pas au taux d’accès.
- Des variables omises qui changent dans le temps (réputation, changements de l’offre locale, etc.) peuvent biaiser les coefficients.
- Les données viennent du site du ministère, que je considère comme une source sûre, mais je ne les ai pas collectées moi-même.
 
## Reproduire le travail
 
Outils : Python, pandas, NumPy, Matplotlib, linearmodels.
 
```bash
pip install pandas numpy matplotlib linearmodels
python [À compléter : nom du script]
```
