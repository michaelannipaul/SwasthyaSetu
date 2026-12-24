export const CANONICAL_DEPARTMENTS = [
  "General Medicine",
  "Pulmonary Medicine",
  "Cardiology",
  "Neurology",
  "Endocrinology & Metabolism",
  "Nephrology",
  "Gastroenterology",
  "Orthopedics",
  "Gynecology & Obstetrics",
  "Pediatrics",
  "General Surgery",
  "ENT",
  "Dermatology",
] as const;

export type SpecialistFieldType = "text" | "number" | "select" | "checkbox";

export interface SpecialistField {
  key: string;
  type: SpecialistFieldType;
  labelEn: string;
  labelBn: string;
  placeholderEn?: string;
  placeholderBn?: string;
  options?: string[];
  helperEn?: string;
  helperBn?: string;
}

export interface SpecialistExamConfig {
  department: string;
  titleEn: string;
  titleBn: string;
  hasCurb65?: boolean;
  fields: SpecialistField[];
}

export function normalizeDepartmentName(department?: string | null): string {
  const cleaned = String(department || "").trim();
  if (!cleaned) return "";
  if (cleaned.toLowerCase() === "pulmonology") return "Pulmonary Medicine";
  return cleaned;
}

export function computeCurb65(exam: Record<string, unknown> = {}): {
  score: number;
  tier: "low" | "moderate" | "high";
  labelEn: string;
  labelBn: string;
} {
  const rr = Number(exam.respiratory_rate);
  let score = 0;
  if (Boolean(exam.confusion)) score += 1;
  if (Boolean(exam.bun_gt_19)) score += 1;
  if (Number.isFinite(rr) && rr >= 30) score += 1;
  if (Boolean(exam.bp_low)) score += 1;
  if (Boolean(exam.age_ge_65)) score += 1;

  if (score <= 1) {
    return {
      score,
      tier: "low",
      labelEn: "0–1: Low risk / Outpatient consideration",
      labelBn: "০–১: কম ঝুঁকি / বহির্বিভাগে চিকিৎসাযোগ্য",
    };
  }
  if (score === 2) {
    return {
      score,
      tier: "moderate",
      labelEn: "2: Moderate / Consider admission",
      labelBn: "২: মাঝারি ঝুঁকি / ভর্তির বিবেচনা",
    };
  }
  return {
    score,
    tier: "high",
    labelEn: "3–5: High risk / Evaluate for severe CAP & ICU",
    labelBn: "৩–৫: উচ্চ ঝুঁকি / গুরুতর নিউমোনিয়া ও ICU মূল্যায়ন",
  };
}

const DEPARTMENT_CONFIGS: Record<string, SpecialistExamConfig> = {
  "Pulmonary Medicine": {
    department: "Pulmonary Medicine",
    titleEn: "Pulmonary Medicine Examination & CURB-65",
    titleBn: "পালমোনারি মেডিসিন পরীক্ষা ও CURB-65",
    hasCurb65: true,
    fields: [
      { key: "spo2_pct", type: "number", labelEn: "SpO2 (%)", labelBn: "SpO2 (%)", placeholderEn: "e.g. 92", placeholderBn: "যেমন ৯২" },
      { key: "respiratory_rate", type: "number", labelEn: "Respiratory Rate (/min)", labelBn: "শ্বাসের হার (/মিনিট)", placeholderEn: "e.g. 32", placeholderBn: "যেমন ৩২" },
      {
        key: "auscultation",
        type: "select",
        labelEn: "Auscultation",
        labelBn: "স্টেথোস্কোপিক শব্দ",
        options: ["Clear", "Crepitations", "Wheeze", "Reduced Air Entry"],
      },
      { key: "chest_xray_zone", type: "text", labelEn: "Chest X-Ray Zone", labelBn: "চেস্ট এক্স-রে জোন", placeholderEn: "e.g. Right lower zone consolidation", placeholderBn: "যেমন ডান নিচের জোনে সংক্রমণ" },
      { key: "confusion", type: "checkbox", labelEn: "Confusion (new disorientation)", labelBn: "বিভ্রান্তি / চেতনা হ্রাস" },
      { key: "bun_gt_19", type: "checkbox", labelEn: "BUN > 19 mg/dL", labelBn: "BUN > ১৯ mg/dL" },
      { key: "bp_low", type: "checkbox", labelEn: "SBP < 90 or DBP <= 60 mmHg", labelBn: "SBP < ৯০ বা DBP <= ৬০ mmHg" },
      { key: "age_ge_65", type: "checkbox", labelEn: "Patient Age >= 65 years", labelBn: "রোগীর বয়স >= ৬৫ বছর" },
    ],
  },
  Cardiology: {
    department: "Cardiology",
    titleEn: "Cardiology Specialist Examination",
    titleBn: "কার্ডিওলজি বিশেষজ্ঞ পরীক্ষা",
    fields: [
      { key: "bp_mmhg", type: "text", labelEn: "BP (mmHg)", labelBn: "রক্তচাপ (mmHg)", placeholderEn: "e.g. 138/86" },
      { key: "hr_rhythm", type: "text", labelEn: "HR / Rhythm", labelBn: "হৃদস্পন্দন / ছন্দ", placeholderEn: "e.g. 88 bpm, regular" },
      { key: "nyha_class", type: "select", labelEn: "NYHA Class", labelBn: "NYHA শ্রেণি", options: ["Class I", "Class II", "Class III", "Class IV"] },
      { key: "lvef_pct", type: "number", labelEn: "LVEF (%)", labelBn: "LVEF (%)", placeholderEn: "e.g. 45" },
      { key: "ecg_interpretation", type: "text", labelEn: "ECG Interpretation", labelBn: "ECG বিশ্লেষণ", placeholderEn: "e.g. Sinus rhythm, ST-T changes" },
      { key: "troponin_bnp_status", type: "text", labelEn: "Troponin / BNP Status", labelBn: "ট্রোপোনিন / BNP অবস্থা", placeholderEn: "e.g. Negative / Pending" },
    ],
  },
  "Endocrinology & Metabolism": {
    department: "Endocrinology & Metabolism",
    titleEn: "Endocrinology & Metabolism Examination",
    titleBn: "এন্ডোক্রিনোলজি বিশেষজ্ঞ পরীক্ষা",
    fields: [
      { key: "hba1c_pct", type: "number", labelEn: "HbA1c (%)", labelBn: "HbA1c (%)", placeholderEn: "e.g. 8.4" },
      { key: "glucose_f_pp", type: "text", labelEn: "Fasting / PP Glucose (mg/dL)", labelBn: "খালি পেটে / খাবার পর গ্লুকোজ", placeholderEn: "e.g. 156 / 242" },
      { key: "egfr", type: "number", labelEn: "eGFR (mL/min)", labelBn: "eGFR (mL/min)", placeholderEn: "e.g. 72" },
      { key: "foot_neuropathy", type: "text", labelEn: "Foot Neuropathy Exam", labelBn: "পায়ের স্নায়ু পরীক্ষা", placeholderEn: "e.g. Monofilament intact" },
      { key: "retinopathy_screen", type: "text", labelEn: "Retinopathy Screen", labelBn: "রেটিনোপ্যাথি স্ক্রিন", placeholderEn: "e.g. Fundus normal / referred" },
    ],
  },
  Neurology: {
    department: "Neurology",
    titleEn: "Neurology Specialist Examination",
    titleBn: "নিউরোলজি বিশেষজ্ঞ পরীক্ষা",
    fields: [
      { key: "gcs_score", type: "number", labelEn: "GCS (3–15)", labelBn: "GCS (৩–১৫)", placeholderEn: "e.g. 15" },
      { key: "motor_deficit", type: "text", labelEn: "Motor Deficit (L/R)", labelBn: "মোটর দুর্বলতা (বাম/ডান)", placeholderEn: "e.g. Power 5/5 all limbs" },
      { key: "cranial_nerves", type: "text", labelEn: "Cranial Nerves", labelBn: "ক্র্যানিয়াল নার্ভ", placeholderEn: "e.g. II–XII intact" },
      { key: "ct_mri_summary", type: "text", labelEn: "CT / MRI Summary", labelBn: "CT / MRI সারসংক্ষেপ", placeholderEn: "e.g. No acute infarct" },
    ],
  },
  Pediatrics: {
    department: "Pediatrics",
    titleEn: "Pediatrics Specialist Examination",
    titleBn: "শিশুরোগ বিশেষজ্ঞ পরীক্ষা",
    fields: [
      {
        key: "weight_kg",
        type: "number",
        labelEn: "Weight (kg)",
        labelBn: "ওজন (কেজি)",
        placeholderEn: "e.g. 14.5",
        helperEn: "Verify weight-based (mg/kg) pediatric dosing before prescribing.",
        helperBn: "ওষুধ লেখার আগে ওজন অনুযায়ী (mg/kg) মাত্রা যাচাই করুন।",
      },
      { key: "immunization_status", type: "text", labelEn: "Immunization Status", labelBn: "টিকাকরণের অবস্থা", placeholderEn: "e.g. Up to date for age" },
      { key: "hydration_danger_signs", type: "text", labelEn: "Hydration / Danger Signs", labelBn: "হাইড্রেশন / বিপদ চিহ্ন", placeholderEn: "e.g. Alert, good oral intake" },
    ],
  },
  "Gynecology & Obstetrics": {
    department: "Gynecology & Obstetrics",
    titleEn: "Gynecology & Obstetrics Examination",
    titleBn: "স্ত্রীরোগ ও প্রসূতি বিশেষজ্ঞ পরীক্ষা",
    fields: [
      { key: "lmp_gestational_age", type: "text", labelEn: "LMP / Gestational Age", labelBn: "LMP / গর্ভকালীন সপ্তাহ", placeholderEn: "e.g. 28w 3d" },
      { key: "gp_status", type: "text", labelEn: "G/P Status", labelBn: "G/P অবস্থা", placeholderEn: "e.g. G2P1L1" },
      { key: "fhr_bpm", type: "number", labelEn: "FHR (bpm)", labelBn: "ভ্রূণের হৃদস্পন্দন (bpm)", placeholderEn: "e.g. 144" },
      {
        key: "bp_proteinuria",
        type: "text",
        labelEn: "BP + Urine Proteinuria",
        labelBn: "রক্তচাপ ও প্রস্রাবে প্রোটিন",
        placeholderEn: "e.g. 140/90, Urine albumin 1+",
        helperEn: "If BP >= 140/90 or proteinuria is present, evaluate for preeclampsia.",
        helperBn: "রক্তচাপ >= ১৪০/৯০ বা প্রোটিন থাকলে প্রি-এক্লাম্পসিয়া যাচাই করুন।",
      },
    ],
  },
};

const FALLBACK_SPECIALIST_CONFIG: Omit<SpecialistExamConfig, "department"> = {
  titleEn: "Specialist Focused Examination",
  titleBn: "বিশেষজ্ঞ পরীক্ষা",
  fields: [
    { key: "key_exam_finding", type: "text", labelEn: "Key Exam Finding", labelBn: "মূল পরীক্ষার ফলাফল", placeholderEn: "Focused clinical finding" },
    { key: "severity_stage", type: "text", labelEn: "Severity / Stage", labelBn: "তীব্রতা / পর্যায়", placeholderEn: "Mild / Moderate / Severe or stage" },
    { key: "targeted_advice", type: "text", labelEn: "Targeted Advice / Follow-up", labelBn: "বিশেষ পরামর্শ / ফলো-আপ", placeholderEn: "Specific specialist follow-up plan" },
  ],
};

export function getSpecialistExamConfig(
  department?: string | null
): SpecialistExamConfig | null {
  const normalized = normalizeDepartmentName(department);
  if (!normalized || normalized === "General Medicine") {
    return null;
  }
  if (DEPARTMENT_CONFIGS[normalized]) {
    return DEPARTMENT_CONFIGS[normalized];
  }
  return {
    department: normalized,
    ...FALLBACK_SPECIALIST_CONFIG,
  };
}
