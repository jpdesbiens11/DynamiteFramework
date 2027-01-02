"""Pugh matrices: the scores never change meaning under another reference, and only a concept rated on every criterion has a rank, the
same on the page and in Excel, in Goldmine and in Diamond."""
import unittest

from modules.exploration import xlsx
from tests.server import ServerCase


class PughRank(ServerCase):
    def ok(self, method, path, body=None):
        status, answer = self.admin(method, path, body)
        self.assertEqual(status, 200, answer)
        return answer

    def matrix(self, key, concepts):
        pid = self.space(key)
        base = "/api/agile/p/{}".format(pid)
        numbers = [self.ok("POST", base + "/goldmine/requirements", {"title": "Besoin", "statement": "Faire {}.".format(i), "kind": "need"})["number"]
                   for i in range(3)]
        made = self.ok("POST", base + "/pugh", {"title": "Choix", "concepts": concepts})
        self.url = "{}/pugh/{}".format(base, made["matrix"]["id"])
        data = self.ok("POST", self.url + "/criteria", {"numbers": numbers})
        self.criteria = [k["id"] for k in data["criteria"]]
        self.ids = {c["name"]: c["id"] for c in data["concepts"]}
        return pid, data["matrix"]["id"]

    def rate(self, name, column):
        for k, s in zip(self.criteria, column):
            data = self.ok("PUT", self.url + "/score", {"criterion_id": k, "concept_id": self.ids[name], "score": s})
        return data

    def ranks(self, data):
        return {name: data["totals"][str(i)]["rank"] for name, i in self.ids.items()}

    def excel(self):
        with self.admin.opener.open(self.admin.base + self.url + "/export.xlsx") as resp:
            rows = xlsx.read(resp.read())["Pugh"]
        names = next(r for r in rows if "Key" in r)[5:]
        return dict(zip([n.replace(" (réf.)", "") for n in names], next(r for r in rows if "Rang" in r)[5:]))

    def test_only_complete_concepts_are_ranked_as_in_excel(self):
        self.matrix("PGA", ["Ref", "X", "Y", "Z", "Jamais", "Presque"])
        for name, column in (("X", "++S"), ("Y", "++S"), ("Z", "+SS"), ("Presque", "++")):
            data = self.rate(name, column)
        want = {"Ref": 4, "X": 1, "Y": 1, "Z": 3, "Jamais": None, "Presque": None}
        self.assertEqual(self.ranks(data), want)
        self.assertEqual({k: str(v) for k, v in self.excel().items()}, {k: str(v or "—") for k, v in want.items()})

    def test_reference_does_not_change_under_the_scores(self):
        self.matrix("PGB", ["A", "B", "C"])
        self.assertEqual(self.ok("PATCH", self.url, {"datum_id": self.ids["B"]})["matrix"]["datum_id"], self.ids["B"])  # nothing rated yet
        self.ok("PATCH", self.url, {"datum_id": self.ids["A"]})
        before = self.rate("C", "+++")
        status, answer = self.admin("PATCH", self.url, {"datum_id": self.ids["B"], "title": "Autre"})
        self.assertEqual(status, 409, answer)
        self.assertIn("Correctif", answer["error"])
        self.assertEqual(self.ok("GET", self.url), before)
        self.ok("PATCH", self.url, {"datum_id": self.ids["A"], "title": "Même référence"})
        new = self.ok("POST", self.url + "/round", {"datum_id": self.ids["B"]})
        self.assertEqual((new["scores"], next(c["name"] for c in new["concepts"] if c["id"] == new["matrix"]["datum_id"])), ([], "B"))

    def test_a_reference_removed_is_not_replaced_by_the_next_concept(self):
        self.matrix("PGC", ["A", "B"])
        self.rate("B", "+++")
        self.ok("PATCH", "{}/concepts/{}".format(self.url, self.ids["A"]), {"delete": True})
        self.assertIsNone(self.ok("POST", self.url + "/concepts", {"name": "Tout neuf"})["matrix"]["datum_id"])

    def test_scores_of_the_functions_in_diamond_count_too(self):
        pid, mid = self.matrix("PGD", ["A", "B"])
        base = "/api/diamond/p/{}".format(pid)
        status, fn = self.admin("POST", base + "/functions", {"text": "Chauffer l'élément", "verb": "Chauffer", "noun": "élément"})
        self.assertEqual(status, 200, fn)
        fid = self.ok("GET", base + "/concepts")["functions"][0]["id"]
        twin = "{}/pugh/{}".format(base, mid)
        data = self.ok("POST", twin + "/criteria", {"function_ids": [fid]})
        crit = next(k["id"] for k in data["criteria"] if k.get("fn"))
        self.ok("PUT", twin + "/score", {"criterion_id": crit, "concept_id": self.ids["B"], "score": "+"})
        self.assertEqual(self.admin("PATCH", twin, {"datum_id": self.ids["B"]})[0], 409)
        self.assertIsNone(self.ok("GET", twin)["totals"][str(self.ids["B"])]["rank"])


if __name__ == "__main__":
    unittest.main()
