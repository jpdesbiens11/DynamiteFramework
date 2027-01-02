"""The forms of Forge and the writes of the browser, run by node in a small page (tests/js/driver/mini_dom.js)."""
import json
import subprocess

from tests.server import BASE_DIR
from tests.test_headframe_api import HeadframeCase


class FormTest(HeadframeCase):
    def node(self, script, *args):
        run = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / script)] + list(args), capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("OK", run.stdout)

    def test_an_owner_who_left_stays_until_somebody_takes_over(self):
        person = self.person("edi{}".format(self.pid), {self.pid: "editor"})
        risk = self.add("risks", title="Référence fausse", probability=2, impact=2, cause="Copie", owner_id=person.uid)
        self.assertEqual(self.admin("PATCH", "/api/admin/users/{}".format(person.uid), {"is_active": False})[0], 200)
        model = self.model()
        self.assertNotIn(person.uid, [m["id"] for m in model["members"]])
        file = self.data / "form.json"
        file.write_text(json.dumps({"model": model, "risk": risk, "gone": "Edi{}".format(self.pid)}), "utf-8")
        self.node("driver/forge_form.js", str(file))
        self.call("PATCH", "/risks/{}".format(risk), {"cause": "Fichier copié à la main"})
        self.assertEqual(self.model()["risks"][0]["owner_id"], person.uid)

    def test_a_double_click_writes_once(self):
        self.node("send_once.js")


del HeadframeCase
