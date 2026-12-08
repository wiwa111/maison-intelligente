"""
Mini-projet IoT - Maison intelligente (simulation Python)
=========================================================

Une maison est simulee avec :
  - un capteur de presence virtuel (occupant present / absent) ;
  - un capteur de luminosite virtuel (en lux) ;
  - un eclairage virtuel (actionneur) commande automatiquement.

Regle de decision :
  SI presence ET luminosite < seuil ALORS allumer l'eclairage
  (avec un delai de reaction du controleur).

Strategies comparees :
  1. Eclairage toujours allume (reference)
  2. Eclairage automatique
  3. Eclairage automatique + commande manuelle (facultative)

Hypotheses de simulation :
  - pas de temps : 10 minutes ;
  - presence : modele probabiliste (entrees / sorties selon l'heure de la journee) ;
  - luminosite : lumiere naturelle (courbe du soleil de 6 h a 20 h) x meteo du jour + bruit ;
  - journee 3 tres nuageuse : situation limite (meteo = 0,2) ;
  - lampe LED de 10 W ;
  - prix de l'electricite : 0,15 EUR/kWh (hypothese, a adapter) ;
  - seuil de luminosite : 150 lux (hypothese) ;
  - delai de reaction : 1 pas (10 min) avant l'allumage.

Bibliotheques : NumPy, Pandas, Matplotlib.
Execution : python maison_intelligente.py   (ou dans Google Colab / Jupyter)
"""

import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


# ---------------------------------------------------------------
# 1. Parametres de simulation
# ---------------------------------------------------------------
PAS_MIN = 10                  # une mesure toutes les 10 minutes
PUISSANCE_LAMPE_W = 10        # puissance nominale d'une lampe LED (W)
PRIX_KWH = 0.15               # cout de l'electricite (EUR/kWh) - hypothese
SEUIL_LUX_DEFAUT = 150        # en dessous de ce seuil, la piece est sombre (lux)
DELAI_DEFAUT = 1              # delai de reaction, en pas de 10 min
MANUEL_DEBUT_DEFAUT = 20      # commande manuelle facultative : de 20 h...
MANUEL_FIN_DEFAUT = 21        # ...a 21 h
DATE_DEBUT = "2026-12-07 00:00"
SEED_DEFAUT = 42

STRATEGIES = {
    "Toujours allumée": "lampe_toujours_allumee",
    "Automatique": "lampe_automatique",
    "Automatique + manuel": "lampe_auto_manuel",
}


# ---------------------------------------------------------------
# 2. Horloge de la simulation
# ---------------------------------------------------------------
def generer_horloge(jours):
    """Retourne les horodatages et l'heure decimale (0 a 24) de chaque pas."""
    n = int(jours * 24 * 60 / PAS_MIN)
    dates = pd.date_range(DATE_DEBUT, periods=n, freq=f"{PAS_MIN}min")
    heures = (dates.hour + dates.minute / 60).values
    return dates, heures


# ---------------------------------------------------------------
# 3. Capteurs virtuels
# ---------------------------------------------------------------
def simuler_presence(heures, rng):
    """
    Capteur de presence virtuel.
    Modele de Markov : l'occupant entre ou sort avec une probabilite
    qui depend de l'heure de la journee.
    """
    presence = np.zeros(len(heures), dtype=bool)
    etat = False
    for i, h in enumerate(heures):
        if etat:
            # sortie : frequente en journee (travail), rare la nuit
            p_sortie = 0.20 if 8 <= h < 17 else 0.04
            if rng.random() < p_sortie:
                etat = False
        else:
            # entree : matin et soiree
            if 7 <= h < 9:
                p_entree = 0.15
            elif 17 <= h < 23:
                p_entree = 0.10
            else:
                p_entree = 0.01
            if rng.random() < p_entree:
                etat = True
        presence[i] = etat
    return presence


def simuler_luminosite(heures, jours, rng):
    """
    Capteur de luminosite virtuel (en lux).
    Lumiere naturelle : courbe du soleil entre 6 h et 20 h,
    multipliee par un facteur meteo propre a chaque jour, plus un bruit de mesure.
    """
    n = len(heures)
    index_jour = np.arange(n) * PAS_MIN // (24 * 60)

    facteurs = rng.uniform(0.6, 1.0, size=jours)   # journees normales
    if jours >= 3:
        facteurs[2] = 0.2                          # journee tres nuageuse (cas limite)

    soleil = np.clip(np.sin(np.pi * (heures - 6) / 14), 0, None)
    lux = 800 * soleil * facteurs[index_jour] + rng.normal(0, 10, n)
    return np.clip(lux, 0, None)


def planning_manuel(heures, debut, fin):
    """Commande manuelle facultative : l'utilisateur allume entre debut et fin (heures)."""
    if debut is None or fin is None:
        return np.zeros(len(heures), dtype=bool)
    return (heures >= debut) & (heures < fin)


# ---------------------------------------------------------------
# 4. Algorithmes de decision (actionneur : eclairage)
# ---------------------------------------------------------------
def strategie_toujours_allumee(n):
    """Reference : l'eclairage reste allume en permanence."""
    return np.ones(n, dtype=bool)


def strategie_automatique(presence, lux, seuil, delai):
    """
    Regle : SI presence ET luminosite < seuil ALORS allumer.
    Le controleur n'allume qu'apres 'delai' pas consecutifs de besoin
    (delai de reaction du capteur et du controleur).
    """
    besoin = presence & (lux < seuil)
    lampe = np.zeros(len(besoin), dtype=bool)
    compteur = 0
    for i, b in enumerate(besoin):
        compteur = compteur + 1 if b else 0
        lampe[i] = compteur > delai
    return lampe


# ---------------------------------------------------------------
# 5. Simulation complete
# ---------------------------------------------------------------
def simuler_maison(jours=7, seuil=SEUIL_LUX_DEFAUT, delai=DELAI_DEFAUT,
                   manuel_debut=MANUEL_DEBUT_DEFAUT, manuel_fin=MANUEL_FIN_DEFAUT,
                   seed=SEED_DEFAUT):
    """Lance la simulation et retourne un DataFrame (une ligne par pas de 10 min)."""
    rng = np.random.default_rng(seed)
    dates, heures = generer_horloge(jours)

    presence = simuler_presence(heures, rng)
    lux = simuler_luminosite(heures, jours, rng)
    n = len(heures)

    lampe_auto = strategie_automatique(presence, lux, seuil, delai)
    manuel = planning_manuel(heures, manuel_debut, manuel_fin)

    return pd.DataFrame({
        "horodatage": dates,
        "heure": heures.round(2),
        "presence": presence,
        "luminosite_lux": lux.round(1),
        "sombre": lux < seuil,
        "lampe_toujours_allumee": strategie_toujours_allumee(n),
        "lampe_automatique": lampe_auto,
        "lampe_auto_manuel": lampe_auto | manuel,
    })


# ---------------------------------------------------------------
# 6. Indicateurs
# ---------------------------------------------------------------
def calculer_indicateurs(df, colonne):
    """Calcule les indicateurs demandes pour une strategie d'eclairage."""
    pas_h = PAS_MIN / 60
    lampe = df[colonne].values.astype(bool)
    presence = df["presence"].values.astype(bool)
    sombre = df["sombre"].values.astype(bool)

    duree_h = lampe.sum() * pas_h
    activations = int((np.diff(lampe.astype(int), prepend=0) == 1).sum())
    obscurite_h = (presence & sombre & ~lampe).sum() * pas_h
    energie_kwh = PUISSANCE_LAMPE_W * duree_h / 1000
    cout = energie_kwh * PRIX_KWH

    return {
        "Durée d'éclairage (h)": round(duree_h, 1),
        "Nombre d'activations": activations,
        "Présence dans l'obscurité (h)": round(obscurite_h, 2),
        "Énergie (kWh)": round(energie_kwh, 3),
        "Coût estimé (€)": round(cout, 3),
    }


def comparer_strategies(df):
    """Tableau comparatif des strategies et economie par rapport a l'eclairage permanent."""
    lignes = {nom: calculer_indicateurs(df, col) for nom, col in STRATEGIES.items()}
    tab = pd.DataFrame(lignes).T.astype(float)
    reference = tab.loc["Toujours allumée", "Énergie (kWh)"]
    tab["Économie vs toujours allumée (%)"] = (
        (reference - tab["Énergie (kWh)"]) / reference * 100
    ).round(1)
    return tab


# ---------------------------------------------------------------
# 7. Graphiques
# ---------------------------------------------------------------
def tracer_chronologie(df, jour=0, seuil=SEUIL_LUX_DEFAUT):
    """Graphique 1 : presence, luminosite et eclairage automatique sur une journee."""
    pas_jour = 24 * 60 // PAS_MIN
    d = df.iloc[jour * pas_jour:(jour + 1) * pas_jour]
    x = d["horodatage"]

    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, sharex=True, figsize=(11, 8))

    ax1.step(x, d["presence"].astype(int), where="post", color="tab:blue")
    ax1.set_ylabel("Présence\n(0 = absent, 1 = présent)")
    ax1.set_yticks([0, 1])
    ax1.set_title(f"Journée {jour + 1} : présence, luminosité et éclairage automatique")

    ax2.plot(x, d["luminosite_lux"], color="goldenrod", label="Luminosité mesurée")
    ax2.axhline(seuil, color="red", linestyle="--", label=f"Seuil = {seuil} lux")
    ax2.set_ylabel("Luminosité (lux)")
    ax2.legend(loc="upper right")

    ax3.step(x, d["lampe_automatique"].astype(int), where="post", color="tab:green")
    ax3.set_ylabel("Éclairage\n(0 = éteint, 1 = allumé)")
    ax3.set_yticks([0, 1])
    ax3.set_xlabel("Heure de la journée")
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    fig.tight_layout()
    return fig


def tracer_comparaison(tab):
    """Graphique 2 : durée d'éclairage et énergie par strategie."""
    noms = list(tab.index)
    couleurs = ["grey", "tab:green", "tab:orange"][:len(noms)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

    b1 = ax1.bar(noms, tab["Durée d'éclairage (h)"], color=couleurs)
    ax1.bar_label(b1, fmt="%.1f h")
    ax1.set_ylabel("Durée d'éclairage (heures)")
    ax1.set_title("Durée d'éclairage sur la période simulée")
    ax1.tick_params(axis="x", labelrotation=10)

    b2 = ax2.bar(noms, tab["Énergie (kWh)"], color=couleurs)
    ax2.bar_label(b2, fmt="%.3f kWh")
    ax2.set_ylabel("Énergie consommée (kWh)")
    ax2.set_title("Consommation énergétique estimée")
    ax2.tick_params(axis="x", labelrotation=10)

    fig.tight_layout()
    return fig


# ---------------------------------------------------------------
# 8. Programme principal
# ---------------------------------------------------------------
def main(dossier="resultats"):
    os.makedirs(dossier, exist_ok=True)

    df = simuler_maison()
    tab = comparer_strategies(df)

    print("=== Comparaison des strategies d'eclairage (7 jours simules) ===")
    print(tab.to_string())

    df.to_csv(os.path.join(dossier, "donnees_maison.csv"), index=False)
    tab.to_csv(os.path.join(dossier, "comparaison_strategies.csv"))

    # Journee 3 = journee tres nuageuse (situation limite)
    fig1 = tracer_chronologie(df, jour=2)
    fig1.savefig(os.path.join(dossier, "chronologie_jour3.png"), dpi=120)

    fig2 = tracer_comparaison(tab)
    fig2.savefig(os.path.join(dossier, "comparaison_strategies.png"), dpi=120)

    print(f"\nFichiers enregistres dans le dossier : {dossier}/")
    plt.show()


if __name__ == "__main__":
    main()
