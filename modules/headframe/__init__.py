"""Forge (0.1.0, D-F-002): the processes of a company and how they change -- the first tab of Dynamite Framework.

The forge is the workshop at the foot of the scaffolding: the company is being renovated, and its processes, its tools and its ways of
working are remade there, one level above the product (Goldmine, Testing, Agile…). It holds the tree process -> step -> activity ->
tools, the before / after of each activity with who does it (a person, a person with an AI, an AI), the gains in time and money, the
satisfaction of employees and customers, the pilots, the waves (one at a time), and the risks with the tests that prove them under
control.

The key of the module stays « headframe », its first name: tables, routes, rights, backups and packages already sent hold it. A person
reads and types « Forge » (0.5.0, D-F-034, core/address.py).

  schema.py tables.py labels.py crud.py     what is kept, checked and named
  compute.py fmea_ap.py model.py            the figures (compute.py: pure functions)
  fit.py costs.py options.py                0.2.0: where an AI helps, what a model costs where it runs, the option kept
  learn.py rollout.py reality.py            the lessons (kept in Training), the phases of the site, estimated / measured / proven
  deck.py pptx.py strategy.py               the strategy shown to the management, and its PowerPoint file
  scaffold.py advice.py advice_ai.py        the scaffolding of the overview, the live advice
  study.py versions.py                      0.6.0: a function of Diamond becomes a process, a step or an activity of the site, and stays linked to it
  challenges.py                             0.6.0: what threatens the company, what is known of it, and what on the site answers it
  branches.py                               the branches of the company compared: money, delay, effort, costly tools, innovation apart
  api.py waves.py proof.py follow.py        the writes; export.py: the CSV
  rt*.py                                    « ↔ IA », the round trip with an AI assistant
  hooks.py                                  search, « Changements », Dashboard, Bob le mineur
"""
from . import api, export, follow, learn, options, proof, rt_api, strategy, versions, waves
from .hooks import bot_summary, change_link, dashboard, search  # noqa: F401  (hooks of the core)
from .schema import MIGRATIONS, TABLES  # noqa: F401  (TABLES: « Copier un Space »)
from .tables import T

SCHEMA = ""

P = r"/api/headframe/p/(?P<pid>\d+)"
TABLE = P + r"/(?P<table>" + "|".join(T) + ")"
ITEM = TABLE + r"/(?P<id>\d+)"
RISK = P + r"/(?P<table>risks|fmea)/(?P<id>\d+)"

ROUTES = [
    ("GET", P, api.api_model, "user"),
    ("PUT", P + r"/settings", api.api_settings, "user"),
    ("GET", P + r"/archives", api.api_archives, "user"),
    ("GET", P + r"/tests", proof.api_choices, "user"),
    ("GET", P + r"/export/(?P<what>[a-z]+)\.csv", export.api_export, "user"),
    ("GET", P + r"/rt/sections", rt_api.api_sections, "user"),
    ("GET", P + r"/rt/export", rt_api.api_export, "user"),
    ("GET", P + r"/rt/prompt", rt_api.api_prompt, "user"),
    ("POST", P + r"/rt/import", rt_api.api_import, "user"),
    ("POST", P + r"/waves/suggest", waves.api_suggest, "user"),
    ("PUT", P + r"/(?P<table>waves)/(?P<id>\d+)/status", waves.api_status, "user"),
    ("PUT", P + r"/(?P<table>steps)/(?P<id>\d+)/wave", waves.api_place, "user"),
    ("PUT", RISK + r"/tests", proof.api_link, "user"),
    ("POST", RISK + r"/tests", proof.api_new, "user"),
    ("POST", P + r"/(?P<table>steps|risks|fmea)/(?P<id>\d+)/track", follow.api_track, "user"),
    ("POST", P + r"/(?P<table>processes)/(?P<id>\d+)/duplicate", api.api_duplicate, "user"),
    ("POST", P + r"/(?P<table>trainings)/(?P<id>\d+)/topic", learn.api_topic, "user"),  # 0.2.0 (D-F-018)
    ("POST", P + r"/(?P<table>trainings)/(?P<id>\d+)/plan", learn.api_plan, "user"),
    ("POST", P + r"/(?P<table>options)/(?P<id>\d+)/choose", options.api_choose, "user"),  # 0.2.0 (D-F-017)
    ("POST", P + r"/(?P<table>options)/(?P<id>\d+)/status", options.api_status, "user"),
    ("GET", P + r"/strategy", strategy.api_deck, "user"),  # 0.2.0 (D-F-020)
    ("GET", P + r"/diamond", versions.api_overview, "user"),  # 0.6.0 (D-F-037): the version in co-intelligence of a function
    ("POST", P + r"/diamond/match", versions.api_match, "user"),
    ("GET", P + r"/diamond/(?P<id>\d+)", versions.api_plan, "user"),
    ("POST", P + r"/diamond/(?P<id>\d+)", versions.api_create, "user"),
    ("POST", P + r"/diamond/(?P<id>\d+)/link", versions.api_link, "user"),
    ("POST", P + r"/diamond/(?P<id>\d+)/unlink", versions.api_unlink, "user"),
    ("POST", P + r"/strategy\.pptx", strategy.api_pptx, "user"),
    ("POST", TABLE, api.api_create, "user"),
    ("PATCH", ITEM, api.api_update, "user"),
    ("POST", ITEM + r"/archive", api.api_archive, "user"),
    ("POST", ITEM + r"/restore", api.api_restore, "user"),
    ("POST", ITEM + r"/move", api.api_move, "user"),
]
