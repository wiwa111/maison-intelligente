"""
Mini-projet IoT - Maison intelligente : tableau de bord Streamlit (facultatif)

Lancement :
    streamlit run dashboard_maison.py

Le fichier maison_intelligente.py doit se trouver dans le meme dossier.
"""

import matplotlib.pyplot as plt
import streamlit as st

from maison_intelligente import (
    SEUIL_LUX_DEFAUT,
    DELAI_DEFAUT,
    MANUEL_DEBUT_DEFAUT,
    MANUEL_FIN_DEFAUT,
    comparer_strategies,
    simuler_maison,
    tracer_chronologie,
    tracer_comparaison,
)

st.set_page_config(page_title="Maison intelligente", layout="wide")
st.title("Tableau de bord - Maison intelligente (simulation)")
st.caption("Capteurs de présence et de luminosité virtuels, éclairage commandé automatiquement.")

# ---------------------------------------------------------------
# Parametres (barre laterale)
# ---------------------------------------------------------------
with st.sidebar:
    st.header("Paramètres")
    jours = st.slider("Durée de la simulation (jours)", 3, 30, 7)
    seuil = st.slider("Seuil de luminosité (lux)", 20, 400, SEUIL_LUX_DEFAUT, step=10)
    delai = st.slider("Délai de réaction (pas de 10 min)", 0, 6, DELAI_DEFAUT)
    seed = st.number_input("Graine aléatoire", value=42, step=1)
    manuel_actif = st.checkbox("Commande manuelle active", value=True)
    plage = st.slider("Plage de commande manuelle (heures)", 0, 24,
                      (MANUEL_DEBUT_DEFAUT, MANUEL_FIN_DEFAUT))

# ---------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------
df = simuler_maison(
    jours=jours,
    seuil=seuil,
    delai=delai,
    manuel_debut=plage[0] if manuel_actif else None,
    manuel_fin=plage[1] if manuel_actif else None,
    seed=int(seed),
)
tab = comparer_strategies(df)

# ---------------------------------------------------------------
# Indicateurs cles
# ---------------------------------------------------------------
eco = tab.loc["Automatique", "Économie vs toujours allumée (%)"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Énergie - toujours allumée",
          f"{tab.loc['Toujours allumée', 'Énergie (kWh)']:.3f} kWh")
c2.metric("Énergie - automatique",
          f"{tab.loc['Automatique', 'Énergie (kWh)']:.3f} kWh")
c3.metric("Économie (automatique)", f"{eco:.1f} %")
c4.metric("Activations automatiques",
          int(tab.loc["Automatique", "Nombre d'activations"]))

# ---------------------------------------------------------------
# Chronologie d'une journee
# ---------------------------------------------------------------
st.subheader("Chronologie d'une journée")
jour = st.selectbox("Journée", range(jours), format_func=lambda j: f"Jour {j + 1}")
fig1 = tracer_chronologie(df, jour=jour, seuil=seuil)
st.pyplot(fig1)
plt.close(fig1)

# ---------------------------------------------------------------
# Comparaison des strategies
# ---------------------------------------------------------------
st.subheader("Comparaison des stratégies")
st.dataframe(tab, use_container_width=True)
fig2 = tracer_comparaison(tab)
st.pyplot(fig2)
plt.close(fig2)

st.download_button(
    "Télécharger les données (CSV)",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="donnees_maison.csv",
    mime="text/csv",
)
