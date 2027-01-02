"""The answers that named a Space which only an older installation has: topic -> [(the answer now, the answer before)].

The tests say who can do it instead: an administrator, or an Admin of the Space that holds the reference content. before(text) gives
a default test back as it was, and catalog.UPGRADES replaces it where nobody wrote in it. Same questions, same right answers at the
same place: a round under way goes on (circle.follow).
"""
WIKI = "Dans Dynamite, ouvertes par les boutons « La méthode » et « FAQ » de la méthode"
ASK = "un administrateur, ou un Admin du Space de référence"

TL_BEFORE = "Les méthodes de l'onglet Tools et leurs pages dans le Space TOOLS."  # the text of the topic TL
BEFORE = {
    "HL-06": [("Dans l'onglet Tools, avec les méthodes de conception", "Dans le Space wiki TOOLS, avec les méthodes de conception")],
    "HL-08": [(WIKI, "Dans le Space wiki TOOLS")],
    "HL-13": [("Chaque Space reçoit une copie de la base de référence, modifiable sans toucher les autres",
               "Chaque Space reçoit une copie de la base TESTING, modifiable sans toucher les autres"),
              ("Tous les Spaces lisent la même base ; seuls les administrateurs la modifient",
               "Tous les Spaces lisent la base TESTING ; seul TESTING la modifie"),
              ("Les procédures (pages Dynamite du Space de référence)", "Les procédures (wiki TESTING)"),
              ("Sans identifiant jusqu'à son approbation par un administrateur", "Sans identifiant jusqu'à son approbation par TESTING"),
              ("Demander l'ajout à un administrateur, ou à un Admin du Space de référence", "Demander l'ajout à un Admin du Space TESTING")],
    "HL-14": [("Un administrateur, en fin d'année", "Un Admin du Space TRAINING, en fin d'année"),
              ("L'Admin de votre Space", "L'Admin du Space TRAINING"),
              ("Les administrateurs, et les Admin du Space où sont les topics", "Les administrateurs et les Admin du Space TRAINING"),
              ("Tout Éditeur d'un Space", "Tout Éditeur du Space TRAINING")],
    "KB-01": [("Testing → Listes centrales ({})".format(ASK), "Testing → Listes centrales (Admin du Space TESTING ou administrateur)")],
    "KB-03": [("Un administrateur, ou un Admin du Space de référence", "Un Admin du Space TESTING ou un administrateur"),
              ("Ceux du catalogue de référence seulement", "Ceux du catalogue TESTING seulement")],
}


def before(code, text):
    for now, then in BEFORE[code]:
        text = text.replace("] " + now + "\n", "] " + then + "\n")
    return text
