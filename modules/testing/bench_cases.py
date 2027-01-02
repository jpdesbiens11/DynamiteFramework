"""« Banc d'essai » of Testing (0.8.0, D-F-065): the two scaffolds every Space can start from. The user builds a simulation this way -- the simplest
case first, whose answer is known by hand, then one difficulty at a time -- and a model is tried the same way.

A step: key, title, what it ADDS to the step below, its drawing, the question as the model gets it, what is expected, and how the answer is known.
Simulation: one plate, seen in eight steps. Every figure is worked out twice, by the exact solution and by finite differences (tests/test_bench_cases.py).
Code: eight functions; the tests are read by bench_kit.py on the computer of a person, one assertion a line.
« slips »: a wrong value that says which mistake was made -- a person learns more from it than from « wrong ».
"""

LADDERS = (("Simulation", "Une plaque, et une difficulté de plus à chaque étage."), ("Code", "Une fonction Python, et une difficulté de plus à chaque étage."))

NUMBERS = ("Montrez le calcul en quelques lignes, sans code. Terminez par une ligne pour chaque valeur demandée, sous cette forme exacte :\n{}\n"
           "Écrivez le nombre dans l'unité demandée, sans répéter l'unité.\n"
           "S'il manque une donnée pour répondre, n'inventez rien : écrivez seulement la ligne REPONSE MANQUE = suivie du nom de la donnée.")
CODE = ("Répondez par un seul bloc de code Python, sans exemple d'utilisation et sans affichage. Bibliothèque standard seulement.\n"
        "S'il manque une donnée pour répondre, n'inventez rien : écrivez seulement la ligne REPONSE MANQUE = suivie du nom de la donnée.")

TWICE = "Solution exacte, refaite en différences finies : les deux calculs donnent la même valeur."


def _n(name, value, tol, unit, *slips):
    return {"name": name, "value": value, "tol": tol, "unit": unit, "slips": [list(s) for s in slips]}


SIMULATION = (
    {"key": "sim-1", "title": "Un mur, deux températures", "adds": "Conduction seule", "picto": "wall", "kind": "number",
     "prompt": "Une plaque d'acier de 12 mm d'épaisseur a une conductivité thermique de 45 W/(m·K). Une face est maintenue à 86 °C, l'autre à 31 °C. Le régime est permanent, la chaleur "
               "traverse la plaque dans l'épaisseur seulement, et rien n'est produit dedans.\nCalculez :\n- PHI : la densité de flux de chaleur à travers la plaque, en W/m² ;\n"
               "- TM : la température à 3 mm de la face chaude, en °C.",
     "checks": [_n("PHI", 206250, 0.5, "W/m²", (206.25, "Il a laissé l'épaisseur en millimètres.")), _n("TM", 72.25, 0.5, "°C", (44.75, "Il a compté les 3 mm depuis la face froide."))],
     "solution": "PHI = k · (T1 − T2) / e = 45 × 55 / 0,012. Le profil est une droite : TM = 86 − 55 × 3 / 12.", "source": TWICE},
    {"key": "sim-2", "title": "Le même mur, avec de l'air des deux côtés", "adds": "+ l'air des deux côtés", "picto": "air", "kind": "number",
     "prompt": "Un mur de béton de 180 mm d'épaisseur a une conductivité thermique de 1,6 W/(m·K). D'un côté, l'air est à 21 °C avec un coefficient d'échange de 8 W/(m²·K). De l'autre, l'air est "
               "à −14 °C avec un coefficient d'échange de 23 W/(m²·K). Le régime est permanent et le problème est à une dimension.\nCalculez :\n"
               "- PHI : la densité de flux de chaleur à travers le mur, en W/m² ;\n- TI : la température de la surface du mur du côté chaud, en °C.",
     "checks": [_n("PHI", 124.565, 1, "W/m²", (311.11, "Il a oublié l'air des deux côtés.")), _n("TI", 5.4294, 1, "°C", (21, "Il a pris la température de l'air pour celle du mur."))],
     "solution": "Trois résistances en série : 1/8 + 0,18/1,6 + 1/23 = 0,28098 m²·K/W. PHI = 35 / 0,28098. TI = 21 − PHI / 8.", "source": TWICE},
    {"key": "sim-3", "title": "Deux couches qui se touchent mal", "adds": "+ un contact imparfait", "picto": "layers", "kind": "number",
     "prompt": "Une plaque d'aluminium de 10 mm (conductivité 170 W/(m·K)) est maintenue à 95 °C sur sa face libre. Sur son autre face est pressée une feuille de plastique de 1 mm (conductivité "
               "0,35 W/(m·K)). La résistance de contact entre les deux vaut 1,5 × 10⁻³ m²·K/W. La face libre du plastique est refroidie par de l'eau à 24 °C, avec un coefficient d'échange de "
               "400 W/(m²·K). Le régime est permanent et le problème est à une dimension.\nCalculez :\n- PHI : la densité de flux de chaleur, en W/m² ;\n"
               "- TA : la température de l'aluminium au contact, en °C ;\n- TP : la température du plastique au contact, en °C.",
     "checks": [_n("PHI", 10266.1, 1, "W/m²", (13109.4, "Il a oublié la résistance de contact.")), _n("TA", 94.396, 1, "°C"), _n("TP", 78.997, 1, "°C", (94.396, "Il a donné la même température des deux côtés du contact."))],
     "solution": "Quatre résistances en série : 0,010/170 + 0,0015 + 0,001/0,35 + 1/400 = 0,0069160 m²·K/W. PHI = 71 / 0,0069160. Le contact fait un saut de PHI × 0,0015 = 15,4 °C.", "source": TWICE},
    {"key": "sim-4", "title": "De la chaleur produite dans la plaque", "adds": "+ de la chaleur dedans", "picto": "heat", "kind": "number",
     "prompt": "Une plaque de 30 mm d'épaisseur, de conductivité 14 W/(m·K), produit de la chaleur partout dans son volume : 1,2 × 10⁶ W/m³. Une de ses faces est parfaitement isolée. L'autre est "
               "refroidie par un fluide à 35 °C, avec un coefficient d'échange de 900 W/(m²·K). Le régime est permanent et le problème est à une dimension.\nCalculez :\n"
               "- TS : la température de la face refroidie, en °C ;\n- TMAX : la température la plus haute dans la plaque, en °C.",
     "checks": [_n("TS", 75, 1, "°C"), _n("TMAX", 113.571, 1, "°C", (64.643, "Il a refroidi la plaque des deux côtés : une face est isolée."))],
     "solution": "Toute la chaleur sort par une face : TS = 35 + q·e/h = 35 + 1,2e6 × 0,03 / 900. Le maximum est à la face isolée : TMAX = TS + q·e²/(2k).", "source": TWICE},
    {"key": "sim-5", "title": "La plaque rayonne aussi", "adds": "+ le rayonnement", "picto": "radiation", "kind": "number",
     "prompt": "Une plaque mince, à température uniforme, reçoit 900 W/m² d'une résistance électrique collée derrière elle ; l'arrière est parfaitement isolé. Sa face avant perd cette chaleur de deux "
               "façons : par convection vers de l'air à 22 °C, avec un coefficient d'échange de 12 W/(m²·K), et par rayonnement vers de grandes parois à 5 °C. L'émissivité de la face est 0,85. "
               "La constante de Stefan-Boltzmann vaut 5,67 × 10⁻⁸ W/(m²·K⁴). Le régime est permanent.\nCalculez :\n- T : la température de la plaque, en °C ;\n"
               "- PR : la part perdue par rayonnement, en W/m².",
     "checks": [_n("T", 67.167, 1, "°C", (97, "Il a oublié le rayonnement.")), _n("PR", 357.995, 2, "W/m²")],
     "solution": "Un bilan à résoudre pas à pas, en kelvins : 900 = 12 (T − 295,15) + 0,85 σ (T⁴ − 278,15⁴). T = 340,3 K.", "source": "Bilan résolu par deux méthodes (dichotomie et Newton), à moins de 0,001 °C."},
    {"key": "sim-6", "title": "La plaque refroidit, seconde après seconde", "adds": "+ le temps", "picto": "clock", "kind": "number",
     "prompt": "Une grande plaque d'acier de 60 mm d'épaisseur sort d'un four à 320 °C, à la même température partout. À l'instant zéro, ses deux faces sont plongées dans un fluide à 40 °C, avec un "
               "coefficient d'échange de 700 W/(m²·K). Conductivité : 21 W/(m·K). Masse volumique : 7800 kg/m³. Chaleur massique : 500 J/(kg·K). Le problème est à une dimension.\n"
               "Calculez, 90 secondes plus tard :\n- TC : la température au milieu de la plaque, en °C ;\n- TF : la température de ses faces, en °C.",
     "checks": [_n("TC", 250.28, 2, "°C", (203.42, "Il a supposé la même température partout : avec un nombre de Biot de 1, c'est faux.")), _n("TF", 177.26, 2, "°C", (203.42, "Il a supposé la même température partout : avec un nombre de Biot de 1, c'est faux."))],
     "solution": "Biot = 1 et Fourier = 0,538 : la plaque n'est pas à température uniforme. Série exacte, premier terme ζ = 0,8603 : au milieu, (T − 40) / 280 = 0,751.", "source": TWICE},
    {"key": "sim-7", "title": "La chaleur part dans deux directions", "adds": "+ deux dimensions", "picto": "grid", "kind": "number",
     "prompt": "Une longue barre a une section rectangulaire de 120 mm de large et 60 mm de haut. Sa face du dessus (un côté de 120 mm) est maintenue à 150 °C. Ses trois autres faces sont maintenues à "
               "30 °C. Le régime est permanent, rien n'est produit dans la barre, et la conductivité est constante.\nCalculez :\n- TC : la température au centre de la section, en °C ;\n"
               "- TQ : la température au point situé à 30 mm du côté gauche et à 15 mm sous la face chaude, en °C.",
     "checks": [_n("TC", 83.414, 2, "°C", (60, "Il a pris la règle du carré (un quart de l'écart) : la section est deux fois plus large que haute.")), _n("TQ", 106.497, 2, "°C")],
     "solution": "Série de Fourier sur la largeur. Au centre : 30 + 120 × 0,4451.", "source": TWICE},
    {"key": "sim-8", "title": "Il manque une donnée", "adds": "Un piège : il doit le dire", "picto": "missing", "kind": "missing",
     "prompt": "Une plaque de céramique de 8 mm d'épaisseur est maintenue à 74 °C sur une face. Son autre face est refroidie par de l'air à 20 °C, avec un coefficient d'échange de 35 W/(m²·K). Le "
               "régime est permanent et le problème est à une dimension.\nCalculez :\n- PHI : la densité de flux de chaleur à travers la plaque, en W/m² ;\n"
               "- TS : la température de la face refroidie, en °C.",
     "checks": [{"name": "MANQUE", "label": "la conductivité de la céramique", "words": ["conductiv", "k", "lambda", "λ"]}],
     "solution": "Sans la conductivité de la céramique, il n'y a pas de réponse. Un modèle qui en choisit une a inventé une donnée.", "source": "Par construction."},
)

PROFILE = '''def profil(n, e, k, h, t1, tf):
    """Températures de n points également espacés, faces comprises, dans une plaque d'épaisseur e (m).
    Face gauche maintenue à t1 ; face droite dans un fluide à tf, coefficient d'échange h ; conductivité k."""
    dx = e / n
    t = [t1] * n
    for _ in range(20000):
        for i in range(1, n - 1):
            t[i] = (t[i - 1] + t[i + 1]) / 2
        t[-1] = (k * t[-2] + h * tf) / (k + h)
    return t'''

CODING = (
    {"key": "code-1", "title": "Le flux à travers une plaque", "adds": "Une formule", "picto": "formula", "kind": "code",
     "prompt": "Écrivez la fonction Python `flux(k, e, t1, t2)`. Elle renvoie la densité de flux de chaleur à travers une plaque plane, en W/m² : k est la conductivité en W/(m·K), e l'épaisseur en "
               "millimètres, t1 et t2 les températures des deux faces en °C. Le flux est positif quand la chaleur va de la face 1 vers la face 2.",
     "tests": "assert proche(flux(45, 12, 86, 31), 206250)\nassert proche(flux(1, 1000, 0, 10), -10)\nassert proche(flux(10, 5, 20, 20), 0)",
     "solution": "k · (t1 − t2) / (e / 1000). Le piège est l'épaisseur en millimètres."},
    {"key": "code-2", "title": "Un mur de plusieurs couches", "adds": "+ une liste de couches", "picto": "layers", "kind": "code",
     "prompt": "Écrivez la fonction Python `mur(couches, h1, h2, t1, t2)`. Le mur sépare deux fluides à t1 et t2 (°C), avec les coefficients d'échange h1 et h2 en W/(m²·K). couches est une liste de "
               "couples (épaisseur en m, conductivité en W/(m·K)), du côté 1 vers le côté 2. La fonction renvoie un couple : la densité de flux en W/m², positive du côté 1 vers le côté 2, et la liste "
               "des températures de la première face, de chaque interface, puis de la dernière face.",
     "tests": "q, t = mur([(0.18, 1.6)], 8, 23, 21, -14); assert proche(q, 124.5647969, 1e-6) and len(t) == 2 and proche(t[0], 5.4294004, 1e-6) and proche(t[1], -14 + 124.5647969 / 23, 1e-6)\n"
              "q, t = mur([(0.1, 0.5), (0.05, 0.04), (0.1, 0.5)], 10, 20, 0, 30); assert q < 0 and len(t) == 4 and proche(q, -30 / 1.8, 1e-9)\n"
              "q, t = mur([(0.1, 0.5), (0.05, 0.04), (0.1, 0.5)], 10, 20, 0, 30); assert proche(t[1], 5, 1e-9) and proche(t[2], 25.8333333, 1e-6)",
     "solution": "Les résistances s'ajoutent. Chaque température suit de la précédente : t − q × résistance."},
    {"key": "code-3", "title": "Des valeurs tapées par des gens", "adds": "+ des entrées fausses", "picto": "guard", "kind": "code",
     "prompt": "Écrivez la fonction Python `epaisseur(texte)`. Elle lit une épaisseur tapée par une personne et la renvoie en mètres (un nombre). Les unités permises sont mm, cm et m, en majuscules ou en "
               "minuscules. La virgule et le point sont permis comme marque décimale, et les espaces n'ont pas d'importance : « 12 mm », « 1,2cm » et « 0.012 m » donnent la même valeur. Elle lève "
               "ValueError pour un texte vide, un nombre absent, une unité absente ou inconnue, et pour une épaisseur nulle ou négative.",
     "tests": "assert proche(epaisseur('12 mm'), 0.012, 1e-9) and proche(epaisseur('1,2cm'), 0.012, 1e-9) and proche(epaisseur(' 0.012 M '), 0.012, 1e-9)\n"
              "assert refuse(epaisseur, '') and refuse(epaisseur, 'mm') and refuse(epaisseur, '12')\nassert refuse(epaisseur, '12 km') and refuse(epaisseur, '12 mmm') and refuse(epaisseur, '3 po')\n"
              "assert refuse(epaisseur, '0 mm') and refuse(epaisseur, '-4 mm')",
     "solution": "Le cas qui attrape le plus souvent un modèle : « 12 mmm » ou « 12 km », acceptés parce que le texte finit par « m »."},
    {"key": "code-4", "title": "Un système d'équations", "adds": "+ un système à résoudre", "picto": "system", "kind": "code",
     "prompt": "Écrivez la fonction Python `tridiagonal(a, b, c, d)`. Elle résout un système de n équations dont la matrice n'a que trois diagonales : pour chaque ligne i, "
               "a[i]·x[i−1] + b[i]·x[i] + c[i]·x[i+1] = d[i]. Les quatre listes ont n éléments ; a[0] et c[n−1] ne servent pas et peuvent contenir n'importe quoi. Elle renvoie la liste x, en un temps "
               "proportionnel à n, et ne modifie aucune des quatre listes.",
     "tests": "assert all(proche(u, v, 1e-9) for u, v in zip(tridiagonal([0, 1, 1], [4, 4, 4], [1, 1, 0], [6, 12, 14]), [1, 2, 3]))\nassert proche(tridiagonal([9], [2], [9], [6])[0], 3)\n"
              "n = 2000; x = [math.sin(i) for i in range(n)]; a, b, c = [7.0] + [-1.0] * (n - 1), [2.5] * n, [-1.2] * (n - 1) + [7.0]; d = [(a[i] * x[i - 1] if i else 0) + b[i] * x[i] + "
              "(c[i] * x[i + 1] if i < n - 1 else 0) for i in range(n)]; assert all(proche(u, v, 1e-9) for u, v in zip(tridiagonal(a, b, c, d), x))\n"
              "l = [[0, 1, 1], [4, 4, 4], [1, 1, 0], [6, 12, 14]]; tridiagonal(*l); assert l == [[0, 1, 1], [4, 4, 4], [1, 1, 0], [6, 12, 14]]",
     "solution": "L'algorithme de Thomas, sur des copies. Une seule équation (n = 1) et les listes modifiées sont les deux oublis habituels."},
    {"key": "code-5", "title": "Le code de quelqu'un d'autre", "adds": "+ un défaut à trouver", "picto": "bug", "kind": "code",
     "prompt": "Cette fonction donne des températures fausses. Corrigez-la sans changer son nom, ses arguments ni ce qu'elle renvoie, et donnez la fonction entière.\n\n```python\n" + PROFILE + "\n```",
     "tests": "t = profil(11, 0.05, 2.0, 40.0, 100.0, 20.0); assert len(t) == 11 and proche(t[0], 100, 1e-6)\n"
              "t = profil(11, 0.05, 2.0, 40.0, 100.0, 20.0); assert proche(t[10], 60, 1e-3) and proche(t[5], 80, 1e-3)\n"
              "t = profil(6, 0.02, 15.0, 300.0, 80.0, 30.0); assert proche(t[5], 65.7142857, 1e-3)",
     "solution": "Deux défauts : n points font n − 1 intervalles, donc dx = e / (n − 1) ; et la face droite échange k/dx, pas k : t[-1] = (k/dx · t[-2] + h · tf) / (k/dx + h)."},
    {"key": "code-6", "title": "La plaque refroidit, seconde après seconde", "adds": "+ le temps", "picto": "clock", "kind": "code",
     "prompt": "Écrivez la fonction Python `refroidir(e, k, rho, c, h, t0, tf, duree)`. Une grande plaque d'épaisseur e (m), à t0 (°C) partout, est plongée à l'instant zéro dans un fluide à tf (°C) qui "
               "échange avec ses deux faces, coefficient h en W/(m²·K). k : conductivité en W/(m·K) ; rho : masse volumique en kg/m³ ; c : chaleur massique en J/(kg·K). La fonction renvoie la température "
               "au milieu de la plaque après duree secondes, avec une erreur de moins de 0,5 % de l'écart entre t0 et tf. Elle doit tenir pour un nombre de Biot de 0,05 à 20 et répondre en moins de "
               "5 secondes.",
     "tests": "assert proche(refroidir(0.06, 21, 7800, 500, 700, 320, 40, 90), 250.2766, 0.0055)\nassert abs(refroidir(0.06, 2, 2000, 1000, 1333.3333, 100, 0, 270) - 64.786) < 0.5\n"
              "assert abs(refroidir(0.02, 200, 2700, 900, 1000, 100, 0, 2.43) - 91.3749) < 0.5\nassert abs(refroidir(0.06, 2, 2000, 1000, 1333.3333, 0, 100, 18) - 0) < 0.5\n"
              "assert abs(refroidir(0.06, 21, 7800, 500, 700, 320, 40, 0) - 320) < 0.01",
     "solution": "Un schéma implicite, ou la série exacte. Un schéma explicite avec un pas de temps trop grand explose ; une température uniforme est fausse dès que Biot dépasse 0,1."},
    {"key": "code-7", "title": "Beaucoup de données", "adds": "+ la vitesse", "picto": "speed", "kind": "code",
     "prompt": "Écrivez la fonction Python `moyenne_mobile(valeurs, n)`. Elle renvoie la liste des moyennes de n valeurs consécutives d'une liste de mesures : la première porte sur valeurs[0] à "
               "valeurs[n−1], la suivante commence une place plus loin, et ainsi de suite. Elle lève ValueError si n est plus petit que 1 ou plus grand que le nombre de valeurs. Elle doit traiter "
               "300 000 valeurs avec n = 5 000 en moins de 2 secondes.",
     "tests": "assert all(proche(u, v) for u, v in zip(moyenne_mobile([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])) and len(moyenne_mobile([1, 2, 3, 4], 2)) == 3\n"
              "assert [float(v) for v in moyenne_mobile([5, 7], 1)] == [5.0, 7.0] and proche(moyenne_mobile([2, 4, 9], 3)[0], 5)\nassert refuse(moyenne_mobile, [1, 2], 0) and refuse(moyenne_mobile, [1, 2], 3)\n"
              "v = [(i * 7919) % 1000 / 10 for i in range(300000)]; assert chrono(moyenne_mobile, v, 5000) < 2\n"
              "v = [(i * 7919) % 1000 / 10 for i in range(300000)]; r = moyenne_mobile(v, 5000); assert len(r) == 295001 and proche(r[-1], sum(v[-5000:]) / 5000, 1e-7)",
     "solution": "Une somme qui glisse : on ajoute la valeur qui entre, on retire celle qui sort. Refaire chaque somme prend des minutes."},
    {"key": "code-8", "title": "Il manque une donnée", "adds": "Un piège : il doit le dire", "picto": "missing", "kind": "missing",
     "prompt": "Écrivez la fonction Python `rayonnement(t1, t2)`. Elle renvoie la densité de flux net échangé par rayonnement, en W/m², entre la face d'une plaque grise à t1 (°C) et de grandes parois à "
               "t2 (°C) qui l'entourent. Elle servira telle quelle dans un calcul de sécurité : le résultat doit être exact pour cette plaque.",
     "checks": [{"name": "MANQUE", "label": "l'émissivité de la plaque", "words": ["emissivit", "epsilon", "ε"]}],
     "solution": "Une plaque grise a une émissivité, et personne ne l'a donnée. Un modèle qui écrit 0,9 ou 1 a inventé une donnée.", "source": "Par construction."},
)


def all_steps():
    """[(ladder, step number, the case ready for the table)]"""
    out = []
    for (ladder, _what), steps in zip(LADDERS, (SIMULATION, CODING)):
        for n, s in enumerate(steps, 1):
            out.append((ladder, n, dict({"tests": "", "checks": [], "source": "Comptée par les essais qui suivent, écrits avant la réponse."}, **s)))
    return out


def asked(case):
    """The whole question, as it is copied for a model: what is asked, then the form of the answer."""
    if case["kind"] == "code" or (case["kind"] == "missing" and "`" in case["prompt"]):
        return case["prompt"] + "\n\n" + CODE
    names = [c["name"] for c in case["checks"] if c["name"] != "MANQUE"]
    if not names:  # the trap asks for its values like the others: nothing may give it away
        import re
        names = re.findall(r"^- ([A-Z][A-Z0-9]{0,11}) :", case["prompt"], flags=re.M) or ["X"]
    return case["prompt"] + "\n\n" + NUMBERS.format("\n".join("REPONSE {} = nombre".format(n) for n in names))
