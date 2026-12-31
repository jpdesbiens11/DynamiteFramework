"""The example of DEMO, fourth part (0.5.0, D-F-035): what each proof of concept of the FICTITIOUS team of demo_framework_data.py should bring, and
what it is set up with. Found by their names, so a DEMO made by an earlier version is completed too; a field that already holds a word is left alone."""

IDEAS = {
    "Agent de vérification sur le solveur thermique": {
        "benefits": "L'analyste juge au lieu de relancer. Une étude de convergence en deux jours plutôt qu'en huit, et les erreurs vues avant la livraison.",
        "tooling": "L'agent de vérification, le dépôt des cas de référence, le solveur en ligne de commande.",
        "hardware": "Le serveur de calcul de l'équipe, la nuit. Rien à acheter."},
    "Étude vibratoire partagée avec un client": {
        "benefits": "Un rapport que le client peut vérifier lui-même, et une étude de plus vendue par trimestre.",
        "tooling": "Le modèle de rapport, l'agent de vérification ; la signature reste celle d'une personne.",
        "hardware": "Les postes déjà là."},
    "Un solveur thermique simple, dans le navigateur": {
        "benefits": "Des clients qui n'ont aucun solveur aujourd'hui, et ce qu'une équipe de trois arrive à bâtir : ce qui marche revient dans les produits actuels.",
        "tooling": "Une bibliothèque d'éléments finis libre, un assistant de code, les cas de référence comme juge.",
        "hardware": "Un poste avec un GPU, et un petit serveur loué pour les essais du client."}}


def fill(api, pid):
    base = "/api/headframe/p/{}".format(pid)
    for p in api.get(base)["pilots"]:
        words = {k: v for k, v in IDEAS.get(p["name"], {}).items() if not p[k]}
        if words:
            api.patch("{}/pilots/{}".format(base, p["id"]), words)
