import { useEffect, useMemo, useState } from "react";
import {
  Activity, AlertCircle, AlertTriangle, ArrowRight, Check, CheckCircle2,
  ChevronDown, ClipboardList, Clock3, FileImage, HeartPulse, Hospital,
  Languages, LoaderCircle, LockKeyhole, LogOut, Plus, RefreshCw, ShieldCheck,
  Sparkles, Stethoscope, Trash2, Upload, X,
} from "lucide-react";
import { apiError } from "./apiError.js";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const SESSION_TOKEN_KEY = "swasthyasetu_token";
const HOSPITALS = [
  "Burdwan District Hospital",
  "SSKM Hospital Kolkata",
  "NRS Medical College",
  "Medical College Kolkata",
];
const COPY = {
  en: {
    eyebrow: "CARE, CARRIED FORWARD", title: "The next hospital shouldn't start from zero.",
    intro: "A private, patient-controlled clinical handoff for care that moves with you.",
    signin: "Sign in to your care space", username: "Username", password: "Password",
    demo: "Demo accounts: rahul_das / anita_roy · password: demo123",
    continue: "Continue securely", signout: "Sign out", hospital: "Current hospital",
    tabs: ["Record visit", "Doctor brief", "Memory vault"], recordTitle: "Add a verified visit",
    recordIntro: "Only facts you confirm are saved. Your private memory is never shared with another patient.",
    visitDate: "Visit date", diagnosis: "Diagnosis", diagnosisPh: "Clinician-recorded diagnosis",
    medicines: "Medicines", medName: "Medicine name", dose: "Dose (optional)",
    allergies: "Known allergies", allergiesPh: "Separate allergies with commas",
    tests: "Lab tests done", testName: "Test name", testDate: "Test date", result: "Key result (optional)",
    addTest: "Add test", consent: "I consent to store my test medical history in my private Geniffy space.",
    save: "Save to patient memory", upload: "Extract from prescription photo",
    uploadHint: "JPEG, PNG or WebP · max 8 MB · review extracted fields before saving",
    briefTitle: "Arrive informed. Continue care.", briefIntro: "Retrieve relevant history before the next clinical decision.",
    reason: "Reason for visit", reasonPh: "e.g. Fever and throat infection",
    loadBrief: "Load 30-second brief", allergiesLabel: "Critical allergies",
    medsLabel: "Active medications", testsLabel: "Recent lab tests",
    summary: "2-line clinical summary", noKnown: "No allergy information recorded",
    noMeds: "No medicines found in memory", noTests: "No recent tests found",
    stopChange: "Stop / change dose", proposal: "New prescription or test",
    proposalPh: "e.g. Amoxicillin 500mg or Complete Blood Count (CBC)",
    medicine: "Medicine", test: "Test", check: "Check & prescribe",
    saveReviewed: "Save reviewed item", consentShort: "I consent to save this reviewed clinical action to my private memory.",
    vaultTitle: "Your memory, in your view.", vaultIntro: "Review and correct what your care space remembers.",
    refresh: "Refresh memories", correct: "Correct", correction: "Correction text",
    saveCorrection: "Save correction", emptyVault: "No stored memories yet.",
    forget: "Delete my entire history (Forget Me)", forgetConfirm: "This permanently deletes all memories in your private space. This cannot be undone. Continue?",
    cancel: "Cancel", confirmDelete: "Delete entire history", language: "বাংলা",
    loading: "Loading…", saving: "Saving…", extracting: "Reading image…",
    alertHeader: "Review before proceeding", safe: "No conflict detected in available memory. Verify with the patient before prescribing.",
    signInError: "Unable to sign in.", missing: "Please complete the required fields.",
    success: "Saved to private patient memory.", working: "Checking patient memory…",
    hospitalNote: "Patient memory remains isolated to this signed-in account.",
  },
  bn: {
    eyebrow: "চিকিৎসার ধারাবাহিকতা", title: "নতুন হাসপাতালে যেন আবার শূন্য থেকে শুরু না হয়।",
    intro: "হাসপাতাল বদলালেও আপনার সঙ্গে থাকবে ব্যক্তিগত, রোগী-নিয়ন্ত্রিত চিকিৎসার তথ্য।",
    signin: "আপনার চিকিৎসা স্পেসে সাইন ইন করুন", username: "ব্যবহারকারীর নাম", password: "পাসওয়ার্ড",
    demo: "ডেমো অ্যাকাউন্ট: rahul_das / anita_roy · পাসওয়ার্ড: demo123",
    continue: "নিরাপদে এগিয়ে যান", signout: "সাইন আউট", hospital: "বর্তমান হাসপাতাল",
    tabs: ["ভিজিট লিখুন", "ডাক্তারের সংক্ষিপ্ত বিবরণ", "মেমরি ভল্ট"], recordTitle: "যাচাইকৃত ভিজিট যোগ করুন",
    recordIntro: "আপনার নিশ্চিত করা তথ্যই শুধু সংরক্ষিত হবে। আপনার ব্যক্তিগত তথ্য অন্য রোগীর সঙ্গে ভাগ করা হয় না।",
    visitDate: "ভিজিটের তারিখ", diagnosis: "রোগ নির্ণয়", diagnosisPh: "চিকিৎসকের নথিভুক্ত রোগ নির্ণয়",
    medicines: "ওষুধ", medName: "ওষুধের নাম", dose: "মাত্রা (ঐচ্ছিক)",
    allergies: "জানা অ্যালার্জি", allergiesPh: "কমা দিয়ে আলাদা করুন",
    tests: "সম্পন্ন ল্যাব পরীক্ষা", testName: "পরীক্ষার নাম", testDate: "পরীক্ষার তারিখ", result: "ফলাফল (ঐচ্ছিক)",
    addTest: "পরীক্ষা যোগ করুন", consent: "আমি আমার পরীক্ষামূলক চিকিৎসার ইতিহাস ব্যক্তিগত Geniffy স্পেসে সংরক্ষণে সম্মতি দিচ্ছি।",
    save: "রোগীর মেমরিতে সংরক্ষণ", upload: "প্রেসক্রিপশনের ছবি থেকে তথ্য নিন",
    uploadHint: "JPEG, PNG বা WebP · সর্বোচ্চ ৮ MB · সংরক্ষণের আগে তথ্য যাচাই করুন",
    briefTitle: "তথ্যসহ আসুন। চিকিৎসা চালিয়ে যান।", briefIntro: "পরবর্তী সিদ্ধান্তের আগে প্রাসঙ্গিক ইতিহাস দেখুন।",
    reason: "ভিজিটের কারণ", reasonPh: "যেমন: জ্বর এবং গলার সংক্রমণ",
    loadBrief: "৩০ সেকেন্ডের বিবরণ দেখুন", allergiesLabel: "গুরুত্বপূর্ণ অ্যালার্জি",
    medsLabel: "চলমান ওষুধ", testsLabel: "সাম্প্রতিক ল্যাব পরীক্ষা",
    summary: "২ লাইনের ক্লিনিক্যাল সারাংশ", noKnown: "অ্যালার্জির তথ্য নথিভুক্ত নেই",
    noMeds: "মেমরিতে ওষুধ পাওয়া যায়নি", noTests: "সাম্প্রতিক পরীক্ষা পাওয়া যায়নি",
    stopChange: "বন্ধ / মাত্রা পরিবর্তন", proposal: "নতুন প্রেসক্রিপশন বা পরীক্ষা",
    proposalPh: "যেমন: Amoxicillin 500mg অথবা CBC",
    medicine: "ওষুধ", test: "পরীক্ষা", check: "যাচাই ও প্রেসক্রাইব",
    saveReviewed: "যাচাইকৃত তথ্য সংরক্ষণ", consentShort: "আমি এই যাচাইকৃত চিকিৎসার পদক্ষেপ ব্যক্তিগত মেমরিতে সংরক্ষণে সম্মতি দিচ্ছি।",
    vaultTitle: "আপনার মেমরি, আপনার নিয়ন্ত্রণে।", vaultIntro: "আপনার চিকিৎসা স্পেসের তথ্য দেখুন ও সংশোধন করুন।",
    refresh: "মেমরি রিফ্রেশ", correct: "সংশোধন", correction: "সংশোধিত তথ্য",
    saveCorrection: "সংশোধন সংরক্ষণ", emptyVault: "এখনও কোনো মেমরি সংরক্ষিত নেই।",
    forget: "আমার সম্পূর্ণ ইতিহাস মুছে দিন (Forget Me)", forgetConfirm: "এটি আপনার ব্যক্তিগত স্পেসের সব মেমরি স্থায়ীভাবে মুছে দেবে। এটি ফেরানো যাবে না। এগোবেন?",
    cancel: "বাতিল", confirmDelete: "সম্পূর্ণ ইতিহাস মুছুন", language: "English",
    loading: "লোড হচ্ছে…", saving: "সংরক্ষণ হচ্ছে…", extracting: "ছবি পড়া হচ্ছে…",
    alertHeader: "এগোনোর আগে যাচাই করুন", safe: "উপলব্ধ মেমরিতে কোনো সংঘাত পাওয়া যায়নি। প্রেসক্রাইবের আগে রোগীর সঙ্গে যাচাই করুন।",
    signInError: "সাইন ইন করা যায়নি।", missing: "প্রয়োজনীয় তথ্য পূরণ করুন।",
    success: "ব্যক্তিগত রোগী মেমরিতে সংরক্ষিত হয়েছে।", working: "রোগীর মেমরি যাচাই হচ্ছে…",
    hospitalNote: "রোগীর মেমরি শুধু এই সাইন-ইন করা অ্যাকাউন্টের জন্য।",
  },
};

function today() {
  return new Date().toISOString().slice(0, 10);
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(SESSION_TOKEN_KEY) || "");
  const [profile, setProfile] = useState(null);
  const [language, setLanguage] = useState("en");
  const [hospital, setHospital] = useState(HOSPITALS[0]);
  const [tab, setTab] = useState(0);
  const [toast, setToast] = useState(null);
  const [busy, setBusy] = useState("");
  const t = COPY[language];
  const [login, setLogin] = useState({ username: "rahul_das", password: "demo123" });
  const [visit, setVisit] = useState({
    date: today(), diagnosis: "", medicines: [{ name: "", dose: "" }],
    allergies: "", tests: [{ name: "", date: today(), result: "" }], consent: false,
  });
  const [briefInput, setBriefInput] = useState({ reason: "", language: "en" });
  const [brief, setBrief] = useState(null);
  const [proposal, setProposal] = useState("");
  const [kind, setKind] = useState("medicine");
  const [review, setReview] = useState(null);
  const [continueConsent, setContinueConsent] = useState(false);
  const [memories, setMemories] = useState([]);
  const [editingMemory, setEditingMemory] = useState(null);
  const [correction, setCorrection] = useState("");
  const [forgetOpen, setForgetOpen] = useState(false);

  const headers = useMemo(
    () => ({ Authorization: `Bearer ${token}`, "Content-Type": "application/json" }),
    [token],
  );

  useEffect(() => {
    if (!token) return;
    fetch(`${API}/api/auth/me`, { headers })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(apiError(data));
        setProfile(data);
      })
      .catch(() => {
        sessionStorage.removeItem(SESSION_TOKEN_KEY);
        setToken("");
      });
  }, [token, headers]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 4200);
    return () => clearTimeout(timer);
  }, [toast]);

  async function request(path, options = {}) {
    const requestHeaders = { ...headers, ...(options.headers || {}) };
    if (options.body instanceof FormData) delete requestHeaders["Content-Type"];
    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: requestHeaders,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(apiError(data));
    return data;
  }

  async function signIn(event) {
    event.preventDefault();
    setBusy("login");
    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(login),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(apiError(data));
      sessionStorage.setItem(SESSION_TOKEN_KEY, data.access_token);
      setToken(data.access_token);
      setProfile({ user_id: data.user_id, display_name: data.display_name });
    } catch (error) {
      setToast({ type: "error", text: error.message || t.signInError });
    } finally {
      setBusy("");
    }
  }

  function signOut() {
    sessionStorage.removeItem(SESSION_TOKEN_KEY);
    setToken("");
    setProfile(null);
    setBrief(null);
    setMemories([]);
  }

  async function saveVisit(event) {
    event.preventDefault();
    if (!visit.consent || !visit.date) return setToast({ type: "error", text: t.missing });
    setBusy("save");
    try {
      const data = await request("/api/visits", {
        method: "POST",
        body: JSON.stringify({
          consent: visit.consent, hospital, visit_date: visit.date,
          diagnosis: visit.diagnosis,
          medicines: visit.medicines.filter((item) => item.name.trim()),
          allergies: visit.allergies.split(",").map((item) => item.trim()).filter(Boolean),
          tests: visit.tests.filter((item) => item.name.trim()).map((item) => ({
            ...item, date: item.date || null,
          })),
        }),
      });
      setToast({ type: "success", text: data.message || t.success });
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function uploadPrescription(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setBusy("ocr");
    try {
      const data = await request("/api/prescription/ocr", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: (() => { const body = new FormData(); body.append("file", file); return body; })(),
      });
      setVisit((current) => ({
        ...current,
        diagnosis: data.diagnosis || current.diagnosis,
        medicines: Array.isArray(data.medicines) && data.medicines.length
          ? data.medicines.map((item) => ({ name: item.name || "", dose: item.dose || "" }))
          : current.medicines,
        allergies: Array.isArray(data.allergies) && data.allergies.length
          ? data.allergies.join(", ") : current.allergies,
        tests: Array.isArray(data.tests) && data.tests.length
          ? data.tests.map((item) => ({
            name: item.name || "", date: item.date || today(), result: item.result || "",
          })) : current.tests,
      }));
      setToast({ type: "success", text: language === "bn" ? "তথ্য এসেছে—সংরক্ষণের আগে যাচাই করুন।" : "Fields extracted. Review them before saving." });
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function loadBrief(event) {
    event.preventDefault();
    if (!briefInput.reason.trim()) return setToast({ type: "error", text: t.missing });
    setBusy("brief");
    setReview(null);
    try {
      const data = await request("/api/brief", {
        method: "POST",
        body: JSON.stringify({ ...briefInput, hospital, language }),
      });
      setBrief(data);
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function checkProposal(event) {
    event.preventDefault();
    if (!proposal.trim()) return setToast({ type: "error", text: t.missing });
    setBusy("check");
    try {
      const data = await request("/api/check", {
        method: "POST",
        body: JSON.stringify({ proposal, kind, reason: briefInput.reason, language }),
      });
      setReview(data);
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function saveReviewed() {
    if (!continueConsent) return setToast({ type: "error", text: t.missing });
    setBusy("continue");
    try {
      const data = await request("/api/continue", {
        method: "POST",
        body: JSON.stringify({
          proposal, kind, reason: briefInput.reason, language, hospital,
          visit_date: today(), consent: continueConsent,
        }),
      });
      if (data.status === "review_required") {
        setReview(data.review);
        setToast({ type: "error", text: t.alertHeader });
      } else {
        setReview({ ...review, saved: true });
        setToast({ type: "success", text: data.message || t.success });
      }
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function loadMemories() {
    setBusy("vault");
    try {
      const data = await request("/api/memory");
      setMemories(Array.isArray(data.memories) ? data.memories : []);
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  useEffect(() => {
    if (profile && tab === 2) loadMemories();
    // Load on opening the vault; the refresh button is explicit thereafter.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile, tab]);

  async function saveCorrection(event) {
    event.preventDefault();
    if (!correction.trim()) return;
    setBusy("correct");
    try {
      const data = await request(`/api/memory/${encodeURIComponent(editingMemory)}`, {
        method: "PATCH",
        body: JSON.stringify({ consent: true, corrected_text: correction }),
      });
      setToast({ type: "success", text: data.message });
      setEditingMemory(null);
      setCorrection("");
      await loadMemories();
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function forgetHistory() {
    setBusy("forget");
    try {
      await request("/api/memory", {
        method: "DELETE", body: JSON.stringify({ confirmation: "FORGET" }),
      });
      setMemories([]);
      setBrief(null);
      setReview(null);
      setForgetOpen(false);
      setToast({ type: "success", text: language === "bn" ? "আপনার ইতিহাস মুছে ফেলা হয়েছে।" : "Your patient history has been deleted." });
    } catch (error) {
      setToast({ type: "error", text: error.message });
    } finally {
      setBusy("");
    }
  }

  async function stopOrChange(item) {
    const text = window.prompt(
      language === "bn"
        ? "কী সংশোধন করতে হবে? উদাহরণ: Amoxicillin 500mg বন্ধ করুন।"
        : "Enter the clinician-verified change, e.g. Stop Amoxicillin 500mg.",
    );
    if (!text?.trim()) return;
    try {
      await request("/api/memory/medication-correction", {
        method: "POST",
        body: JSON.stringify({
          consent: true, medication: item.name, corrected_text: text.trim(),
        }),
      });
      setToast({ type: "success", text: language === "bn" ? "সংশোধন পাঠানো হয়েছে।" : "Correction sent to patient memory." });
      if (tab === 2) await loadMemories();
    } catch (error) {
      setToast({ type: "error", text: error.message });
    }
  }

  if (!profile) {
    return (
      <main className="signin-shell">
        <section className="signin-aside">
          <div className="brand"><span className="brand-mark"><HeartPulse size={22} /></span><span>Swasthya<span className="brand-light">Setu</span></span></div>
          <div className="signin-copy">
            <p className="eyebrow">{t.eyebrow}</p>
            <h1>{t.title}</h1>
            <p>{t.intro}</p>
            <div className="trust-line"><ShieldCheck size={18} /> Patient-controlled · Private by design · Built for handoffs</div>
          </div>
          <div className="aside-orbit orbit-one" /><div className="aside-orbit orbit-two" />
          <span className="aside-caption">CONTINUITY IS A CLINICAL FEATURE</span>
        </section>
        <section className="signin-panel">
          <div className="language-control"><Languages size={16} /><button onClick={() => setLanguage(language === "en" ? "bn" : "en")}>{t.language}</button></div>
          <form className="signin-card" onSubmit={signIn}>
            <div className="signin-icon"><LockKeyhole size={21} /></div>
            <p className="eyebrow">PATIENT TEST SPACE</p>
            <h2>{t.signin}</h2>
            <label>{t.username}<input autoComplete="username" value={login.username} onChange={(event) => setLogin({ ...login, username: event.target.value })} /></label>
            <label>{t.password}<input type="password" autoComplete="current-password" value={login.password} onChange={(event) => setLogin({ ...login, password: event.target.value })} /></label>
            <button className="button primary full" disabled={busy === "login"}>{busy === "login" ? <LoaderCircle className="spin" size={17} /> : null}{t.continue}<ArrowRight size={17} /></button>
            <p className="demo-hint">{t.demo}</p>
            <p className="safety-note"><ShieldCheck size={15} /> Demo-only accounts. Do not enter real patient data.</p>
          </form>
        </section>
        <Toast toast={toast} onClose={() => setToast(null)} />
      </main>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={(event) => event.preventDefault()}><span className="brand-mark"><HeartPulse size={21} /></span><span>Swasthya<span className="brand-light">Setu</span></span></a>
        <div className="topbar-right">
          <label className="hospital-picker"><Hospital size={16} /><span className="sr-only">{t.hospital}</span><select value={hospital} onChange={(event) => setHospital(event.target.value)}>{HOSPITALS.map((name) => <option key={name}>{name}</option>)}</select><ChevronDown size={14} /></label>
          <span className="top-divider" />
          <button className="language-button" onClick={() => setLanguage(language === "en" ? "bn" : "en")}><Languages size={16} />{t.language}</button>
          <button className="account-button" onClick={signOut} title={t.signout}><span className="avatar">{profile.display_name?.[0]}</span><span className="account-name">{profile.display_name}</span><LogOut size={15} /></button>
        </div>
      </header>
      <main className="workspace">
        <div className="page-heading">
          <div><p className="eyebrow">{t.eyebrow}</p><h1>{t.title}</h1><p>{t.intro}</p></div>
          <div className="privacy-chip"><ShieldCheck size={17} /><span>PRIVATE SPACE<br /><b>{profile.user_id}</b></span></div>
        </div>
        <nav className="tabs" aria-label="Clinical workflow">
          {t.tabs.map((label, index) => {
            const Icon = [ClipboardList, Stethoscope, ShieldCheck][index];
            return <button key={label} className={`tab ${tab === index ? "active" : ""}`} onClick={() => setTab(index)}><Icon size={17} /><span>{label}</span><span className="tab-index">0{index + 1}</span></button>;
          })}
        </nav>
        {tab === 0 && (
          <section className="content-card">
            <div className="section-head"><div className="head-icon teal"><ClipboardList size={20} /></div><div><h2>{t.recordTitle}</h2><p>{t.recordIntro}</p></div><span className="verified-badge"><ShieldCheck size={14} /> CLINICIAN VERIFIED</span></div>
            <div className="upload-strip"><div className="upload-icon"><FileImage size={20} /></div><div className="upload-copy"><b>{t.upload}</b><span>{t.uploadHint}</span></div><label className="button secondary upload-button">{busy === "ocr" ? <LoaderCircle className="spin" size={16} /> : <Upload size={16} />}{busy === "ocr" ? t.extracting : t.upload}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={uploadPrescription} hidden /></label></div>
            <form onSubmit={saveVisit}>
              <div className="form-grid">
                <Field label={t.hospital}><div className="readonly-control"><Hospital size={16} />{hospital}</div></Field>
                <Field label={t.visitDate}><input type="date" value={visit.date} onChange={(event) => setVisit({ ...visit, date: event.target.value })} required /></Field>
                <Field label={t.diagnosis} wide><input placeholder={t.diagnosisPh} value={visit.diagnosis} onChange={(event) => setVisit({ ...visit, diagnosis: event.target.value })} /></Field>
                <Field label={t.allergies} wide><input placeholder={t.allergiesPh} value={visit.allergies} onChange={(event) => setVisit({ ...visit, allergies: event.target.value })} /></Field>
              </div>
              <div className="repeat-section"><div className="repeat-heading"><h3>{t.medicines}</h3><span>OPTIONAL</span></div>{visit.medicines.map((item, index) => <div className="repeat-row" key={`med-${index}`}><input placeholder={t.medName} value={item.name} onChange={(event) => setVisit({ ...visit, medicines: visit.medicines.map((med, i) => i === index ? { ...med, name: event.target.value } : med) })} /><input placeholder={t.dose} value={item.dose} onChange={(event) => setVisit({ ...visit, medicines: visit.medicines.map((med, i) => i === index ? { ...med, dose: event.target.value } : med) })} /><button className="icon-button" type="button" aria-label="Remove medicine" onClick={() => setVisit({ ...visit, medicines: visit.medicines.filter((_, i) => i !== index) })}><X size={16} /></button></div>)}<button className="text-button" type="button" onClick={() => setVisit({ ...visit, medicines: [...visit.medicines, { name: "", dose: "" }] })}><Plus size={15} />{language === "bn" ? "আরও ওষুধ যোগ করুন" : "Add another medicine"}</button></div>
              <div className="repeat-section"><div className="repeat-heading"><h3>{t.tests}</h3><span>OPTIONAL</span></div>{visit.tests.map((item, index) => <div className="repeat-row test-row" key={`test-${index}`}><input placeholder={t.testName} value={item.name} onChange={(event) => setVisit({ ...visit, tests: visit.tests.map((test, i) => i === index ? { ...test, name: event.target.value } : test) })} /><input aria-label={t.testDate} type="date" value={item.date} onChange={(event) => setVisit({ ...visit, tests: visit.tests.map((test, i) => i === index ? { ...test, date: event.target.value } : test) })} /><input placeholder={t.result} value={item.result} onChange={(event) => setVisit({ ...visit, tests: visit.tests.map((test, i) => i === index ? { ...test, result: event.target.value } : test) })} /><button className="icon-button" type="button" aria-label="Remove test" onClick={() => setVisit({ ...visit, tests: visit.tests.filter((_, i) => i !== index) })}><X size={16} /></button></div>)}<button className="text-button" type="button" onClick={() => setVisit({ ...visit, tests: [...visit.tests, { name: "", date: today(), result: "" }] })}><Plus size={15} />{t.addTest}</button></div>
              <label className="consent-box"><input type="checkbox" checked={visit.consent} onChange={(event) => setVisit({ ...visit, consent: event.target.checked })} /><span className="checkmark"><Check size={13} /></span><span>{t.consent}</span></label>
              <div className="form-footer"><p><LockKeyhole size={14} /> {t.hospitalNote}</p><button className="button primary" disabled={busy === "save"}>{busy === "save" ? <LoaderCircle className="spin" size={17} /> : <CheckCircle2 size={17} />}{busy === "save" ? t.saving : t.save}</button></div>
            </form>
          </section>
        )}
        {tab === 1 && (
          <section className="content-card">
            <div className="section-head"><div className="head-icon blue"><Stethoscope size={20} /></div><div><h2>{t.briefTitle}</h2><p>{t.briefIntro}</p></div><span className="time-badge"><Clock3 size={14} /> 30-SECOND READ</span></div>
            <form className="brief-form" onSubmit={loadBrief}><Field label={t.hospital}><div className="readonly-control"><Hospital size={16} />{hospital}</div></Field><Field label={t.reason}><input placeholder={t.reasonPh} value={briefInput.reason} onChange={(event) => setBriefInput({ ...briefInput, reason: event.target.value })} required /></Field><button className="button primary" disabled={busy === "brief"}>{busy === "brief" ? <LoaderCircle className="spin" size={17} /> : <Sparkles size={17} />}{busy === "brief" ? t.working : t.loadBrief}</button></form>
            {brief && <div className="brief-results">
              <div className="critical-banner"><div className="alert-symbol"><AlertCircle size={20} /></div><div><span>{t.allergiesLabel.toUpperCase()}</span><strong>{brief.allergies?.length ? brief.allergies.join(" · ") : t.noKnown}</strong></div><span className="critical-tag">CRITICAL</span></div>
              <div className="brief-grid">
                <div className="brief-panel"><div className="panel-title"><span className="panel-icon teal"><Activity size={16} /></span><h3>{t.medsLabel}</h3></div>{brief.medications?.length ? brief.medications.map((med, i) => <div className="brief-item" key={`${med.name}-${i}`}><div><b>{med.name}</b><span>{med.dose}{med.status ? ` · ${med.status}` : ""}</span></div><button className="mini-button" onClick={() => stopOrChange(med)}>{t.stopChange}</button></div>) : <p className="empty-note">{t.noMeds}</p>}</div>
                <div className="brief-panel"><div className="panel-title"><span className="panel-icon amber"><Activity size={16} /></span><h3>{t.testsLabel}</h3></div>{brief.recent_tests?.length ? brief.recent_tests.map((test, i) => <div className="test-item" key={`${test.name}-${i}`}><b>{test.name}</b><span>{[test.date, test.hospital].filter(Boolean).join(" · ")}</span>{test.result && <small>{test.result}</small>}</div>) : <p className="empty-note">{t.noTests}</p>}</div>
              </div>
              <div className="summary-panel"><div className="panel-title"><span className="panel-icon blue"><Sparkles size={16} /></span><h3>{t.summary}</h3></div><p>{brief.summary}</p><details><summary>{language === "bn" ? "মেমরি থেকে পাওয়া নোট" : "Notes retrieved from memory"}</summary><pre>{brief.memory_text}</pre></details></div>
            </div>}
            <div className="divider-label"><span>CONTINUE CARE</span></div>
            <form className="checker-form" onSubmit={checkProposal}>
              <Field label={t.proposal}><div className="proposal-control"><input placeholder={t.proposalPh} value={proposal} onChange={(event) => { setProposal(event.target.value); setReview(null); }} /><select value={kind} onChange={(event) => { setKind(event.target.value); setReview(null); }}><option value="medicine">{t.medicine}</option><option value="test">{t.test}</option></select></div></Field>
              <button className="button dark" disabled={busy === "check"}>{busy === "check" ? <LoaderCircle className="spin" size={17} /> : <ShieldCheck size={17} />}{busy === "check" ? t.working : t.check}</button>
            </form>
            {review && <div className={`review-result ${review.alerts?.length ? "has-alert" : "is-safe"}`}>
              <div className="review-heading">{review.alerts?.length ? <AlertTriangle size={19} /> : <CheckCircle2 size={19} />}<b>{review.alerts?.length ? t.alertHeader : t.safe}</b></div>
              {review.alerts?.map((alert, index) => <div className={`clash-alert ${alert.severity === "red" ? "red" : "amber"}`} key={index}><b>{alert.title}</b><span>{alert.detail}</span></div>)}
              {review.rationale && <p className="review-rationale">{review.rationale}</p>}
              {!review.alerts?.length && !review.saved && <div className="continue-save"><label className="consent-box compact"><input type="checkbox" checked={continueConsent} onChange={(event) => setContinueConsent(event.target.checked)} /><span className="checkmark"><Check size={13} /></span><span>{t.consentShort}</span></label><button className="button primary" onClick={saveReviewed} disabled={busy === "continue"}>{busy === "continue" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.saveReviewed}</button></div>}
              {review.saved && <p className="saved-inline"><CheckCircle2 size={16} />{t.success}</p>}
            </div>}
          </section>
        )}
        {tab === 2 && (
          <section className="content-card">
            <div className="section-head"><div className="head-icon violet"><ShieldCheck size={20} /></div><div><h2>{t.vaultTitle}</h2><p>{t.vaultIntro}</p></div><button className="button secondary refresh-button" onClick={loadMemories} disabled={busy === "vault"}>{busy === "vault" ? <LoaderCircle size={16} className="spin" /> : <RefreshCw size={15} />}{t.refresh}</button></div>
            <div className="vault-meta"><span><LockKeyhole size={14} /> PRIVATE TO {profile.user_id.toUpperCase()}</span><span>{memories.length} {language === "bn" ? "টি মেমরি" : "MEMORIES"}</span></div>
            <div className="memory-list">{memories.length ? memories.map((item, index) => {
              const memoryId = item.id ?? item.memory_id ?? item.memoryId;
              const text = item.text || item.content || item.fact || item.statement || item.quote || JSON.stringify(item, null, 2);
              return <article className="memory-row" key={memoryId ?? index}><div className="memory-dot"><Activity size={15} /></div><div className="memory-body"><p>{text}</p><div className="memory-meta"><span>ID: {memoryId ?? "—"}</span>{item.date && <span>{item.date}</span>}{item.status && <span>{item.status}</span>}</div></div>{memoryId !== undefined && <button className="text-button memory-correct" onClick={() => { setEditingMemory(String(memoryId)); setCorrection(String(text)); }}>{t.correct}</button>}</article>;
            }) : <div className="empty-vault"><div><ShieldCheck size={23} /></div><b>{busy === "vault" ? t.loading : t.emptyVault}</b><span>{t.hospitalNote}</span></div>}</div>
            <div className="forget-zone"><div><b>{t.forget}</b><span>{language === "bn" ? "এই ব্যক্তিগত স্পেসের সব মেমরি স্থায়ীভাবে মুছে যাবে।" : "Permanently remove every memory from this private space."}</span></div><button className="button danger-outline" onClick={() => setForgetOpen(true)}><Trash2 size={16} />{t.forget}</button></div>
          </section>
        )}
        <footer className="app-footer"><span><HeartPulse size={14} /> SwasthyaSetu · Studio1 Buildathon 2026</span><span>Decision support only · Verify with the patient</span></footer>
      </main>
      {editingMemory !== null && <div className="modal-backdrop" role="presentation"><form className="modal-card" onSubmit={saveCorrection}><button className="modal-close" type="button" onClick={() => setEditingMemory(null)}><X size={18} /></button><div className="modal-icon"><RefreshCw size={20} /></div><p className="eyebrow">MEMORY CORRECTION · {editingMemory}</p><h2>{t.correct}</h2><label>{t.correction}<textarea rows="4" value={correction} onChange={(event) => setCorrection(event.target.value)} required /></label><p className="modal-note"><ShieldCheck size={15} /> Corrections preserve an audit trail in Geniffy.</p><button className="button primary full" disabled={busy === "correct"}>{busy === "correct" ? <LoaderCircle size={16} className="spin" /> : <CheckCircle2 size={16} />}{t.saveCorrection}</button></form></div>}
      {forgetOpen && <div className="modal-backdrop" role="presentation"><div className="modal-card confirm-card"><button className="modal-close" onClick={() => setForgetOpen(false)}><X size={18} /></button><div className="modal-icon danger"><Trash2 size={20} /></div><p className="eyebrow danger-text">PERMANENT ACTION</p><h2>{t.forget}</h2><p className="confirm-copy">{t.forgetConfirm}</p><div className="modal-actions"><button className="button secondary" onClick={() => setForgetOpen(false)}>{t.cancel}</button><button className="button danger" onClick={forgetHistory} disabled={busy === "forget"}>{busy === "forget" ? <LoaderCircle size={16} className="spin" /> : <Trash2 size={16} />}{t.confirmDelete}</button></div></div></div>}
      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}

function Field({ label, wide, children }) {
  return <label className={`field ${wide ? "wide" : ""}`}><span>{label}</span>{children}</label>;
}

function Toast({ toast, onClose }) {
  if (!toast) return null;
  return <div className={`toast ${toast.type === "error" ? "toast-error" : "toast-success"}`} role="status">{toast.type === "error" ? <AlertCircle size={18} /> : <CheckCircle2 size={18} />}<span>{toast.text}</span><button onClick={onClose} aria-label="Close notification"><X size={16} /></button></div>;
}
