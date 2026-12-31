"""Tables of Forge (0.1.0, D-F-002). Every table holds project_id, so that access, backups and « Copier un Space » follow
the Space; every number (P-1, E-4…) is given once and never reused, an archived row keeps it.

  process -> step -> activity        the tree: a process of the company, its steps, what is done in each one and by whom
  tool, activity_tools               software, assistants, agents, automations; used « before » and / or « after »
  gain                               money (client revenue, contract kept, cost avoided, recurring cost, investment, client value)
  wave                               a few steps changed together, one active wave at a time
  pilot, criteria                    a demonstration, internal or external, with its own measures
  pulse                              satisfaction of the employees and of the customers, before / during / after
  risk, fmea, risk_tests             what may go wrong, and the tests of Testing that prove it is under control
  option                             0.2.0: a model, the place where it runs (web, API, VPS, GPU rented or bought) and what it costs
  training                           0.2.0: what the people of a changed step learn; its content and its test live in Training
The measures that prove a gain live in Testing (testing_measures, 0.2.0): Forge reads them, never copies them.
"""

AUDIT = ("created_by INTEGER REFERENCES users(id) ON DELETE SET NULL, created_at TEXT NOT NULL, "
         "updated_by INTEGER REFERENCES users(id) ON DELETE SET NULL, updated_at TEXT NOT NULL")
HEAD = ("id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE, number INTEGER NOT NULL, "
        "position INTEGER NOT NULL DEFAULT 0, archived INTEGER NOT NULL DEFAULT 0")

V1 = """
CREATE TABLE headframe_settings (
    project_id  INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
    client      TEXT NOT NULL DEFAULT '',      -- for whom something is being built
    builds      TEXT NOT NULL DEFAULT '',      -- what is being built for this client
    hourly_rate REAL,                          -- NULL: not given, the hours are then never turned into money
    currency    TEXT NOT NULL DEFAULT 'CAD',
    w_time      INTEGER NOT NULL DEFAULT 30,
    w_money     INTEGER NOT NULL DEFAULT 40,
    w_employees INTEGER NOT NULL DEFAULT 15,
    w_customers INTEGER NOT NULL DEFAULT 15,
    wave_limit  INTEGER NOT NULL DEFAULT 3,
    updated_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at  TEXT NOT NULL
);
CREATE TABLE headframe_processes (
    {head},
    name TEXT NOT NULL, area TEXT NOT NULL DEFAULT '', domain TEXT NOT NULL DEFAULT 'software',
    purpose TEXT NOT NULL DEFAULT '', customer TEXT NOT NULL DEFAULT '',
    runs_per_year REAL, hourly_rate REAL,
    lead_before REAL, lead_target REAL, lead_measured REAL,   -- days from request to delivery
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_waves (
    {head},
    name TEXT NOT NULL, goal TEXT NOT NULL DEFAULT '', start_date TEXT NOT NULL DEFAULT '', end_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'planned', closing_note TEXT NOT NULL DEFAULT '', closed_at TEXT NOT NULL DEFAULT '',
    {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_steps (
    {head},
    process_id INTEGER NOT NULL REFERENCES headframe_processes(id) ON DELETE CASCADE,
    wave_id INTEGER REFERENCES headframe_waves(id) ON DELETE SET NULL,
    name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    employee_effect INTEGER, customer_effect INTEGER,         -- expected effect on satisfaction, -2..2, NULL: not estimated
    effort INTEGER,                                           -- effort of the change, 1..5, NULL: not estimated
    issue_id INTEGER REFERENCES agile_issues(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE INDEX idx_headframe_steps_process ON headframe_steps(process_id);
CREATE TABLE headframe_activities (
    {head},
    step_id INTEGER NOT NULL REFERENCES headframe_steps(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    actor_before TEXT NOT NULL DEFAULT 'human', actor_after TEXT NOT NULL DEFAULT 'human',
    hours_before REAL, hours_after REAL, hours_measured REAL,  -- hours of people for one run of the process
    checkpoint TEXT NOT NULL DEFAULT '',                       -- what a person checks when an AI takes part
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE INDEX idx_headframe_activities_step ON headframe_activities(step_id);
CREATE TABLE headframe_tools (
    {head},
    name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'software', vendor TEXT NOT NULL DEFAULT '', use TEXT NOT NULL DEFAULT '',
    annual_cost REAL, setup_cost REAL,
    autonomy TEXT NOT NULL DEFAULT '', connection TEXT NOT NULL DEFAULT 'manual', data_rule TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'idea', owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_activity_tools (
    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    activity_id INTEGER NOT NULL REFERENCES headframe_activities(id) ON DELETE CASCADE,
    tool_id INTEGER NOT NULL REFERENCES headframe_tools(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'after', UNIQUE (activity_id, tool_id, state)
);
CREATE TABLE headframe_pilots (
    {head},
    name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'internal', mode TEXT NOT NULL DEFAULT '',
    q1 INTEGER, q2 INTEGER, q3 INTEGER, q4 INTEGER, q5 INTEGER,  -- the five questions of a disruptive change (1 yes, 0 no)
    partner TEXT NOT NULL DEFAULT '', hypothesis TEXT NOT NULL DEFAULT '', team TEXT NOT NULL DEFAULT '',
    sponsor TEXT NOT NULL DEFAULT '', separate_team INTEGER NOT NULL DEFAULT 0, budget REAL,
    start_date TEXT NOT NULL DEFAULT '', end_date TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL DEFAULT 'idea', decision TEXT NOT NULL DEFAULT '', learned TEXT NOT NULL DEFAULT '',
    step_id INTEGER REFERENCES headframe_steps(id) ON DELETE SET NULL,
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL, {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_criteria (
    {head},
    pilot_id INTEGER NOT NULL REFERENCES headframe_pilots(id) ON DELETE CASCADE,
    name TEXT NOT NULL, unit TEXT NOT NULL DEFAULT '', direction TEXT NOT NULL DEFAULT 'down',
    baseline REAL, target REAL, measured REAL, {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_gains (
    {head},
    title TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'client_revenue', customer TEXT NOT NULL DEFAULT '',
    amount REAL, confidence INTEGER NOT NULL DEFAULT 50, measured REAL, evidence TEXT NOT NULL DEFAULT '',
    step_id INTEGER REFERENCES headframe_steps(id) ON DELETE SET NULL,
    pilot_id INTEGER REFERENCES headframe_pilots(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_pulses (
    {head},
    audience TEXT NOT NULL DEFAULT 'employees', date TEXT NOT NULL, phase TEXT NOT NULL DEFAULT 'before',
    score REAL NOT NULL, responses INTEGER, comment TEXT NOT NULL DEFAULT '',
    process_id INTEGER REFERENCES headframe_processes(id) ON DELETE SET NULL,
    pilot_id INTEGER REFERENCES headframe_pilots(id) ON DELETE SET NULL, {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_risks (
    {head},
    title TEXT NOT NULL, cause TEXT NOT NULL DEFAULT '', consequence TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'qualite', probability INTEGER NOT NULL DEFAULT 3, impact INTEGER NOT NULL DEFAULT 3,
    response TEXT NOT NULL DEFAULT '', action TEXT NOT NULL DEFAULT '', action_status TEXT NOT NULL DEFAULT 'open',
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL, due_date TEXT NOT NULL DEFAULT '',
    residual_p INTEGER, residual_i INTEGER,
    process_id INTEGER REFERENCES headframe_processes(id) ON DELETE SET NULL,
    step_id INTEGER REFERENCES headframe_steps(id) ON DELETE SET NULL,
    issue_id INTEGER REFERENCES agile_issues(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_fmea (
    {head},
    activity_id INTEGER NOT NULL REFERENCES headframe_activities(id) ON DELETE CASCADE,
    failure_mode TEXT NOT NULL, effect TEXT NOT NULL DEFAULT '', cause TEXT NOT NULL DEFAULT '',
    severity INTEGER, occurrence INTEGER, detection INTEGER,
    prevention TEXT NOT NULL DEFAULT '', current_control TEXT NOT NULL DEFAULT '',
    action TEXT NOT NULL DEFAULT '', action_status TEXT NOT NULL DEFAULT 'open',
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL, due_date TEXT NOT NULL DEFAULT '',
    after_o INTEGER, after_d INTEGER,                         -- occurrence and detection once the action is done
    issue_id INTEGER REFERENCES agile_issues(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_risk_tests (
    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    risk_id INTEGER REFERENCES headframe_risks(id) ON DELETE CASCADE,
    fmea_id INTEGER REFERENCES headframe_fmea(id) ON DELETE CASCADE,
    test_row_id INTEGER NOT NULL REFERENCES testing_tests(id) ON DELETE CASCADE,
    UNIQUE (risk_id, test_row_id), UNIQUE (fmea_id, test_row_id)
);
""".replace("{head}", HEAD).replace("{audit}", AUDIT)

V2 = """
-- 0.2.0 (D-F-016): five answers per step say where an AI helps (0 no, 1 partly, 2 yes, NULL: not answered)
ALTER TABLE headframe_steps ADD COLUMN fit_repeat INTEGER;
ALTER TABLE headframe_steps ADD COLUMN fit_digital INTEGER;
ALTER TABLE headframe_steps ADD COLUMN fit_data INTEGER;
ALTER TABLE headframe_steps ADD COLUMN fit_check INTEGER;
ALTER TABLE headframe_steps ADD COLUMN fit_error INTEGER;
-- 0.2.0: a pilot may show a whole process, not only one step
ALTER TABLE headframe_pilots ADD COLUMN process_id INTEGER REFERENCES headframe_processes(id) ON DELETE SET NULL;
-- 0.2.0 (D-F-020): the words of the strategy shown to the management; its figures are worked out, never typed
ALTER TABLE headframe_settings ADD COLUMN audience TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_settings ADD COLUMN message TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_settings ADD COLUMN decision TEXT NOT NULL DEFAULT '';
CREATE TABLE headframe_options (
    {head},
    name TEXT NOT NULL, place TEXT NOT NULL DEFAULT 'web', model TEXT NOT NULL DEFAULT '', provider TEXT NOT NULL DEFAULT '',
    tool_id INTEGER REFERENCES headframe_tools(id) ON DELETE SET NULL,
    seats REAL, seat_month REAL,                              -- subscription: people x price of a seat a month
    requests_month REAL, tokens_in REAL, tokens_out REAL,     -- use: requests a month, tokens read and written by one request
    price_in REAL, price_out REAL,                            -- price of a million tokens read, written
    fixed_month REAL, hour_price REAL, hours_month REAL,      -- a server: price a month, or an hour x the hours a month
    purchase REAL, life_years REAL, power_w REAL, power_price REAL,   -- a machine bought: price, life, watts, price of a kWh
    admin_hours REAL, setup_hours REAL,                       -- the work of people: a month of upkeep, the set-up
    fx REAL,                                                  -- the prices are in another currency: x this rate
    memory_gb REAL, memory_need REAL,                         -- memory of the GPU, memory the model asks for
    data_place TEXT NOT NULL DEFAULT '', data_ok TEXT NOT NULL DEFAULT '',
    quality REAL,                                             -- right answers on the reference cases, in %
    source TEXT NOT NULL DEFAULT '', price_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'idea', notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
CREATE TABLE headframe_trainings (
    {head},
    title TEXT NOT NULL, audience TEXT NOT NULL DEFAULT '', skill TEXT NOT NULL DEFAULT '', format TEXT NOT NULL DEFAULT 'workshop',
    people INTEGER, trained INTEGER, hours REAL,              -- people to train, people trained (typed), hours for one person
    date TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'planned',
    process_id INTEGER REFERENCES headframe_processes(id) ON DELETE SET NULL,   -- the whole process…
    step_id INTEGER REFERENCES headframe_steps(id) ON DELETE SET NULL,          -- …or one step of it
    tool_id INTEGER REFERENCES headframe_tools(id) ON DELETE SET NULL,
    topic_id INTEGER REFERENCES training_topics(id) ON DELETE SET NULL,   -- its content and its test, in Training
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '', {audit}, UNIQUE (project_id, number)
);
""".replace("{head}", HEAD).replace("{audit}", AUDIT)

# 0.3.0 (D-F-027, D-F-028): the team apart beside the waves, and what may leave the company at a step
V3 = """
ALTER TABLE headframe_pilots ADD COLUMN pace TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_pilots ADD COLUMN borrows TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_pilots ADD COLUMN skips TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_pilots ADD COLUMN fences TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_steps ADD COLUMN leaves TEXT NOT NULL DEFAULT '';
"""

# 0.5.0 (D-F-035, JP: « les idées et leurs retombées anticipées et leur mode d'implantation (outil, HW, etc.) »): what a proof of concept should
# bring, and what it is set up with; its people, its budget and its dates were already there
V4 = """
ALTER TABLE headframe_pilots ADD COLUMN benefits TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_pilots ADD COLUMN tooling TEXT NOT NULL DEFAULT '';
ALTER TABLE headframe_pilots ADD COLUMN hardware TEXT NOT NULL DEFAULT '';
"""

MIGRATIONS = [(1, V1), (2, V2), (3, V3), (4, V4)]

# parents before children: the order in which « Copier un Space » copies them
TABLES = ("headframe_settings", "headframe_processes", "headframe_waves", "headframe_steps", "headframe_activities",
          "headframe_tools", "headframe_activity_tools", "headframe_pilots", "headframe_criteria", "headframe_gains",
          "headframe_pulses", "headframe_risks", "headframe_fmea", "headframe_risk_tests", "headframe_options", "headframe_trainings")
