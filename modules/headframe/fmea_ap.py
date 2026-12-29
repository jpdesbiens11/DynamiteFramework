"""Ratings of the process DFMEA (0.1.0, from DynamiteAgile's DFMEA): Severity, Occurrence, Detection on 1-10, the RPN and the
Action Priority. The table is the one of DynamiteAgile, written after the AIAG & VDA FMEA Handbook (2019); check it against your copy
of the handbook before a formal review. The scales are rewritten for a process of a company: short paraphrases, a home choice.
"""

S_BANDS = ((9, 10), (7, 8), (4, 6), (2, 3), (1, 1))
O_BANDS = ((8, 10), (6, 7), (4, 5), (2, 3), (1, 1))
D_BANDS = ((7, 10), (5, 6), (2, 4), (1, 1))
# AP[s band][o band] = AP for each detection band (D 7-10, 5-6, 2-4, 1)
AP = {
    (9, 10): {(8, 10): "HHHH", (6, 7): "HHHH", (4, 5): "HHHM", (2, 3): "HMLL", (1, 1): "LLLL"},
    (7, 8): {(8, 10): "HHHH", (6, 7): "HHHM", (4, 5): "HMMM", (2, 3): "MMLL", (1, 1): "LLLL"},
    (4, 6): {(8, 10): "HHMM", (6, 7): "MMML", (4, 5): "MLLL", (2, 3): "LLLL", (1, 1): "LLLL"},
    (2, 3): {(8, 10): "MMLL", (6, 7): "LLLL", (4, 5): "LLLL", (2, 3): "LLLL", (1, 1): "LLLL"},
    (1, 1): {(8, 10): "LLLL", (6, 7): "LLLL", (4, 5): "LLLL", (2, 3): "LLLL", (1, 1): "LLLL"},
}
AP_LABELS = {"H": "Haute", "M": "Moyenne", "L": "Basse"}
AP_MEANING = {"H": "Action nécessaire, ou une raison écrite de s'en passer.",
              "M": "Action recommandée, ou une raison écrite de s'en passer.", "L": "Action possible, sans obligation."}
SCALES = {
    "severity": [((9, 10), "Sécurité d'une personne, loi, norme ou contrat : le client ou l'entreprise est exposé."),
                 ((7, 8), "Le client reçoit un résultat faux ou inutilisable."),
                 ((4, 6), "Travail à refaire, retard visible ou qualité dégradée."),
                 ((2, 3), "Gêne à l'intérieur de l'équipe, sans effet pour le client."), ((1, 1), "Aucun effet perceptible.")],
    "occurrence": [((8, 10), "Presque à chaque fois : façon de faire nouvelle, aucune prévention."),
                   ((6, 7), "Souvent : façon de faire nouvelle ou modifiée, prévention peu éprouvée."),
                   ((4, 5), "Parfois : façon de faire proche de l'ancienne, prévention partielle."),
                   ((2, 3), "Rarement : façon de faire éprouvée, prévention efficace."), ((1, 1), "Écarté par la façon de faire elle-même.")],
    "detection": [((7, 10), "Rien ne le voit avant le client, ou un contrôle non éprouvé (10 : aucun contrôle)."),
                  ((5, 6), "Un contrôle le voit en général, pas encore éprouvé sur ce processus."),
                  ((2, 4), "Un essai ou une revue éprouvés le voient avant la livraison."), ((1, 1), "Vu à coup sûr, ou impossible.")],
}


def _band(value, bands):
    return next((b for b in bands if b[0] <= value <= b[1]), None)


def action_priority(s, o, d):
    """'H' | 'M' | 'L', or '' when a rating is missing."""
    if not (s and o and d):
        return ""
    return AP[_band(s, S_BANDS)][_band(o, O_BANDS)][D_BANDS.index(_band(d, D_BANDS))]


def rpn(s, o, d):
    return s * o * d if s and o and d else None


def legend():
    return {"d_bands": [list(b) for b in D_BANDS],
            "table": [{"s": list(s), "rows": [{"o": list(o), "ap": list(AP[s][o])} for o in O_BANDS]} for s in S_BANDS],
            "labels": AP_LABELS, "meaning": AP_MEANING, "scales": {k: [{"range": list(r), "text": t} for r, t in v] for k, v in SCALES.items()}}
