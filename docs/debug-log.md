# Debug log

| Symptom | Root cause | Fix |
|---|---|---|
| A question with the answer `""` was accepted | The check was `is None`, and `""` is not `None` | Check for blank text, with a test |
| A scoring question had two right answers | Two chillers tied for most work orders | Replaced it, and the script now fails on ties |
| Questions 14 and 15 had the same answer | The extra filter removed nothing | Changed the filter, and the script now checks it matters |
| Test drafts stayed in the database | `conn.transaction()` commits when it is the outermost transaction | The fixture opens a transaction first, so it becomes a savepoint |
| SQL found 45 but the answer was "Pivot" | A small model could not read a bare JSON result | Results in plain words, simpler prompt |
| The agent fails every manual question | It never picks `search_manuals` | **Open.** First improvement to make |
