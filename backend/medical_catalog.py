"""Local reference data for Indian OPD workflows.

The values are decision-support references, not patient-specific prescribing
instructions. Reporting laboratories and treating clinicians remain authoritative.
"""

import asyncio
from collections import OrderedDict
from difflib import SequenceMatcher
import json
import os
import threading
import time
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import catalog_data


_MEDICINE_GROUPS = [
    ("Analgesics / antipyretics", "650 mg", "As needed; confirm interval", "As advised by clinician", "Tablet", [
        ("Paracetamol", ["Dolo 650", "Calpol"], "Acetaminophen"),
        ("Ibuprofen", ["Brufen"], "NSAID"),
        ("Diclofenac", ["Voveran"], "NSAID"),
        ("Aceclofenac", ["Zerodol"], "NSAID"),
        ("Naproxen", ["Naprosyn"], "NSAID"),
        ("Mefenamic acid", ["Meftal"], "NSAID"),
        ("Etoricoxib", ["Nucoxia"], "COX-2 inhibitor"),
        ("Celecoxib", ["Celact"], "COX-2 inhibitor"),
        ("Nimesulide", ["Nimulid"], "NSAID"),
        ("Paracetamol + ibuprofen", ["Combiflam"], "Acetaminophen / NSAID"),
    ]),
    ("Antibiotics · penicillins", "As prescribed", "At clinician-directed intervals", "Course set by prescriber", "Tablet", [
        ("Amoxicillin", ["Mox", "Novamox"], "Penicillin"),
        ("Amoxicillin + clavulanic acid", ["Augmentin 625", "Clavam"], "Penicillin"),
        ("Ampicillin", ["Principen"], "Penicillin"),
        ("Cloxacillin", ["Orbenin"], "Penicillin"),
        ("Flucloxacillin", ["Floxapen"], "Penicillin"),
        ("Piperacillin + tazobactam", ["Piptaz"], "Penicillin"),
        ("Phenoxymethylpenicillin", ["Pen-V"], "Penicillin"),
    ]),
    ("Antibiotics · cephalosporins", "As prescribed", "At clinician-directed intervals", "Course set by prescriber", "Tablet", [
        ("Cephalexin", ["Phexin"], "Cephalosporin"),
        ("Cefadroxil", ["Cefadrox"], "Cephalosporin"),
        ("Cefixime", ["Taxim-O"], "Cephalosporin"),
        ("Cefpodoxime", ["Cepodem"], "Cephalosporin"),
        ("Cefuroxime", ["Ceftum"], "Cephalosporin"),
        ("Cefdinir", ["Cefdin"], "Cephalosporin"),
        ("Ceftriaxone", ["Monocef"], "Cephalosporin"),
        ("Cefotaxime", ["Taxim"], "Cephalosporin"),
        ("Cefoperazone + sulbactam", ["Magnex"], "Cephalosporin"),
        ("Cefepime", ["Maxipime"], "Cephalosporin"),
        ("Ceftazidime", ["Fortum"], "Cephalosporin"),
        ("Cefaclor", ["Distaclor"], "Cephalosporin"),
    ]),
    ("Antibiotics · macrolides / tetracyclines", "As prescribed", "At clinician-directed intervals", "Course set by prescriber", "Tablet", [
        ("Azithromycin", ["Azithral"], "Macrolide"),
        ("Clarithromycin", ["Claribid"], "Macrolide"),
        ("Erythromycin", ["Erythrocin"], "Macrolide"),
        ("Doxycycline", ["Doxicip"], "Tetracycline"),
        ("Tetracycline", ["Tetracyn"], "Tetracycline"),
        ("Minocycline", ["Minolox"], "Tetracycline"),
    ]),
    ("Antibiotics · other classes", "As prescribed", "At clinician-directed intervals", "Course set by prescriber", "Tablet", [
        ("Ciprofloxacin", ["Ciplox"], "Fluoroquinolone"),
        ("Levofloxacin", ["Levoflox"], "Fluoroquinolone"),
        ("Ofloxacin", ["Oflox"], "Fluoroquinolone"),
        ("Moxifloxacin", ["Moxicip"], "Fluoroquinolone"),
        ("Metronidazole", ["Flagyl"], "Nitroimidazole"),
        ("Tinidazole", ["Fasigyn"], "Nitroimidazole"),
        ("Cotrimoxazole", ["Septran"], "Sulfonamide"),
        ("Nitrofurantoin", ["Niftran"], "Nitrofuran"),
        ("Fosfomycin", ["Monuril"], "Phosphonic acid"),
        ("Linezolid", ["Linox"], "Oxazolidinone"),
        ("Clindamycin", ["Dalacin C"], "Lincosamide"),
        ("Amikacin", ["Amicin"], "Aminoglycoside"),
        ("Gentamicin", ["Garamycin"], "Aminoglycoside"),
        ("Meropenem", ["Meronem"], "Carbapenem"),
    ]),
    ("Antidiabetics", "As prescribed", "With meals or as prescribed", "Review with treating clinician", "Tablet", [
        ("Metformin", ["Glycomet"], "Biguanide"),
        ("Glimepiride", ["Amaryl"], "Sulfonylurea"),
        ("Gliclazide", ["Diamicron"], "Sulfonylurea"),
        ("Glipizide", ["Glynase"], "Sulfonylurea"),
        ("Sitagliptin", ["Januvia"], "DPP-4 inhibitor"),
        ("Vildagliptin", ["Galvus"], "DPP-4 inhibitor"),
        ("Teneligliptin", ["Tenepure"], "DPP-4 inhibitor"),
        ("Empagliflozin", ["Jardiance"], "SGLT2 inhibitor"),
        ("Dapagliflozin", ["Forxiga"], "SGLT2 inhibitor"),
        ("Canagliflozin", ["Invokana"], "SGLT2 inhibitor"),
        ("Pioglitazone", ["Pioz"], "Thiazolidinedione"),
        ("Acarbose", ["Glucobay"], "Alpha-glucosidase inhibitor"),
        ("Insulin regular", ["Actrapid"], "Insulin"),
        ("Insulin glargine", ["Lantus"], "Insulin"),
        ("Insulin aspart", ["NovoRapid"], "Insulin"),
    ]),
    ("Antihypertensives", "As prescribed", "At the clinician-directed time", "Long-term only under review", "Tablet", [
        ("Amlodipine", ["Amlong"], "Calcium-channel blocker"),
        ("Nifedipine", ["Nicardia"], "Calcium-channel blocker"),
        ("Diltiazem", ["Dilzem"], "Calcium-channel blocker"),
        ("Verapamil", ["Calaptin"], "Calcium-channel blocker"),
        ("Telmisartan", ["Telma 40"], "ARB"),
        ("Losartan", ["Repace"], "ARB"),
        ("Olmesartan", ["Olmezest"], "ARB"),
        ("Valsartan", ["Valzaar"], "ARB"),
        ("Enalapril", ["Envas"], "ACE inhibitor"),
        ("Ramipril", ["Cardace"], "ACE inhibitor"),
        ("Perindopril", ["Coversyl"], "ACE inhibitor"),
        ("Atenolol", ["Aten"], "Beta blocker"),
        ("Metoprolol", ["Betaloc"], "Beta blocker"),
        ("Carvedilol", ["Carca"], "Beta blocker"),
        ("Bisoprolol", ["Concor"], "Beta blocker"),
        ("Hydrochlorothiazide", ["Aquazide"], "Thiazide diuretic"),
        ("Chlorthalidone", ["Hygroton"], "Thiazide-like diuretic"),
        ("Indapamide", ["Natrilix"], "Thiazide-like diuretic"),
        ("Prazosin", ["Minipress"], "Alpha blocker"),
    ]),
    ("Cardiac / lipid-lowering", "As prescribed", "At clinician-directed intervals", "Long-term only under review", "Tablet", [
        ("Aspirin low dose", ["Ecosprin"], "Antiplatelet / salicylate"),
        ("Clopidogrel", ["Clopilet"], "Antiplatelet"),
        ("Atorvastatin", ["Atorva"], "Statin"),
        ("Rosuvastatin", ["Crestor"], "Statin"),
        ("Simvastatin", ["Simvotin"], "Statin"),
        ("Fenofibrate", ["Lipicard"], "Fibrate"),
        ("Isosorbide mononitrate", ["Monotrate"], "Nitrate"),
        ("Nitroglycerin", ["Angised"], "Nitrate"),
        ("Furosemide", ["Lasix"], "Loop diuretic"),
        ("Spironolactone", ["Aldactone"], "Potassium-sparing diuretic"),
        ("Digoxin", ["Lanoxin"], "Cardiac glycoside"),
        ("Amiodarone", ["Cordarone"], "Antiarrhythmic"),
        ("Ranolazine", ["Ranexa"], "Antianginal"),
    ]),
    ("Gastrointestinal", "As prescribed", "Before food unless directed otherwise", "Review with treating clinician", "Tablet", [
        ("Pantoprazole", ["Pan 40"], "Proton-pump inhibitor"),
        ("Omeprazole", ["Omez"], "Proton-pump inhibitor"),
        ("Esomeprazole", ["Nexpro"], "Proton-pump inhibitor"),
        ("Rabeprazole", ["Rablet"], "Proton-pump inhibitor"),
        ("Famotidine", ["Famocid"], "H2 blocker"),
        ("Domperidone", ["Domstal"], "Dopamine antagonist"),
        ("Ondansetron", ["Emeset"], "5-HT3 antagonist"),
        ("Lactulose", ["Looz"], "Osmotic laxative"),
        ("Polyethylene glycol", ["Pegclear"], "Osmotic laxative"),
        ("Loperamide", ["Eldoper"], "Antimotility"),
        ("Rifaximin", ["Rifagut"], "Rifamycin"),
        ("Sucralfate", ["Sucrafil"], "Mucosal protectant"),
        ("Dicyclomine", ["Cyclopam"], "Antispasmodic"),
    ]),
    ("Respiratory", "As prescribed", "Use device or route as directed", "Review with treating clinician", "Inhaler", [
        ("Salbutamol", ["Asthalin"], "Short-acting beta agonist"),
        ("Levosalbutamol", ["Levolin"], "Short-acting beta agonist"),
        ("Budesonide", ["Budecort"], "Inhaled corticosteroid"),
        ("Formoterol", ["Foracort"], "Long-acting beta agonist"),
        ("Budesonide + formoterol", ["Foracort"], "ICS / LABA"),
        ("Salmeterol + fluticasone", ["Seroflo"], "ICS / LABA"),
        ("Tiotropium", ["Tiova"], "Long-acting antimuscarinic"),
        ("Ipratropium", ["Ipravent"], "Short-acting antimuscarinic"),
        ("Montelukast", ["Montair"], "Leukotriene receptor antagonist"),
        ("Ambroxol", ["Mucolite"], "Mucolytic"),
        ("Acetylcysteine", ["Mucyst"], "Mucolytic"),
        ("Dextromethorphan", ["Benadryl DR"], "Antitussive"),
    ]),
    ("Antihistamines", "As prescribed", "At clinician-directed time", "Use as directed", "Tablet", [
        ("Cetirizine", ["Alerid"], "H1 antihistamine"),
        ("Levocetirizine", ["Xyzal"], "H1 antihistamine"),
        ("Fexofenadine", ["Allegra"], "H1 antihistamine"),
        ("Loratadine", ["Lorfast"], "H1 antihistamine"),
        ("Desloratadine", ["Deslor"], "H1 antihistamine"),
        ("Chlorpheniramine", ["Avil"], "H1 antihistamine"),
        ("Montelukast + levocetirizine", ["Montair LC"], "Leukotriene antagonist / H1 antihistamine"),
    ]),
    ("Thyroid", "As prescribed", "Take consistently as directed", "Long-term only under review", "Tablet", [
        ("Levothyroxine", ["Thyronorm"], "Thyroid hormone"),
        ("Carbimazole", ["Neo-Mercazole"], "Thionamide"),
        ("Propylthiouracil", ["PTU"], "Thionamide"),
    ]),
    ("Vitamins / supplements", "As prescribed", "As directed; verify interactions", "Review with treating clinician", "Tablet", [
        ("Calcium carbonate + vitamin D3", ["Shelcal"], "Mineral / vitamin"),
        ("Cholecalciferol", ["Uprise-D3"], "Vitamin D"),
        ("Mecobalamin", ["Nurokind"], "Vitamin B12"),
        ("Ferrous ascorbate + folic acid", ["Orofer F"], "Iron / folate"),
        ("Folic acid", ["Folvite"], "Vitamin B9"),
        ("Zinc sulfate", ["Zinconia"], "Mineral"),
        ("Thiamine", ["Becosules"], "Vitamin B1"),
        ("Pyridoxine", ["Vitamin B6"], "Vitamin B6"),
        ("Cyanocobalamin", ["Nervijen"], "Vitamin B12"),
        ("Ascorbic acid", ["Limcee"], "Vitamin C"),
    ]),
    ("Dermatology", "As prescribed", "Apply or take as directed", "Review with treating clinician", "Cream", [
        ("Clotrimazole", ["Candid"], "Azole antifungal"),
        ("Terbinafine", ["Sebifin"], "Allylamine antifungal"),
        ("Mupirocin", ["T-Bact"], "Topical antibiotic"),
        ("Hydrocortisone topical", ["Cort-S"], "Corticosteroid"),
        ("Calamine", ["Caladryl"], "Skin protectant"),
        ("Permethrin", ["Scaboma"], "Topical antiparasitic"),
        ("Adapalene", ["Adaferin"], "Retinoid"),
        ("Benzoyl peroxide", ["Persol"], "Topical antimicrobial"),
    ]),
    ("Pediatrics", "Age/weight-based; clinician to specify", "As prescribed", "As directed by pediatric clinician", "Syrup", [
        ("Paracetamol pediatric", ["Calpol"], "Acetaminophen"),
        ("Amoxicillin pediatric", ["Mox"], "Penicillin"),
        ("Zinc sulfate pediatric", ["Zinconia"], "Mineral"),
        ("ORS", ["Electral"], "Oral rehydration salts"),
        ("Vitamin D3 pediatric", ["Uprise-D3"], "Vitamin D"),
        ("Lactulose pediatric", ["Looz"], "Osmotic laxative"),
        ("Cetirizine pediatric", ["Alerid"], "H1 antihistamine"),
    ]),
    ("ENT / ophthalmic", "As prescribed", "Use as directed", "Review with treating clinician", "Drops", [
        ("Xylometazoline nasal", ["Otrivin"], "Imidazoline decongestant"),
        ("Fluticasone nasal", ["Flomist"], "Corticosteroid"),
        ("Ofloxacin ophthalmic", ["Oflox"], "Fluoroquinolone"),
        ("Moxifloxacin ophthalmic", ["Moxicip"], "Fluoroquinolone"),
        ("Carboxymethylcellulose eye drops", ["Refresh Tears"], "Ocular lubricant"),
        ("Ciprofloxacin ear drops", ["Ciplox"], "Fluoroquinolone"),
    ]),
    ("Gynecology", "As prescribed", "At clinician-directed intervals", "Course set by prescriber", "Tablet", [
        ("Medroxyprogesterone", ["Meprate"], "Progestin"),
        ("Dydrogesterone", ["Duphaston"], "Progestin"),
        ("Tranexamic acid", ["Pause"], "Antifibrinolytic"),
        ("Clotrimazole vaginal", ["Candid-V"], "Azole antifungal"),
        ("Ethinylestradiol + levonorgestrel", ["Mala-D"], "Combined hormonal contraceptive"),
        ("Miconazole vaginal", ["Mico"], "Azole antifungal"),
    ]),
    ("Psychiatry / neurology", "As prescribed", "At clinician-directed time", "Specialist review required", "Tablet", [
        ("Amitriptyline", ["Tryptomer"], "Tricyclic antidepressant"),
        ("Sertraline", ["Serta"], "SSRI"),
        ("Escitalopram", ["Nexito"], "SSRI"),
        ("Fluoxetine", ["Fludac"], "SSRI"),
        ("Clonazepam", ["Clonotril"], "Benzodiazepine"),
        ("Levetiracetam", ["Levera"], "Antiepileptic"),
        ("Sodium valproate", ["Encorate"], "Antiepileptic"),
        ("Carbamazepine", ["Mazetol"], "Antiepileptic"),
        ("Gabapentin", ["Gabapin"], "Gabapentinoid"),
        ("Pregabalin", ["Pregaba"], "Gabapentinoid"),
        ("Levodopa + carbidopa", ["Syndopa"], "Dopamine precursor"),
        ("Sumatriptan", ["Suminat"], "Triptan"),
    ]),
]

MEDICINES: List[Dict[str, Any]] = []
for _category, _dose, _timing, _duration, _form, _items in _MEDICINE_GROUPS:
    for _name, _brands, _drug_class in _items:
        MEDICINES.append({
            "name": _name,
            "brands": _brands,
            "category": _category,
            "drug_class": _drug_class,
            "default_dose": _dose,
            "default_timing": _timing,
            "default_duration": _duration,
            "form": _form,
        })

_medicine_index = {item["name"].casefold(): item for item in MEDICINES}
for _line in catalog_data.MEDICINE_ROWS.splitlines():
    _category, _drug_class, _name, _brands = _line.split("|", 3)
    _brand_names = [brand.strip() for brand in _brands.split(",") if brand.strip()]
    _key = _name.casefold()
    if _key in _medicine_index:
        _medicine_index[_key]["brands"] = list(dict.fromkeys(
            _medicine_index[_key]["brands"] + _brand_names
        ))
        continue
    _item = {
        "name": _name,
        "brands": _brand_names,
        "category": _category,
        "drug_class": _drug_class,
        "default_dose": "Clinician to specify; verify indication and patient factors",
        "default_timing": "Clinician to specify",
        "default_duration": "Clinician to specify",
        "form": "Check prescribed formulation",
    }
    MEDICINES.append(_item)
    _medicine_index[_key] = _item


def _parameter(name: str, unit: str, reference_range: str,
               low: Optional[float] = None, high: Optional[float] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "unit": unit,
        "reference_range": reference_range,
        "low": low,
        "high": high,
        "input_type": "numeric",
    }


def _panel(code: str, name: str, aliases: Iterable[str], category: str,
           parameters: List[Dict[str, Any]], fasting: bool = False) -> Dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "aliases": list(aliases),
        "category": category,
        "report_type": "panel",
        "fasting_required": fasting,
        "parameters": parameters,
    }


def _single(code: str, name: str, aliases: Iterable[str], category: str,
            param: Dict[str, Any], fasting: bool = False) -> Dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "aliases": list(aliases),
        "category": category,
        "report_type": "single_numeric",
        "fasting_required": fasting,
        "parameters": [param],
    }


def _qualitative(code: str, name: str, aliases: Iterable[str], category: str,
                 fields: Optional[List[str]] = None) -> Dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "aliases": list(aliases),
        "category": category,
        "report_type": "qualitative",
        "fasting_required": False,
        "parameters": [
            {"name": field, "unit": "", "reference_range": "Negative / not detected",
             "low": None, "high": None, "input_type": "qualitative",
             "options": ["Negative", "Positive", "Reactive", "Non-reactive"]}
            for field in (fields or ["Result"])
        ],
    }


def _imaging(code: str, name: str, aliases: Iterable[str], category: str) -> Dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "aliases": list(aliases),
        "category": category,
        "report_type": "imaging",
        "fasting_required": False,
        "parameters": [
            {"name": field, "unit": "", "reference_range": "",
             "low": None, "high": None, "input_type": "text"}
            for field in ("Findings", "Impression", "Recommendation")
        ],
    }


TESTS: List[Dict[str, Any]] = [
    _panel("CBC", "Complete Blood Count", ["hemogram", "full blood count"], "Hematology", [
        _parameter("Hemoglobin (Hb)", "g/dL", "M: 13.0–17.0 | F: 12.0–15.5", 12.0, 17.0),
        _parameter("Total WBC Count (TLC)", "/cumm", "4000–11000", 4000, 11000),
        _parameter("RBC Count", "million/µL", "4.0–5.5", 4.0, 5.5),
        _parameter("Platelet Count", "/cumm", "150000–450000", 150000, 450000),
        _parameter("Hematocrit / PCV", "%", "36–50", 36, 50),
        _parameter("MCV", "fL", "80–100", 80, 100),
        _parameter("Neutrophils", "%", "40–75", 40, 75),
        _parameter("Lymphocytes", "%", "20–40", 20, 40),
    ]),
    _panel("LFT", "Liver Function Test", ["liver panel", "hepatic function"], "Biochemistry", [
        _parameter("Total Bilirubin", "mg/dL", "0.2–1.2", 0.2, 1.2),
        _parameter("Direct Bilirubin", "mg/dL", "0.0–0.3", 0.0, 0.3),
        _parameter("SGOT / AST", "U/L", "10–40", 10, 40),
        _parameter("SGPT / ALT", "U/L", "7–45", 7, 45),
        _parameter("Alkaline Phosphatase / ALP", "U/L", "44–147", 44, 147),
        _parameter("Total Protein", "g/dL", "6.0–8.3", 6.0, 8.3),
        _parameter("Serum Albumin", "g/dL", "3.5–5.0", 3.5, 5.0),
    ]),
    _panel("KFT", "Kidney Function Test", ["RFT", "renal function", "renal panel"], "Biochemistry", [
        _parameter("Serum Creatinine", "mg/dL", "0.6–1.3", 0.6, 1.3),
        _parameter("Blood Urea", "mg/dL", "15–40", 15, 40),
        _parameter("Uric Acid", "mg/dL", "2.4–7.0", 2.4, 7.0),
        _parameter("eGFR", "mL/min/1.73m²", ">90", 90, None),
        _parameter("Sodium", "mEq/L", "135–145", 135, 145),
        _parameter("Potassium", "mEq/L", "3.5–5.0", 3.5, 5.0),
    ]),
    _panel("LIPID", "Lipid Profile", ["lipid panel", "cholesterol profile"], "Biochemistry", [
        _parameter("Total Cholesterol", "mg/dL", "<200", None, 200),
        _parameter("LDL Cholesterol", "mg/dL", "<100", None, 100),
        _parameter("HDL Cholesterol", "mg/dL", ">40", 40, None),
        _parameter("Triglycerides", "mg/dL", "<150", None, 150),
        _parameter("VLDL", "mg/dL", "5–40", 5, 40),
    ], fasting=True),
    _panel("TFT", "Thyroid Profile", ["thyroid function", "thyroid profile"], "Biochemistry", [
        _parameter("TSH", "mIU/L", "0.4–4.0", 0.4, 4.0),
        _parameter("Free T3", "pg/mL", "2.3–4.2", 2.3, 4.2),
        _parameter("Free T4", "ng/dL", "0.8–1.8", 0.8, 1.8),
    ]),
    _panel("FBS_PPBS", "Blood Sugar Panel", ["blood glucose", "FBS PPBS HbA1c"], "Biochemistry", [
        _parameter("Fasting Blood Sugar / FBS", "mg/dL", "70–100", 70, 100),
        _parameter("Post Prandial / PPBS", "mg/dL", "<140", None, 140),
        _parameter("HbA1c", "%", "<5.7", None, 5.7),
    ], fasting=True),
    _panel("COAG", "Coagulation Profile", ["coagulation panel", "PT INR aPTT"], "Hematology", [
        _parameter("PT", "sec", "11–13.5", 11, 13.5),
        _parameter("INR", "", "0.8–1.2", 0.8, 1.2),
        _parameter("aPTT", "sec", "25–35", 25, 35),
    ]),
    _panel("ELECTROLYTES", "Serum Electrolytes", ["electrolyte panel"], "Biochemistry", [
        _parameter("Sodium", "mEq/L", "135–145", 135, 145),
        _parameter("Potassium", "mEq/L", "3.5–5.0", 3.5, 5.0),
        _parameter("Chloride", "mEq/L", "98–107", 98, 107),
        _parameter("Bicarbonate", "mEq/L", "22–29", 22, 29),
    ]),
    _panel("URINE_RM", "Urine Routine and Microscopy", ["urine R/M", "urinalysis"], "Pathology", [
        {"name": "Colour / Appearance", "unit": "", "reference_range": "Lab interpretation", "low": None, "high": None, "input_type": "text"},
        {"name": "pH", "unit": "", "reference_range": "5.0–8.0", "low": 5.0, "high": 8.0, "input_type": "numeric"},
        {"name": "Specific Gravity", "unit": "", "reference_range": "1.005–1.030", "low": 1.005, "high": 1.030, "input_type": "numeric"},
        {"name": "Protein / Glucose", "unit": "", "reference_range": "Negative", "low": None, "high": None, "input_type": "qualitative", "options": ["Negative", "Trace", "1+", "2+", "3+"]},
        {"name": "Pus Cells", "unit": "/HPF", "reference_range": "0–5", "low": 0, "high": 5, "input_type": "numeric"},
        {"name": "RBC", "unit": "/HPF", "reference_range": "0–2", "low": 0, "high": 2, "input_type": "numeric"},
    ]),
    _panel("IRON", "Iron Studies", ["iron profile"], "Biochemistry", [
        _parameter("Serum Iron", "µg/dL", "60–170", 60, 170),
        _parameter("Ferritin", "ng/mL", "Lab-specific; interpret by age/sex", None, None),
        _parameter("TIBC", "µg/dL", "240–450", 240, 450),
    ]),
    _panel("ABG", "Arterial Blood Gas", ["blood gas"], "Critical Care", [
        _parameter("pH", "", "7.35–7.45", 7.35, 7.45),
        _parameter("pCO₂", "mmHg", "35–45", 35, 45),
        _parameter("pO₂", "mmHg", "80–100", 80, 100),
        _parameter("HCO₃", "mmol/L", "22–26", 22, 26),
    ]),
    _panel("CSF", "Cerebrospinal Fluid Analysis", ["CSF analysis"], "Pathology", [
        _parameter("Cell Count", "cells/µL", "0–5", 0, 5),
        _parameter("Protein", "mg/dL", "15–45", 15, 45),
        _parameter("Glucose", "mg/dL", "45–80", 45, 80),
    ]),
    _panel("SEMEN", "Semen Analysis", ["semen test"], "Pathology", [
        _parameter("Volume", "mL", "≥1.4", 1.4, None),
        _parameter("pH", "", "7.2–8.0", 7.2, 8.0),
        _parameter("Sperm Concentration", "million/mL", "≥16", 16, None),
        _parameter("Progressive Motility", "%", "≥30", 30, None),
    ]),
    _panel("PREG_PROFILE", "Antenatal Profile", ["antenatal tests", "pregnancy panel"], "Obstetrics", [
        _parameter("Hemoglobin", "g/dL", "Lab/trimester-specific", None, None),
        _parameter("Blood Group", "", "ABO / Rh typing", None, None),
        _parameter("TSH", "mIU/L", "Trimester-specific", None, None),
    ]),
    _qualitative("DENGUE", "Dengue NS1 / IgM / IgG", ["dengue test", "dengue profile"], "Serology", ["NS1 Antigen", "IgM Antibody", "IgG Antibody"]),
    _qualitative("WIDAL", "Typhoid / Widal Test", ["typhoid", "widal"], "Serology", ["O titre", "H titre"]),
    _qualitative("MALARIA", "Malaria Antigen / Smear", ["malaria test", "MP"], "Microbiology"),
    _qualitative("HBSAG", "Hepatitis B Surface Antigen", ["HBsAg", "hepatitis B"], "Serology"),
    _qualitative("HIV", "HIV 1 & 2 Screening", ["HIV test"], "Serology"),
    _qualitative("PREG_TEST", "Urine Pregnancy Test", ["UPT", "pregnancy test"], "Pathology"),
    _qualitative("HCV", "Hepatitis C Antibody", ["anti-HCV", "HCV"], "Serology"),
    _qualitative("URINE_CULTURE", "Urine Culture and Sensitivity", ["urine C/S"], "Microbiology", ["Growth", "Organism", "Sensitivity"]),
    _qualitative("BLOOD_CULTURE", "Blood Culture and Sensitivity", ["blood C/S"], "Microbiology", ["Growth", "Organism", "Sensitivity"]),
    _qualitative("STOOL_RM", "Stool Routine and Microscopy", ["stool R/M"], "Pathology", ["Macroscopy", "Microscopy", "Occult blood"]),
    _imaging("CXR", "Chest X-Ray PA", ["chest X-Ray", "CXR PA", "chest radiograph"], "Radiology"),
    _imaging("ECG", "ECG 12-Lead", ["electrocardiogram", "12 lead ECG"], "Cardiology"),
    _imaging("USG_ABD", "USG Whole Abdomen", ["ultrasound abdomen", "USG abdomen"], "Radiology"),
    _imaging("ECHO", "2D Echocardiogram", ["echo", "echocardiography"], "Cardiology"),
    _imaging("CT_BRAIN", "CT Scan Brain", ["CT head", "CT brain"], "Radiology"),
    _imaging("MRI_BRAIN", "MRI Brain", ["MRI head"], "Radiology"),
    _imaging("USG_PELVIS", "USG Pelvis", ["pelvic ultrasound"], "Radiology"),
    _imaging("MAMMOGRAPHY", "Mammography", ["mammogram"], "Radiology"),
    _imaging("BONE_DENSITY", "DEXA Bone Density", ["DEXA", "bone density"], "Radiology"),
]

_SINGLE_TESTS = [
    ("HBA1C", "HbA1c", ["glycated hemoglobin"], "Biochemistry", "%", "<5.7", None, 5.7, False),
    ("FBS", "Fasting Blood Sugar", ["FBS", "fasting glucose"], "Biochemistry", "mg/dL", "70–100", 70, 100, True),
    ("PPBS", "Post Prandial Blood Sugar", ["PPBS", "post meal glucose"], "Biochemistry", "mg/dL", "<140", None, 140, False),
    ("RBS", "Random Blood Sugar", ["RBS", "random glucose"], "Biochemistry", "mg/dL", "Lab-specific", None, None, False),
    ("CREATININE", "Serum Creatinine", ["creatinine"], "Biochemistry", "mg/dL", "0.6–1.3", 0.6, 1.3, False),
    ("UREA", "Blood Urea", ["urea"], "Biochemistry", "mg/dL", "15–40", 15, 40, False),
    ("URIC_ACID", "Uric Acid", ["serum uric acid"], "Biochemistry", "mg/dL", "2.4–7.0", 2.4, 7.0, False),
    ("TSH", "Thyroid Stimulating Hormone", ["TSH"], "Biochemistry", "mIU/L", "0.4–4.0", 0.4, 4.0, False),
    ("VIT_D", "Vitamin D 25-OH", ["25 hydroxy vitamin D"], "Biochemistry", "ng/mL", "30–100", 30, 100, False),
    ("VIT_B12", "Vitamin B12", ["cobalamin"], "Biochemistry", "pg/mL", "200–900", 200, 900, False),
    ("CRP", "C-Reactive Protein", ["CRP"], "Biochemistry", "mg/L", "<5; lab-specific", None, 5, False),
    ("HS_CRP", "High-Sensitivity CRP", ["hs-CRP"], "Biochemistry", "mg/L", "<1.0", None, 1.0, False),
    ("ESR", "Erythrocyte Sedimentation Rate", ["ESR"], "Hematology", "mm/hr", "0–20", 0, 20, False),
    ("PROCALCITONIN", "Procalcitonin", ["PCT"], "Biochemistry", "ng/mL", "Lab-specific", None, None, False),
    ("FERRITIN", "Serum Ferritin", ["ferritin"], "Biochemistry", "ng/mL", "Lab/age/sex-specific", None, None, False),
    ("SERUM_IRON", "Serum Iron", ["iron"], "Biochemistry", "µg/dL", "60–170", 60, 170, False),
    ("TROPONIN_I", "Troponin I", ["cardiac troponin I"], "Cardiology", "ng/mL", "Assay-specific", None, None, False),
    ("TROPONIN_T", "Troponin T", ["cardiac troponin T"], "Cardiology", "ng/L", "Assay-specific", None, None, False),
    ("BNP", "B-type Natriuretic Peptide", ["BNP"], "Cardiology", "pg/mL", "Assay-specific", None, None, False),
    ("D_DIMER", "D-Dimer", ["D dimer"], "Hematology", "µg/mL FEU", "Assay-specific", None, None, False),
    ("AMYLASE", "Serum Amylase", ["amylase"], "Biochemistry", "U/L", "30–110", 30, 110, False),
    ("LIPASE", "Serum Lipase", ["lipase"], "Biochemistry", "U/L", "13–60", 13, 60, False),
    ("BILIRUBIN", "Total Bilirubin", ["bilirubin"], "Biochemistry", "mg/dL", "0.2–1.2", 0.2, 1.2, False),
    ("AST", "SGOT / AST", ["aspartate aminotransferase"], "Biochemistry", "U/L", "10–40", 10, 40, False),
    ("ALT", "SGPT / ALT", ["alanine aminotransferase"], "Biochemistry", "U/L", "7–45", 7, 45, False),
    ("ALP", "Alkaline Phosphatase", ["ALP"], "Biochemistry", "U/L", "44–147", 44, 147, False),
    ("SODIUM", "Serum Sodium", ["Na"], "Biochemistry", "mEq/L", "135–145", 135, 145, False),
    ("POTASSIUM", "Serum Potassium", ["K"], "Biochemistry", "mEq/L", "3.5–5.0", 3.5, 5.0, False),
    ("CALCIUM", "Serum Calcium", ["calcium"], "Biochemistry", "mg/dL", "8.5–10.5", 8.5, 10.5, False),
    ("MAGNESIUM", "Serum Magnesium", ["magnesium"], "Biochemistry", "mg/dL", "1.7–2.2", 1.7, 2.2, False),
    ("PHOSPHATE", "Serum Phosphate", ["phosphorus"], "Biochemistry", "mg/dL", "2.5–4.5", 2.5, 4.5, False),
    ("HEMOGLOBIN", "Hemoglobin", ["Hb"], "Hematology", "g/dL", "M: 13.0–17.0 | F: 12.0–15.5", 12, 17, False),
    ("WBC", "Total WBC Count", ["TLC", "white blood cells"], "Hematology", "/cumm", "4000–11000", 4000, 11000, False),
    ("PLATELET", "Platelet Count", ["platelets"], "Hematology", "/cumm", "150000–450000", 150000, 450000, False),
    ("RETIC", "Reticulocyte Count", ["reticulocytes"], "Hematology", "%", "0.5–2.5", 0.5, 2.5, False),
    ("INR", "International Normalized Ratio", ["INR"], "Hematology", "", "0.8–1.2", 0.8, 1.2, False),
    ("PT", "Prothrombin Time", ["PT"], "Hematology", "sec", "11–13.5", 11, 13.5, False),
    ("APTT", "Activated Partial Thromboplastin Time", ["aPTT"], "Hematology", "sec", "25–35", 25, 35, False),
    ("PSA", "Prostate Specific Antigen", ["PSA"], "Biochemistry", "ng/mL", "Age/lab-specific", None, None, False),
    ("URINE_ALBUMIN", "Urine Albumin", ["microalbumin urine"], "Pathology", "mg/L", "Lab-specific", None, None, False),
    ("URINE_PROTEIN", "Urine Protein", ["proteinuria test"], "Pathology", "", "Negative", None, None, False),
    ("STOOL_OCCULT", "Stool Occult Blood", ["FOBT"], "Pathology", "", "Negative", None, None, False),
    ("BLOOD_GROUP", "ABO and Rh Blood Group", ["blood group"], "Hematology", "", "A/B/AB/O; Rh +/-", None, None, False),
    ("TOTAL_IGE", "Total IgE", ["immunoglobulin E"], "Immunology", "IU/mL", "Age/lab-specific", None, None, False),
    ("IGE", "Allergen-Specific IgE", ["specific IgE"], "Immunology", "kUA/L", "Assay-specific", None, None, False),
    ("RHEUMATOID", "Rheumatoid Factor", ["RF"], "Immunology", "IU/mL", "Assay-specific", None, None, False),
    ("ANA", "Antinuclear Antibody", ["ANA profile"], "Immunology", "", "Negative", None, None, False),
    ("ASO", "Anti-Streptolysin O", ["ASO titre"], "Immunology", "IU/mL", "Age/lab-specific", None, None, False),
    ("VDRL", "VDRL / RPR", ["syphilis screening"], "Serology", "", "Non-reactive", None, None, False),
    ("HBSAB", "Hepatitis B Surface Antibody", ["anti-HBs"], "Serology", "mIU/mL", "Assay-specific", None, None, False),
    ("COVID_RTPCR", "SARS-CoV-2 RT-PCR", ["COVID PCR"], "Microbiology", "", "Not detected", None, None, False),
    ("INFLUENZA", "Influenza A/B Antigen", ["flu test"], "Microbiology", "", "Not detected", None, None, False),
    ("STOOL_CULTURE", "Stool Culture", ["stool C/S"], "Microbiology", "", "No pathogen isolated", None, None, False),
]

for _code, _name, _aliases, _category, _unit, _range, _low, _high, _fasting in _SINGLE_TESTS:
    TESTS.append(_single(
        _code, _name, _aliases, _category,
        _parameter(_name, _unit, _range, _low, _high), _fasting,
    ))

_test_index = {item["code"].casefold(): item for item in TESTS}
_test_names = {item["name"].casefold(): item for item in TESTS}
for _line in catalog_data.TEST_ROWS.splitlines():
    _code, _name, _aliases, _category, _kind = _line.split("|", 4)
    _alias_names = [alias.strip() for alias in _aliases.split(",") if alias.strip()]
    _existing = _test_index.get(_code.casefold()) or _test_names.get(_name.casefold())
    if _existing:
        _existing["aliases"] = list(dict.fromkeys(
            _existing["aliases"] + _alias_names
        ))
        continue
    if _kind == "imaging":
        _item = _imaging(_code, _name, _alias_names, _category)
    elif _kind == "qualitative":
        _item = _qualitative(_code, _name, _alias_names, _category)
    elif _kind == "numeric":
        _item = _single(
            _code,
            _name,
            _alias_names,
            _category,
            _parameter(_name, "", "Assay / laboratory specific", None, None),
        )
    else:
        _item = _panel(
            _code,
            _name,
            _alias_names,
            _category,
            [{"name": "Result", "unit": "", "reference_range": "Laboratory specific",
              "low": None, "high": None, "input_type": "text"}],
        )
    TESTS.append(_item)
    _test_index[_code.casefold()] = _item
    _test_names[_name.casefold()] = _item

_test_parameter_updates = {
    "OGTT": [
        _parameter("Fasting glucose", "mg/dL", "Laboratory-specific", None, None),
        _parameter("1-hour glucose", "mg/dL", "Laboratory-specific", None, None),
        _parameter("2-hour glucose", "mg/dL", "Laboratory-specific", None, None),
    ],
    "URINE_A_C_RATIO": [
        _parameter("Urine albumin", "mg/L", "Laboratory-specific", None, None),
        _parameter("Urine creatinine", "mg/dL", "Laboratory-specific", None, None),
        _parameter("Albumin/creatinine ratio", "mg/g", "Laboratory-specific", None, None),
    ],
    "URINE_P_C_RATIO": [
        _parameter("Urine protein", "mg/dL", "Laboratory-specific", None, None),
        _parameter("Urine creatinine", "mg/dL", "Laboratory-specific", None, None),
        _parameter("Protein/creatinine ratio", "mg/g", "Laboratory-specific", None, None),
    ],
    "IMMUNOGLOBULIN_PANEL": [
        _parameter("IgG", "mg/dL", "Age/laboratory-specific", None, None),
        _parameter("IgA", "mg/dL", "Age/laboratory-specific", None, None),
        _parameter("IgM", "mg/dL", "Age/laboratory-specific", None, None),
    ],
    "TOXOPLASMA": [
        {"name": "Toxoplasma IgG", "unit": "", "reference_range": "Negative / positive",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
        {"name": "Toxoplasma IgM", "unit": "", "reference_range": "Negative / positive",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
    ],
    "RUBELLA": [
        {"name": "Rubella IgG", "unit": "IU/mL", "reference_range": "Assay-specific",
         "low": None, "high": None, "input_type": "numeric"},
        {"name": "Rubella IgM", "unit": "", "reference_range": "Negative / positive",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
    ],
    "CMV": [
        {"name": "CMV IgG", "unit": "AU/mL", "reference_range": "Assay-specific",
         "low": None, "high": None, "input_type": "numeric"},
        {"name": "CMV IgM", "unit": "", "reference_range": "Negative / positive",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
    ],
    "EBV": [
        {"name": "EBV VCA IgG", "unit": "", "reference_range": "Assay-specific",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
        {"name": "EBV VCA IgM", "unit": "", "reference_range": "Assay-specific",
         "low": None, "high": None, "input_type": "qualitative",
         "options": ["Negative", "Positive", "Equivocal"]},
    ],
    "HBA2": [
        _parameter("HbA", "%", "Laboratory-specific", None, None),
        _parameter("HbA2", "%", "Laboratory-specific", None, None),
        _parameter("HbF", "%", "Laboratory-specific", None, None),
    ],
    "URINE_ELECTROLYTES": [
        _parameter("Urine sodium", "mmol/L", "Laboratory-specific", None, None),
        _parameter("Urine potassium", "mmol/L", "Laboratory-specific", None, None),
        _parameter("Urine chloride", "mmol/L", "Laboratory-specific", None, None),
    ],
}
for _code, _parameters in _test_parameter_updates.items():
    if _code in _test_index:
        _test_index[_code]["parameters"] = _parameters


_DISEASE_ROWS = [
    ("A09", "Acute gastroenteritis", ["AGE", "stomach infection"], "Gastroenterology"),
    ("A09", "Acute diarrhoea", ["loose stools"], "Gastroenterology"),
    ("A08.4", "Viral gastroenteritis", ["stomach flu"], "Gastroenterology"),
    ("R50.9", "Viral fever", ["viral illness"], "General Medicine"),
    ("A90", "Dengue fever", ["dengue"], "General Medicine"),
    ("A01.0", "Enteric fever", ["typhoid", "typhoid fever"], "General Medicine"),
    ("B54", "Malaria", ["malarial fever"], "General Medicine"),
    ("J06.9", "Acute upper respiratory infection", ["URTI", "common cold"], "ENT"),
    ("J02.9", "Acute pharyngitis", ["sore throat"], "ENT"),
    ("J03.9", "Acute tonsillitis", ["tonsillitis"], "ENT"),
    ("J20.9", "Acute bronchitis", ["bronchitis"], "Pulmonology"),
    ("J18.9", "Community-acquired pneumonia", ["CAP", "pneumonia"], "Pulmonology"),
    ("J45.9", "Bronchial asthma", ["asthma"], "Pulmonology"),
    ("J44.9", "Chronic obstructive pulmonary disease", ["COPD"], "Pulmonology"),
    ("J30.9", "Allergic rhinitis", ["hay fever"], "ENT"),
    ("I10", "Essential hypertension", ["high blood pressure", "hypertension"], "Cardiology"),
    ("E11.9", "Type 2 diabetes mellitus", ["diabetes", "T2DM"], "General Medicine"),
    ("E10.9", "Type 1 diabetes mellitus", ["T1DM"], "General Medicine"),
    ("E03.9", "Hypothyroidism", ["underactive thyroid"], "General Medicine"),
    ("E05.9", "Hyperthyroidism", ["overactive thyroid"], "General Medicine"),
    ("K21.9", "Gastroesophageal reflux disease", ["GERD", "acid reflux"], "Gastroenterology"),
    ("K30", "Dyspepsia", ["indigestion", "acidity"], "Gastroenterology"),
    ("K29.7", "Gastritis", ["gastric irritation"], "Gastroenterology"),
    ("K59.0", "Constipation", ["hard stools"], "Gastroenterology"),
    ("D50.9", "Iron deficiency anemia", ["IDA", "low hemoglobin"], "General Medicine"),
    ("N39.0", "Urinary tract infection", ["UTI", "urine infection"], "General Medicine"),
    ("N30.0", "Acute cystitis", ["bladder infection"], "General Medicine"),
    ("G43.9", "Migraine", ["migraine headache"], "General Medicine"),
    ("G44.2", "Tension-type headache", ["tension headache"], "General Medicine"),
    ("B35.4", "Dermatophytosis of body", ["tinea corporis", "ringworm"], "Dermatology"),
    ("B35.3", "Dermatophytosis of foot", ["tinea pedis", "athlete's foot"], "Dermatology"),
    ("L30.9", "Eczema", ["dermatitis"], "Dermatology"),
    ("L20.9", "Atopic dermatitis", ["atopic eczema"], "Dermatology"),
    ("M17.9", "Osteoarthritis of knee", ["knee OA"], "Orthopedics"),
    ("M54.5", "Low back pain", ["lumbar pain", "backache"], "Orthopedics"),
    ("I25.1", "Coronary artery disease", ["CAD", "ischemic heart disease"], "Cardiology"),
    ("K76.0", "Fatty liver disease", ["NAFLD", "hepatic steatosis"], "Gastroenterology"),
    ("H10.9", "Conjunctivitis", ["red eye"], "Ophthalmology"),
    ("H52.7", "Refractive error", ["short sight", "long sight"], "Ophthalmology"),
    ("H66.9", "Otitis media", ["middle ear infection"], "ENT"),
    ("J01.9", "Acute sinusitis", ["sinus infection"], "ENT"),
    ("J04.0", "Acute laryngitis", ["voice box inflammation"], "ENT"),
    ("K04.7", "Dental abscess", ["tooth abscess"], "ENT"),
    ("L02.9", "Cutaneous abscess", ["skin abscess"], "Dermatology"),
    ("L03.9", "Cellulitis", ["skin infection"], "Dermatology"),
    ("L50.9", "Urticaria", ["hives"], "Dermatology"),
    ("L70.0", "Acne vulgaris", ["acne"], "Dermatology"),
    ("B02.9", "Herpes zoster", ["shingles"], "Dermatology"),
    ("B01.9", "Varicella", ["chickenpox"], "Dermatology"),
    ("B05.9", "Measles", ["rubeola"], "Pediatrics"),
    ("B06.9", "Rubella", ["German measles"], "Pediatrics"),
    ("A37.9", "Pertussis", ["whooping cough"], "Pediatrics"),
    ("J21.9", "Acute bronchiolitis", ["bronchiolitis"], "Pediatrics"),
    ("P07.3", "Prematurity", ["preterm birth"], "Pediatrics"),
    ("R62.0", "Delayed milestone", ["developmental delay"], "Pediatrics"),
    ("E66.9", "Obesity", ["overweight"], "General Medicine"),
    ("E78.5", "Dyslipidemia", ["high cholesterol", "hyperlipidemia"], "Cardiology"),
    ("E55.9", "Vitamin D deficiency", ["low vitamin D"], "General Medicine"),
    ("E53.8", "Vitamin B12 deficiency", ["low B12"], "General Medicine"),
    ("E61.1", "Iron deficiency", ["low iron"], "General Medicine"),
    ("R51.9", "Headache", ["head pain"], "General Medicine"),
    ("R42", "Dizziness", ["vertigo"], "ENT"),
    ("R10.9", "Abdominal pain", ["stomach pain"], "Gastroenterology"),
    ("R07.9", "Chest pain", ["chest discomfort"], "Cardiology"),
    ("R05.9", "Cough", ["persistent cough"], "Pulmonology"),
    ("R06.02", "Shortness of breath", ["dyspnea", "breathlessness"], "Pulmonology"),
    ("R53.83", "Fatigue", ["tiredness", "weakness"], "General Medicine"),
    ("R11.2", "Nausea and vomiting", ["vomiting"], "Gastroenterology"),
    ("M25.5", "Joint pain", ["arthralgia"], "Orthopedics"),
    ("M79.1", "Myalgia", ["muscle pain"], "General Medicine"),
    ("M54.2", "Neck pain", ["cervical pain"], "Orthopedics"),
    ("M25.561", "Knee pain", ["painful knee"], "Orthopedics"),
    ("S93.4", "Ankle sprain", ["twisted ankle"], "Orthopedics"),
    ("S52.5", "Wrist fracture", ["distal radius fracture"], "Orthopedics"),
    ("M81.0", "Age-related osteoporosis", ["osteoporosis"], "Orthopedics"),
    ("M10.9", "Gout", ["gouty arthritis"], "Orthopedics"),
    ("M06.9", "Rheumatoid arthritis", ["RA"], "Orthopedics"),
    ("N20.0", "Renal calculus", ["kidney stone"], "General Medicine"),
    ("N40.1", "Benign prostatic hyperplasia", ["BPH", "enlarged prostate"], "Urology"),
    ("N41.9", "Prostatitis", ["prostate inflammation"], "Urology"),
    ("N92.0", "Heavy menstrual bleeding", ["menorrhagia"], "Gynecology"),
    ("N94.6", "Dysmenorrhea", ["painful periods"], "Gynecology"),
    ("N76.0", "Vaginitis", ["vaginal infection"], "Gynecology"),
    ("O21.9", "Pregnancy-related nausea", ["morning sickness"], "Gynecology"),
    ("O80", "Uncomplicated delivery", ["normal delivery"], "Gynecology"),
    ("N91.2", "Amenorrhea", ["missed periods"], "Gynecology"),
    ("N95.1", "Menopausal symptoms", ["menopause"], "Gynecology"),
    ("F32.9", "Depressive episode", ["depression"], "General Medicine"),
    ("F41.1", "Generalized anxiety disorder", ["anxiety"], "General Medicine"),
    ("F51.0", "Insomnia", ["sleep difficulty"], "General Medicine"),
    ("G40.9", "Epilepsy", ["seizure disorder"], "Neurology"),
    ("G20", "Parkinson disease", ["Parkinson's"], "Neurology"),
    ("G62.9", "Peripheral neuropathy", ["nerve damage"], "Neurology"),
    ("G35", "Multiple sclerosis", ["MS"], "Neurology"),
    ("I50.9", "Heart failure", ["congestive heart failure", "CHF"], "Cardiology"),
    ("I48.91", "Atrial fibrillation", ["AF"], "Cardiology"),
    ("I63.9", "Cerebral infarction", ["ischemic stroke"], "Neurology"),
    ("I64", "Stroke, unspecified", ["CVA"], "Neurology"),
    ("D25.9", "Uterine leiomyoma", ["fibroid"], "Gynecology"),
    ("N80.9", "Endometriosis", ["endometriosis"], "Gynecology"),
    ("C50.9", "Breast malignancy", ["breast cancer"], "General Medicine"),
    ("D24.9", "Benign breast lump", ["fibroadenoma"], "General Medicine"),
    ("A16.9", "Pulmonary tuberculosis", ["TB", "tuberculosis"], "Pulmonology"),
    ("B18.1", "Chronic hepatitis B", ["hepatitis B"], "Gastroenterology"),
    ("B18.2", "Chronic hepatitis C", ["hepatitis C"], "Gastroenterology"),
    ("K80.2", "Gallstones", ["cholelithiasis"], "Gastroenterology"),
    ("K40.9", "Inguinal hernia", ["groin hernia"], "General Medicine"),
    ("K64.9", "Hemorrhoids", ["piles"], "General Medicine"),
    ("K50.9", "Crohn disease", ["Crohn's"], "Gastroenterology"),
    ("K58.9", "Irritable bowel syndrome", ["IBS"], "Gastroenterology"),
]

DISEASES = [
    {"icd10": code, "name": name, "aliases": aliases, "default_department": department}
    for code, name, aliases, department in _DISEASE_ROWS
]
_disease_index = {
    (item["icd10"].casefold(), item["name"].casefold()): item
    for item in DISEASES
}
for _line in catalog_data.DISEASE_ROWS.splitlines():
    _code, _name, _aliases, _department = _line.split("|", 3)
    _alias_names = [alias.strip() for alias in _aliases.split(",") if alias.strip()]
    _key = (_code.casefold(), _name.casefold())
    if _key in _disease_index:
        _disease_index[_key]["aliases"] = list(dict.fromkeys(
            _disease_index[_key]["aliases"] + _alias_names
        ))
        continue
    _item = {
        "icd10": _code,
        "name": _name,
        "aliases": _alias_names,
        "default_department": _department,
    }
    DISEASES.append(_item)
    _disease_index[_key] = _item


_EXTERNAL_TIMEOUT_SECONDS = 1.5
_EXTERNAL_CACHE_TTL_SECONDS = 300
_EXTERNAL_FAILURE_TTL_SECONDS = 8
_EXTERNAL_CACHE_MAX_ENTRIES = 256
_external_cache: "OrderedDict[tuple, tuple]" = OrderedDict()
_external_cache_lock = threading.RLock()


def _search_values(item: Dict[str, Any], kind: str) -> List[str]:
    if kind == "medicine":
        return [item["name"], *item["brands"], item["category"], item["drug_class"]]
    if kind == "disease":
        return [
            item["name"],
            item["icd10"],
            item["default_department"],
            *item["aliases"],
        ]
    return [item["name"], item["code"], item["category"], *item["aliases"]]


def suggest(kind: str, query: str, limit: int = 10) -> List[Dict[str, Any]]:
    catalogs = {"medicine": MEDICINES, "test": TESTS, "disease": DISEASES}
    if kind not in catalogs:
        raise ValueError("type must be medicine, test, or disease")
    needle = " ".join(query.casefold().split())
    if not needle:
        return []
    ranked = []
    for position, item in enumerate(catalogs[kind]):
        values = _search_values(item, kind)
        normalized = [" ".join(value.casefold().split()) for value in values]
        if needle in normalized:
            rank = 0
        elif any(value.startswith(needle) for value in normalized):
            rank = 1
        elif any(needle in value for value in normalized):
            rank = 2
        else:
            score = max(SequenceMatcher(None, needle, value).ratio() for value in normalized)
            if score < 0.66:
                continue
            rank = 3
        ranked.append((rank, position, item))
    ranked.sort(key=lambda result: (result[0], result[1]))
    return [dict(item) for _, _, item in ranked[:max(1, min(limit, 20))]]


def find_test(name_or_code: str) -> Optional[Dict[str, Any]]:
    needle = " ".join(name_or_code.casefold().split())
    if not needle:
        return None
    for test in TESTS:
        values = [test["code"], test["name"], *test["aliases"]]
        if needle in (" ".join(value.casefold().split()) for value in values):
            return dict(test)
    suggested = suggest("test", name_or_code, 1)
    return suggested[0] if suggested else None


def get_test_template(name_or_code: str) -> Dict[str, Any]:
    matched = find_test(name_or_code)
    if matched:
        return matched
    cleaned = " ".join(name_or_code.strip().split())[:120]
    return {
        "code": cleaned.upper().replace(" ", "_"),
        "name": cleaned or "Custom test",
        "aliases": [],
        "category": "Custom",
        "report_type": "panel",
        "fasting_required": False,
        "parameters": [],
        "custom": True,
    }


def compute_flag(value: Any, reference: Optional[Dict[str, Any]] = None) -> str:
    """Return a simple bounds flag; lab-specific ranges still take precedence."""
    if value is None or str(value).strip() == "":
        return "info"
    text = str(value).strip().casefold()
    if text in {"positive", "reactive", "detected", "present", "abnormal"}:
        return "abnormal"
    if text in {"negative", "non-reactive", "not detected", "absent", "normal"}:
        return "info"
    if not reference:
        return "info"
    try:
        numeric = float(text.replace(",", ""))
    except ValueError:
        return "info"
    low, high = reference.get("low"), reference.get("high")
    if low is not None and numeric < float(low):
        return "low"
    if high is not None and numeric > float(high):
        return "high"
    return "normal"


def parameter_definition(test_name: str, parameter_name: str) -> Optional[Dict[str, Any]]:
    template = find_test(test_name)
    if not template:
        return None
    normalized = parameter_name.casefold().strip()
    for parameter in template["parameters"]:
        if parameter["name"].casefold().strip() == normalized:
            return dict(parameter)
    return None


def _external_cache_get(key: tuple) -> Optional[List[Dict[str, Any]]]:
    now = time.monotonic()
    with _external_cache_lock:
        cached = _external_cache.get(key)
        if not cached:
            return None
        expires_at, records = cached
        if expires_at <= now:
            del _external_cache[key]
            return None
        _external_cache.move_to_end(key)
        return [dict(record) for record in records]


def _external_cache_put(
    key: tuple,
    records: List[Dict[str, Any]],
    ttl_seconds: int = _EXTERNAL_CACHE_TTL_SECONDS,
) -> None:
    with _external_cache_lock:
        _external_cache[key] = (
            time.monotonic() + ttl_seconds,
            [dict(record) for record in records],
        )
        _external_cache.move_to_end(key)
        while len(_external_cache) > _EXTERNAL_CACHE_MAX_ENTRIES:
            _external_cache.popitem(last=False)


def _fetch_nlm(kind: str, query: str, limit: int) -> List[Dict[str, Any]]:
    if kind == "medicine":
        base_url = "https://clinicaltables.nlm.nih.gov/api/rxterms/v3/search"
        parameters = {
            "terms": query,
            "ef": "STRENGTHS_AND_FORMS",
            "maxList": str(limit),
        }
    elif kind == "disease":
        base_url = "https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search"
        parameters = {
            "sf": "code,name",
            "terms": query,
            "maxList": str(limit),
        }
    elif kind == "test":
        base_url = "https://clinicaltables.nlm.nih.gov/api/loinc_items/v3/search"
        parameters = {
            "df": "text,LOINC_NUM",
            "terms": query,
            "maxList": str(limit),
        }
    else:
        return []

    url = "{}?{}".format(base_url, urlencode(parameters))
    request = Request(url, headers={"User-Agent": "SwasthyaSetu/1.0"})
    with urlopen(request, timeout=1.25) as response:
        payload = json.loads(response.read(1024 * 1024).decode("utf-8"))
    if not isinstance(payload, list) or len(payload) < 2:
        return []

    raw_rows = (
        payload[3]
        if len(payload) > 3 and isinstance(payload[3], list)
        else payload[1]
    )
    if not isinstance(raw_rows, list):
        return []
    records: List[Dict[str, Any]] = []
    if kind == "medicine":
        extra_fields = payload[2] if len(payload) > 2 and isinstance(payload[2], dict) else {}
        strengths = extra_fields.get("STRENGTHS_AND_FORMS", [])
        for index, row in enumerate(raw_rows):
            name = row if isinstance(row, str) else row[0] if isinstance(row, list) and row else ""
            if not isinstance(name, str) or not name.strip():
                continue
            row_strengths = strengths[index] if index < len(strengths) else []
            if isinstance(row_strengths, str):
                row_strengths = [row_strengths]
            records.append({
                "name": name.strip(),
                "brands": [],
                "category": "NIH NLM RxTerms",
                "drug_class": "",
                "default_dose": "",
                "default_timing": "",
                "default_duration": "",
                "form": "",
                "strengths_and_forms": row_strengths if isinstance(row_strengths, list) else [],
            })
    else:
        for row in raw_rows:
            if not isinstance(row, list):
                continue
            if kind == "disease":
                code = str(row[0]).strip() if row else ""
                name = str(row[1]).strip() if len(row) > 1 else ""
                if code and name:
                    records.append({
                        "icd10": code,
                        "name": name,
                        "aliases": [],
                        "default_department": "",
                    })
            else:
                name = str(row[0]).strip() if row else ""
                code = str(row[1]).strip() if len(row) > 1 else ""
                if name:
                    records.append({
                        "code": code or name,
                        "name": name,
                        "aliases": [],
                        "category": "LOINC",
                        "report_type": "panel",
                        "fasting_required": False,
                        "parameters": [],
                    })
    return records[:limit]


def _external_disabled() -> bool:
    return os.getenv("DISABLE_EXTERNAL_CATALOG", "").strip().casefold() in {
        "1", "true", "yes", "on",
    }


_DEPARTMENT_CATALOG_BOOSTS = {
    "pulmonary medicine": (
        "hrct thorax", "sputum afb", "abg", "chest x-ray", "spirometry",
        "azithromycin", "amoxicillin + clavulanic acid", "amoxicillin-clavulanate",
        "salbutamol", "budesonide", "montelukast",
    ),
    "pulmonology": (
        "hrct thorax", "sputum afb", "abg", "chest x-ray", "spirometry",
        "azithromycin", "amoxicillin + clavulanic acid", "salbutamol", "budesonide",
    ),
    "cardiology": (
        "ecg", "troponin i", "2d echo", "nt-probnp", "lipid profile",
        "atorvastatin", "aspirin", "clopidogrel", "metoprolol", "ramipril",
    ),
    "endocrinology & metabolism": (
        "hba1c", "fasting blood sugar", "post prandial blood sugar", "tsh",
        "metformin", "glimepiride", "empagliflozin", "insulin glargine", "levothyroxine",
    ),
    "neurology": (
        "ct brain", "mri brain", "eeg", "nerve conduction",
        "levetiracetam", "aspirin", "clopidogrel", "atorvastatin",
    ),
    "nephrology": (
        "serum creatinine", "egfr", "urine routine", "urine albumin", "electrolytes",
        "furosemide", "telmisartan", "sodium bicarbonate",
    ),
    "gastroenterology": (
        "liver function test", "lft", "ultrasound abdomen", "upper gi endoscopy",
        "pantoprazole", "ursodeoxycholic acid", "rifaximin",
    ),
    "gynecology & obstetrics": (
        "cbc", "urine routine", "usg obstetrics", "ogtt", "thyroid",
        "ferrous sulfate", "folic acid", "calcium", "labetalol",
    ),
    "pediatrics": (
        "cbc", "crp", "chest x-ray", "blood culture",
        "paracetamol", "amoxicillin", "azithromycin", "ors", "zinc",
    ),
}


def _boost_for_department(
    records: List[Dict[str, Any]], department: Optional[str]
) -> List[Dict[str, Any]]:
    if not department or not records:
        return records
    boost_terms = _DEPARTMENT_CATALOG_BOOSTS.get(department.casefold().strip())
    if not boost_terms:
        return records

    def _priority(record: Dict[str, Any]) -> int:
        haystack = " ".join(
            [
                str(record.get("name") or ""),
                str(record.get("code") or ""),
                " ".join(str(alias) for alias in (record.get("aliases") or [])),
            ]
        ).casefold()
        for idx, term in enumerate(boost_terms):
            if term in haystack:
                return idx
        return len(boost_terms)

    return [
        item
        for _, item in sorted(
            enumerate(records),
            key=lambda pair: (_priority(pair[1]), pair[0]),
        )
    ]


async def suggest_with_fallback(
    kind: str,
    query: str,
    limit: int = 12,
    department: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return local Indian matches first, then bounded and cached NLM results."""
    bounded_limit = max(1, min(int(limit), 12))
    fetch_limit = max(bounded_limit, 24) if department else bounded_limit
    local_records = _boost_for_department(
        [
            {**record, "source": "local"}
            for record in suggest(kind, query, limit=fetch_limit)
        ],
        department,
    )[:bounded_limit]
    if (
        len(local_records) >= bounded_limit
        or len(query.strip()) < 2
        or _external_disabled()
    ):
        return local_records[:bounded_limit]

    normalized_query = " ".join(query.casefold().split())
    cache_key = (kind, normalized_query)
    external_records = _external_cache_get(cache_key)
    if external_records is None:
        try:
            external_records = await asyncio.wait_for(
                asyncio.to_thread(_fetch_nlm, kind, query.strip(), bounded_limit),
                timeout=_EXTERNAL_TIMEOUT_SECONDS,
            )
        except (asyncio.TimeoutError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
            external_records = []
            _external_cache_put(
                cache_key,
                external_records,
                _EXTERNAL_FAILURE_TTL_SECONDS,
            )
        else:
            _external_cache_put(cache_key, external_records)

    merged = list(local_records)
    seen = set()
    for record in local_records:
        code = record.get("code") or record.get("icd10") or ""
        identity = (str(code).casefold(), str(record.get("name", "")).casefold())
        seen.add(identity)
        seen.add(("", identity[1]))
    for record in external_records:
        code = record.get("code") or record.get("icd10") or ""
        name = str(record.get("name", "")).strip()
        identity = (str(code).casefold(), name.casefold())
        if not name or identity in seen or ("", name.casefold()) in seen:
            continue
        merged.append({**record, "source": "nlm"})
        seen.add(identity)
        seen.add(("", name.casefold()))
        if len(merged) >= bounded_limit:
            break
    return merged[:bounded_limit]


def clear_external_cache() -> None:
    """Clear the process-local cache; used by isolated tests."""
    with _external_cache_lock:
        _external_cache.clear()

