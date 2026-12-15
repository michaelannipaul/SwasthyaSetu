import { useCallback, useEffect, useState } from "react";
import {
  Activity, AlertCircle, CheckCircle2, Clock3, HeartPulse, Hospital,
  Languages, LoaderCircle, LockKeyhole, LogOut, RefreshCw, ShieldCheck,
  Stethoscope, Trash2, Upload, UserRound, X,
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
const DEPARTMENTS = [
  "General Medicine", "Pulmonology", "Cardiology", "ENT", "Orthopedics",
  "Dermatology", "Gastroenterology",
];
const DEMO_ACCOUNTS = [
  { role: "patient", username: "rahul_das", name: "Rahul Das" },
  { role: "patient", username: "anita_roy", name: "Anita Roy" },
  { role: "doctor", username: "dr_burdwan", name: "Dr. Sen" },
  { role: "doctor", username: "dr_sskm", name: "Dr. Chatterjee" },
];
const TEXT = {
  en: {
    tagline: "Care, carried forward", title: "The next hospital shouldn't start from zero.",
    intro: "OPD booking and patient-controlled clinical continuity, in one place.",
    signIn: "Sign in", create: "Create account", username: "Username", fullName: "Full name",
    password: "Password", role: "I am a", patient: "Patient", doctor: "Doctor",
    hospital: "Hospital", department: "Department", continue: "Continue securely",
    register: "Create account", demo: "Demo accounts · password: demo123",
    language: "বাংলা", signOut: "Sign out", triageTitle: "AI symptom triage & OPD booking",
    symptoms: "Describe your symptoms", symptomHint: "English or বাংলা",
    findDepartment: "Find OPD department", recommended: "Recommended department",
    keywords: "Extracted symptom keywords", reason: "Why this department",
    disclaimer: "OPD routing only — not a medical prescription or diagnosis.",
    book: "Book OPD", bookings: "My bookings", memoryVault: "Geniffy Memory Vault",
    noBookings: "No OPD visits booked yet.", noMemories: "No stored memories yet.",
    upcoming: "Booked", completed: "Completed", viewMemory: "Refresh memories",
    forget: "Forget all memory", forgetConfirm: "Permanently delete your entire Geniffy memory?",
    queue: "OPD queue", noQueue: "No booked patients in this queue.",
    selectPatient: "Select a patient to open their clinical brief.",
    brief: "30-second Geniffy brief", allergies: "Allergies", meds: "Active medications",
    labs: "Recent labs", safety: "Safety checks", redCheck: "Recorded allergies — verify before care.",
    amberCheck: "Confirm allergy and medication details with the patient.",
    visitNotes: "Visit notes", prescribedMeds: "Prescribed medicines (one per line)",
    report: "Prescription or lab report", completeVisit: "Save to Geniffy & complete visit",
    consent: "I confirm the patient agreed to save these visit facts to their Geniffy history.",
    saved: "Visit saved to Geniffy and marked completed.", loading: "Loading…",
    error: "Something went wrong.", emptyBrief: "No verified clinical history is available.",
    created: "Account created.", invalid: "Please complete the required fields.",
    status: "Status", symptomsCol: "Symptoms", keywordsEmpty: "No keywords",
    outsideHospital: "Only the doctor's assigned hospital can be opened.",
    privacyNote: "Your clinical memory remains private to your Geniffy space.",
  },
  bn: {
    tagline: "চিকিৎসার ধারাবাহিকতা", title: "নতুন হাসপাতালে যেন আবার শূন্য থেকে শুরু না হয়।",
    intro: "OPD বুকিং এবং রোগী-নিয়ন্ত্রিত চিকিৎসার ধারাবাহিকতা—এক জায়গায়।",
    signIn: "সাইন ইন", create: "অ্যাকাউন্ট তৈরি", username: "ব্যবহারকারীর নাম",
    fullName: "পুরো নাম", password: "পাসওয়ার্ড", role: "আমি একজন",
    patient: "রোগী", doctor: "চিকিৎসক", hospital: "হাসপাতাল", department: "বিভাগ",
    continue: "নিরাপদে এগিয়ে যান", register: "অ্যাকাউন্ট তৈরি",
    demo: "ডেমো অ্যাকাউন্ট · পাসওয়ার্ড: demo123", language: "English",
    signOut: "সাইন আউট", triageTitle: "AI উপসর্গ যাচাই ও OPD বুকিং",
    symptoms: "আপনার উপসর্গ লিখুন", symptomHint: "English অথবা বাংলা",
    findDepartment: "OPD বিভাগ খুঁজুন", recommended: "প্রস্তাবিত বিভাগ",
    keywords: "উপসর্গের চিহ্নিত শব্দ", reason: "বিভাগের কারণ",
    disclaimer: "শুধু OPD বিভাগ নির্বাচন—চিকিৎসা নির্ণয় বা প্রেসক্রিপশন নয়।",
    book: "OPD বুক করুন", bookings: "আমার বুকিং", memoryVault: "Geniffy মেমরি ভল্ট",
    noBookings: "এখনও কোনো OPD ভিজিট বুক করা হয়নি।", noMemories: "এখনও কোনো মেমরি নেই।",
    upcoming: "বুক করা", completed: "সম্পন্ন", viewMemory: "মেমরি রিফ্রেশ",
    forget: "সব মেমরি ভুলে যান", forgetConfirm: "আপনার সম্পূর্ণ Geniffy মেমরি স্থায়ীভাবে মুছবেন?",
    queue: "OPD সারি", noQueue: "এই সারিতে কোনো বুক করা রোগী নেই।",
    selectPatient: "ক্লিনিক্যাল বিবরণ দেখতে একজন রোগী নির্বাচন করুন।",
    brief: "৩০ সেকেন্ডের Geniffy বিবরণ", allergies: "অ্যালার্জি",
    meds: "চলমান ওষুধ", labs: "সাম্প্রতিক ল্যাব", safety: "নিরাপত্তা যাচাই",
    redCheck: "নথিভুক্ত অ্যালার্জি — চিকিৎসার আগে যাচাই করুন।",
    amberCheck: "রোগীর সঙ্গে অ্যালার্জি ও ওষুধের তথ্য নিশ্চিত করুন।",
    visitNotes: "ভিজিটের নোট", prescribedMeds: "প্রেসক্রাইব করা ওষুধ (প্রতি লাইনে একটি)",
    report: "প্রেসক্রিপশন বা ল্যাব রিপোর্ট", completeVisit: "Geniffy-তে সংরক্ষণ ও ভিজিট সম্পন্ন",
    consent: "রোগী এই তথ্য Geniffy-তে সংরক্ষণে সম্মতি দিয়েছেন বলে নিশ্চিত করছি।",
    saved: "ভিজিট Geniffy-তে সংরক্ষিত এবং সম্পন্ন হয়েছে।", loading: "লোড হচ্ছে…",
    error: "সমস্যা হয়েছে।", emptyBrief: "যাচাইকৃত চিকিৎসার ইতিহাস নেই।",
    created: "অ্যাকাউন্ট তৈরি হয়েছে।", invalid: "প্রয়োজনীয় তথ্য পূরণ করুন।",
    status: "অবস্থা", symptomsCol: "উপসর্গ", keywordsEmpty: "কোনো শব্দ নেই",
    outsideHospital: "শুধু চিকিৎসকের নির্ধারিত হাসপাতালের রোগী খোলা যাবে।",
    privacyNote: "আপনার চিকিৎসার মেমরি আপনার Geniffy স্পেসেই ব্যক্তিগত থাকে।",
  },
};

function splitList(value) {
  return value.split(/\r?\n|,/).map((part) => part.trim()).filter(Boolean);
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(SESSION_TOKEN_KEY) || "");
  const [profile, setProfile] = useState(null);
  const [language, setLanguage] = useState("en");
  const [authMode, setAuthMode] = useState("signin");
  const [form, setForm] = useState({
    username: "rahul_das", password: "demo123", full_name: "",
    role: "patient", hospital: HOSPITALS[0], department: DEPARTMENTS[0],
  });
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState("");
  const [symptoms, setSymptoms] = useState("");
  const [triage, setTriage] = useState(null);
  const [hospital, setHospital] = useState(HOSPITALS[0]);
  const [department, setDepartment] = useState(DEPARTMENTS[0]);
  const [appointments, setAppointments] = useState([]);
  const [memories, setMemories] = useState([]);
  const [queueFilter, setQueueFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [brief, setBrief] = useState(null);
  const [visitNotes, setVisitNotes] = useState("");
  const [prescribedMeds, setPrescribedMeds] = useState("");
  const [allergies, setAllergies] = useState("");
  const [report, setReport] = useState(null);
  const [consent, setConsent] = useState(false);
  const t = TEXT[language];

  const request = useCallback(async (path, options = {}) => {
    const headers = { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) };
    if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
    const response = await fetch(`${API}${path}`, { ...options, headers });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(apiError(data));
    return data;
  }, [token]);

  const loadAppointments = useCallback(async () => {
    if (!profile) return;
    const filter = profile.role === "doctor" ? `?hospital=${encodeURIComponent(queueFilter)}` : "";
    const data = await request(`/api/appointments${filter}`);
    setAppointments(data.appointments || []);
  }, [profile, queueFilter, request]);

  const loadMemories = useCallback(async () => {
    const data = await request("/api/memory");
    setMemories(data.memories || []);
  }, [request]);

  useEffect(() => {
    if (!token) return;
    request("/api/auth/me")
      .then(setProfile)
      .catch(() => {
        sessionStorage.removeItem(SESSION_TOKEN_KEY);
        setToken("");
        setProfile(null);
      });
  }, [request, token]);

  useEffect(() => {
    if (!profile) return;
    loadAppointments().catch((error) => setToast(error.message));
    if (profile.role === "patient") loadMemories().catch((error) => setToast(error.message));
  }, [profile, loadAppointments, loadMemories]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(""), 4500);
    return () => clearTimeout(timer);
  }, [toast]);

  function acceptSession(data) {
    sessionStorage.setItem(SESSION_TOKEN_KEY, data.access_token);
    setToken(data.access_token);
    setProfile({
      user_id: data.user_id,
      display_name: data.display_name,
      role: data.role,
      hospital: data.hospital,
      department: data.department,
    });
  }

  async function submitAuth(event) {
    event.preventDefault();
    setBusy("auth");
    try {
      const path = authMode === "signin" ? "/api/auth/login" : "/api/auth/register";
      const payload = authMode === "signin"
        ? { username: form.username, password: form.password }
        : {
          username: form.username, password: form.password, full_name: form.full_name,
          role: form.role, hospital: form.role === "doctor" ? form.hospital : null,
          department: form.role === "doctor" ? form.department : null,
        };
      const data = await request(path, { method: "POST", body: JSON.stringify(payload) });
      acceptSession(data);
      setToast(authMode === "create" ? t.created : "");
    } catch (error) {
      setToast(error.message || t.error);
    } finally {
      setBusy("");
    }
  }

  function signOut() {
    sessionStorage.removeItem(SESSION_TOKEN_KEY);
    setToken("");
    setProfile(null);
    setAppointments([]);
    setMemories([]);
    setSelected(null);
    setBrief(null);
  }

  async function findDepartment(event) {
    event.preventDefault();
    if (!symptoms.trim()) return setToast(t.invalid);
    setBusy("triage");
    try {
      const result = await request("/api/triage", {
        method: "POST",
        body: JSON.stringify({ symptoms, language }),
      });
      setTriage(result);
      setDepartment(result.department);
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function bookOPD() {
    if (!triage) return;
    setBusy("book");
    try {
      await request("/api/appointments", {
        method: "POST",
        body: JSON.stringify({
          hospital, department, symptoms_raw: symptoms,
          extracted_keywords: triage.keywords, triage_summary: triage.reason,
        }),
      });
      setToast(language === "bn" ? "OPD বুকিং সম্পন্ন হয়েছে।" : "OPD visit booked.");
      setSymptoms("");
      setTriage(null);
      await loadAppointments();
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function openPatient(appointment) {
    setSelected(appointment);
    setBrief(null);
    setBusy("brief");
    try {
      const data = await request("/api/brief", {
        method: "POST",
        body: JSON.stringify({
          reason: appointment.symptoms_raw, hospital: appointment.hospital, language,
          patient_username: appointment.patient_username, appointment_id: appointment.id,
        }),
      });
      setBrief(data);
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function completeVisit(event) {
    event.preventDefault();
    if (!selected || !consent) return setToast(t.invalid);
    const body = new FormData();
    body.append("consent", "true");
    body.append("visit_notes", visitNotes);
    body.append("prescribed_meds", JSON.stringify(splitList(prescribedMeds)));
    body.append("allergies", JSON.stringify(splitList(allergies)));
    if (report) body.append("file", report);
    setBusy("complete");
    try {
      await request(`/api/appointments/${selected.id}/complete`, { method: "POST", body });
      setToast(t.saved);
      setSelected(null);
      setBrief(null);
      setVisitNotes("");
      setPrescribedMeds("");
      setAllergies("");
      setReport(null);
      setConsent(false);
      await loadAppointments();
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function forgetMemory() {
    if (!window.confirm(t.forgetConfirm)) return;
    setBusy("forget");
    try {
      await request("/api/memory", {
        method: "DELETE", body: JSON.stringify({ confirmation: "FORGET" }),
      });
      setMemories([]);
      setToast(language === "bn" ? "মেমরি মুছে ফেলা হয়েছে।" : "Geniffy memory forgotten.");
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  if (!profile) {
    return (
      <main className="signin-shell">
        <section className="signin-aside">
          <div className="brand"><span className="brand-mark"><HeartPulse size={22} /></span><span>Swasthya<span className="brand-light">Setu</span></span></div>
          <div className="signin-copy">
            <p className="eyebrow">{t.tagline}</p><h1>{t.title}</h1><p>{t.intro}</p>
            <div className="trust-line"><ShieldCheck size={18} /> Patient-controlled · Private by design</div>
          </div>
          <span className="aside-caption">CONTINUITY IS A CLINICAL FEATURE</span>
        </section>
        <section className="signin-panel">
          <div className="language-control"><Languages size={16} /><button onClick={() => setLanguage(language === "en" ? "bn" : "en")}>{t.language}</button></div>
          <form className="signin-card" onSubmit={submitAuth}>
            <div className="signin-icon"><LockKeyhole size={21} /></div>
            <p className="eyebrow">PATIENT & DOCTOR OPD</p>
            <div className="auth-toggle">
              <button type="button" className={authMode === "signin" ? "active" : ""} onClick={() => setAuthMode("signin")}>{t.signIn}</button>
              <button type="button" className={authMode === "create" ? "active" : ""} onClick={() => setAuthMode("create")}>{t.create}</button>
            </div>
            {authMode === "create" && <>
              <label>{t.fullName}<input value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} required /></label>
              <label>{t.role}<select value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}><option value="patient">{t.patient}</option><option value="doctor">{t.doctor}</option></select></label>
              {form.role === "doctor" && <>
                <label>{t.hospital}<select value={form.hospital} onChange={(event) => setForm({ ...form, hospital: event.target.value })}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label>
                <label>{t.department}<select value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}>{DEPARTMENTS.map((item) => <option key={item}>{item}</option>)}</select></label>
              </>}
            </>}
            <label>{t.username}<input autoComplete="username" value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} required /></label>
            <label>{t.password}<input type="password" autoComplete={authMode === "signin" ? "current-password" : "new-password"} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} required minLength={authMode === "create" ? 8 : 1} /></label>
            <button className="button primary full" disabled={busy === "auth"}>{busy === "auth" ? <LoaderCircle className="spin" size={17} /> : null}{authMode === "signin" ? t.continue : t.register}</button>
            <p className="demo-hint">{t.demo}</p>
            <div className="demo-account-list">{DEMO_ACCOUNTS.map((account) => <button type="button" key={account.username} onClick={() => setForm({ ...form, username: account.username, password: "demo123" })}><b>{account.name}</b><span>{account.role === "patient" ? t.patient : t.doctor}</span></button>)}</div>
            <p className="safety-note"><ShieldCheck size={15} /> Demo-only accounts. Do not enter real patient data.</p>
          </form>
        </section>
        <Toast message={toast} onClose={() => setToast("")} />
      </main>
    );
  }

  const isPatient = profile.role === "patient";
  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={(event) => event.preventDefault()}><span className="brand-mark"><HeartPulse size={21} /></span><span>Swasthya<span className="brand-light">Setu</span></span></a>
        <div className="topbar-right">
          <span className="role-pill"><UserRound size={14} />{isPatient ? t.patient : t.doctor}</span>
          <button className="language-button" onClick={() => setLanguage(language === "en" ? "bn" : "en")}><Languages size={16} />{t.language}</button>
          <button className="account-button" onClick={signOut} title={t.signOut}><span className="avatar">{profile.display_name?.[0]}</span><span className="account-name">{profile.display_name}</span><LogOut size={15} /></button>
        </div>
      </header>
      <main className="workspace">
        <div className="page-heading"><div><p className="eyebrow">{t.tagline}</p><h1>{t.title}</h1><p>{t.intro}</p></div><div className="privacy-chip"><ShieldCheck size={17} /><span>{profile.role.toUpperCase()}<br /><b>{profile.user_id}</b></span></div></div>
        {isPatient ? (
          <div className="patient-layout">
            <section className="content-card">
              <SectionTitle icon={<Activity size={20} />} title={t.triageTitle} />
              <form className="triage-form" onSubmit={findDepartment}>
                <label className="field">{t.symptoms}<textarea rows="4" placeholder={t.symptomHint} value={symptoms} onChange={(event) => setSymptoms(event.target.value)} required /></label>
                <button className="button primary" disabled={busy === "triage"}>{busy === "triage" ? <LoaderCircle className="spin" size={16} /> : <Stethoscope size={16} />}{t.findDepartment}</button>
              </form>
              {triage && <div className="triage-result">
                <div><span className="result-label">{t.recommended}</span><strong>{triage.department}</strong><select value={department} onChange={(event) => setDepartment(event.target.value)}>{DEPARTMENTS.map((item) => <option key={item}>{item}</option>)}</select></div>
                <div><span className="result-label">{t.keywords}</span><div className="keyword-list">{triage.keywords?.map((word) => <span key={word}>{word}</span>)}</div></div>
                <p><b>{t.reason}:</b> {triage.reason}</p><p className="disclaimer">{triage.disclaimer || t.disclaimer}</p>
                <div className="book-row"><label className="field">{t.hospital}<select value={hospital} onChange={(event) => setHospital(event.target.value)}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label><button className="button primary" onClick={bookOPD} disabled={busy === "book"}>{busy === "book" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.book}</button></div>
              </div>}
            </section>
            <section className="content-card">
              <SectionTitle icon={<Clock3 size={20} />} title={t.bookings} />
              {appointments.length ? <div className="appointment-list">{appointments.map((item) => <AppointmentCard key={item.id} appointment={item} t={t} />)}</div> : <EmptyState text={t.noBookings} />}
            </section>
            <section className="content-card memory-card">
              <div className="section-head"><div className="head-icon violet"><ShieldCheck size={20} /></div><div><h2>{t.memoryVault}</h2><p>{t.privacyNote}</p></div><button className="button secondary refresh-button" onClick={() => loadMemories().catch((error) => setToast(error.message))}><RefreshCw size={15} />{t.viewMemory}</button></div>
              {memories.length ? <div className="memory-list">{memories.map((item, index) => <article className="memory-row" key={item.id ?? index}><div className="memory-dot"><Activity size={15} /></div><div className="memory-body"><p>{item.text || item.content || item.fact || item.statement || JSON.stringify(item)}</p><div className="memory-meta">{item.date && <span>{item.date}</span>}{item.status && <span>{item.status}</span>}</div></div></article>)}</div> : <EmptyState text={memories.length === 0 ? t.noMemories : t.loading} />}
              <div className="forget-zone"><div><b>{t.forget}</b><span>{t.forgetConfirm}</span></div><button className="button danger-outline" onClick={forgetMemory} disabled={busy === "forget"}><Trash2 size={15} />{t.forget}</button></div>
            </section>
          </div>
        ) : (
          <div className="doctor-layout">
            <section className="content-card">
              <div className="section-head"><div className="head-icon blue"><Stethoscope size={20} /></div><div><h2>{t.queue}</h2><p>{profile.hospital || t.hospital}</p></div><label className="queue-filter"><Hospital size={15} /><select value={queueFilter} onChange={(event) => setQueueFilter(event.target.value)}><option value="all">{language === "bn" ? "সব হাসপাতাল" : "All hospitals"}</option>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label></div>
              {appointments.length ? <div className="queue-list">{appointments.map((item) => <button className={`queue-item ${selected?.id === item.id ? "selected" : ""}`} key={item.id} disabled={item.hospital !== profile.hospital} title={item.hospital !== profile.hospital ? t.outsideHospital : ""} onClick={() => openPatient(item)}>
                <span className="avatar"><UserRound size={16} /></span><span className="queue-patient"><b>{item.patient_name}</b><small>{item.hospital} · {item.department}</small><small>{item.extracted_keywords?.join(" · ") || t.keywordsEmpty}</small></span><span className="button secondary queue-select">{language === "bn" ? "দেখুন" : "Select"}</span>
              </button>)}</div> : <EmptyState text={t.noQueue} />}
            </section>
            <section className="content-card">
              {!selected ? <EmptyState text={t.selectPatient} /> : <>
                <div className="section-head"><div className="head-icon teal"><ShieldCheck size={20} /></div><div><h2>{t.brief}</h2><p>{selected.patient_name} · {selected.department} · {selected.hospital}</p></div><span className="time-badge"><Clock3 size={14} />30-SECOND READ</span></div>
                {busy === "brief" ? <EmptyState text={t.loading} /> : brief && <>
                  <div className="safety-checks"><b>{t.safety}</b><div className={brief.allergies?.length ? "safety-red" : "safety-amber"}><AlertCircle size={16} />{brief.allergies?.length ? `${t.redCheck} ${brief.allergies.join(" · ")}` : t.amberCheck}</div><div className="safety-amber"><ShieldCheck size={16} />{t.amberCheck}</div></div>
                  <div className="brief-grid">
                    <BriefPanel title={t.allergies} values={brief.allergies || []} empty={t.emptyBrief} />
                    <BriefPanel title={t.meds} values={(brief.medications || []).map((item) => [item.name, item.dose, item.status].filter(Boolean).join(" · "))} empty={t.emptyBrief} />
                    <BriefPanel title={t.labs} values={(brief.recent_tests || []).map((item) => [item.name, item.date, item.hospital, item.result].filter(Boolean).join(" · "))} empty={t.emptyBrief} />
                  </div>
                  <div className="summary-panel"><div className="panel-title"><span className="panel-icon blue"><Activity size={16} /></span><h3>{language === "bn" ? "সারাংশ" : "Clinical summary"}</h3></div><p>{brief.summary || t.emptyBrief}</p></div>
                  <form className="complete-form" onSubmit={completeVisit}>
                    <h3>{language === "bn" ? "চিকিৎসা চালিয়ে যান" : "Continue care"}</h3>
                    <label className="field">{t.visitNotes}<textarea rows="3" value={visitNotes} onChange={(event) => setVisitNotes(event.target.value)} /></label>
                    <label className="field">{t.prescribedMeds}<textarea rows="3" value={prescribedMeds} onChange={(event) => setPrescribedMeds(event.target.value)} /></label>
                    <label className="field">{t.allergies}<input value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Separate with commas" /></label>
                    <label className="field report-picker">{t.report}<span className="button secondary"><Upload size={15} />{report?.name || (language === "bn" ? "রিপোর্ট আপলোড করুন" : "Upload report")}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => setReport(event.target.files?.[0] || null)} /></span></label>
                    <label className="consent-box"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span className="checkmark">✓</span><span>{t.consent}</span></label>
                    <button className="button primary" disabled={busy === "complete" || !consent}>{busy === "complete" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.completeVisit}</button>
                  </form>
                </>}
              </>}
            </section>
          </div>
        )}
        <footer className="app-footer"><span><HeartPulse size={14} /> SwasthyaSetu · OPD continuity</span><span>Decision support only · Verify with the patient</span></footer>
      </main>
      <Toast message={toast} onClose={() => setToast("")} />
    </div>
  );
}

function SectionTitle({ icon, title }) {
  return <div className="section-head"><div className="head-icon teal">{icon}</div><div><h2>{title}</h2></div></div>;
}

function AppointmentCard({ appointment, t }) {
  return <article className="appointment-card"><div className="appointment-heading"><b>{appointment.hospital}</b><span className={`status-pill ${appointment.status}`}>{appointment.status === "completed" ? t.completed : t.upcoming}</span></div><p>{appointment.department} · {new Date(appointment.created_at).toLocaleString()}</p><div className="keyword-list">{(appointment.extracted_keywords || []).map((word) => <span key={word}>{word}</span>)}</div><small>{t.symptomsCol}: {appointment.symptoms_raw}</small></article>;
}

function BriefPanel({ title, values, empty }) {
  return <div className="brief-panel"><div className="panel-title"><span className="panel-icon teal"><Activity size={16} /></span><h3>{title}</h3></div>{values.length ? values.map((value, index) => <div className="brief-list-item" key={`${value}-${index}`}>{value}</div>) : <p className="empty-note">{empty}</p>}</div>;
}

function EmptyState({ text }) {
  return <div className="empty-vault"><div><Stethoscope size={22} /></div><b>{text}</b></div>;
}

function Toast({ message, onClose }) {
  if (!message) return null;
  return <div className="toast toast-error" role="status"><AlertCircle size={18} /><span>{message}</span><button onClick={onClose} aria-label="Close notification"><X size={16} /></button></div>;
}
