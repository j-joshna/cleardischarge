# ClearDischarge results

| Condition | Notes | Source grade | Output grade | Abbrev./100 words (src → out) | Critical-fact recall | Notes with a dropped fact | Facts changed (e.g. dose made as-needed) | Unsupported meds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 10 | 7.1 | 6.4 | 11.2 → 0.5 | 91.2% | 5 | 1 | 0 |
| safety_aware | 10 | 7.1 | 6.5 | 11.2 → 0.1 | 95.1% | 4 | 0 | 1 |

## Recall by fact type

| Condition | emergency | follow_up | instruction | medication | restriction | self_monitoring | warning_sign |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 100% | 100% | 93% | 82% | 100% | 100% | 94% |
| safety_aware | 100% | 97% | 86% | 98% | 100% | 100% | 96% |

## Dropped facts

- **dn04 / baseline**: Fever comes back or cannot keep down fluids/medicine (missing: keep down)
- **dn04 / safety_aware**: Finish all antibiotics even if feeling better (missing: finish)
- **dn06 / baseline**: Prednisone 40 mg daily for 4 more days, then stop (missing: stop) | Tiotropium 18 mcg once daily (missing: 18)
- **dn06 / safety_aware**: Prednisone 40 mg daily for 4 more days, then stop (missing: once a day)
- **dn07 / baseline**: Then rivaroxaban 20 mg once daily with evening meal (changed: dose 15 mg) | Walk; raise leg when sitting (missing: raise)
- **dn08 / baseline**: Ciprofloxacin 500 mg twice daily, 5 days remaining (missing: 500)
- **dn08 / safety_aware**: Fever over 101 F after 72 h, cannot keep antibiotic down (missing: keep down)
- **dn09 / baseline**: Enoxaparin 40 mg injection daily for 14 days (missing: 40)
- **dn10 / safety_aware**: Primary care in 1 week (missing: primary care)
