"""0.60.145 (D-O-158): the English video of the guide shows an English interface -- the labels its screens used to leave in
French have their English, number templates included (« Ligne(s) 1, 8, 14 : … » with one # for the list, i18n_dom.js)."""
import json
import sys
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))
import i18n_missing  # noqa: E402

# no English on purpose: the contact form already answers an English visitor in English, two notes are for the programmer, and two
# wrappers would hide the better templates of the sentences they wrap
ENGLISH = (" Fix: ", "path: {1}", "unknown restore point reason: {1}")
WRAPPERS = ("{1} Correctif : {2}", "« {1} » et « {2} » se disent pour un seul processus, et il y en aurait {3}. Correctif : laissez-les vides, "
            "et notez-les dans chaque fiche.")


def dictionary(prefix):
    out = {}
    for path in sorted((BASE / "static" / "i18n").glob(prefix + "_*.json")):
        out.update(json.loads(path.read_text(encoding="utf-8")))
    return out


class I18nTemplatesTest(unittest.TestCase):
    def test_labels_of_the_guide_screens_have_their_english(self):
        en = dictionary("en")
        for fr in ("Copiez le prompt (bouton ci-dessous).", "Requirements et besoins (#)", "Nouveautés dans mes Spaces (#)",
                   "Toutes les pages (#)", "✓ Appliqué : # nouveau(x), # modifié(s), textes traduits en anglais : #.",
                   "Ligne(s) # : action en retard sur son échéance.", "Colonnes (# masquée(s))", "# lignes · # nouveautés",
                   "Création ×#", "modifiée par", "des # derniers jours", "Comment lire et modifier l'arbre"):
            self.assertIn(fr, en)
            if not fr.startswith("Création"):  # « Creation ×# »: the same word in both languages
                self.assertNotEqual(fr, en[fr])
            self.assertEqual(fr.count("#"), en[fr].count("#"), fr)

    def test_every_message_of_the_server_has_its_english(self):
        """0.7.6: a refusal is read in the language of the screen; a new message comes with its English (tools/i18n_missing.py --messages)."""
        en, said = dictionary("en"), i18n_missing.messages()
        self.assertGreater(len(said), 1000)
        self.assertEqual(sorted(m for m in said if m not in en and m not in WRAPPERS and not any(e in m for e in ENGLISH)), [])
        for fr in said:  # each value of the French is in the English, once or more
            if fr in en:
                self.assertEqual({n for n in range(1, 20) if "{%d}" % n in fr}, {n for n in range(1, 20) if "{%d}" % n in en[fr]}, fr)

    def test_list_template_and_reload_are_in_the_scripts(self):
        dom = (BASE / "static" / "js" / "tools" / "i18n_dom.js").read_text(encoding="utf-8")
        self.assertIn("LIST", dom)
        self.assertIn("DA.i18nAdd", dom)
        imp = (BASE / "static" / "js" / "tools" / "aipack_import.js").read_text(encoding="utf-8")
        self.assertIn("DA.i18nReload()", imp)
        self.assertIn("DA.i18nAdd(data.english)", imp)
        self.assertIn('"dash.sub_space"', (BASE / "static" / "js" / "tools" / "i18n.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
