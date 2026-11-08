# DeepTutor Calendar Attribution

`app/services/learner/calendar_recurrence.py` is ported from
HKUDS/DeepTutor `deeptutor/services/calendar/recurrence.py`, commit
`f7aed0744c36c5afef16a4261c31ebee1208cac2`, Apache-2.0.
The original license is reproduced in LICENSE; no root NOTICE was present.

TheDocAI restricts public recurrence to daily/weekly/monthly, limits request
ranges/capacity, and uses its own authenticated PostgreSQL records and row
versioning. DeepTutor's SQLite store, account context, cron, transports and
teaching models are not imported. Only supported calendar/board interactions
are exposed; recurrence rules alone do not establish scheduled background jobs.
