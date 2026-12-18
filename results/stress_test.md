# Checker stress test

Each row edits one medication on the hand-written reference sheets. For errors, the score is how often the check flags the fact; for correct rewordings, how often it accepts it.

| Edit | Cases | Current check | Naive check (words anywhere) |
|---|---:|---:|---:|
| Medication line removed | 27 | 100% | 100% |
| Schedule changed to "as needed" | 23 | 100% | 48% |
| Dose doubled | 27 | 100% | 96% |
| Doses swapped between two medicines | 27 | 93% | 4% |
| Correct rewording (should pass) | 26 | 69% | 73% |

## Cases the current check gets wrong

- reword / dn02: Insulin glargine 14 units at bedtime (missing: bedtime)
- reword / dn03: Acetaminophen 1000 mg every 8 hours, max 3 g/day (missing: 8 hours)
- reword / dn03: Oxycodone 5 mg every 6 hours as needed for severe pain (missing: 5 mg)
- reword / dn05: Apixaban 5 mg twice daily (missing: 5 mg)
- swap_dose / dn07: Rivaroxaban 15 mg twice daily with food for 21 days (passed)
- reword / dn07: Rivaroxaban 15 mg twice daily with food for 21 days (changed: dose 20 mg)
- swap_dose / dn07: Then rivaroxaban 20 mg once daily with evening meal (passed)
- reword / dn07: Then rivaroxaban 20 mg once daily with evening meal (missing: 20 mg)
- reword / dn09: Oxycodone 5 mg every 4 hours as needed (missing: 5 mg)
- reword / dn10: Atorvastatin 80 mg at bedtime (missing: bedtime)
