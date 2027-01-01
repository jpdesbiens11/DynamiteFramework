"""What the screens of JSA-3, JSA-11 and JSB-5 keep: read in the code here, tried in a real browser when it was written."""
import unittest

from tests.server import BASE_DIR


class KeptScreens(unittest.TestCase):
    def read(self, name):
        return (BASE_DIR / "static" / "js" / name).read_text("utf-8")

    def test_a_failed_save_never_redraws_the_ticket(self):
        save = self.read("agile/issue.js").split("async function save(body)")[1].split("// D-B-011")[0]
        self.assertNotIn("reload()", save.split("catch")[1].split("}")[0])

    def test_a_date_is_saved_when_one_leaves_the_field(self):
        self.assertIn('input.type === "date" ? "blur" : "change"', self.read("agile/issue.js"))

    def test_the_note_of_a_returned_week_is_closed_after_the_answer(self):
        self.assertIn('if (await decide("return", note.value)) close();', self.read("timesheet/manage.js"))

    def test_someone_gone_stays_in_the_list(self):
        self.assertIn("(n'est plus membre)", self.read("exploration/plan_people.js"))
        self.assertIn("(compte désactivé)", self.read("admin_extra.js"))


if __name__ == "__main__":
    unittest.main()
