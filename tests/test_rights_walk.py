"""Every write of a Space, route by route: a reader is refused, somebody from another Space too. A new route comes in by itself; one that lets a
reader write has to be named here, with its reason."""
import re
import unittest

from core import router
from tests.server import ServerCase

# the routes a reader may call: nothing of the Space is written
READS = {"/strategy.pptx": "the PowerPoint of what the reader sees", "/pdf": "the PDF of what the reader sees", "/docx": "the Word of what the reader sees",
         "/dfmea/import": "the preview of a file; « apply » asks for the editor role"}
# a reader takes part: the item is looked for first, so an unknown one answers 404
TAKES_PART = (("POST", "/dynamite/p/#/pages/1/comments"), ("DELETE", "/dynamite/p/#/pages/1/comments/1"), ("POST", "/tools/p/#/ideation/1/ideas/1/star"),
              ("PATCH", "/exploration/p/#/tasks/1"), ("POST", "/headframe/p/#/trainings/1/plan"))
BODIES = {"/costs/import": {"file": "x"}, "/transfer": {"mode": "move"}}
WORDS = ("1", "processes", "ABC", "DEMO-1", "PR-1")


def address(pattern, pid):
    """An address the pattern accepts: the Space first, then 1 for a number and the first word of a choice."""
    def one(match):
        inner = re.sub(r"^\(\?P<\w+>|\)$", "", match.group(0))
        if "P<pid>" in match.group(0):
            return str(pid)
        return next((w for w in WORDS if re.fullmatch(inner, w)), inner.split("|")[0])
    return re.sub(r"\(\?P<\w+>[^()]*\)", one, pattern).replace("\\.", ".")


class RightsWalk(ServerCase):
    def test_no_reader_and_no_stranger_writes(self):
        pid, other = self.space("WALK"), self.space("ELSE")
        reader, stranger = self.person("lecteur", {pid: "reader"}), self.person("etranger", {other: "editor"})
        walked, wrong = {}, []
        for method, pattern, handler, _access in router.ROUTES:
            if method == "GET" or "(?P<pid>" not in pattern.pattern:
                continue
            url = address(pattern.pattern, pid)
            if not pattern.fullmatch(url):
                wrong.append("address not built: {} -> {}".format(pattern.pattern, url))
            part = url.split("/p/{}".format(pid))[-1]
            body = next((b for end, b in BODIES.items() if url.endswith(end)), {})
            got = reader(method, url, body)[0], stranger(method, url, body)[0]
            walked[url.split("/")[2]] = walked.get(url.split("/")[2], 0) + 1
            free = part in READS or (method, url[4:].replace("/p/{}".format(pid), "/p/#")) in TAKES_PART
            if got[1] not in (403, 404) or (got[0] not in (200, 400, 404) if free else got[0] != 403):
                wrong.append("{} {} ({}): reader {}, stranger {}".format(method, url, handler.__name__, *got))
        self.assertEqual(wrong, [])
        self.assertGreater(walked["headframe"], 20, walked)
        self.assertGreater(sum(walked.values()), 200, walked)


if __name__ == "__main__":
    unittest.main()
