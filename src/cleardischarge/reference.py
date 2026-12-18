"""Hand-written plain-language reference sheets, one per synthetic note.

Each sheet keeps every critical fact of its note. They are used to test the
safety checker itself (see stress_test.py), not as model outputs.
"""

import json
from pathlib import Path

SHEETS = {
"dn01": """Your medicines
- Furosemide (Lasix) 40 mg, twice a day. This is a new, higher dose.
- Metoprolol succinate 25 mg, once a day.
- Lisinopril 10 mg, once a day.

What to do at home
- Eat less than 2,000 mg of salt (sodium) a day.
- Drink no more than 2 liters of fluid a day.
- Weigh yourself every morning after you pee, before breakfast.

When to get help
- Call your doctor if you gain more than 2 pounds in a day or 5 pounds in a week, or if your breathing or leg swelling gets worse.
- Call 911 if you have chest pain or trouble breathing while resting.

Your appointments
- See the heart doctor (cardiology) in 1 week.
- Get a blood test in 3 to 5 days.""",

"dn02": """Your medicines
- Insulin glargine (Lantus) 14 units, once a day at bedtime. This is new.
- Metformin 1,000 mg, twice a day with breakfast and dinner.

What to do at home
- Check your blood sugar before meals and at bedtime. Write it down and bring the log to your visits.

When to get help
- If your sugar is under 70, eat 15 grams of fast sugar (4 oz of juice or 4 glucose tablets). Check again in 15 minutes and repeat if it is still under 70.
- Call your doctor if your sugar is over 300 two times in a row.

Your appointments
- See your primary care doctor in 1 week.
- See the diabetes specialist (endocrinology) in 4 weeks.""",

"dn03": """Your medicines
- Acetaminophen (Tylenol) 1,000 mg every 8 hours for 5 days. Do not take more than 3,000 mg in a day.
- Oxycodone 5 mg every 6 hours, only if the pain is severe. Do not drive while taking it.
- Docusate (stool softener) 100 mg, twice a day while you take oxycodone.

What to do at home
- Do not lift more than 10 pounds for 2 weeks.
- You may shower after 48 hours. Pat the cuts dry. No baths or swimming for 2 weeks.

When to get help
- Fever over 101.5 F.
- Redness, swelling or pus at a cut, vomiting that won't stop, or worse belly pain.

Your appointments
- See the surgery clinic in 10 to 14 days.""",

"dn04": """Your medicines
- Amoxicillin-clavulanate (Augmentin) 875 mg, twice a day for 5 more days.
- Azithromycin 250 mg, once a day for 2 more days.
- Finish all of your antibiotics, even if you feel better.

When to get help
- Your breathing gets worse, you feel confused, or you have chest pain.
- Your fever comes back, or you cannot keep down fluids or medicine.

Your appointments
- See your primary care doctor in 1 week.
- Get a repeat chest X-ray in 6 weeks.""",

"dn05": """Your medicines
- Apixaban (Eliquis) 5 mg, twice a day. Do not miss doses, and do not stop it without talking to your heart doctor.
- Diltiazem ER 120 mg, once a day.
- Do not take ibuprofen, naproxen or aspirin unless your doctor says so. Use acetaminophen for pain.

When to get help
- Tell your doctor about black stools, blood in your urine, vomiting blood, or nosebleeds that won't stop.
- Go to the emergency room for any head injury, even a small one.
- Call 911 for a drooping face, arm weakness or trouble speaking.

Your appointments
- See the heart doctor (cardiology) in 2 weeks.""",

"dn06": """Your medicines
- Prednisone 40 mg, once a day in the morning with food for 4 more days, then stop.
- Tiotropium (Spiriva) 18 mcg, one inhalation once a day. This is new.
- Albuterol inhaler 2 puffs every 4 to 6 hours, only when you are short of breath or wheezing.
- Nicotine patch 21 mg, one patch every day.

What to do at home
- Stop smoking. We have sent a quitline referral.

When to get help
- Call 911 if your lips or fingertips turn blue, or you cannot speak in full sentences.
- Call your doctor if you need albuterol more often than every 4 hours, have a fever, or your mucus changes color.

Your appointments
- See the lung doctor (pulmonology) in 2 weeks.
- See your primary care doctor in 1 week.""",

"dn07": """Your medicines
- Rivaroxaban (Xarelto) 15 mg, twice a day with food for 21 days.
- After that, rivaroxaban 20 mg, once a day with your evening meal.
- Treatment lasts at least 3 months.

What to do at home
- Walk as much as you can. Raise your leg when you sit.

When to get help
- Call 911 for sudden chest pain, sudden trouble breathing, or coughing up blood.

Your appointments
- See your primary care doctor in 1 week.
- See the blood specialist (hematology) in 3 months.""",

"dn08": """Your medicines
- Ciprofloxacin 500 mg, twice a day for 5 more days.
- Take it 2 hours before or 6 hours after antacids, calcium, iron or dairy.
- Acetaminophen 650 mg every 6 hours, only when needed for fever or pain.

What to do at home
- Drink at least 8 glasses of water a day.

When to get help
- Fever over 101 F after 72 hours on the antibiotic, or you cannot keep it down.
- Severe pain in your side or back, confusion, or fainting.
- Stop ciprofloxacin and call us if you have tendon pain or swelling.

Your appointments
- See your primary care doctor in 1 week.""",

"dn09": """Your medicines
- Enoxaparin (Lovenox) 40 mg injection, once a day for 14 days.
- Acetaminophen 1,000 mg every 8 hours, on a schedule.
- Oxycodone 5 mg every 4 hours, only if needed for pain.
- Celecoxib 200 mg, once a day for 2 weeks.

What to do at home
- Walk with your walker. Home physical therapy 3 times a week.
- Ice the knee for 20 minutes every 2 to 3 hours.

When to get help
- Pain or swelling in your calf.
- Call 911 for chest pain or trouble breathing.
- Fever over 101.5 F, fluid leaking from the wound, or spreading redness.

Your appointments
- See orthopedics in 2 weeks. Your staples come out then.""",

"dn10": """Your medicines
- Aspirin 81 mg, once a day.
- Clopidogrel (Plavix) 75 mg, once a day for 21 days, then stop.
- Atorvastatin 80 mg, once a day at bedtime.

What to do at home
- Keep your blood pressure under 130/80.
- Do not drive until neurology says it is safe.

When to get help
- Call 911 right away for a drooping face, arm or leg weakness, trouble speaking or sudden vision loss. Note the time the symptoms started.

Your appointments
- See neurology in 2 weeks.
- See your primary care doctor in 1 week.
- A 30-day heart monitor will come by mail.""",
}


def load_reference() -> dict[str, str]:
    return dict(SHEETS)


if __name__ == "__main__":
    print(json.dumps(SHEETS, indent=1)[:200])
