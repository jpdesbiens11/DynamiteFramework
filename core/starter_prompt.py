"""What an AI assistant must know to write the « diamond » file (0.60.18, D-O-019; brought back for Diamond by D-F-032):
the vocabularies, read from the module so they never drift from the screens, and a short valid example (a desk lamp).
Used by modules/diamond/story_ai.py: the Storyline told by the team becomes a first functional analysis."""
import json

FIELDS = [  # (field, FR, EN, key of starter_diamond._vocab())
    ("diamond.functions.type", "type de fonction", "kind of function", "type"),
    ("diamond.functions.kano", "Kano : Base, Performance, Innovation, Contrainte", "Kano: basic, performance, innovation, constraint", "kano"),
    ("diamond.functions.importance", "importance", "importance", "importance"),
    ("diamond.ports.kind / flows.kind", "énergie, matière, information", "energy, material, information", "kind"),
    ("diamond.parts.kind", "conçue, achetée, normalisée", "designed, bought, standard", "part_kind"),
    ("diamond.risks.category", "catégorie du risque", "risk category", "category"),
    ("diamond.risks.phase", "phase du PDP", "PDP phase", "phase"),
    ("diamond.risks.response", "éviter, réduire, transférer, accepter", "avoid, reduce, transfer, accept", "response"),
]

EXAMPLE = {
    "functions": [
        {"ref": "F1", "text": "Éclairer une surface de travail", "type": "usage", "parent": None, "kano": "B", "importance": "indispensable",
         "critical": True, "notes": "Fonction primaire : ce que le produit réalise, le plus simplement possible."},
        {"ref": "F2", "text": "Se poser et tenir stable sur le bureau", "type": "usage", "parent": "F1", "kano": "B", "importance": "indispensable",
         "notes": "Première branche : ce qui se passe en premier, au sortir de la boîte."},
        {"ref": "F3", "text": "Reposer sur une base lestée", "type": "usage", "parent": "F2", "kano": "B", "importance": "indispensable"},
        {"ref": "F4", "text": "Orienter la tête d'éclairage", "type": "usage", "parent": "F2", "kano": "P", "importance": "importante"}],
    "ports": [{"ref": "E1", "side": "in", "label": "Force de la main", "kind": "energy"}],
    "flows": [{"view": "general", "kind": "energy", "label": "force", "src": "E1", "dst": "F2"},
              {"view": "detail", "kind": "energy", "label": "force", "src": "E1", "dst": "F4"}],
    "parts": [{"name": "Base lestée en zamak", "kind": "designed", "notes": "Moulée sous pression ; son poids tient la lampe stable.",
               "functions": ["F3"]},
              {"name": "Bras articulé à friction", "kind": "designed", "notes": "Deux ball joints à friction : la tête reste où on la place.",
               "functions": ["F4"]}],
    "risks": [{"title": "Coût des pièces au-dessus de la cible", "cause": "le bras articulé en aluminium coûte plus cher qu'estimé",
               "consequence": "prix de vente non compétitif", "category": "couts", "phase": "C", "probability": 3, "impact": 3,
               "response": "reduire", "action": "Matrice de Pugh bras aluminium / bras plastique renforcé", "function": "F4"}],
    "dfmea": [{"higher": "Utilisateur et lampe de bureau", "focus": "Base", "lower": "Lest en acier", "function": "F3",
               "requirement": "Ne bascule pas, bras tendu, sur un plan incliné de 10°", "failure_mode": "La lampe bascule",
               "effect": "Chute, tête abîmée", "severity": 6, "cause": "Masse du lest insuffisante",
               "prevention": "Calcul du centre de gravité", "occurrence": 4, "detection_ctrl": "Essai de stabilité sur plan incliné",
               "detection": 3}],
    "concepts": [{"name": "Socle lesté moulé", "initial_name": "Presse-papier", "kind": "existing",
                  "reference": "Base en zamak moulée sous pression (lampes d'architecte du marché)",
                  "description": "Le poids du socle tient la lampe stable.", "functions": ["F3"]},
                 {"name": "Bras articulé à friction", "initial_name": "Bras d'architecte", "kind": "existing",
                  "reference": "Ball joints à friction réglables du commerce", "description": "La tête reste où on la place.",
                  "functions": ["F4"]}],
}


def values_table(lang):
    from . import starter_diamond
    vocab = starter_diamond._vocab()
    rows = ["| Champ | Valeurs | Sens |\n|---|---|---|" if lang == "fr" else "| Field | Values | Meaning |\n|---|---|---|"]
    for field, fr, en, source in FIELDS:
        rows.append("| `{}` | {} | {} |".format(field, ", ".join("`{}`".format(v) for v in vocab[source] if v), fr if lang == "fr" else en))
    return "\n".join(rows)


def example():
    """The short example, as the assistant must write it."""
    return json.dumps({"diamond": EXAMPLE}, ensure_ascii=False, indent=1)
