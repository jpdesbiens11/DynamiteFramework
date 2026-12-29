"""What « ↔ IA » carries to an assistant and back (0.1.0): one Section per kind of artefact of Headframe. The engine (rt.py) writes
only through the routes of the screens: the checks, the numbers, the journal and the rules of the waves apply to an AI too."""
from . import labels as L, model
from .rt import Field, Section


def _data(rt):
    if "_headframe" not in rt.temp:
        rt.temp["_headframe"] = model.build(rt.ctx.conn, rt.pid)
    return rt.temp["_headframe"]


def _items(key):
    return lambda rt: _data(rt)[key]


def _section(key, label, pages, order, guide, fields, **more):
    return Section(key, label, pages, fields, _items(key), lambda r: r["code"], "headframe_" + key, create="/" + key, update="/" + key + "/{id}",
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
    return (None, "tests : « {} » n'est pas un essai de la Test Base du Space.".format(", ".join(bad))) if bad else (codes, "")


def _tests(key):
    return Field("tests", kind="json", out=lambda rt, rec: [t["test_id"] for t in rec["tests"]], check=_tests_check,
                 setter=lambda rt, item_id, codes: rt.call("PUT", "/{}/{}/tests".format(key, item_id), {"tests": codes}),
                 note="codes des essais de la Test Base (TST-PRO-01…) qui prouvent que le risque est contrôlé")


CONTROL = Field("control", ro=True, note="none = sans essai ; todo = essai à faire ; failed = non contrôlé ; passed = contrôlé (lu dans Testing)")

SECTIONS = [
    _section("processes", "Processus", ["tree", "compare"], 10, "Un processus de l'entreprise, rattaché à une fonction (area). runs_per_year × heures "
             "gagnées = gain par an : laissez vide ce que personne ne sait, n'inventez pas de chiffre.", [
                 Field("name", note="ce que l'entreprise fait"), Field("area", note="fonction de l'entreprise, ex. " + " ; ".join(L.AREAS[:6])),
                 _enum("domain", L.DOMAINS), Field("purpose", note="ce qu'il apporte"), Field("customer", note="qui reçoit le résultat"),
                 Field("runs_per_year", kind="num", note="fois par an"), Field("hourly_rate", kind="num", note="taux propre au processus, sinon vide"),
                 Field("lead_before", kind="num", note="délai actuel, en jours"), Field("lead_target", kind="num", note="délai cible"),
                 Field("lead_measured", kind="num", note="délai mesuré après le changement"), Field("notes")]),
    _section("tools", "Outils et agents", ["tools"], 11, "Un software, un assistant IA, un agent IA, une automatisation ou un équipement. Pour une IA, "
             "la règle sur les données (data_rule) est obligatoire avant l'usage.", [
                 Field("name"), _enum("kind", L.TOOL_KINDS), Field("vendor"), Field("use", note="à quoi il sert"),
                 Field("annual_cost", kind="num"), Field("setup_cost", kind="num"), _enum("autonomy", L.AUTONOMY), _enum("connection", L.CONNECTIONS),
                 Field("data_rule", note="quelles données on peut lui donner, lesquelles jamais"), _enum("status", L.TOOL_STATUSES), Field("notes")]),
    _section("waves", "Vagues", ["priorities"], 12, "Quelques étapes changées ensemble, d'une seule fonction si possible. Une seule vague est en cours à la "
             "fois ; une personne la démarre et la termine à l'écran.", [
                 Field("name"), Field("goal"), Field("start_date", note="AAAA-MM-JJ"), Field("end_date", note="AAAA-MM-JJ"),
                 Field("status", ro=True, note="planned, active ou done : se change à l'écran")]),
    _section("steps", "Étapes", ["tree", "priorities"], 13, "Une étape d'un processus (3 à 8 par processus). Les effets et l'effort servent au classement.", [
        Field("process", src="process_id", kind="ref", ref="processes"), Field("name", note="un verbe et son complément"), Field("description"),
        Field("employee_effect", kind="int", note="effet attendu sur la satisfaction des employés, de -2 à 2, vide si inconnu"),
        Field("customer_effect", kind="int", note="effet attendu sur les clients, de -2 à 2, vide si inconnu"),
        Field("effort", kind="int", note="effort du changement, 1 (très faible) à 5 (très élevé)"),
        Field("wave", src="wave_id", kind="ref", ref="waves", setter=_set_wave, note="vague où l'étape change, ou vide"),
        Field("priority", kind="num", ro=True, note="calculé : valeur ÷ effort"), Field("notes")]),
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
                 Field("partner"), Field("hypothesis"), Field("team"), Field("sponsor"), Field("separate_team", kind="bool"),
                 Field("budget", kind="num"), Field("start_date"), Field("end_date"), _enum("stage", L.STAGES), _enum("decision", L.DECISIONS),
                 Field("learned", note="ce que la démonstration a appris"), Field("step", src="step_id", kind="ref", ref="steps")]),
    _section("criteria", "Critères des pilotes", ["pilots"], 16, "Comment on saura si le pilote a réussi.", [
        Field("pilot", src="pilot_id", kind="ref", ref="pilots"), Field("name"), Field("unit"), _enum("direction", L.DIRECTIONS),
        Field("baseline", kind="num"), Field("target", kind="num"), Field("measured", kind="num")]),
    _section("gains", "Gains", ["gains"], 17, "Argent par an. confidence : 0 à 100. client_value : ce que le client gagne, jamais additionné aux gains de "
             "l'entreprise. Ne donnez un montant que s'il s'appuie sur quelque chose (evidence).", [
                 Field("title"), _enum("kind", L.GAIN_KINDS), Field("customer"), Field("amount", kind="num"), Field("confidence", kind="int"),
                 Field("measured", kind="num"), Field("evidence"), Field("step", src="step_id", kind="ref", ref="steps"),
                 Field("pilot", src="pilot_id", kind="ref", ref="pilots"), Field("notes")]),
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
]
