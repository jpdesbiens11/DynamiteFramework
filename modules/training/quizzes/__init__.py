"""Default quizzes of the Training topics (0.50.10, D-B-128): one multiple-choice test of medium difficulty per
topic, in the Markdown format of modules/training/quiz.py, 80 % to pass, circle-back of the missed questions
(circle.py). Every answer is in the reference of the topic (Help chapter, BDC page, page of the method).

catalog.ensure() puts a default quiz in a topic whose quiz is empty or still a previous default (UPGRADES); a quiz
edited by an administrator is never replaced.
"""
from . import dm, hf, hf_b, hl_a, hl_b, hl_c, kb, rh, spaces, tl

QUIZZES = {
    "HL-01": hl_a.HL_01, "HL-02": hl_a.HL_02, "HL-03": hl_a.HL_03, "HL-04": hl_a.HL_04, "HL-05": hl_a.HL_05,
    "HL-06": hl_b.HL_06, "HL-07": hl_b.HL_07, "HL-08": hl_b.HL_08, "HL-09": hl_b.HL_09, "HL-10": hl_b.HL_10,
    "HL-11": hl_c.HL_11, "HL-12": hl_c.HL_12, "HL-13": hl_c.HL_13, "HL-14": hl_c.HL_14,
    "KB-01": kb.KB_01, "KB-02": kb.KB_02, "KB-03": kb.KB_03,
    "TL-01": tl.TL_01, "TL-02": tl.TL_02, "TL-03": tl.TL_03, "TL-06": tl.TL_06,
    "RH-01": rh.RH_01, "RH-02": rh.RH_02,
    "HL-15": hf.HL_15, "HF-01": hf.HF_01, "HF-02": hf.HF_02, "HF-03": hf.HF_03,  # Forge
    "HF-04": hf_b.HF_04, "HF-05": hf_b.HF_05,
    "DM-01": dm.DM_01, "DM-02": dm.DM_02, "DM-03": dm.DM_03, "DM-04": dm.DM_04, "DM-05": dm.DM_05,  # Diamond, back in 0.4.0
}


def default(code):
    """Default quiz of a topic code ('' when none)."""
    return QUIZZES.get(code, "")
