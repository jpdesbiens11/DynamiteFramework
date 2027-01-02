"""What « ↔ IA » carries to an assistant and back (0.1.0): one Section per kind of artefact of Forge. The engine (rt.py) writes
only through the routes of the screens: the checks, the numbers, the journal and the rules of the waves apply to an AI too."""
from . import challenges, labels as L, model
from .rt import Field, Section
from .tables import SETTINGS, T


def _data(rt):
    if "_headframe" not in rt.temp:
        from . import learn
        rt.temp["_headframe"] = learn.without_answers(rt.ctx, rt.pid, model.build(rt.ctx.conn, rt.pid))
    return rt.temp["_headframe"]


def _items(key):
    return lambda rt: _data(rt)[key]


def _long(fields, cols):
    """Marks the fields whose lines the page keeps."""
    for f in fields:
        f.long = f.long or (f.src in cols and cols[f.src].kind == "long")
    return fields


def _section(key, label, pages, order, guide, fields, **more):
    return Section(key, label, pages, _long(fields, T[key].cols), _items(key), lambda r: r["code"], "headframe_" + key, create="/" + key, update="/" + key + "/{id}",
                   remove="/" + key + "/{id}/archive", removes="archive", prefix=L.CODES[key] + "-", guide=guide, order=order, **more)


def _enum(key, values, **more):
    return Field(key, kind="enum", values=list(values), note=" ; ".join("{} = {}".format(k or "vide", v) for k, v in values.items()), **more)


def _set_wave(rt, item_id, wave_id):
    rt.call("PUT", "/steps/{}/wave".format(item_id), {"wave_id": wave_id})


def known_tests(rt):
    known = {r[0] for r in rt.ctx.conn.execute("SELECT test_id FROM testing_tests WHERE project_id = ?", (rt.pid,))}
    if not known:  # a new Space: its Test Base is copied the first time a test is needed
        from modules.testing import catalog
        known = set(catalog.known_tests(rt.ctx.conn, None))
    return known


def _tests_check(rt, value, temps):
    codes = value if isinstance(value, list) else [x for x in str(value or "").replace(";", ",").split(",")]
    codes = [str(c).strip().upper() for c in codes if str(c).strip()]
    known = known_tests(rt)
    bad = [c for c in codes if c not in known and c not in temps.get("tests", set())]
    return (None, "tests : « {} » n'est pas un essai de la Test Base du Space. Correctif : prenez un code de Testing, ex. TST-PRO-01.".format(
        ", ".join(bad)[:60])) if bad else (codes, "")


def _tests(key):
    return Field("tests", kind="json", out=lambda rt, rec: [t["test_id"] for t in rec["tests"]], check=_tests_check,
                 setter=lambda rt, item_id, codes: rt.call("PUT", "/{}/{}/tests".format(key, item_id), {"tests": codes}),
                 note="codes des essais de la Test Base (TST-PRO-01…) qui prouvent que le risque est contrôlé")


def _plain(value):
    return "{:.6f}".format(value).rstrip("0").rstrip(".")  # every digit, never 1.23457e+06


def _proof(rt, rec):
    """What Testing says of this figure (0.2.0, D-F-019), for the assistant to read: it never writes a proof."""
    p = rec.get("proof")
    if not p:
        return ""
    if p["state"] != "closed":
        return "{} : mesure en cours".format(p["code"])
    return "{} : {}, {}{} {}".format(p["code"], "prouvé" if p["verdict"] == "passed" else "sous la promesse",
                                     _plain(p["before"]) + " → " if p["compare"] else "", _plain(p["after"]), p["unit"]).strip()


PROOF = Field("proof", ro=True, out=_proof, note="gain réel, mesuré et conclu dans Testing ; vide = rien de prouvé")


def _teach(rt, item_id, name, text):
    from . import learn
    if str(text or "").strip() or learn.lesson(rt.ctx.conn, item_id).get(name):  # an empty part that was already empty writes nothing
        rt.call("POST", "/trainings/{}/topic".format(item_id), {name: text})


def _lesson(name, note):
    """A part of the lesson of a training (0.2.0, D-F-018): written in Training by the route of the lesson."""
    return Field(name, out=lambda rt, rec: (rec["topic"] or {}).get(name, ""), note=note, long=True,
                 setter=lambda rt, item_id, text: _teach(rt, item_id, name, text))


def _settings(rt):
    return [dict(_data(rt)["settings"], id=rt.pid, code="CLIENT")]


CONTROL = Field("control", ro=True, note="none = sans essai ; todo = essai à faire ; failed = non contrôlé ; passed = contrôlé (lu dans Testing)")

SECTIONS = [
    Section("settings", "Client et message", ["overview", "strategy"], _long([
        Field("client", note="pour qui l'entreprise construit"), Field("builds", note="ce qu'elle construit pour lui"),
        Field("hourly_rate", kind="num", note="coût moyen d'une heure de travail ; vide si personne ne le donne"),
        Field("currency", kind="enum", values=["CAD", "USD", "EUR", "CHF", "GBP"]), Field("audience", note="à qui la stratégie est présentée"),
        Field("message", note="ce que la direction doit retenir, en une phrase"), Field("decision", note="ce qu'on lui demande : un accord, un budget, une date ; une demande par ligne")], SETTINGS),
            _settings, lambda r: r["code"], "headframe_settings", update=lambda rt, _id, values: rt.call("PUT", "/settings", values), single=True, order=9,
            guide="Une seule fiche, code CLIENT : pour qui on travaille, et le message de la présentation à la direction."),
    _section("processes", "Processus", ["tree", "compare"], 10, "Un processus de l'entreprise, rattaché à une fonction (area). runs_per_year × heures "
             "gagnées = gain par an : laissez vide ce que personne ne sait, n'inventez pas de chiffre.", [
                 Field("name", note="ce que l'entreprise fait"), Field("area", note="fonction de l'entreprise, ex. " + " ; ".join(L.AREAS[:6])),
                 _enum("domain", L.DOMAINS), _enum("nature", L.NATURES), Field("purpose", note="ce qu'il apporte"), Field("customer", note="qui reçoit le résultat"),
                 Field("runs_per_year", kind="num", note="fois par an"), Field("hourly_rate", kind="num", note="taux propre au processus, sinon vide"),
                 Field("lead_before", kind="num", note="délai actuel, en jours"), Field("lead_target", kind="num", note="délai cible"),
                 Field("lead_measured", kind="num", note="délai mesuré après le changement"), Field("notes")]),
    _section("tools", "Outils et agents", ["tools", "options"], 11, "Un software, un assistant IA, un agent IA, une automatisation ou un équipement. Pour une IA, "
             "la règle sur les données (data_rule) est obligatoire avant l'usage.", [
                 Field("name"), _enum("kind", L.TOOL_KINDS), Field("vendor"), Field("use", note="à quoi il sert"),
                 Field("annual_cost", kind="num"), Field("setup_cost", kind="num"), _enum("autonomy", L.AUTONOMY), _enum("connection", L.CONNECTIONS),
                 Field("data_rule", note="quelles données on peut lui donner, lesquelles jamais"), _enum("status", L.TOOL_STATUSES), Field("notes")]),
    _section("waves", "Vagues", ["priorities"], 12, "Quelques étapes changées ensemble, d'une seule fonction si possible. Une seule vague est en cours à la "
             "fois ; une personne la démarre et la termine à l'écran.", [
                 Field("name"), Field("goal"), Field("start_date", note="AAAA-MM-JJ"), Field("end_date", note="AAAA-MM-JJ"),
                 Field("status", ro=True, note="planned, active ou done : se change à l'écran")]),
    _section("steps", "Étapes", ["tree", "priorities", "fit", "rollout"], 13, "Une étape d'un processus (3 à 8 par processus). Les effets et l'effort servent au classement ; "
             "les cinq réponses fit_… disent si une IA peut aider (2 = oui, 1 = en partie, 0 = non, vide = on ne sait pas).", [
        Field("process", src="process_id", kind="ref", ref="processes"), Field("name", note="un verbe et son complément"), Field("description"),
        Field("employee_effect", kind="int", note="effet attendu sur la satisfaction des employés, de -2 à 2, vide si inconnu"),
        Field("customer_effect", kind="int", note="effet attendu sur les clients, de -2 à 2, vide si inconnu"),
        Field("effort", kind="int", note="effort du changement, 1 (très faible) à 5 (très élevé)"),
        *[Field(key, kind="int", note=question) for key, _label, question in L.FIT],
        _enum("leaves", L.LEAVES),
        Field("ground", ro=True, out=lambda rt, rec: "" if rec["ground"]["score"] is None else rec["ground"]["score"], note="calculé : qualité du terrain, sur 100"),
        Field("wave", src="wave_id", kind="ref", ref="waves", setter=_set_wave, note="vague où l'étape change, ou vide"),
        Field("priority", kind="num", ro=True, note="calculé : valeur ÷ effort"), PROOF, Field("notes")]),
    _section("activities", "Activités (avant / après)", ["compare", "tree"], 14, "Ce qui se fait dans une étape : qui et avec quoi aujourd'hui, qui et avec "
             "quoi dans la cible. Heures de travail des personnes pour une exécution du processus. Dès qu'une IA participe, checkpoint dit ce qu'une "
             "personne vérifie.", [
                 Field("step", src="step_id", kind="ref", ref="steps"), Field("name", note="un verbe et son complément"),
                 _enum("actor_before", L.ACTORS), Field("tools_before", kind="refs", ref="tools"), Field("hours_before", kind="num"),
                 _enum("actor_after", L.ACTORS), Field("tools_after", kind="refs", ref="tools"), Field("hours_after", kind="num"),
                 Field("hours_measured", kind="num", note="heures mesurées après le changement, jamais une estimation"),
                 Field("checkpoint", note="le contrôle humain"), Field("notes")]),
    _section("pilots", "Projets pilotes", ["pilots"], 15, "Une démonstration courte, interne ou avec un client. q1 à q5 (1 oui, 0 non) : "
             + " ".join("q{} = {}".format(n, q) for n, q in enumerate(L.QUESTIONS, start=1)) + " Trois oui ou plus : changement disruptif, donc équipe à part, "
             "petits enjeux, critères à lui (The Innovator's Dilemma, Christensen).", [
                 Field("name"), _enum("kind", L.PILOT_KINDS), _enum("mode", L.PILOT_MODES),
                 Field("q1", kind="int"), Field("q2", kind="int"), Field("q3", kind="int"), Field("q4", kind="int"), Field("q5", kind="int"),
                 Field("partner"), Field("hypothesis"), Field("benefits", note="retombées attendues : pour les employés, les clients, en temps, en argent ; un montant se met dans les gains"),
                 Field("tooling", note="mode d'implantation : logiciels, modèles d'IA, scripts ; ceux que l'entreprise a déjà d'abord"),
                 Field("hardware", note="mode d'implantation : poste, serveur ou GPU ; déjà là, à louer ou à acheter"),
                 Field("team"), Field("sponsor"), Field("separate_team", kind="bool"),
                 Field("pace", note="équipe à part : son rythme"), Field("borrows", note="ce qu'elle emprunte à l'entreprise : des gens, des essais, des références"),
                 Field("skips", note="ce qu'elle ne suit pas : les vagues, les marges, les habitudes"), Field("fences", note="ses clôtures : ce que même cette équipe ne fait pas"),
                 Field("budget", kind="num"), Field("start_date"), Field("end_date"), _enum("stage", L.STAGES, ro=True, person=True), _enum("decision", L.DECISIONS, ro=True, person=True),
                 Field("learned", note="ce que la démonstration a appris"), Field("step", src="step_id", kind="ref", ref="steps", note="l'étape démontrée"),
                 Field("process", src="process_id", kind="ref", ref="processes", note="ou tout un processus, si la démonstration les couvre toutes")]),
    _section("criteria", "Critères des pilotes", ["pilots"], 16, "Comment on saura si le pilote a réussi.", [
        Field("pilot", src="pilot_id", kind="ref", ref="pilots"), Field("name"), Field("unit"), _enum("direction", L.DIRECTIONS),
        Field("baseline", kind="num"), Field("target", kind="num"), Field("measured", kind="num"), PROOF]),
    _section("gains", "Gains", ["gains"], 17, "Argent par an. confidence : 0 à 100. client_value : ce que le client gagne, jamais additionné aux gains de "
             "l'entreprise. Ne donnez un montant que s'il s'appuie sur quelque chose (evidence).", [
                 Field("title"), _enum("kind", L.GAIN_KINDS), Field("customer"), Field("amount", kind="num"), Field("confidence", kind="int"),
                 Field("measured", kind="num"), Field("evidence"), Field("step", src="step_id", kind="ref", ref="steps"),
                 Field("pilot", src="pilot_id", kind="ref", ref="pilots"), PROOF, Field("notes")]),
    _section("pulses", "Satisfaction", ["pulse"], 18, "Une mesure de satisfaction, 0 à 10, d'un groupe : jamais le nom d'une personne.", [
        _enum("audience", L.AUDIENCES), Field("date"), _enum("phase", L.PHASES), Field("score", kind="num"), Field("responses", kind="int"),
        Field("comment", note="ce que les gens disent, sans nom"), Field("process", src="process_id", kind="ref", ref="processes"),
        Field("pilot", src="pilot_id", kind="ref", ref="pilots")]),
    _section("risks", "Risques", ["risks"], 19, "« Si <cause>, alors <événement>, ce qui <conséquence> ». Probabilité et impact de 1 à 5. Un risque n'est "
             "contrôlé que lorsque tous ses essais ont réussi.", [
                 Field("title"), Field("cause"), Field("consequence"), _enum("category", L.RISK_CATEGORIES), Field("probability", kind="int"),
                 Field("impact", kind="int"), _enum("response", L.RESPONSES), Field("action"), Field("due_date"), Field("residual_p", kind="int"),
                 Field("residual_i", kind="int"), Field("process", src="process_id", kind="ref", ref="processes"),
                 Field("step", src="step_id", kind="ref", ref="steps"), _tests("risks"), CONTROL, Field("notes")]),
    _section("fmea", "DFMEA de processus", ["fmea"], 20, "Comment une activité peut rater : mode de défaillance, effet pour le client, cause. S, O, D de 1 à "
             "10 ; l'AP (H, M, L) se calcule.", [
                 Field("activity", src="activity_id", kind="ref", ref="activities"), Field("failure_mode"), Field("effect"), Field("severity", kind="int"),
                 Field("cause"), Field("occurrence", kind="int"), Field("prevention"), Field("current_control", note="contrôle actuel"),
                 Field("detection", kind="int"), Field("ap", ro=True), Field("action"), Field("due_date"), Field("after_o", kind="int"),
                 Field("after_d", kind="int"), _tests("fmea"), CONTROL, Field("notes")]),
    _section("options", "Modèles et coûts", ["options"], 21, "Une option = un modèle, l'endroit où il tourne et son prix, pour un outil. Donnez-en deux ou trois par "
             "outil. Un prix se lit sur la page officielle du fournisseur : son adresse va dans source, le jour de la lecture dans price_date ; jamais un prix de mémoire. "
             "Les prix restent dans la devise du fournisseur, fx dit ce qu'elle vaut dans la vôtre.", [
                 Field("name", note="ex. « API, modèle moyen »"), Field("tool", src="tool_id", kind="ref", ref="tools"), _enum("place", L.PLACES), Field("model"), Field("provider"),
                 Field("requests_month", kind="num", note="demandes par mois"), Field("tokens_in", kind="num", note="jetons lus par demande"),
                 Field("tokens_out", kind="num", note="jetons écrits par demande"), Field("price_in", kind="num", note="prix du million de jetons lus"),
                 Field("price_out", kind="num", note="prix du million de jetons écrits"), Field("seats", kind="num", note="personnes"),
                 Field("seat_month", kind="num", note="prix par personne et par mois"), Field("fixed_month", kind="num", note="prix fixe par mois"),
                 Field("hour_price", kind="num", note="prix par heure de GPU loué"), Field("hours_month", kind="num", note="heures de marche par mois"),
                 Field("purchase", kind="num", note="prix d'achat"), Field("life_years", kind="num", note="durée de vie, en années"), Field("power_w", kind="num", note="watts en marche"),
                 Field("power_price", kind="num", note="prix du kWh, dans la devise de l'entreprise"), Field("setup_hours", kind="num", note="heures de mise en place"),
                 Field("admin_hours", kind="num", note="heures d'entretien par mois"), Field("memory_gb", kind="num", note="mémoire du GPU, en Go"),
                 Field("memory_need", kind="num", note="mémoire que demande le modèle, en Go"), _enum("data_place", L.DATA_PLACES), _enum("data_ok", L.YESNO),
                 Field("quality", kind="num", note="% de bonnes réponses sur VOS cas ; jamais un classement public"), Field("fx", kind="num", note="taux de change des prix"),
                 Field("source", note="adresse de la page du prix"), Field("price_date", note="AAAA-MM-JJ"),
                 Field("status", ro=True, note="idea, chosen ou dropped : une personne décide à l'écran"), PROOF, Field("notes")]),
    _section("trainings", "Formation", ["training"], 22, "Ce que les gens doivent apprendre pour qu'une étape change : un geste qu'on peut voir. La leçon tient en une page ; le "
             "test s'écrit en Markdown (# Quiz : titre, pass: 80, ## question, - [x] bonne réponse, - [ ] mauvaise, > explication).", [
                 Field("title"), Field("audience", note="pour qui"), Field("skill", note="ce que la personne saura faire"), _enum("format", L.FORMATS), _enum("status", L.TRAINING_STATUSES),
                 Field("people", kind="int", note="personnes à former"), Field("trained", kind="int", note="personnes qui font l'étape seules"),
                 Field("hours", kind="num", note="heures par personne"), Field("date", note="AAAA-MM-JJ"), Field("process", src="process_id", kind="ref", ref="processes"),
                 Field("step", src="step_id", kind="ref", ref="steps"), Field("tool", src="tool_id", kind="ref", ref="tools"), _lesson("content", "la leçon, une page"),
                 _lesson("reference", "un lien pour aller plus loin"), _lesson("quiz_md", "le test, en Markdown"), Field("notes")]),
    _section("challenges", "Défis", ["challenges"], 23, "Ce qui menace l'entreprise, ou ce qu'elle peut gagner, avant de toucher à un processus. Un défi dit un fait du marché ou de l'entreprise, jamais une "
             "solution. force (1 à 5) : " + " ; ".join("{} = {}".format(k, v) for k, v in L.FORCE_MEANS.items()) + " ; vide si personne ne l'a jugée. Les listes processes, steps, pilots, tools et trainings "
             "disent ce qui y répond déjà dans ce chantier : des codes existants seulement.", [
                 Field("title", note="le défi en une phrase"), _enum("family", L.FAMILIES), Field("force", kind="int"), _enum("horizon", L.HORIZONS),
                 Field("story", note="ce qui se passe, en détail ; les faits et leurs sources vont dans « facts »"), Field("if_nothing", note="ce qui arrive si on ne fait rien"),
                 Field("opening", note="l'ouverture : ce que l'entreprise peut y gagner"), *[Field(key, kind="refs", ref=key) for key, _column in challenges.ANSWERS],
                 Field("reply", ro=True, note="calculé : none = rien n'y répond ; planned = prévu ; doing = en chantier ; proven = un gain est déjà prouvé"), Field("notes")]),
    _section("facts", "Faits et questions", ["challenges"], 24, "Ce qu'on sait d'un défi, une ligne par fait, avec sa source. Une question que personne n'a encore tranchée a « question » et un « text » vide : c'est "
             "ainsi qu'on prépare une rencontre. N'écrivez « read » que si vous avez vraiment ouvert la page, avec son adresse dans url ; sinon « extract » ou « guess ».", [
                 Field("challenge", src="challenge_id", kind="ref", ref="challenges"), Field("question", note="la question à poser, vide pour un simple fait"),
                 Field("text", note="ce qu'on sait, ou la réponse ; vide = question ouverte"), _enum("level", L.EVIDENCE), Field("source", note="titre, auteur ou rôle ; jamais le nom d'une personne sans son accord"),
                 Field("url", note="adresse complète de la page lue"), Field("seen_on", note="AAAA-MM-JJ")]),
]
