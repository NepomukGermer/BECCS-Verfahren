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
    """
    Berechnet CO2-Entfernung, Kosten, Markterlöse, Nettoertrag,
    CO2-Vermeidungskosten, Nettoertrag pro t CO2 und Förderkosten pro t CO2.
    """
    bm = BECCS_BIOMASSE_PROFILE.get(biomasse_art, BECCS_BIOMASSE_PROFILE["Waldrestholz / Hackschnitzel"])
    sp = BECCS_SPEICHER_PFADE.get(speicher_pfad, BECCS_SPEICHER_PFADE["Offshore-Speicher (Nordsee, Pipeline/Schiff)"])

    effektiver_abscheidegrad = max(0.0, min(1.0, (abscheidegrad_pct / 100.0) * (1.0 - sp["energie_penalty_pct"] / 200.0)))
    co2_entfernung_t = max(0.0, biomasse_menge_t_tm * bm["co2_faktor_t_pro_t_tm"] * effektiver_abscheidegrad)

    if nutze_pauschal_kosten:
        gesamtkosten_jahr = co2_entfernung_t * pauschal_kosten_eur_pro_t_co2
        markterloes_jahr = co2_entfernung_t * pauschal_erloes_eur_pro_t_co2
    else:
        biomasse_kosten_jahr = biomasse_menge_t_tm * (
            bm["biomasse_kosten_eur_pro_t_tm"] + bm["transport_basis_eur_pro_t_tm"] * (transport_km / 50.0)
        )
        ccs_kosten_jahr = co2_entfernung_t * (
            sp["capture_und_transport_eur_pro_t_co2"] + sp["speicherung_eur_pro_t_co2"]
        )
        gesamtkosten_jahr = biomasse_kosten_jahr + ccs_kosten_jahr
        markterloes_jahr = co2_entfernung_t * (strom_erloes_eur_pro_t_co2 + cdr_zertifikat_erloes_eur_pro_t_co2)

    erloes_inkl_foerderung_jahr = markterloes_jahr + foerderung_gesamt_eur_jahr
    netto_ertrag_jahr = erloes_inkl_foerderung_jahr - gesamtkosten_jahr

    if co2_entfernung_t > 0:
        # Reale Vermeidungskosten ohne Förderung (gecappt bei 0, wie im bisherigen Modell)
        vermeidungskosten_pro_t = max(0.0, (gesamtkosten_jahr - markterloes_jahr) / co2_entfernung_t)
        # Nettoertrag pro t CO2 inklusive Förderung
        nettoertrag_pro_t = netto_ertrag_jahr / co2_entfernung_t
        # Förderkosten pro t CO2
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
