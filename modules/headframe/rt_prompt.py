"""Forge · « ↔ IA »: the prompt that carries the page (or all of Forge) to an AI assistant.

Five modes, the same answer format (one ```json block, the sections complete):
  review     the assistant reads the artefacts and returns them corrected and completed, in one go;
  interview  one question at a time, in the order of the method; the document when the person writes « GÉNÈRE »;
  challenges what threatens the company, found with sources, before anything is renovated (0.6.0, D-F-039);
  survey     the whole company, function by function: where an AI helps most, with what and at what price (0.2.0);
  workshop   the blackboard: the team dictates post-its; the assistant keeps the board, and gives the document at « GÉNÈRE ».
"""
import json

from core.terms import RULE_FR

from . import rt_foreign
from .rt import context, dump

MODES = {
    "review": "Révision : lisez ces artéfacts, corrigez ce qui ne tient pas (méthode, cohérence entre sections, formulation), "
              "complétez ce qui manque, retirez ce qui est en double ou hors sujet ; rendez le document complet en une fois, "
              "suivi d'une courte liste de ce que vous avez changé et pourquoi.",
    "interview": "Entrevue guidée : posez UNE question à la fois, dans l'ordre de la méthode : (1) pour quel client et ce qu'on construit "
                 "pour lui, (2) le processus et combien de fois par an, (3) ses étapes, (4) pour chaque étape, qui fait quoi "
                 "aujourd'hui, avec quel outil, en combien d'heures, (5) ce qui fait perdre du temps ou de la qualité, (6) la cible "
                 "(humain, humain + IA, automatisé) et le contrôle humain, (7) ce qui peut mal tourner et l'essai qui le prouverait, "
                 "(8) l'effet sur les employés et sur les clients. Partez de ce qui est déjà là. Ne rendez le document que lorsque la "
                 "personne écrit « GÉNÈRE ».",
    "challenges": "Recherche des défis de l'entreprise, avant de toucher à un processus. (1) Demandez d'abord, UNE question à la fois : ce que l'entreprise vend, à qui, depuis combien de temps, avec combien de gens, "
                  "et ce qui inquiète déjà la direction. (2) Cherchez ensuite ce qui arrive à ce métier : clients et prix, concurrents et nouveaux venus, technologie et IA, gens et savoir-faire, produits à soutenir, "
                  "partenaires, règles et contrats, façon de vendre. Ouvrez chaque page que vous citez : un fait lu va dans « facts » avec son adresse et sa date (level read) ; un extrait de recherche reste « extract » ; "
                  "le reste est « guess ». N'écrivez jamais « told » ni « measured » : seule l'équipe le peut. (3) Pour chaque défi : ce qui se passe, ce qui arrive si on ne fait rien, et l'ouverture que le même vent "
                  "apporte ; 8 à 12 défis au plus, le plus fort d'abord. (4) Ce que personne ne sait devient une question ouverte (text vide), à poser dans l'entreprise. (5) Reliez à chaque défi les processus, "
                  "étapes, projets pilotes, outils et formations qui y répondent déjà ; s'il n'y en a pas, dites-le sans en inventer. Ne rendez le document que lorsque la personne écrit « GÉNÈRE ».",
    "survey": "Survol de l'entreprise, pour trouver où l'IA rapporte le plus. Posez UNE question à la fois : (1) les fonctions de l'entreprise, puis un à "
              "trois processus par fonction et leurs étapes, sans détailler les activités ; (2) pour chaque étape, combien de fois par an, combien "
              "d'heures si quelqu'un le sait, les cinq questions fit_…, et ce qui peut sortir de l'entreprise (leaves) ; (3) classez les étapes et dites pourquoi, en deux lignes chacune ; (4) pour les trois "
              "premières seulement : qui ferait quoi dans la cible, le contrôle humain, l'outil, deux ou trois options (web, API, VPS, GPU loué, "
              "GPU local, poste déjà là) avec la page et la date de leur prix, ce que les gens doivent apprendre, le pilote qui le prouverait et son "
              "critère ; (5) le message et la décision pour la direction. Ne rendez le document que lorsque la personne écrit « GÉNÈRE ».",
    "workshop": "Atelier (tableau blanc) : l'équipe pense, vous tenez le tableau. (1) Chaque message apporte un ou plusieurs post-it : "
                "numérotez-les P1, P2… sans juger, et répondez seulement par le tableau à jour ; ne proposez vos idées, marquées « (IA) », "
                "que si l'on écrit « TES IDÉES ». (2) « REGROUPE » : proposez 3 à 8 groupes nommés G1, G2…, chaque post-it dans un seul "
                "groupe ; l'équipe corrige. (3) Couleur selon la nature : jaune = idée ou outil ; bleu = étape ou activité ; rouge = "
                "risque ou irritant ; violet = question ouverte ; gris = contrainte ; vert = gain ou décision. (4) « GÉNÈRE » seulement : "
                "traduisez les groupes retenus en éléments des sections envoyées et rendez le document JSON selon les règles ci-dessous.",
}
METHOD = ("Règles du métier : une seule fonction et une seule vague à la fois, la plus rentable d'abord ; un changement disruptif commence par un "
          "projet pilote petit et protégé ; une équipe à part n'attend pas les vagues, mais elle a ses clôtures ; ce qui fait l'expertise de "
          "l'entreprise n'en sort pas (leaves), et un morceau ne sort que s'il ne sert à rien seul ; dès qu'une IA participe, une personne garde un "
          "contrôle écrit ; un risque n'est contrôlé que "
          "lorsqu'un essai l'a prouvé ; un gain est une estimation tant que Testing ne l'a pas prouvé, avant et après ; la satisfaction des employés et "
          "des clients se mesure avant, pendant et après. N'inventez jamais un chiffre, ni un prix : laissez le champ vide et posez la question.")


def _fields(sec):
    out = []
    for f in sec.fields:
        what = {"ref": "code de " + str(f.ref), "refs": "liste de codes de " + str(f.ref), "bool": "true / false", "int": "entier",
                "num": "nombre", "json": "liste JSON", "enum": "une de : " + ", ".join(repr(v) for v in (f.values or []) if v != "")
                + (" ou \"\"" if "" in (f.values or []) else "")}.get(f.kind, "texte")
        out.append("    - {}{} ({}){}".format(f.key, " [lecture seule]" if f.ro else "", what, " : " + f.note if f.note else ""))
    return "\n".join(out)


def build(rt, keys, mode, goal="", board=None):
    project = rt.ctx.conn.execute("SELECT key, name FROM projects WHERE id = ?", (rt.pid,)).fetchone()
    row = rt.ctx.conn.execute("SELECT client, builds, hourly_rate, currency FROM headframe_settings WHERE project_id = ?", (rt.pid,)).fetchone()
    doc = dict({"_framework": rt_foreign.stamp(rt.ctx, rt.pid)}, **dump(rt, keys))
    ctx = context(rt, keys)
    parts = [
        "Vous aidez l'équipe du Space {} — {} à transformer les processus de son entreprise (étapes, activités, outils et agents IA, gains, "
        "satisfaction, projets pilotes, risques). {}".format(project["key"], project["name"], MODES[mode]),
        "Ce que l'entreprise construit : {} — pour : {}.".format(row["builds"] or "à préciser", row["client"] or "à préciser") if row else "",
        "Objectif de la séance : " + goal.strip() if goal and goal.strip() else "",
        METHOD, RULE_FR, "SECTIONS ENVOYÉES",
    ]
    for key in keys:
        sec = rt.sections[key]
        parts.append("« {} » ({} élément(s)){}. {}\n  Champs :\n{}".format(
            key, len(doc[key]), " [LECTURE SEULE ici : ne rendez pas cette section. {}]".format(sec.writes) if sec.writes else "",
            sec.guide, _fields(sec)))
    parts += [
        "RÈGLES DU DOCUMENT RENDU",
        "1. Un seul bloc ```json contenant un objet {\"section\": [éléments]}, avec chaque section que vous rendez COMPLÈTE : "
        "un élément existant absent d'une section rendue est archivé. Ne rendez pas une section que vous ne voulez pas toucher. "
        "Recopiez « _framework » tel quel : la plateforme y reconnaît le Space d'où vient ce document.",
        "2. Gardez le « code » de chaque élément existant, tel quel. Un nouvel élément n'a pas de code, ou un code temporaire qui "
        "commence par « + » (\"+E1\", \"+O1\") si d'autres éléments doivent le pointer. Ne recréez jamais un élément existant "
        "sans son code : la plateforme le reconnaît (même nom…) et lui rend son code ; un doublon arrive décoché.",
        "3. Les liens s'écrivent avec les codes (\"step\": \"E-2\", \"tools_after\": [\"O-3\", \"+O1\"]). Un lien vers un code qui "
        "n'existe ni dans le Space ni dans votre réponse est refusé.",
        "4. Un champ omis garde sa valeur ; une valeur vide l'efface. Les champs [lecture seule] sont ignorés.",
        "5. Les valeurs à choix : exactement une des valeurs données. Pas de champ inventé.",
        "6. Après le bloc, une courte liste de ce que vous avez changé et pourquoi (pour la revue de l'équipe).",
        "L'équipe colle votre réponse dans Forge (« ↔ IA » → « Importer la réponse ») : elle voit chaque ajout, modification et "
        "retrait, décoche ce qu'elle refuse, puis applique — une sauvegarde du Space est prise avant.",
        "DOCUMENT ACTUEL",
        "```json\n" + json.dumps(doc, ensure_ascii=False, indent=1) + "\n```",
    ]
    if board:
        parts += ["POST-IT DE LA SÉANCE D'IDÉATION « {} » (matière première, par groupe ; I… = un post-it, ★ = étoiles de "
                  "l'équipe)".format(board["title"]),
                  "Partez de ces post-it : les groupes retenus deviennent des éléments des sections envoyées ; les plus étoilés passent en "
                  "premier. Ne recopiez pas ce bloc dans le JSON.",
                  board["text"]]
    if ctx:
        parts += ["CONTEXTE (lecture seule, pour les liens ; ne pas rendre)",
                  "```json\n" + json.dumps(ctx, ensure_ascii=False, indent=1) + "\n```"]
    return "\n\n".join(p for p in parts if p)
