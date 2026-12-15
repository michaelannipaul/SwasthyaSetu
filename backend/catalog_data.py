"""Supplemental India-focused medicine, diagnostic, and diagnosis references.

All medicine dosing is intentionally left to the treating clinician. Test
references are templates, not laboratory-specific result interpretations.
"""

MEDICINE_ROWS = """
Diabetology|DPP-4 inhibitor|Linagliptin|Trajenta
Diabetology|GLP-1 receptor agonist|Semaglutide|Rybelsus,Ozempic
Diabetology|GIP/GLP-1 receptor agonist|Tirzepatide|Mounjaro
Diabetology|SGLT2 inhibitor|Dapagliflozin|Forxiga,Oxra
Diabetology|SGLT2 inhibitor|Empagliflozin|Jardiance
Diabetology|DPP-4 inhibitor|Teneligliptin|Tenlimac
Diabetology|Biguanide|Metformin extended release|Glycomet SR
Diabetology|Sulfonylurea / biguanide combination|Glimepiride + metformin|Glycomet-GP,Amaryl M
Diabetology|Insulin analogue|Insulin glargine|Lantus,Basalog
Diabetology|Insulin analogue|Insulin lispro|Humalog
Diabetology|Insulin analogue|Insulin detemir|Levemir
Diabetology|Insulin analogue|Insulin degludec|Tresiba
Diabetology|Insulin analogue|Insulin aspart|NovoRapid
Diabetology|SGLT2 inhibitor|Ertugliflozin|Steglatro
Diabetology|SGLT2 inhibitor|Ipragliflozin|Suglat
Diabetology|SGLT2 inhibitor|Remogliflozin|Remo
Diabetology|DPP-4 inhibitor|Alogliptin|Nesina
Diabetology|DPP-4 inhibitor|Saxagliptin|Onglyza
Diabetology|DPP-4 inhibitor|Vildagliptin + metformin|Galvus Met
Diabetology|DPP-4 inhibitor|Linagliptin + metformin|Trajenta Duo
Diabetology|DPP-4 inhibitor|Sitagliptin + metformin|Janumet
Diabetology|DPP-4 inhibitor|Teneligliptin + metformin|Tenlimac M
Diabetology|Sulfonylurea / biguanide combination|Glimepiride + metformin SR|Glycomet-GP Forte
Diabetology|Biguanide|Metformin delayed release|Obimet
Diabetology|Thiazolidinedione|Lobeglitazone|Duvie
Diabetology|GLP-1 receptor agonist|Liraglutide|Victoza,Saxenda
Diabetology|GLP-1 receptor agonist|Dulaglutide|Trulicity
Diabetology|Alpha-glucosidase inhibitor|Voglibose|Volix
Diabetology|Alpha-glucosidase inhibitor|Miglitol|Glyset
Diabetology|Meglitinide|Repaglinide|Prandin
Diabetology|Meglitinide|Nateglinide|Starlix
Diabetology|Insulin secretagogue|Repaglinide + metformin|Prandimet
Diabetology|Insulin sensitizer|Pioglitazone + metformin|Pioz MF
Diabetology|Insulin sensitizer|Pioglitazone + glimepiride|Pioz G
Diabetology|Insulin sensitizer|Pioglitazone + alogliptin|Oseni
Diabetology|Insulin sensitizer|Pioglitazone + teneligliptin|Pioz T
Diabetology|SGLT2 inhibitor combination|Dapagliflozin + metformin|Xigduo
Diabetology|SGLT2 inhibitor combination|Empagliflozin + metformin|Synjardy
Diabetology|SGLT2 inhibitor combination|Dapagliflozin + sitagliptin|Qtern
Diabetology|SGLT2 inhibitor combination|Empagliflozin + linagliptin|Glyxambi
Diabetology|SGLT2 inhibitor combination|Dapagliflozin + saxagliptin|Qtern
Cardiology|ARNI|Sacubitril + valsartan|Vymada,Azmarda
Cardiology|Factor Xa inhibitor|Apixaban|Eliquis,Apigat
Cardiology|Factor Xa inhibitor|Rivaroxaban|Xarelto
Cardiology|Direct thrombin inhibitor|Dabigatran|Pradaxa
Cardiology|P2Y12 inhibitor|Ticagrelor|Brilinta
Cardiology|P2Y12 inhibitor|Prasugrel|Effient
Cardiology|Statin|Rosuvastatin|Rosuvas,Crestor
Cardiology|Statin / antiplatelet combination|Rosuvastatin + aspirin|Rosuvas CV
Cardiology|Statin / antiplatelet combination|Atorvastatin + clopidogrel|Clopilet A
Cardiology|ARB / calcium-channel blocker combination|Telmisartan + amlodipine|Telma AM
Cardiology|ARB / thiazide combination|Telmisartan + hydrochlorothiazide|Telma H
Cardiology|ARB|Azilsartan|Azilva
Cardiology|ARB|Azilsartan + chlorthalidone|Edarbyclor
Cardiology|Beta blocker|Nebivolol|Nebicard
Cardiology|Beta blocker|Metoprolol succinate|Metolar XR
Cardiology|Loop diuretic|Torsemide|Dytor
Cardiology|Mineralocorticoid antagonist|Eplerenone|Inspra
Cardiology|SA node inhibitor|Ivabradine|Ivabrad
Cardiology|Antianginal|Ranolazine|Ranexa
Cardiology|Calcium-channel blocker|Cilnidipine|Cilacar
Cardiology|Calcium-channel blocker|Lercanidipine|Lercadip
Cardiology|Calcium-channel blocker|Benidipine|Benitowa
Cardiology|ARB|Telmisartan + chlorthalidone|Telma CT
Cardiology|ARB / calcium-channel blocker combination|Olmesartan + amlodipine|Olmezest AM
Cardiology|ARB / calcium-channel blocker combination|Losartan + amlodipine|Losar A
Cardiology|ARB / thiazide combination|Olmesartan + hydrochlorothiazide|Olmezest H
Cardiology|ARB / thiazide combination|Losartan + hydrochlorothiazide|Losar H
Cardiology|ACE inhibitor / calcium-channel blocker combination|Ramipril + amlodipine|Cardace AM
Cardiology|Beta blocker|Carvedilol|Cardivas
Cardiology|Beta blocker|Labetalol|Labet
Cardiology|Antiarrhythmic|Dronedarone|Multaq
Cardiology|Antiarrhythmic|Flecainide|Tambocor
Cardiology|Antiarrhythmic|Propafenone|Rythmol
Cardiology|Antiplatelet|Cilostazol|Pletaal
Cardiology|Antiplatelet|Ticagrelor + aspirin|Brilinta Duo
Cardiology|Lipid lowering|Ezetimibe|Ezedoc
Cardiology|Lipid lowering|Ezetimibe + rosuvastatin|Rosuvas EZ
Cardiology|Lipid lowering|Ezetimibe + atorvastatin|Aztor EZ
Cardiology|PCSK9 inhibitor|Evolocumab|Repatha
Cardiology|PCSK9 inhibitor|Alirocumab|Praluent
Cardiology|Anticoagulant|Edoxaban|Lixiana
Cardiology|Anticoagulant|Fondaparinux|Arixtra
Cardiology|Anticoagulant|Enoxaparin|Clexane
Cardiology|Nitrate|Isosorbide dinitrate|Isordil
Cardiology|Vasodilator|Nicorandil|Nikoran
Cardiology|Antihypertensive|Methyldopa|Aldomet
Cardiology|Antihypertensive|Moxonidine|Moxovas
Cardiology|Antihypertensive|Aliskiren|Rasilez
Gastroenterology|Potassium-competitive acid blocker|Vonoprazan|Vonoz,Vono
Gastroenterology|Proton-pump inhibitor combination|Rabeprazole + domperidone|Rablet D,Cyra D
Gastroenterology|Proton-pump inhibitor combination|Pantoprazole + domperidone|Pan-D
Gastroenterology|Proton-pump inhibitor|Dexlansoprazole|Dexilant
Gastroenterology|Antibiotic / gut selective|Rifaximin|Rifagut
Gastroenterology|Bile acid|Ursodeoxycholic acid|Udiliv
Gastroenterology|PPAR agonist|Saroglitazar|Lipaglyn
Gastroenterology|Prokinetic|Prucalopride|Resolor
Gastroenterology|Antidiarrheal|Racecadotril|Redotil
Gastroenterology|Probiotic|Saccharomyces boulardii|Econorm
Gastroenterology|5-HT3 antagonist|Ramosetron|Ramoset
Gastroenterology|Antispasmodic|Mebeverine|Mebaspa
Gastroenterology|Mucosal protectant|Rebamipide|Rebagen
Gastroenterology|Bile acid sequestrant|Colesevelam|Welchol
Gastroenterology|Proton-pump inhibitor|Lansoprazole|Lanzol
Gastroenterology|Proton-pump inhibitor|Ilaprazole|Ilapro
Gastroenterology|Prokinetic|Mosapride|Mosid
Gastroenterology|Prokinetic|Itopride|Ganaton
Gastroenterology|Antiemetic|Aprepitant|Emend
Gastroenterology|Antiemetic|Palonosetron|Palzen
Gastroenterology|Antispasmodic|Otilonium bromide|Otilon
Gastroenterology|Antispasmodic|Pinaverium bromide|Dicetel
Gastroenterology|Laxative|Linaclotide|Constella
Gastroenterology|Laxative|Lubiprostone|Amitiza
Gastroenterology|Pancreatic enzyme|Pancreatin|Creon
Gastroenterology|Pancreatic enzyme|Pancrelipase|Pancrease
Gastroenterology|Hepatology|Ornithine aspartate|Hepamerz
Gastroenterology|Hepatology|L-Ornithine L-aspartate|Hepamerz
Gastroenterology|Hepatology|Entecavir|Baraclude
Gastroenterology|Hepatology|Tenofovir alafenamide|Tafnat
Gastroenterology|Hepatology|Tenofovir disoproxil|Tavin
Gastroenterology|Hepatology|Sofosbuvir|Sovaldi
Gastroenterology|Hepatology|Sofosbuvir + velpatasvir|Velpanat
Gastroenterology|Hepatology|Glecaprevir + pibrentasvir|Maviret
Gastroenterology|Hepatology|Lactitol|Lactifiber
Gastroenterology|Antacid|Magaldrate + simethicone|Mucaine
Gastroenterology|Antacid|Aluminium hydroxide + magnesium hydroxide|Digene
Gastroenterology|Antacid|Sodium alginate + bicarbonate|Gaviscon
Gastroenterology|Bile acid|Obeticholic acid|Ocaliva
Gastroenterology|Antifibrotic|Pirfenidone|Pirfenex
Gastroenterology|Antifibrotic|Nintedanib|Nindanib
Respiratory / Allergy|Antihistamine|Bilastine|Bilasure,Bilagra
Respiratory / Allergy|Antihistamine / leukotriene combination|Bilastine + montelukast|Bilasure M
Respiratory / Allergy|Antihistamine|Rupatadine|Rupall
Respiratory / Allergy|Antihistamine / leukotriene combination|Levocetirizine + montelukast|Montair LC
Respiratory / Allergy|ICS / LABA|Budesonide + formoterol|Foracort
Respiratory / Allergy|ICS / LABA|Fluticasone + salmeterol|Seroflo
Respiratory / Allergy|LAMA|Tiotropium|Tiova
Respiratory / Allergy|LAMA / LABA|Glycopyrrolate + indacaterol|Ultibro
Respiratory / Allergy|Methylxanthine|Acebrophylline|Ab Phylline
Respiratory / Allergy|Methylxanthine|Doxofylline|Doxolin
Respiratory / Allergy|Mucolytic|N-acetylcysteine|Mucinac
Respiratory / Allergy|Nasal corticosteroid|Fluticasone furoate|Avamys
Respiratory / Allergy|Nasal corticosteroid|Mometasone nasal|Nasonex
Respiratory / Allergy|ICS / LABA|Fluticasone furoate + vilanterol|Relvar
Respiratory / Allergy|ICS / LABA|Beclometasone + formoterol|Fostair
Respiratory / Allergy|LAMA / LABA|Tiotropium + olodaterol|Spiolto
Respiratory / Allergy|LAMA / LABA|Umeclidinium + vilanterol|Anoro
Respiratory / Allergy|PDE4 inhibitor|Roflumilast|Daxas
Respiratory / Allergy|Biologic|Omalizumab|Omalirel
Respiratory / Allergy|Biologic|Mepolizumab|Nucala
Respiratory / Allergy|Biologic|Dupilumab|Dupixent
Respiratory / Allergy|Antihistamine|Azelastine|Azelast
Respiratory / Allergy|Antihistamine / nasal corticosteroid|Azelastine + fluticasone|Dymista
Respiratory / Allergy|Antitussive|Levodropropizine|Levotuss
Respiratory / Allergy|Mucolytic|Bromhexine|Bisolvon
Respiratory / Allergy|Mucolytic|Carbocisteine|Mucodyne
Respiratory / Allergy|Bronchodilator|Bambuterol|Bambudil
Respiratory / Allergy|Bronchodilator|Indacaterol|Onbrez
Respiratory / Allergy|Bronchodilator|Olodaterol|Striverdi
Respiratory / Allergy|Antiallergic|Ketotifen|Zaditen
Respiratory / Allergy|Antiallergic|Chlorpheniramine + phenylephrine|Sinarest
Antimicrobial|Penicillin antibiotic|Faropenem|Farobact
Antimicrobial|Nitrofuran antibiotic|Nitrofurantoin|Furadantin
Antimicrobial|Phosphonic acid antibiotic|Fosfomycin|Fosirol
Antimicrobial|Antiviral|Oseltamivir|Fluvir
Antimicrobial|Antiviral|Acyclovir|Zovirax
Antimicrobial|Antiviral|Valacyclovir|Valcivir
Antimicrobial|Antiviral|Favipiravir|Fabiflu
Antimicrobial|Antifungal|Fluconazole|Forcan
Antimicrobial|Antifungal|Itraconazole|Canditral
Antimicrobial|Antifungal|Voriconazole|Vorizol
Antimicrobial|Antifungal|Luliconazole|Lulifin
Antimicrobial|Antifungal|Sertaconazole|Onabet
Antimicrobial|Antifungal|Posaconazole|Posatral
Antimicrobial|Antifungal|Caspofungin|Cancidas
Antimicrobial|Antifungal|Micafungin|Mycamine
Antimicrobial|Antibiotic|Cefoperazone + sulbactam|Magnex
Antimicrobial|Antibiotic|Cefepime + tazobactam|Cefepime TZ
Antimicrobial|Antibiotic|Ceftazidime + avibactam|Zavicefta
Antimicrobial|Antibiotic|Ceftolozane + tazobactam|Zerbaxa
Antimicrobial|Antibiotic|Cefixime + ofloxacin|Taxim-O
Antimicrobial|Antibiotic|Cefpodoxime + clavulanate|Cepodem CV
Antimicrobial|Antibiotic|Cefuroxime + clavulanate|Ceftum CV
Antimicrobial|Antibiotic|Amoxicillin + clavulanate|Moxikind-CV
Antimicrobial|Antibiotic|Amoxicillin + clavulanate|Augmentin 625
Antimicrobial|Antibiotic|Piperacillin + tazobactam|Tazact
Antimicrobial|Antibiotic|Meropenem + sulbactam|Meronem SB
Antimicrobial|Antibiotic|Ceftriaxone + sulbactam|Monocef SB
Antimicrobial|Antibiotic|Ceftriaxone + tazobactam|Ceftraz
Antimicrobial|Antibiotic|Cefoperazone + sulbactam|Sulperazone
Antimicrobial|Antibiotic|Cefpodoxime proxetil|Cepodem
Antimicrobial|Antibiotic|Cefuroxime axetil|Ceftum
Antimicrobial|Antibiotic|Cefixime|Taxim-O
Antimicrobial|Antibiotic|Ceftriaxone|Monocef
Antimicrobial|Antibiotic|Ceftazidime|Fortum
Antimicrobial|Antibiotic|Cefotaxime|Taxim
Antimicrobial|Antibiotic|Cefdinir|Cefdin
Antimicrobial|Antibiotic|Cefaclor|Distaclor
Antimicrobial|Antibiotic|Cefuroxime + axetil|Ceftum
Antimicrobial|Antibiotic|Cefprozil|Cefzil
Antimicrobial|Antibiotic|Ceftibuten|Cedax
Antimicrobial|Antibiotic|Cefditoren pivoxil|Spectracef
Antimicrobial|Antibiotic|Ceftaroline fosamil|Teflaro
Antimicrobial|Antibiotic|Ceftazidime + avibactam|AviCaz
Antimicrobial|Antibiotic|Cefepime|Maxipime
Antimicrobial|Antibiotic|Cefpodoxime + ofloxacin|Cepodem OF
Antimicrobial|Antibiotic|Cefixime + clavulanate|Taxim CV
Antimicrobial|Antibiotic|Cefixime + azithromycin|Zifi AZ
Antimicrobial|Antibiotic|Azithromycin|Azithral
Antimicrobial|Antibiotic|Clarithromycin|Claribid
Antimicrobial|Antibiotic|Roxithromycin|Roxid
Antimicrobial|Antibiotic|Doxycycline|Doxicip
Antimicrobial|Antibiotic|Minocycline|Minolox
Antimicrobial|Antibiotic|Tigecycline|Tygacil
Antimicrobial|Antibiotic|Omadacycline|Nuzyra
Antimicrobial|Antibiotic|Delafloxacin|Baxdela
Antimicrobial|Antibiotic|Moxifloxacin|Moxicip
Antimicrobial|Antibiotic|Levofloxacin|Levoflox
Antimicrobial|Antibiotic|Norfloxacin|Norflox
Antimicrobial|Antibiotic|Ciprofloxacin + tinidazole|Ciplox-TZ
Antimicrobial|Antibiotic|Ofloxacin + ornidazole|O2
Antimicrobial|Antibiotic|Linezolid|Linox
Antimicrobial|Antibiotic|Tedizolid|Sivextro
Antimicrobial|Antibiotic|Daptomycin|Cubicin
Antimicrobial|Antibiotic|Vancomycin|Vancocin
Antimicrobial|Antibiotic|Teicoplanin|Targocid
Antimicrobial|Antibiotic|Colistin|Colomycin
Antimicrobial|Antibiotic|Polymyxin B|Poly B
Antimicrobial|Antibiotic|Fosfomycin trometamol|Fosirol
Antimicrobial|Antibiotic|Furazolidone|Furoxone
Antimicrobial|Antibiotic|Rifampicin|R-Cin
Antimicrobial|Antibiotic|Rifabutin|Mycobutin
Antimicrobial|Antibiotic|Isoniazid|Isokin
Antimicrobial|Antibiotic|Pyrazinamide|Pyzina
Antimicrobial|Antibiotic|Ethambutol|Combutol
Antimicrobial|Antibiotic|Bedaquiline|Sirturo
Antimicrobial|Antibiotic|Delamanid|Deltyba
Antimicrobial|Antibiotic|Clofazimine|Lamprene
Antimicrobial|Antibiotic|Amikacin liposome inhalation|Arikayce
Antimicrobial|Antiprotozoal|Artesunate|Falcigo
Antimicrobial|Antiprotozoal|Artemether + lumefantrine|Coartem
Antimicrobial|Antiprotozoal|Dihydroartemisinin + piperaquine|Duo-Cotecxin
Antimicrobial|Antiprotozoal|Atovaquone + proguanil|Malarone
Antimicrobial|Antiviral|Nirmatrelvir + ritonavir|Paxlovid
Antimicrobial|Antiviral|Remdesivir|Veklury
Antimicrobial|Antiviral|Tenofovir disoproxil + emtricitabine|Truvada
Antimicrobial|Antiviral|Dolutegravir|Tivicay
Antimicrobial|Antiviral|Bictegravir + emtricitabine + tenofovir alafenamide|Biktarvy
Antimicrobial|Antiviral|Lamivudine|Lamivir
Antimicrobial|Antiviral|Efavirenz|Evir
Antimicrobial|Antiviral|Nevirapine|Nevimune
Antimicrobial|Antiviral|Ritonavir|Ritomune
Antimicrobial|Antiviral|Entecavir|Baraclude
Antimicrobial|Antifungal|Terbinafine|Sebifin
Antimicrobial|Antifungal|Amphotericin B|Fungizone
Antimicrobial|Antifungal|Nystatin|Nystop
Antimicrobial|Antifungal|Griseofulvin|Grisovin
Antimicrobial|Antifungal|Efinaconazole|Jublia
Antimicrobial|Antifungal|Ciclopirox|Cipla
Antimicrobial|Antifungal|Naftifine|Naftin
Pain / Rheumatology|NSAID / enzyme combination|Aceclofenac + paracetamol + serratiopeptidase|Zerodol-SP
Pain / Rheumatology|NSAID combination|Aceclofenac + paracetamol|Zerodol-P
Pain / Rheumatology|NSAID|Ketorolac|Ketorol
Pain / Rheumatology|Opioid combination|Tramadol + paracetamol|Ultracet
Pain / Rheumatology|Muscle relaxant|Thiocolchicoside|Myoril
Pain / Rheumatology|Neuropathic analgesic combination|Pregabalin + methylcobalamin|Pregalin-M
Pain / Rheumatology|Neuropathic analgesic|Duloxetine|Duzela
Pain / Rheumatology|Triptan|Rizatriptan|Rizact
Pain / Rheumatology|Migraine prophylaxis|Flunarizine|Sibelium
Pain / Rheumatology|Antiepileptic|Topiramate|Topamac
Pain / Rheumatology|Antiepileptic|Brivaracetam|Briviact
Pain / Rheumatology|Antiepileptic|Lacosamide|Lacosam
Pain / Rheumatology|Antiepileptic|Lamotrigine|Lamitor
Pain / Rheumatology|Antiepileptic|Oxcarbazepine|Oxetol
Pain / Rheumatology|Antiepileptic|Levetiracetam extended release|Levera XR
Pain / Rheumatology|Antidepressant|Desvenlafaxine|D-Veniz
Pain / Rheumatology|Antidepressant|Venlafaxine|Veniz
Pain / Rheumatology|Antidepressant|Mirtazapine|Mirnite
Pain / Rheumatology|Antidepressant|Vortioxetine|Brintellix
Pain / Rheumatology|Antidepressant|Agomelatine|Melitor
Pain / Rheumatology|Antipsychotic|Quetiapine|Qutipin
Pain / Rheumatology|Antipsychotic|Aripiprazole|Arip
Pain / Rheumatology|Antipsychotic|Olanzapine|Olan
Pain / Rheumatology|Antipsychotic|Risperidone|Risperdal
Pain / Rheumatology|Antipsychotic|Lurasidone|Luramax
Pain / Rheumatology|Sedative|Zolpidem|Zolfresh
Pain / Rheumatology|Sleep aid|Melatonin|Meloset
Pain / Rheumatology|Cognitive enhancer|Donepezil|Donep
Pain / Rheumatology|Dopamine replacement|Levodopa + carbidopa|Syndopa
Pain / Rheumatology|Urate lowering|Febuxostat|Febutaz
Pain / Rheumatology|Urate lowering|Allopurinol|Zyloric
Pain / Rheumatology|DMARD|Methotrexate|Folitrax
Pain / Rheumatology|DMARD|Hydroxychloroquine|HCQS
Pain / Rheumatology|JAK inhibitor|Tofacitinib|Tofaxen
Pain / Rheumatology|Corticosteroid|Deflazacort|Defza
Pain / Rheumatology|Corticosteroid|Methylprednisolone|Medrol
Pain / Rheumatology|DMARD|Leflunomide|Lefno
Pain / Rheumatology|DMARD|Sulfasalazine|Saaz
Pain / Rheumatology|Biologic DMARD|Adalimumab|Humira
Pain / Rheumatology|Biologic DMARD|Etanercept|Etacept
Pain / Rheumatology|Biologic DMARD|Rituximab|Reditux
Pain / Rheumatology|Biologic DMARD|Tocilizumab|Actemra
Pain / Rheumatology|Biologic DMARD|Secukinumab|Cosentyx
Pain / Rheumatology|Biologic DMARD|Ustekinumab|Stelara
Pain / Rheumatology|Osteoporosis|Denosumab|Prolia
Pain / Rheumatology|Osteoporosis|Teriparatide|Forteo
Pain / Rheumatology|Osteoporosis|Raloxifene|Ralista
Pain / Rheumatology|Osteoporosis|Risedronate|Actonel
Pain / Rheumatology|Osteoporosis|Ibandronate|Boniva
Pain / Rheumatology|Osteoporosis|Zoledronic acid|Zoldria
Pain / Rheumatology|Neuropathic analgesic|Amitriptyline + pregabalin|Pregaba-A
Pain / Rheumatology|Neuropathic analgesic|Gabapentin + methylcobalamin|Gabapin-M
Pain / Rheumatology|Neuropathic analgesic|Pregabalin + nortriptyline|Pregaba NT
Pain / Rheumatology|Muscle relaxant|Baclofen|Lioresal
Pain / Rheumatology|Muscle relaxant|Tizanidine|Sirdalud
Pain / Rheumatology|Muscle relaxant|Cyclobenzaprine|Flexeril
Pain / Rheumatology|NSAID|Meloxicam|Melonex
Pain / Rheumatology|NSAID|Piroxicam|Pirox
Pain / Rheumatology|NSAID|Etoricoxib + thiocolchicoside|Nucoxia MR
Pain / Rheumatology|Analgesic|Tapentadol|Tapal
Pain / Rheumatology|Analgesic|Buprenorphine|Buprenex
Dermatology / Ophthalmology / ENT|Topical antibiotic|Fusidic acid|Fucidin
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Clobetasol|Tenovate
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Mometasone|Elocon
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Fluticasone propionate topical|Cutivate
Dermatology / Ophthalmology / ENT|Topical calcineurin inhibitor|Tacrolimus ointment|Tacroz
Dermatology / Ophthalmology / ENT|Topical retinoid combination|Adapalene + benzoyl peroxide|Epiduo
Dermatology / Ophthalmology / ENT|Topical antibiotic|Clindamycin gel|Clindac
Dermatology / Ophthalmology / ENT|Retinoid|Isotretinoin|Sotret
Dermatology / Ophthalmology / ENT|Antifungal shampoo|Ketoconazole shampoo|Nizral
Dermatology / Ophthalmology / ENT|Moisturizer|Urea + ceramide moisturizer|Moisturex
Dermatology / Ophthalmology / ENT|Topical antifungal|Luliconazole|Lulifin
Dermatology / Ophthalmology / ENT|Topical antifungal|Sertaconazole|Onabet
Dermatology / Ophthalmology / ENT|Topical antifungal|Eberconazole|Ebernet
Dermatology / Ophthalmology / ENT|Topical antifungal|Amorolfine|Loceryl
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Beclometasone topical|Betnovate
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Fluocinolone acetonide|Synalar
Dermatology / Ophthalmology / ENT|Topical corticosteroid|Desonide|Desowen
Dermatology / Ophthalmology / ENT|Topical immunomodulator|Pimecrolimus|Elidel
Dermatology / Ophthalmology / ENT|Acne treatment|Azelaic acid|Aziderm
Dermatology / Ophthalmology / ENT|Acne treatment|Tretinoin|A-Ret
Dermatology / Ophthalmology / ENT|Acne treatment|Clindamycin + nicotinamide|Clindac A
Dermatology / Ophthalmology / ENT|Scabicide|Permethrin|Scaboma
Dermatology / Ophthalmology / ENT|Scabicide|Ivermectin topical|Soolantra
Dermatology / Ophthalmology / ENT|Antihistamine|Hydroxyzine|Atarax
Dermatology / Ophthalmology / ENT|Antihistamine|Bilastine|Bilasure
Dermatology / Ophthalmology / ENT|Depigmenting agent|Hydroquinone|Melalite
Dermatology / Ophthalmology / ENT|Depigmenting combination|Kojic acid + glycolic acid|Kojivit
Dermatology / Ophthalmology / ENT|Antipsoriatic|Calcipotriol|Dovonex
Dermatology / Ophthalmology / ENT|Antipsoriatic|Calcipotriol + betamethasone|Daivobet
Dermatology / Ophthalmology / ENT|Antifungal|Ciclopirox olamine|Cipla
Dermatology / Ophthalmology / ENT|Ophthalmic antibiotic|Moxifloxacin eye drops|Moxigram
Dermatology / Ophthalmology / ENT|Ocular lubricant|Carboxymethylcellulose|Refresh Tears
Dermatology / Ophthalmology / ENT|Ophthalmic antihistamine|Olopatadine eye drops|Olopat
Dermatology / Ophthalmology / ENT|Ophthalmic antibiotic / steroid|Ofloxacin + dexamethasone ear drops|Otidex
Dermatology / Ophthalmology / ENT|Ophthalmic antibiotic|Gatifloxacin eye drops|Zymar
Dermatology / Ophthalmology / ENT|Ophthalmic antibiotic|Besifloxacin eye drops|Besivance
Dermatology / Ophthalmology / ENT|Ophthalmic anti-inflammatory|Nepafenac eye drops|Nevanac
Dermatology / Ophthalmology / ENT|Ophthalmic anti-inflammatory|Bromfenac eye drops|Prolensa
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Latanoprost|Latoprost
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Timolol eye drops|Iotim
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Brimonidine|Alphagan
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma combination|Brimonidine + timolol|Combigan
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Dorzolamide|Trusopt
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Brinzolamide|Azopt
Dermatology / Ophthalmology / ENT|Ophthalmic glaucoma agent|Travoprost|Travatan
Dermatology / Ophthalmology / ENT|Ophthalmic mydriatic|Tropicamide|Mydriacyl
Dermatology / Ophthalmology / ENT|Otic antibiotic|Ciprofloxacin ear drops|Ciplox
Dermatology / Ophthalmology / ENT|Otic antifungal|Clotrimazole ear drops|Candid
Dermatology / Ophthalmology / ENT|Nasal antihistamine|Azelastine nasal spray|Azep
Dermatology / Ophthalmology / ENT|Nasal decongestant|Oxymetazoline nasal spray|Nasivion
Dermatology / Ophthalmology / ENT|Otic analgesic|Lignocaine + phenazone ear drops|Otogesic
Obstetrics / Pediatrics / Urology / Supplements|Antispasmodic|Drotaverine|Drotin
Obstetrics / Pediatrics / Urology / Supplements|Antifibrinolytic|Tranexamic acid|Pause
Obstetrics / Pediatrics / Urology / Supplements|Antispasmodic combination|Mefenamic acid + dicyclomine|Meftal-Spas
Obstetrics / Pediatrics / Urology / Supplements|Progestogen|Progesterone|Susten
Obstetrics / Pediatrics / Urology / Supplements|Ovulation induction|Letrozole|Letroz
Obstetrics / Pediatrics / Urology / Supplements|Ovulation induction|Clomiphene citrate|Siphene
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Myo-inositol|Inofolic
Obstetrics / Pediatrics / Urology / Supplements|Alpha blocker|Tamsulosin|Urimax
Obstetrics / Pediatrics / Urology / Supplements|Alpha blocker|Silodosin|Silodal
Obstetrics / Pediatrics / Urology / Supplements|Beta-3 agonist|Mirabegron|Myrbetriq
Obstetrics / Pediatrics / Urology / Supplements|Antimuscarinic|Solifenacin|Vesicare
Obstetrics / Pediatrics / Urology / Supplements|5-alpha reductase inhibitor|Finasteride|Finpecia
Obstetrics / Pediatrics / Urology / Supplements|5-alpha reductase inhibitor|Dutasteride|Dutas
Obstetrics / Pediatrics / Urology / Supplements|PDE5 inhibitor|Sildenafil|Manforce
Obstetrics / Pediatrics / Urology / Supplements|PDE5 inhibitor|Tadalafil|Cialis
Obstetrics / Pediatrics / Urology / Supplements|Vitamin D|Cholecalciferol 60000 IU|Uprise-D3
Obstetrics / Pediatrics / Urology / Supplements|Vitamin B12|Methylcobalamin|Nurokind
Obstetrics / Pediatrics / Urology / Supplements|Iron / folate|Ferrous ascorbate + folic acid|Orofer XT
Obstetrics / Pediatrics / Urology / Supplements|Calcium / vitamin D|Calcium + vitamin D3|Shelcal 500
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Coenzyme Q10|Q-Sorb
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Omega-3 fatty acids|Seven Seas
Obstetrics / Pediatrics / Urology / Supplements|Vitamin / mineral|Zinc + multivitamins|Zinconia
Obstetrics / Pediatrics / Urology / Supplements|Vitamin / mineral|Vitamin B complex|Becosules
Obstetrics / Pediatrics / Urology / Supplements|Vitamin / mineral|Folic acid + iron|Autrin
Obstetrics / Pediatrics / Urology / Supplements|Vitamin / mineral|Calcium citrate + vitamin D3|Cipcal
Obstetrics / Pediatrics / Urology / Supplements|Vitamin / mineral|Magnesium + vitamin B6|Magnesium Diasporal
Obstetrics / Pediatrics / Urology / Supplements|Pediatric analgesic|Paracetamol drops|Calpol,P-250
Obstetrics / Pediatrics / Urology / Supplements|Pediatric rehydration|Oral rehydration salts|Electral
Obstetrics / Pediatrics / Urology / Supplements|Pediatric supplement|Zinc syrup|Zinconia
Obstetrics / Pediatrics / Urology / Supplements|Pediatric antibiotic|Amoxicillin + clavulanate oral suspension|Moxikind-CV
Obstetrics / Pediatrics / Urology / Supplements|Pediatric antihistamine|Desloratadine syrup|Deslor
Obstetrics / Pediatrics / Urology / Supplements|Pediatric supplement|Cholecalciferol drops|D-Rise
Obstetrics / Pediatrics / Urology / Supplements|Antiemetic|Domperidone suspension|Domstal
Obstetrics / Pediatrics / Urology / Supplements|Antiemetic|Ondansetron orally disintegrating tablet|Emeset MD
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Nifedipine|Nicardia
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Labetalol|Labet
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Methylergometrine|Methergin
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Carboprost|Prostodin
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Oxytocin|Syntocinon
Obstetrics / Pediatrics / Urology / Supplements|Obstetric|Misoprostol|Misoprost
Obstetrics / Pediatrics / Urology / Supplements|Contraceptive|Levonorgestrel|i-Pill
Obstetrics / Pediatrics / Urology / Supplements|Contraceptive|Ulipristal acetate|Ella
Obstetrics / Pediatrics / Urology / Supplements|Contraceptive|Desogestrel|Cerazette
Obstetrics / Pediatrics / Urology / Supplements|Contraceptive|Drospirenone + ethinylestradiol|Yasmin
Obstetrics / Pediatrics / Urology / Supplements|Hormone therapy|Estradiol|Progynova
Obstetrics / Pediatrics / Urology / Supplements|Hormone therapy|Clomiphene + myo-inositol|Fertisure
Obstetrics / Pediatrics / Urology / Supplements|Urology|Oxybutynin|Oxyspas
Obstetrics / Pediatrics / Urology / Supplements|Urology|Tolterodine|Detrusitol
Obstetrics / Pediatrics / Urology / Supplements|Urology|Darifenacin|Enablex
Obstetrics / Pediatrics / Urology / Supplements|Urology|Alfuzosin|Alfoo
Obstetrics / Pediatrics / Urology / Supplements|Urology|Tadalafil + dutasteride|Duodart
Obstetrics / Pediatrics / Urology / Supplements|Urology|Potassium citrate|Cital
Obstetrics / Pediatrics / Urology / Supplements|Urology|Febuxostat|Febutaz
Obstetrics / Pediatrics / Urology / Supplements|Urology|Desmopressin|Minirin
Obstetrics / Pediatrics / Urology / Supplements|Urology|Phenazopyridine|Pyridium
Obstetrics / Pediatrics / Urology / Supplements|Urology|Mirabegron + solifenacin|Myrbetriq
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Biotin|Biotin Forte
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Alpha-lipoic acid|Thioctic
Obstetrics / Pediatrics / Urology / Supplements|Supplement|L-carnitine|Carnisure
Obstetrics / Pediatrics / Urology / Supplements|Supplement|Vitamin K2-7 + vitamin D3|D-Rise K2
Oncology / Specialty|Antineoplastic|Imatinib|Imat
Oncology / Specialty|Antineoplastic|Dasatinib|Sprycel
Oncology / Specialty|Antineoplastic|Nilotinib|Tasigna
Oncology / Specialty|Antineoplastic|Osimertinib|Tagrisso
Oncology / Specialty|Antineoplastic|Erlotinib|Erlocip
Oncology / Specialty|Antineoplastic|Gefitinib|Iressa
Oncology / Specialty|Antineoplastic|Palbociclib|Palbace
Oncology / Specialty|Antineoplastic|Ribociclib|Kisqali
Oncology / Specialty|Antineoplastic|Abemaciclib|Verzenio
Oncology / Specialty|Antineoplastic|Olaparib|Lynparza
Oncology / Specialty|Antineoplastic|Everolimus|Afinitor
Oncology / Specialty|Antineoplastic|Capecitabine|Xeloda
Oncology / Specialty|Antineoplastic|Temozolomide|Temodal
Oncology / Specialty|Antineoplastic|Bortezomib|Velcade
Oncology / Specialty|Antineoplastic|Lenalidomide|Lenalid
Oncology / Specialty|Antineoplastic|Pomalidomide|Pomalyst
Oncology / Specialty|Antineoplastic|Abiraterone|Abirapro
Oncology / Specialty|Antineoplastic|Enzalutamide|Xtandi
Oncology / Specialty|Antineoplastic|Apalutamide|Erleada
Oncology / Specialty|Antineoplastic|Daratumumab|Darzalex
Oncology / Specialty|Antineoplastic|Trastuzumab|Herclon
Oncology / Specialty|Antineoplastic|Bevacizumab|Avastin
Oncology / Specialty|Antineoplastic|Pembrolizumab|Keytruda
Oncology / Specialty|Antineoplastic|Nivolumab|Opdivo
Oncology / Specialty|Antineoplastic|Rituximab|Reditux
Oncology / Specialty|Antineoplastic|Paclitaxel|Paclitax
Oncology / Specialty|Antineoplastic|Docetaxel|Taxotere
Oncology / Specialty|Antineoplastic|Oxaliplatin|Eloxatin
Oncology / Specialty|Antineoplastic|Irinotecan|Campto
Oncology / Specialty|Antineoplastic|Cyclophosphamide|Endoxan
Oncology / Specialty|Antineoplastic|Doxorubicin|Adriamycin
Oncology / Specialty|Antineoplastic|Cisplatin|Cisplat
Oncology / Specialty|Antineoplastic|Carboplatin|Carboplat
Oncology / Specialty|Antineoplastic|Methotrexate injection|Folitrax
Oncology / Specialty|Antineoplastic|Vincristine|Oncovin
Oncology / Specialty|Antineoplastic|Vinorelbine|Navelbine
Oncology / Specialty|Antineoplastic|Etoposide|Etopos
Oncology / Specialty|Antineoplastic|Gemcitabine|Gemita
Oncology / Specialty|Antineoplastic|Pemetrexed|Pemnat
Oncology / Specialty|Antineoplastic|Fulvestrant|Faslodex
Oncology / Specialty|Antineoplastic|Letrozole|Letroz
Oncology / Specialty|Antineoplastic|Anastrozole|Arimidex
Oncology / Specialty|Antineoplastic|Exemestane|Aromasin
Oncology / Specialty|Antineoplastic|Tamoxifen|Tamodex
Oncology / Specialty|Antineoplastic|Goserelin|Zoladex
Oncology / Specialty|Antineoplastic|Leuprolide|Lupride
Oncology / Specialty|Supportive care|Filgrastim|Neupogen
Oncology / Specialty|Supportive care|Pegfilgrastim|Neulasta
Oncology / Specialty|Supportive care|Epoetin alfa|Eprex
Oncology / Specialty|Supportive care|Ondansetron injection|Emeset
Oncology / Specialty|Supportive care|Aprepitant|Emend
Critical care / Other|Vasopressor|Noradrenaline|Norad
Critical care / Other|Vasopressor|Vasopressin|Vasostrict
Critical care / Other|Vasopressor|Dobutamine|Dobutrex
Critical care / Other|Antiarrhythmic|Adenosine|Adenocor
Critical care / Other|Anticoagulant|Unfractionated heparin|Hepalean
Critical care / Other|Anticoagulant|Dalteparin|Fragmin
Critical care / Other|Thrombolytic|Tenecteplase|Metalyse
Critical care / Other|Thrombolytic|Alteplase|Actilyse
Critical care / Other|Antidote|Naloxone|Narcotan
Critical care / Other|Antidote|Flumazenil|Anexate
Critical care / Other|Antidote|N-acetylcysteine|Mucinac
Critical care / Other|Antidote|Atropine|Atropen
Critical care / Other|Antidote|Pralidoxime|PAM
Critical care / Other|Antidote|Deferoxamine|Desferal
Critical care / Other|Antidote|Deferasirox|Asunra
Critical care / Other|Immunosuppressant|Tacrolimus|Prograf
Critical care / Other|Immunosuppressant|Mycophenolate mofetil|Cellcept
Critical care / Other|Immunosuppressant|Azathioprine|Imuran
Critical care / Other|Immunosuppressant|Cyclosporine|Neoral
Critical care / Other|Immunosuppressant|Sirolimus|Rapamune
Critical care / Other|Immunosuppressant|Everolimus|Certican
Critical care / Other|Bone health|Calcitonin|Miacalcic
Critical care / Other|Hormone|Octreotide|Sandostatin
Critical care / Other|Hormone|Lanreotide|Somatuline
Critical care / Other|Hormone|Cabergoline|Dostinex
Critical care / Other|Hormone|Bromocriptine|Parlodel
Critical care / Other|Antiplatelet|Eptifibatide|Integrilin
Critical care / Other|Antiplatelet|Tirofiban|Aggrastat
Critical care / Other|Vasodilator|Iloprost|Ilomedin
Critical care / Other|Vasodilator|Bosentan|Bosentas
Critical care / Other|Vasodilator|Ambrisentan|Volibris
Critical care / Other|Vasodilator|Sildenafil pulmonary|Revatio
Critical care / Other|Antihypertensive|Hydralazine|Apresoline
Critical care / Other|Antihypertensive|Minoxidil|Loniten
Critical care / Other|Antihypertensive|Clonidine|Arkamin
Critical care / Other|Antihypertensive|Guanfacine|Intuniv
Critical care / Other|Hematology|Hydroxyurea|Hydrea
Critical care / Other|Hematology|Deferiprone|Kelfer
Critical care / Other|Hematology|Eltrombopag|Revolade
Critical care / Other|Hematology|Romiplostim|Nplate
Critical care / Other|Hematology|Tranexamic acid injection|Pause
Critical care / Other|Hematology|Desmopressin|Minirin
Critical care / Other|Hematology|Vitamin K1|Konakion
Critical care / Other|Hematology|Protamine sulfate|Protamine
Critical care / Other|Hematology|Iron sucrose|Venofer
Critical care / Other|Hematology|Ferric carboxymaltose|Ferinject
""".strip()


TEST_ROWS = """
NT_PROBNP|NT-proBNP|N-terminal pro B-type natriuretic peptide|Cardiology|numeric
TROPONIN_HS|High-sensitivity Troponin I|hs-Troponin I,High sensitivity troponin|Cardiology|numeric
CKMB|CK-MB|Creatine kinase MB|Cardiology|numeric
D_DIMER_HS|D-Dimer|D dimer,DDimer|Hematology|numeric
ANTI_TPO|Anti-TPO Antibody|Thyroid peroxidase antibody,ATPO|Immunology|numeric
ANTI_TG|Anti-Thyroglobulin Antibody|Anti-Tg,TG antibody|Immunology|numeric
OGTT|Oral Glucose Tolerance Test|GTT,glucose tolerance test|Biochemistry|panel
INSULIN_FASTING|Fasting Insulin|Insulin level|Biochemistry|numeric
CORTISOL|Serum Cortisol|Cortisol AM PM|Endocrinology|numeric
ACTH|ACTH|Adrenocorticotropic hormone|Endocrinology|numeric
PTH|Intact Parathyroid Hormone|iPTH,Parathormone|Endocrinology|numeric
FSH|FSH|Follicle stimulating hormone|Endocrinology|numeric
LH|LH|Luteinizing hormone|Endocrinology|numeric
PROLACTIN|Prolactin|PRL|Endocrinology|numeric
TESTOSTERONE|Total Testosterone|Testosterone total|Endocrinology|numeric
FREE_TESTOSTERONE|Free Testosterone|Testosterone free|Endocrinology|numeric
AMH|Anti-Mullerian Hormone|AMH|Endocrinology|numeric
BETA_HCG|Beta-hCG|Quantitative beta HCG,β-hCG|Endocrinology|numeric
ESTRADIOL|Estradiol|E2|Endocrinology|numeric
PROGESTERONE|Progesterone|P4|Endocrinology|numeric
FOLATE|Serum Folate|Folic acid level|Biochemistry|numeric
TIBC|Total Iron Binding Capacity|TIBC|Biochemistry|numeric
TRANSFERRIN|Transferrin|Transferrin saturation|Biochemistry|numeric
RETIC_COUNT|Reticulocyte Count|Retic count|Hematology|numeric
PERIPHERAL_SMEAR|Peripheral Blood Smear|PBS,peripheral smear|Hematology|qualitative
G6PD|G6PD Assay|Glucose-6-phosphate dehydrogenase|Hematology|numeric
COOMBS_DIRECT|Direct Coombs Test|Direct antiglobulin test,DAT|Hematology|qualitative
COOMBS_INDIRECT|Indirect Coombs Test|Indirect antiglobulin test,IAT|Hematology|qualitative
FIBRINOGEN|Fibrinogen|Fibrinogen assay|Hematology|numeric
ANTITHROMBIN|Antithrombin III|AT III|Hematology|numeric
PROTEIN_C|Protein C Activity|Protein C|Hematology|numeric
PROTEIN_S|Protein S Activity|Protein S|Hematology|numeric
FACTOR_VIII|Factor VIII Activity|FVIII|Hematology|numeric
FACTOR_V_LEIDEN|Factor V Leiden Mutation|Factor V Leiden|Molecular Diagnostics|qualitative
APTT_MIXING|aPTT Mixing Study|Mixing study|Hematology|panel
CRP_HS|hs-CRP|High sensitivity CRP|Biochemistry|numeric
IL6|Interleukin-6|IL-6|Immunology|numeric
ANA_IFA|ANA by IFA|ANA immunofluorescence|Immunology|qualitative
ANA_PROFILE|ANA Profile|ANA immunoblot|Immunology|panel
ANTI_CCP|Anti-CCP Antibody|ACPA,cyclic citrullinated peptide|Immunology|numeric
HLA_B27|HLA-B27|HLA B27 typing|Immunology|qualitative
COMPLEMENT_C3|Complement C3|C3|Immunology|numeric
COMPLEMENT_C4|Complement C4|C4|Immunology|numeric
IMMUNOGLOBULIN_PANEL|Immunoglobulin Panel|IgG IgA IgM|Immunology|panel
IGE_TOTAL|Total IgE|IgE|Immunology|numeric
TROPONIN_T|Troponin T|cTnT|Cardiology|numeric
CK_TOTAL|Creatine Kinase Total|CK total,CPK|Cardiology|numeric
MYOGLOBIN|Serum Myoglobin|Myoglobin|Cardiology|numeric
LIPOPROTEIN_A|Lipoprotein(a)|Lp(a),LPA|Cardiology|numeric
APOLIPOPROTEIN_A1|Apolipoprotein A1|Apo A1|Cardiology|numeric
APOLIPOPROTEIN_B|Apolipoprotein B|Apo B|Cardiology|numeric
HOMOCYSTEINE|Homocysteine|Total homocysteine|Biochemistry|numeric
URINE_A_C_RATIO|Urine Albumin Creatinine Ratio|UACR,microalbumin creatinine ratio|Biochemistry|panel
URINE_P_C_RATIO|Urine Protein Creatinine Ratio|UPCR|Biochemistry|panel
URINE_24H_PROTEIN|24-Hour Urine Protein|24 hour protein|Pathology|numeric
URINE_ELECTROLYTES|Urine Electrolytes|Urine sodium potassium chloride|Pathology|panel
URINE_KETONES|Urine Ketones|Ketone bodies urine|Pathology|qualitative
URINE_BENCE_JONES|Urine Bence Jones Protein|Bence Jones|Pathology|qualitative
MICROALBUMIN|Urine Microalbumin|Albumin urine|Pathology|numeric
STOOL_CALPROTECTIN|Stool Calprotectin|Fecal calprotectin|Gastroenterology|numeric
STOOL_ELASTASE|Fecal Pancreatic Elastase|Stool elastase|Gastroenterology|numeric
STOOL_H_PYLORI|Stool H. pylori Antigen|H pylori stool antigen|Microbiology|qualitative
H_PYLORI_UBT|H. pylori Urea Breath Test|Urea breath test,UBT|Microbiology|qualitative
OCCULT_BLOOD_FIT|Fecal Immunochemical Test|FIT,FOBT|Pathology|qualitative
STOOL_PARASITE|Stool Ova and Parasite Examination|O&P stool|Microbiology|qualitative
STOOL_CDIFF|Clostridioides difficile Toxin|C difficile toxin|Microbiology|qualitative
STOOL_ROTAVIRUS|Rotavirus Antigen|Rotavirus stool|Microbiology|qualitative
STOOL_ADENOVIRUS|Adenovirus Antigen|Adenovirus stool|Microbiology|qualitative
STOOL_REDUCING|Stool Reducing Substances|Reducing substances stool|Pathology|qualitative
SEMEN_CULTURE|Semen Culture|Semen C/S|Microbiology|qualitative
VAGINAL_SWAB|High Vaginal Swab Culture|HVS culture|Microbiology|qualitative
ENDOCERVICAL_SWAB|Endocervical Swab Culture|Cervical swab C/S|Microbiology|qualitative
THROAT_CULTURE|Throat Swab Culture|Throat C/S|Microbiology|qualitative
SPUTUM_CULTURE|Sputum Culture and Sensitivity|Sputum C/S|Microbiology|qualitative
SPUTUM_AFB|Sputum AFB Smear|Acid-fast bacilli sputum|Microbiology|qualitative
CBNAAT_TB|TB CBNAAT / GeneXpert|Xpert MTB/RIF,CBNAAT|Microbiology|qualitative
TB_CULTURE|Mycobacterium tuberculosis Culture|TB culture|Microbiology|qualitative
IGRA|Interferon Gamma Release Assay|Quantiferon TB Gold,IGRA|Microbiology|qualitative
COVID_RTPCR|COVID-19 RT-PCR|SARS-CoV-2 PCR|Microbiology|qualitative
COVID_ANTIGEN|COVID-19 Rapid Antigen Test|RAT,COVID antigen|Microbiology|qualitative
INFLUENZA_PCR|Influenza A/B PCR|Flu PCR|Microbiology|qualitative
RSV_PCR|Respiratory Syncytial Virus PCR|RSV|Microbiology|qualitative
H1N1_PCR|Influenza A H1N1 PCR|H1N1|Microbiology|qualitative
CHIKUNGUNYA|Chikungunya IgM|Chikungunya antibody|Serology|qualitative
SCRUB_TYPHUS|Scrub Typhus IgM|Orientia tsutsugamushi|Serology|qualitative
LEPTOSPIRA|Leptospira IgM|Leptospirosis antibody|Serology|qualitative
MALARIA_PCR|Malaria PCR|Plasmodium PCR|Microbiology|qualitative
MALARIA_SMEAR|Peripheral Smear for Malaria Parasite|MP smear,thick thin smear|Microbiology|qualitative
TYPHIDOT_IGM|Typhidot IgM|Typhoid IgM|Serology|qualitative
TYPHIDOT_IGG|Typhidot IgG|Typhoid IgG|Serology|qualitative
WIDAL_TUBE|Widal Tube Agglutination|Widal test|Serology|qualitative
HBSAG_CONFIRM|HBsAg Confirmatory Test|Hepatitis B surface antigen|Serology|qualitative
ANTI_HBC|Anti-HBc Total|Hepatitis B core antibody|Serology|qualitative
HCV_RNA|HCV RNA PCR|Hepatitis C viral load|Molecular Diagnostics|numeric
HIV_VIRAL_LOAD|HIV-1 Viral Load|HIV RNA PCR|Molecular Diagnostics|numeric
HIV_WB|HIV Immunoblot|HIV confirmatory test|Serology|qualitative
VDRL_TITER|VDRL Quantitative|RPR titre|Serology|numeric
TOXOPLASMA|Toxoplasma IgG / IgM|Toxoplasmosis serology|Serology|panel
RUBELLA|Rubella IgG / IgM|Rubella antibody|Serology|panel
CMV|CMV IgG / IgM|Cytomegalovirus serology|Serology|panel
EBV|EBV VCA IgM / IgG|Epstein Barr virus serology|Serology|panel
PARVOVIRUS|Parvovirus B19 IgM|Parvovirus serology|Serology|qualitative
DENGUE_NS1|Dengue NS1 Antigen|Dengue antigen|Serology|qualitative
DENGUE_IGM|Dengue IgM Antibody|Dengue IgM|Serology|qualitative
DENGUE_IGG|Dengue IgG Antibody|Dengue IgG|Serology|qualitative
HEPATITIS_A|Hepatitis A IgM|HAV IgM|Serology|qualitative
HEPATITIS_E|Hepatitis E IgM|HEV IgM|Serology|qualitative
CEA|Carcinoembryonic Antigen|CEA tumor marker|Oncology|numeric
CA125|CA-125|Cancer antigen 125|Oncology|numeric
CA199|CA 19-9|Cancer antigen 19-9|Oncology|numeric
CA153|CA 15-3|Cancer antigen 15-3|Oncology|numeric
AFP|Alpha-Fetoprotein|AFP tumor marker|Oncology|numeric
PSA_FREE|Free PSA|Free prostate specific antigen|Oncology|numeric
SCC|SCC Antigen|Squamous cell carcinoma antigen|Oncology|numeric
CYFRA21|CYFRA 21-1|Cytokeratin 19 fragment|Oncology|numeric
THYROGLOBULIN|Thyroglobulin|Tg tumor marker|Oncology|numeric
SERUM_ELECTROPHORESIS|Serum Protein Electrophoresis|SPEP|Biochemistry|panel
IMMUNOFIXATION|Serum Immunofixation Electrophoresis|IFE|Biochemistry|panel
FREE_LIGHT_CHAINS|Serum Free Light Chains|Kappa lambda ratio|Biochemistry|panel
AMMONIA|Plasma Ammonia|Ammonia level|Biochemistry|numeric
LACTATE|Blood Lactate|Lactic acid|Biochemistry|numeric
OSMOLALITY|Serum Osmolality|Osmolality|Biochemistry|numeric
URINE_OSMOLALITY|Urine Osmolality|Urine osmolality|Biochemistry|numeric
G6PD_SCREEN|G6PD Screen|G6PD deficiency screen|Hematology|qualitative
HBA2|HbA2 Quantification|Hb electrophoresis|Hematology|panel
HEMOGLOBIN_ELECTROPHORESIS|Hemoglobin Electrophoresis|Hb variant analysis|Hematology|panel
THALASSEMIA_SCREEN|Thalassemia Screen|Thalassemia profile|Hematology|panel
PAP_SMEAR|Pap Smear|Cervical cytology|Pathology|qualitative
HPV_DNA|High-Risk HPV DNA|HPV PCR|Molecular Diagnostics|qualitative
PAP_HPV|Pap Smear with HPV DNA|Cervical screening|Pathology|panel
FNAC|Fine Needle Aspiration Cytology|FNAC|Pathology|qualitative
BIOPSY_HISTOLOGY|Histopathology Biopsy|Tissue biopsy|Pathology|qualitative
FLOW_CYTOMETRY|Flow Cytometry|Immunophenotyping|Pathology|panel
KARYOTYPE|Karyotyping|Chromosome analysis|Genetics|qualitative
CHROMOSOMAL_MICROARRAY|Chromosomal Microarray|CMA|Genetics|qualitative
NIPT|Non-Invasive Prenatal Test|NIPT,NIPS|Genetics|panel
NEWBORN_SCREEN|Newborn Screening Panel|Neonatal screen|Genetics|panel
GASTRIN|Serum Gastrin|Gastrin level|Gastroenterology|numeric
VITAMIN_A|Vitamin A|Retinol|Biochemistry|numeric
VITAMIN_E|Vitamin E|Alpha tocopherol|Biochemistry|numeric
VITAMIN_B1|Vitamin B1|Thiamine|Biochemistry|numeric
VITAMIN_B6|Vitamin B6|Pyridoxal phosphate|Biochemistry|numeric
ZINC|Serum Zinc|Zinc level|Biochemistry|numeric
COPPER|Serum Copper|Copper level|Biochemistry|numeric
SELENIUM|Serum Selenium|Selenium level|Biochemistry|numeric
LEAD|Blood Lead Level|Lead level|Toxicology|numeric
ARSENIC|Blood Arsenic|Arsenic level|Toxicology|numeric
URINE_TOX_SCREEN|Urine Drug Screen|Toxicology screen|Toxicology|panel
ETHANOL|Blood Ethanol|Alcohol level|Toxicology|numeric
CHEST_XRAY_AP|Chest X-Ray AP|CXR AP,chest radiograph|Radiology|imaging
CHEST_XRAY_LATERAL|Chest X-Ray Lateral|Chest lateral view|Radiology|imaging
HRCT_CHEST|HRCT Chest|High resolution CT chest,HRCT thorax|Radiology|imaging
CT_CHEST|CT Chest|Chest CT|Radiology|imaging
CT_ABDOMEN|CT Abdomen and Pelvis|CT abdomen pelvis|Radiology|imaging
CT_KUB|CT KUB|CT kidneys ureters bladder|Radiology|imaging
CT_ANGIO_CHEST|CT Pulmonary Angiography|CTPA,pulmonary angiogram|Radiology|imaging
CT_CORONARY_ANGIO|CT Coronary Angiography|CCTA,coronary CTA|Cardiology|imaging
MRI_SPINE|MRI Spine|MRI cervical spine|Radiology|imaging
MRI_KNEE|MRI Knee|Knee MRI|Radiology|imaging
MRI_LUMBAR|MRI Lumbar Spine|MRI LS spine|Radiology|imaging
MRI_CERVICAL|MRI Cervical Spine|MRI C-spine|Radiology|imaging
MRI_PELVIS|MRI Pelvis|Pelvic MRI|Radiology|imaging
MRI_ANGIO|MR Angiography|MRA|Radiology|imaging
USG_KUB|USG KUB|Ultrasound kidney ureter bladder|Radiology|imaging
USG_THYROID|USG Thyroid|Thyroid ultrasound|Radiology|imaging
USG_DOPPLER|Doppler Ultrasound|Colour Doppler|Radiology|imaging
USG_CAROTID|Carotid Doppler|Carotid ultrasound|Radiology|imaging
USG_OBSTETRIC|Obstetric Ultrasound|Pregnancy ultrasound|Radiology|imaging
USG_OBSTETRIC_DOPPLER|Obstetric Doppler|Fetal Doppler|Radiology|imaging
USG_BREAST|USG Breast|Breast ultrasound|Radiology|imaging
USG_SCROTUM|USG Scrotum|Scrotal ultrasound|Radiology|imaging
USG_TRANSVAGINAL|Transvaginal Ultrasound|TVS|Radiology|imaging
USG_NECK|USG Neck|Neck ultrasound|Radiology|imaging
USG_SOFT_TISSUE|USG Soft Tissue|Soft tissue ultrasound|Radiology|imaging
USG_GUIDED_FNAC|USG Guided FNAC|Image guided FNAC|Radiology|imaging
MAMMO_BILATERAL|Bilateral Mammography|Mammogram|Radiology|imaging
DEXA_HIP_SPINE|DEXA Hip and Spine|Bone mineral density|Radiology|imaging
TMT|Treadmill Stress Test|TMT,exercise stress test|Cardiology|imaging
HOLTER_24H|24-Hour Holter Monitoring|Holter ECG|Cardiology|imaging
HOLTER_48H|48-Hour Holter Monitoring|Extended Holter|Cardiology|imaging
ECG_12|12-Lead ECG|Electrocardiogram,ECG|Cardiology|imaging
ECHO_DOPPLER|2D Echo with Doppler|Echocardiogram|Cardiology|imaging
STRESS_ECHO|Stress Echocardiography|Stress echo|Cardiology|imaging
TEE|Transesophageal Echocardiogram|TEE|Cardiology|imaging
PFT|Pulmonary Function Test|PFT|Pulmonology|panel
SPIROMETRY|Spirometry|Lung function test|Pulmonology|panel
DLCO|Diffusing Capacity of Lung for Carbon Monoxide|DLCO|Pulmonology|numeric
PEAK_FLOW|Peak Expiratory Flow|PEFR|Pulmonology|numeric
SLEEP_STUDY|Polysomnography|Sleep study|Pulmonology|panel
EEG|Electroencephalogram|EEG|Neurology|imaging
EMG_NCV|EMG and Nerve Conduction Study|NCV,nerve conduction|Neurology|imaging
AUDIOMETRY|Pure Tone Audiometry|PTA hearing test|ENT|panel
TYMPANOMETRY|Tympanometry|Impedance audiometry|ENT|panel
ENDOSCOPY|Upper GI Endoscopy|OGD,esophagogastroduodenoscopy|Gastroenterology|imaging
COLONOSCOPY|Colonoscopy|Lower GI endoscopy|Gastroenterology|imaging
BRONCHOSCOPY|Bronchoscopy|Flexible bronchoscopy|Pulmonology|imaging
CYSTOSCOPY|Cystoscopy|Bladder endoscopy|Urology|imaging
HYSTEROSCOPY|Hysteroscopy|Uterine endoscopy|Obstetrics|imaging
HYSTEROSALPINGOGRAPHY|Hysterosalpingography|HSG|Radiology|imaging
ERCP|Endoscopic Retrograde Cholangiopancreatography|ERCP|Gastroenterology|imaging
MRCP|MR Cholangiopancreatography|MRCP|Radiology|imaging
PET_CT|PET-CT Scan|PET CT|Radiology|imaging
SPECT_CT|SPECT-CT Scan|SPECT CT|Radiology|imaging
ANGIOGRAPHY|Peripheral Angiography|Angiogram|Cardiology|imaging
CORONARY_ANGIO|Coronary Angiography|Cardiac catheterization|Cardiology|imaging
MUGA|MUGA Scan|Multigated acquisition scan|Cardiology|imaging
""".strip()


DISEASE_ROWS = """
E11.65|Type 2 diabetes mellitus with hyperglycemia|Diabetes with hyperglycemia|General Medicine
E11.21|Type 2 diabetes mellitus with diabetic nephropathy|Diabetic nephropathy|Nephrology
E11.40|Type 2 diabetes mellitus with diabetic neuropathy|Diabetic neuropathy|Neurology
E11.319|Type 2 diabetes mellitus with retinopathy|Diabetic retinopathy|Ophthalmology
E10.65|Type 1 diabetes mellitus with hyperglycemia|T1DM with hyperglycemia|Endocrinology
E16.2|Hypoglycemia, unspecified|Low blood glucose|Endocrinology
E78.0|Pure hypercholesterolemia|High cholesterol|Cardiology
E78.1|Pure hypertriglyceridemia|High triglycerides|Cardiology
E78.2|Mixed hyperlipidemia|Dyslipidemia|Cardiology
E66.9|Obesity, unspecified|Obesity|General Medicine
E66.01|Morbid obesity due to excess calories|Severe obesity|General Medicine
E88.81|Metabolic syndrome|Insulin resistance syndrome|Endocrinology
E03.8|Other specified hypothyroidism|Subclinical hypothyroidism|Endocrinology
E05.00|Thyrotoxicosis with diffuse goiter|Graves disease|Endocrinology
E04.1|Nontoxic single thyroid nodule|Thyroid nodule|Endocrinology
E06.3|Autoimmune thyroiditis|Hashimoto thyroiditis|Endocrinology
E27.1|Primary adrenocortical insufficiency|Addison disease|Endocrinology
E24.9|Cushing syndrome, unspecified|Cushing syndrome|Endocrinology
E22.1|Hyperprolactinemia|High prolactin|Endocrinology
E28.2|Polycystic ovarian syndrome|PCOS|Obstetrics
E55.9|Vitamin D deficiency, unspecified|Vitamin D deficiency|General Medicine
E53.8|Deficiency of other specified B vitamins|Vitamin B12 deficiency|General Medicine
E61.1|Iron deficiency|Low iron|General Medicine
D50.0|Iron deficiency anemia secondary to blood loss|Chronic blood loss anemia|General Medicine
D51.9|Vitamin B12 deficiency anemia|Megaloblastic anemia|General Medicine
D56.9|Thalassemia, unspecified|Thalassemia|Hematology
D57.1|Sickle-cell disease without crisis|Sickle cell disease|Hematology
D69.6|Thrombocytopenia, unspecified|Low platelet count|Hematology
D68.9|Coagulation defect, unspecified|Coagulopathy|Hematology
D47.3|Essential thrombocythemia|Thrombocythemia|Hematology
I11.9|Hypertensive heart disease without heart failure|Hypertensive heart disease|Cardiology
I12.9|Hypertensive chronic kidney disease|Hypertension with CKD|Nephrology
I20.9|Angina pectoris, unspecified|Angina|Cardiology
I21.4|Non-ST elevation myocardial infarction|NSTEMI|Cardiology
I25.10|Atherosclerotic heart disease of native coronary artery|Coronary artery disease,CAD|Cardiology
I48.91|Unspecified atrial fibrillation|Atrial fibrillation|Cardiology
I50.9|Heart failure, unspecified|Congestive heart failure|Cardiology
I50.22|Chronic systolic heart failure|HFrEF|Cardiology
I50.32|Chronic diastolic heart failure|HFpEF|Cardiology
I47.1|Supraventricular tachycardia|SVT|Cardiology
I49.9|Cardiac arrhythmia, unspecified|Arrhythmia|Cardiology
I73.9|Peripheral vascular disease, unspecified|Peripheral arterial disease|Cardiology
I82.409|Acute embolism and thrombosis of unspecified deep veins|Deep vein thrombosis,DVT|Cardiology
I26.99|Other pulmonary embolism without acute cor pulmonale|Pulmonary embolism|Pulmonology
I34.0|Nonrheumatic mitral valve insufficiency|Mitral regurgitation|Cardiology
I35.0|Nonrheumatic aortic valve stenosis|Aortic stenosis|Cardiology
J06.0|Acute laryngopharyngitis|Laryngopharyngitis|ENT
J01.90|Acute sinusitis, unspecified|Acute sinus infection|ENT
J04.0|Acute laryngitis|Laryngitis|ENT
J15.9|Unspecified bacterial pneumonia|Bacterial pneumonia|Pulmonology
J12.9|Viral pneumonia, unspecified|Viral pneumonia|Pulmonology
J18.1|Lobar pneumonia, unspecified organism|Lobar pneumonia|Pulmonology
J21.9|Acute bronchiolitis, unspecified|Bronchiolitis|Pediatrics
J43.9|Emphysema, unspecified|Emphysema|Pulmonology
J47.9|Bronchiectasis, uncomplicated|Bronchiectasis|Pulmonology
J84.10|Pulmonary fibrosis, unspecified|Interstitial lung disease|Pulmonology
J96.01|Acute respiratory failure with hypoxia|Hypoxemic respiratory failure|Pulmonology
J30.1|Allergic rhinitis due to pollen|Seasonal allergic rhinitis|ENT
J32.9|Chronic sinusitis, unspecified|Chronic sinusitis|ENT
J38.7|Other diseases of larynx|Vocal cord disorder|ENT
A41.9|Sepsis, unspecified organism|Sepsis|General Medicine
A15.0|Tuberculosis of lung|Pulmonary tuberculosis,TB lung|Pulmonology
A15.9|Respiratory tuberculosis, unspecified|Respiratory TB|Pulmonology
A16.9|Respiratory tuberculosis, unspecified|TB|Pulmonology
A27.9|Leptospirosis, unspecified|Leptospirosis|General Medicine
A77.9|Spotted fever, unspecified|Rickettsial fever|General Medicine
B15.9|Hepatitis A without hepatic coma|Hepatitis A|Gastroenterology
B16.9|Acute hepatitis B without delta-agent|Hepatitis B|Gastroenterology
B17.1|Acute hepatitis C|Hepatitis C|Gastroenterology
B18.1|Chronic viral hepatitis B without delta-agent|Chronic hepatitis B|Gastroenterology
B18.2|Chronic viral hepatitis C|Chronic hepatitis C|Gastroenterology
B20|Human immunodeficiency virus disease|HIV disease|General Medicine
B26.9|Mumps without complication|Mumps|Pediatrics
B27.90|Infectious mononucleosis, unspecified|Glandular fever|General Medicine
B30.9|Viral conjunctivitis, unspecified|Viral eye infection|Ophthalmology
B35.1|Tinea unguium|Nail fungal infection|Dermatology
B35.3|Tinea pedis|Athlete's foot|Dermatology
B35.4|Tinea corporis|Ringworm|Dermatology
B36.0|Pityriasis versicolor|Tinea versicolor|Dermatology
B37.3|Candidiasis of vulva and vagina|Vaginal candidiasis|Obstetrics
B37.2|Candidiasis of skin and nail|Cutaneous candidiasis|Dermatology
B85.0|Pediculosis due to Pediculus humanus capitis|Head lice|Dermatology
B86|Scabies|Scabies infestation|Dermatology
K25.9|Gastric ulcer, unspecified|Stomach ulcer|Gastroenterology
K26.9|Duodenal ulcer, unspecified|Duodenal ulcer|Gastroenterology
K22.4|Dyskinesia of esophagus|Esophageal motility disorder|Gastroenterology
K22.7|Barrett esophagus|Barrett's esophagus|Gastroenterology
K40.90|Unilateral inguinal hernia without obstruction|Inguinal hernia|General Surgery
K42.9|Umbilical hernia without obstruction|Umbilical hernia|General Surgery
K43.9|Ventral hernia without obstruction|Ventral hernia|General Surgery
K50.90|Crohn disease, unspecified|Crohn's disease|Gastroenterology
K51.90|Ulcerative colitis, unspecified|Ulcerative colitis|Gastroenterology
K57.90|Diverticular disease of intestine|Diverticulosis|Gastroenterology
K58.0|Irritable bowel syndrome with diarrhea|IBS-D|Gastroenterology
K58.9|Irritable bowel syndrome without diarrhea|IBS|Gastroenterology
K70.30|Alcoholic cirrhosis of liver|Alcoholic liver disease|Gastroenterology
K74.60|Unspecified cirrhosis of liver|Liver cirrhosis|Gastroenterology
K76.0|Fatty liver, not elsewhere classified|NAFLD,hepatic steatosis|Gastroenterology
K80.20|Calculus of gallbladder without cholecystitis|Gallstones,cholelithiasis|Gastroenterology
K81.0|Acute cholecystitis|Gallbladder inflammation|Gastroenterology
K85.90|Acute pancreatitis, unspecified|Pancreatitis|Gastroenterology
K86.1|Other chronic pancreatitis|Chronic pancreatitis|Gastroenterology
K90.0|Celiac disease|Coeliac disease|Gastroenterology
K64.9|Unspecified hemorrhoids|Hemorrhoids,piles|General Surgery
K60.2|Anal fissure, unspecified|Anal fissure|General Surgery
K70.9|Alcoholic liver disease, unspecified|Alcohol-related liver disease|Gastroenterology
N18.3|Chronic kidney disease, stage 3|CKD stage 3|Nephrology
N18.4|Chronic kidney disease, stage 4|CKD stage 4|Nephrology
N18.5|Chronic kidney disease, stage 5|CKD stage 5|Nephrology
N17.9|Acute kidney failure, unspecified|Acute kidney injury,AKI|Nephrology
N20.0|Calculus of kidney|Renal stone|Urology
N20.1|Calculus of ureter|Ureteric stone|Urology
N30.00|Acute cystitis without hematuria|Acute bladder infection|Urology
N30.01|Acute cystitis with hematuria|Hemorrhagic cystitis|Urology
N39.0|Urinary tract infection, site not specified|UTI|Urology
N40.1|Benign prostatic hyperplasia with lower urinary tract symptoms|BPH|Urology
N41.9|Inflammatory disease of prostate, unspecified|Prostatitis|Urology
N10|Acute pyelonephritis|Kidney infection|Nephrology
N13.2|Hydronephrosis with renal and ureteral calculous obstruction|Obstructive uropathy|Urology
N39.3|Stress incontinence|Urinary incontinence|Urology
N32.81|Overactive bladder|OAB|Urology
N04.9|Nephrotic syndrome with unspecified morphologic changes|Nephrotic syndrome|Nephrology
N05.9|Unspecified nephritic syndrome|Glomerulonephritis|Nephrology
N25.81|Secondary hyperparathyroidism of renal origin|Renal hyperparathyroidism|Nephrology
G40.909|Epilepsy, unspecified, not intractable|Epilepsy|Neurology
G43.909|Migraine, unspecified, not intractable|Migraine|Neurology
G44.209|Tension-type headache, unspecified|Tension headache|Neurology
G45.9|Transient cerebral ischemic attack, unspecified|TIA|Neurology
I63.9|Cerebral infarction, unspecified|Ischemic stroke|Neurology
G20|Parkinson disease|Parkinson's disease|Neurology
G30.9|Alzheimer disease, unspecified|Alzheimer's disease|Neurology
G35|Multiple sclerosis|MS|Neurology
G62.9|Polyneuropathy, unspecified|Peripheral neuropathy|Neurology
G56.00|Carpal tunnel syndrome, unspecified upper limb|Carpal tunnel syndrome|Orthopedics
G47.33|Obstructive sleep apnea|OSA|Pulmonology
G25.81|Restless legs syndrome|Restless legs|Neurology
G81.90|Hemiplegia, unspecified|Hemiparesis|Neurology
G83.9|Paralytic syndrome, unspecified|Paralysis|Neurology
F32.A|Depression, unspecified|Depressive disorder|Psychiatry
F33.1|Major depressive disorder, recurrent, moderate|Recurrent depression|Psychiatry
F41.1|Generalized anxiety disorder|GAD|Psychiatry
F41.0|Panic disorder|Panic attacks|Psychiatry
F31.9|Bipolar disorder, unspecified|Bipolar disorder|Psychiatry
F20.9|Schizophrenia, unspecified|Schizophrenia|Psychiatry
F90.9|Attention-deficit hyperactivity disorder, unspecified|ADHD|Psychiatry
F42.9|Obsessive-compulsive disorder, unspecified|OCD|Psychiatry
F43.10|Post-traumatic stress disorder, unspecified|PTSD|Psychiatry
F51.01|Primary insomnia|Insomnia|Psychiatry
F10.20|Alcohol dependence, uncomplicated|Alcohol use disorder|Psychiatry
F17.200|Nicotine dependence, unspecified|Tobacco dependence|Psychiatry
L20.9|Atopic dermatitis, unspecified|Eczema|Dermatology
L30.9|Dermatitis, unspecified|Skin dermatitis|Dermatology
L40.9|Psoriasis, unspecified|Psoriasis|Dermatology
L50.9|Urticaria, unspecified|Hives|Dermatology
L23.9|Allergic contact dermatitis, unspecified cause|Contact dermatitis|Dermatology
L70.0|Acne vulgaris|Acne|Dermatology
L71.9|Rosacea, unspecified|Rosacea|Dermatology
L82.1|Other seborrheic keratosis|Seborrheic keratosis|Dermatology
L63.9|Alopecia areata, unspecified|Alopecia areata|Dermatology
L64.9|Androgenic alopecia, unspecified|Pattern hair loss|Dermatology
L03.90|Cellulitis, unspecified|Cellulitis|Dermatology
L02.91|Cutaneous abscess, unspecified|Skin abscess|Dermatology
L29.9|Pruritus, unspecified|Itching|Dermatology
M05.79|Rheumatoid arthritis with rheumatoid factor|Rheumatoid arthritis|Rheumatology
M06.9|Rheumatoid arthritis, unspecified|RA|Rheumatology
M32.9|Systemic lupus erythematosus, unspecified|SLE,lupus|Rheumatology
M35.3|Polymyalgia rheumatica|PMR|Rheumatology
M45.9|Ankylosing spondylitis of unspecified sites|Ankylosing spondylitis|Rheumatology
M15.9|Polyosteoarthritis, unspecified|Osteoarthritis|Orthopedics
M17.9|Osteoarthritis of knee, unspecified|Knee osteoarthritis|Orthopedics
M16.9|Osteoarthritis of hip, unspecified|Hip osteoarthritis|Orthopedics
M54.5|Low back pain|Lumbago|Orthopedics
M54.2|Cervicalgia|Neck pain|Orthopedics
M54.3|Sciatica|Sciatic pain|Orthopedics
M51.36|Other intervertebral disc degeneration, lumbar region|Lumbar disc disease|Orthopedics
M25.561|Pain in right knee|Right knee pain|Orthopedics
M25.511|Pain in right shoulder|Right shoulder pain|Orthopedics
M79.7|Fibromyalgia|Fibromyalgia syndrome|Rheumatology
M10.9|Gout, unspecified|Gouty arthritis|Rheumatology
M81.0|Age-related osteoporosis without current pathological fracture|Osteoporosis|Orthopedics
M62.838|Other muscle spasm|Muscle spasm|Orthopedics
M75.1|Rotator cuff syndrome|Rotator cuff injury|Orthopedics
M72.2|Plantar fascial fibromatosis|Plantar fasciitis|Orthopedics
M76.61|Achilles tendinitis, right leg|Achilles tendinitis|Orthopedics
S93.401A|Sprain of unspecified ligament of right ankle|Right ankle sprain|Orthopedics
S83.511A|Sprain of anterior cruciate ligament of right knee|ACL sprain|Orthopedics
H10.9|Unspecified conjunctivitis|Conjunctivitis|Ophthalmology
H40.9|Unspecified glaucoma|Glaucoma|Ophthalmology
H25.9|Unspecified age-related cataract|Cataract|Ophthalmology
H52.13|Myopia, bilateral|Short-sightedness|Ophthalmology
H52.4|Presbyopia|Age-related near vision|Ophthalmology
H04.123|Dry eye syndrome of bilateral lacrimal glands|Dry eye|Ophthalmology
H35.30|Unspecified macular degeneration|Macular degeneration|Ophthalmology
H66.90|Otitis media, unspecified|Middle ear infection|ENT
H60.90|Otitis externa, unspecified|Outer ear infection|ENT
H81.10|Benign paroxysmal vertigo, unspecified ear|BPPV|ENT
H91.90|Unspecified hearing loss|Hearing impairment|ENT
H93.19|Tinnitus, unspecified ear|Ringing in ears|ENT
J34.2|Deviated nasal septum|Deviated septum|ENT
J35.01|Chronic tonsillitis|Recurrent tonsillitis|ENT
H66.009|Acute suppurative otitis media|Acute ear infection|ENT
N80.9|Endometriosis, unspecified|Endometriosis|Obstetrics
N92.0|Excessive and frequent menstruation with regular cycle|Menorrhagia|Obstetrics
N92.6|Irregular menstruation, unspecified|Irregular periods|Obstetrics
N94.6|Dysmenorrhea, unspecified|Painful periods|Obstetrics
N76.0|Acute vaginitis|Vaginitis|Obstetrics
N89.8|Other specified noninflammatory disorders of vagina|Vaginal discharge|Obstetrics
O24.419|Gestational diabetes mellitus in pregnancy|Gestational diabetes|Obstetrics
O13.9|Gestational hypertension without significant proteinuria|Pregnancy hypertension|Obstetrics
O99.019|Anemia complicating pregnancy|Anemia in pregnancy|Obstetrics
N83.209|Unspecified ovarian cyst, unspecified side|Ovarian cyst|Obstetrics
N97.9|Female infertility, unspecified|Infertility|Obstetrics
O26.899|Pregnancy related conditions, unspecified trimester|Pregnancy-related complaint|Obstetrics
P59.9|Neonatal jaundice, unspecified|Newborn jaundice|Pediatrics
J21.9|Acute bronchiolitis, unspecified|Infant bronchiolitis|Pediatrics
R56.9|Unspecified convulsions|Febrile seizure|Pediatrics
K52.9|Noninfective gastroenteritis and colitis, unspecified|Childhood gastroenteritis|Pediatrics
E46|Unspecified protein-calorie malnutrition|Malnutrition|Pediatrics
E44.1|Mild protein-calorie malnutrition|Mild malnutrition|Pediatrics
F84.0|Autistic disorder|Autism spectrum disorder|Pediatrics
F80.9|Developmental disorder of speech and language, unspecified|Speech delay|Pediatrics
R62.50|Unspecified lack of expected normal physiological development|Developmental delay|Pediatrics
J18.9|Pneumonia, unspecified organism|Childhood pneumonia|Pediatrics
P22.0|Respiratory distress syndrome of newborn|Neonatal respiratory distress|Pediatrics
Q21.1|Atrial septal defect|ASD|Pediatrics
Q21.0|Ventricular septal defect|VSD|Pediatrics
Q25.0|Patent ductus arteriosus|PDA|Pediatrics
C50.919|Malignant neoplasm of unspecified site of unspecified female breast|Breast cancer|Oncology
C34.90|Malignant neoplasm of unspecified part of unspecified bronchus or lung|Lung cancer|Oncology
C18.9|Malignant neoplasm of colon, unspecified|Colon cancer|Oncology
C61|Malignant neoplasm of prostate|Prostate cancer|Oncology
C16.9|Malignant neoplasm of stomach, unspecified|Gastric cancer|Oncology
C22.0|Liver cell carcinoma|Hepatocellular carcinoma|Oncology
C25.9|Malignant neoplasm of pancreas, unspecified|Pancreatic cancer|Oncology
C73|Malignant neoplasm of thyroid gland|Thyroid cancer|Oncology
C56.9|Malignant neoplasm of unspecified ovary|Ovarian cancer|Oncology
C53.9|Malignant neoplasm of cervix uteri, unspecified|Cervical cancer|Oncology
C91.00|Acute lymphoblastic leukemia, not having achieved remission|ALL|Oncology
C92.00|Acute myeloblastic leukemia, not having achieved remission|AML|Oncology
C85.90|Non-Hodgkin lymphoma, unspecified|NHL|Oncology
C81.90|Hodgkin lymphoma, unspecified|Hodgkin disease|Oncology
D47.2|Monoclonal gammopathy|MGUS|Hematology
R51.9|Headache, unspecified|Headache|General Medicine
R07.9|Chest pain, unspecified|Chest discomfort|General Medicine
R10.9|Unspecified abdominal pain|Abdominal pain|General Medicine
R06.02|Shortness of breath|Dyspnea|Pulmonology
R00.2|Palpitations|Heart palpitations|Cardiology
R42|Dizziness and giddiness|Dizziness|General Medicine
R53.83|Other fatigue|Fatigue|General Medicine
R63.4|Abnormal weight loss|Unintentional weight loss|General Medicine
R63.5|Abnormal weight gain|Weight gain|General Medicine
R11.2|Nausea with vomiting, unspecified|Nausea and vomiting|General Medicine
R19.7|Diarrhea, unspecified|Diarrhoea|General Medicine
R05.9|Cough, unspecified|Cough|Pulmonology
R50.9|Fever, unspecified|Fever|General Medicine
R60.0|Localized edema|Peripheral edema|General Medicine
R25.1|Tremor, unspecified|Tremor|Neurology
R20.2|Paresthesia of skin|Pins and needles|Neurology
R39.9|Unspecified symptoms and signs involving genitourinary system|Urinary symptoms|Urology
R13.10|Dysphagia, unspecified|Difficulty swallowing|Gastroenterology
R14.0|Abdominal distension|Bloating|Gastroenterology
R04.0|Epistaxis|Nosebleed|ENT
R21|Rash and other nonspecific skin eruption|Skin rash|Dermatology
R68.89|Other general symptoms and signs|General symptoms|General Medicine
Z00.00|Encounter for general adult medical examination|Preventive health check|General Medicine
Z00.129|Encounter for routine child health examination|Well child visit|Pediatrics
Z34.90|Encounter for supervision of normal pregnancy|Antenatal care|Obstetrics
Z30.09|Encounter for other general counseling and advice on contraception|Contraceptive counseling|Obstetrics
Z31.69|Encounter for other general counseling and advice on procreation|Preconception counseling|Obstetrics
Z11.3|Encounter for screening for infections with a predominantly sexual mode of transmission|STI screening|General Medicine
Z13.1|Encounter for screening for diabetes mellitus|Diabetes screening|General Medicine
Z13.6|Encounter for screening for cardiovascular disorders|Cardiac screening|Cardiology
Z12.11|Encounter for screening for malignant neoplasm of colon|Colorectal cancer screening|Gastroenterology
Z12.31|Encounter for screening mammogram for malignant neoplasm of breast|Breast screening|Obstetrics
Z23|Encounter for immunization|Vaccination visit|General Medicine
Z71.1|Person with feared health complaint in whom no diagnosis is made|Health counseling|General Medicine
Z76.0|Encounter for issue of repeat prescription|Repeat prescription|General Medicine
""".strip()
