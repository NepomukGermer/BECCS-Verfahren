import streamlit as st

st.set_page_config(
    page_title="Klima- & Berechnungs-Hub",
    layout="wide",
)

BECCS_BIOMASSE_PROFILE = {
    "Waldrestholz / Hackschnitzel": {
        "co2_faktor_t_pro_t_tm": 1.65,
        "biomasse_kosten_eur_pro_t_tm": 68.0,
        "transport_basis_eur_pro_t_tm": 12.0,
    },
    "Paludikultur-Biomasse (Rohrglanzgras / Schilf)": {
        "co2_faktor_t_pro_t_tm": 1.58,
        "biomasse_kosten_eur_pro_t_tm": 85.0,
        "transport_basis_eur_pro_t_tm": 14.5,
    },
    "Sägewerksnebenprodukte (Rinde / Späne)": {
        "co2_faktor_t_pro_t_tm": 1.70,
        "biomasse_kosten_eur_pro_t_tm": 55.0,
        "transport_basis_eur_pro_t_tm": 9.5,
    },
    "Agrarreststoffe (Stroh / Reststoffe)": {
        "co2_faktor_t_pro_t_tm": 1.52,
        "biomasse_kosten_eur_pro_t_tm": 72.0,
        "transport_basis_eur_pro_t_tm": 13.0,
    },
}

BECCS_SPEICHER_PFADE = {
    "Offshore-Speicher (Nordsee, Pipeline/Schiff)": {
        "capture_und_transport_eur_pro_t_co2": 62.0,
        "speicherung_eur_pro_t_co2": 28.0,
        "energie_penalty_pct": 12.0,
    },
    "Onshore-Geologie (Salinare Aquifere / Depleted Fields)": {
        "capture_und_transport_eur_pro_t_co2": 54.0,
        "speicherung_eur_pro_t_co2": 22.0,
        "energie_penalty_pct": 11.0,
    },
    "Mineralisierung / Karbonatisierung": {
        "capture_und_transport_eur_pro_t_co2": 68.0,
        "speicherung_eur_pro_t_co2": 42.0,
        "energie_penalty_pct": 14.0,
    },
}


def berechne_beccs_programm(
    biomasse_art: str,
    speicher_pfad: str,
    biomasse_menge_t_tm: float,
    abscheidegrad_pct: float,
    transport_km: float = 50.0,
    strom_erloes_eur_pro_t_co2: float = 45.0,
    cdr_zertifikat_erloes_eur_pro_t_co2: float = 95.0,
    foerderung_gesamt_eur_jahr: float = 0.0,
    nutze_pauschal_kosten: bool = False,
    pauschal_kosten_eur_pro_t_co2: float = 95.0,
    pauschal_erloes_eur_pro_t_co2: float = 110.0,
) -> dict:
    bm = BECCS_BIOMASSE_PROFILE.get(
        biomasse_art, BECCS_BIOMASSE_PROFILE["Waldrestholz / Hackschnitzel"]
    )
    sp = BECCS_SPEICHER_PFADE.get(
        speicher_pfad,
        BECCS_SPEICHER_PFADE["Offshore-Speicher (Nordsee, Pipeline/Schiff)"],
    )

    effektiver_abscheidegrad = max(
        0.0,
        min(
            1.0,
            (abscheidegrad_pct / 100.0) * (1.0 - sp["energie_penalty_pct"] / 200.0),
        ),
    )
    co2_entfernung_t = max(
        0.0,
        biomasse_menge_t_tm
        * bm["co2_faktor_t_pro_t_tm"]
        * effektiver_abscheidegrad,
    )

    if nutze_pauschal_kosten:
        gesamtkosten_jahr = co2_entfernung_t * pauschal_kosten_eur_pro_t_co2
        markterloes_jahr = co2_entfernung_t * pauschal_erloes_eur_pro_t_co2
    else:
        biomasse_kosten_jahr = biomasse_menge_t_tm * (
            bm["biomasse_kosten_eur_pro_t_tm"]
            + bm["transport_basis_eur_pro_t_tm"] * (transport_km / 50.0)
        )
        ccs_kosten_jahr = co2_entfernung_t * (
            sp["capture_und_transport_eur_pro_t_co2"]
            + sp["speicherung_eur_pro_t_co2"]
        )
        gesamtkosten_jahr = biomasse_kosten_jahr + ccs_kosten_jahr
        markterloes_jahr = co2_entfernung_t * (
            strom_erloes_eur_pro_t_co2 + cdr_zertifikat_erloes_eur_pro_t_co2
        )

    erloes_inkl_foerderung_jahr = markterloes_jahr + foerderung_gesamt_eur_jahr
    netto_ertrag_jahr = erloes_inkl_foerderung_jahr - gesamtkosten_jahr

    if co2_entfernung_t > 0:
        vermeidungskosten_pro_t = max(
            0.0, (gesamtkosten_jahr - markterloes_jahr) / co2_entfernung_t
        )
        nettoertrag_pro_t = netto_ertrag_jahr / co2_entfernung_t
        foerderkosten_pro_t = foerderung_gesamt_eur_jahr / co2_entfernung_t
    else:
        vermeidungskosten_pro_t = 0.0
        nettoertrag_pro_t = 0.0
        foerderkosten_pro_t = 0.0

    return {
        "biomasse_art": biomasse_art,
        "speicher_pfad": speicher_pfad,
        "co2_entfernung_t": co2_entfernung_t,
        "gesamtkosten_jahr": gesamtkosten_jahr,
        "markterloes_jahr": markterloes_jahr,
        "erloes_inkl_foerderung_jahr": erloes_inkl_foerderung_jahr,
        "netto_ertrag_jahr": netto_ertrag_jahr,
        "vermeidungskosten_pro_t": vermeidungskosten_pro_t,
        "nettoertrag_pro_t": nettoertrag_pro_t,
        "foerderkosten_pro_t": foerderkosten_pro_t,
    }


st.markdown(
    """
    <style>
        .stApp {
            background-color: #0b0f17;
            color: #f3f4f6;
        }
        .hero-box {
            background: linear-gradient(90deg, #115e4b 0%, #154c9e 100%);
            border-radius: 12px;
            padding: 22px 26px;
            margin-bottom: 14px;
            border: 1px solid rgba(255,255,255,0.08);
        }
        .hero-title {
            font-size: 1.7rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0 0 6px 0;
        }
        .hero-sub {
            font-size: 0.92rem;
            color: #dbeafe;
            margin: 0;
        }
        .tech-card {
            background: linear-gradient(120deg, #134e4a 0%, #1d4ed8 100%);
            border-radius: 12px;
            padding: 20px;
            color: #ffffff;
            margin-bottom: 12px;
        }
        .chain-card {
            background-color: #121824;
            border: 1px solid #263146;
            border-radius: 12px;
            padding: 16px 20px;
            color: #f3f4f6;
        }
        .kpi-card {
            background-color: #141b29;
            border: 1px solid #2b3852;
            border-radius: 12px;
            padding: 16px 20px;
        }
        .kpi-label {
            font-size: 0.82rem;
            color: #9ca3af;
            margin-bottom: 8px;
        }
        .kpi-value {
            font-size: 1.55rem;
            font-weight: 700;
            color: #ffffff;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">🌿 Klima- &amp; Berechnungs-Hub</div>
        <div class="hero-sub">Interaktive Wirtschaftlichkeits- &amp; Klimawirkungsanalyse für Moor-Wiedervernässung, Paludikultur und BECCS</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_moor, tab_beccs, tab_vergleich = st.tabs(
    [
        "🌱 Moor-Berechnung",
        "⚡ BECCS-Berechnung",
        "📊 Vergleich & Volkswirtschaft",
    ]
)

with tab_beccs:
    st.markdown("## BECCS (Bioenergy with Carbon Capture and Storage)")

    col_left, col_right = st.columns([1.45, 1.0], gap="large")

    with col_left:
        biomasse_menge = st.number_input(
            "Biomasseeinsatz (t Trockenmasse / Jahr):",
            min_value=0.0,
            max_value=1_000_000.0,
            value=50000.0,
            step=1000.0,
            format="%.2f",
        )
        abscheidegrad = st.slider(
            "CO₂-Abscheidegrad (%)",
            min_value=0,
            max_value=100,
            value=85,
        )
        pauschal_kosten = st.number_input(
            "Spezifische Gesamtkosten BECCS (€ / t CO₂):",
            min_value=0.0,
            max_value=1000.0,
            value=95.0,
            step=1.0,
            format="%.2f",
        )
        pauschal_erloes = st.number_input(
            "Erlöse / Gutschriften BECCS (€ / t CO₂):",
            min_value=0.0,
            max_value=1000.0,
            value=110.0,
            step=1.0,
            format="%.2f",
        )

        with st.expander("Weitere Parameter (Biomasseart, Speicherpfad & Förderung)"):
            biomasse_art = st.selectbox(
                "Biomasseart", list(BECCS_BIOMASSE_PROFILE.keys())
            )
            speicher_pfad = st.selectbox(
                "Speicherpfad", list(BECCS_SPEICHER_PFADE.keys())
            )
            nutze_pauschal = st.checkbox(
                "Pauschale Kosten & Erlöse pro t CO₂ verwenden", value=True
            )
            foerderung = st.number_input(
                "Förderung (€ / Jahr):", min_value=0.0, value=0.0, step=10000.0
            )

    with col_right:
        st.markdown(
            """
            <div class="tech-card">
                <div style="font-size: 1.5rem; margin-bottom: 8px;">⚡</div>
                <div style="font-size: 1.25rem; font-weight: 700;">BECCS-Technologie</div>
                <div style="font-size: 0.9rem; color: #dbeafe; margin-top: 4px;">
                    Biomasse, CO₂-Abscheidung &amp; Speicherung
                </div>
            </div>
            <div class="chain-card">
                <div style="font-weight: 700; font-size: 1rem;">BECCS-Prozesskette</div>
                <div style="font-size: 0.88rem; color: #cbd5e1; margin-top: 4px;">
                    Biomassebereitstellung, Abscheidung &amp; Speicherung
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    ergebnis = berechne_beccs_programm(
        biomasse_art=biomasse_art if "biomasse_art" in locals() else "Waldrestholz / Hackschnitzel",
        speicher_pfad=(
            speicher_pfad
            if "speicher_pfad" in locals()
            else "Offshore-Speicher (Nordsee, Pipeline/Schiff)"
        ),
        biomasse_menge_t_tm=biomasse_menge,
        abscheidegrad_pct=float(abscheidegrad),
        foerderung_gesamt_eur_jahr=foerderung if "foerderung" in locals() else 0.0,
        nutze_pauschal_kosten=nutze_pauschal if "nutze_pauschal" in locals() else True,
        pauschal_kosten_eur_pro_t_co2=pauschal_kosten,
        pauschal_erloes_eur_pro_t_co2=pauschal_erloes,
    )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    k1, k2, k3 = st.columns(3, gap="medium")

    k1.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">CO₂-Entfernung BECCS</div>
            <div class="kpi-value">{ergebnis["co2_entfernung_t"]:,.1f} t CO₂/a</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k2.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">Netto-Ergebnis BECCS</div>
            <div class="kpi-value">{ergebnis["netto_ertrag_jahr"]:,.2f} €/a</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k3.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">CO₂-Vermeidungskosten BECCS</div>
            <div class="kpi-value">{ergebnis["vermeidungskosten_pro_t"]:,.2f} €/t CO₂</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with tab_moor:
    st.info("Hier kannst du deinen Bereich für Moor-Wiedervernässung & Paludikultur ergänzen.")

with tab_vergleich:
    st.info("Hier kannst du den Vergleich & die volkswirtschaftliche Auswertung ergänzen.")
