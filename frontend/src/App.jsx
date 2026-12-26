import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity, AlertCircle, CheckCircle2, Clock3, Download, FileText, Image as ImageIcon,
  HeartPulse, Hospital, Languages, LoaderCircle, LockKeyhole, LogOut, Menu, Mic,
  Printer, RefreshCw, ShieldCheck, Square, Stethoscope, Trash2, Upload, UserRound, X,
} from "lucide-react";
import { apiError } from "./apiError.js";
import {
  CANONICAL_DEPARTMENTS,
  computeCurb65,
  getSpecialistExamConfig,
  normalizeDepartmentName,
} from "./config/specialistExamConfig.ts";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const SESSION_TOKEN_KEY = "swasthyasetu_token";
const HOSPITALS = [
  "Burdwan District Hospital",
  "SSKM Hospital Kolkata",
  "NRS Medical College",
  "Medical College Kolkata",
];
const DEPARTMENTS = [...CANONICAL_DEPARTMENTS];
const DEMO_ACCOUNTS = [
  { role: "patient", phone: "9000000001", name: "Rahul Das · Patient" },
  { role: "patient", phone: "9000000002", name: "Anita Roy · Patient" },
  { role: "doctor", phone: "9000000011", name: "Dr. Sen · Burdwan" },
  { role: "nurse", phone: "9000000021", name: "Priya Das · Pathlab" },
];
const STANDARD_TESTS = ["CBC", "Blood Sugar", "ECG", "Chest X-Ray"];
const TEXT = {
  en: {
    tagline: "Care, carried forward", title: "The next hospital shouldn't start from zero.",
    intro: "OPD booking and patient-controlled clinical continuity, in one place.",
    signIn: "Sign in", create: "Create account", phone: "Phone number", fullName: "Full name",
    doctorRegNo: "Doctor registration number", nurseRegNo: "Nurse / lab registration ID",
    adminCode: "Doctor verification code", nurseAdminCode: "Nurse / Pathlab verification code",
    password: "Password", role: "I am a", patient: "Patient", doctor: "Doctor",
    nurse: "Nurse / Pathlab",
    hospital: "Hospital", department: "Department", continue: "Continue securely",
    register: "Create account", demo: "Demo sign-in · password: demo123",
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
    visitNotes: "Doctor notes", prescribedMeds: "Structured digital prescription",
    medicine: "Medicine", medicineName: "Medicine name", dose: "Dose",
    timing: "Timing / frequency", duration: "Duration", addMedicine: "Check & add medicine",
    remove: "Remove", testsOrdered: "Order diagnostic tests", orderedTests: "Tests checklist",
    testInstructions: "Instructions / notes", customTest: "Custom test name",
    addTest: "Check & add custom test", referred: "Refer to another department / hospital",
    referralHospital: "Target hospital", referralDepartment: "Target department",
    referralReason: "Referral reason", reviewCheck: "Geniffy safety check",
    addAfterReview: "Add after reviewing warning", cancelReview: "Cancel",
    prescriptionCard: "Digital prescription & care card", testChecklist: "Patient test checklist",
    referralBanner: "Referral", bookReferred: "Book referred OPD", referralBooked: "OPD booked",
    noPrescription: "No prescription details recorded.",
    moreDemoDoctors: "Doctors & Pathlabs",
    staffDirectoryTitle: "Hospital Doctors & Pathlabs",
    doctorsHeading: "Doctors",
    pathlabHeading: "Pathology Lab",
    staffDirectoryEmpty: "Hospital staff directory unavailable. Make sure the backend is running.",
    retryDirectory: "Retry",
    abhaOptional: "ABHA ID (optional, 14 digits)",
    abhaLinkTitle: "ABHA Health ID (ABDM Ready)",
    abhaLinkDesc: "Link your 14-digit Ayushman Bharat Health Account for national hospital continuity.",
    abhaLinked: "Linked",
    abhaLinkAction: "Link ABHA ID",
    abhaPlaceholder: "e.g. 91-1234-5678-9012",
    voiceSpeak: "Speak (EN / বাংলা)",
    voiceStop: "Stop & transcribe",
    voiceTranscribing: "Transcribing...",
    voiceUnsupported: "Microphone recording is not supported in this browser.",
    voiceDenied: "Allow microphone access to speak your symptoms.",
    printPrescription: "Print prescription",
    printLabReport: "Print lab report",
    printNow: "Print / Save PDF",
    govtOpdHeader: "Government OPD Clinical Prescription",
    govtLabHeader: "Government Pathlab Diagnostic Report",
    physicalPlateNote: "Softcopy reports & attachments are available in the portal. Physical X-ray / imaging plates (if applicable) must be collected from the hospital Pathlab counter.",
    consentGranted: "Past records shared with doctor",
    consentRevoked: "Past records locked (doctor blocked)",
    revokeAccess: "Lock records",
    grantAccess: "Allow access",
    auditLogTitle: "Record Access Audit Log",
    auditLogEmpty: "No clinician access events recorded yet.",
    zeroPiiNote: "Zero-PII Geniffy Space: login credentials, phone numbers & ABHA IDs never leave the primary DB.",
    referralSpecialist: "Target specialist", anySpecialist: "Any available specialist in department",
    clinicalSupportNote: "Clinical decision support — verify with clinician judgment.",
    specialistExam: "Specialist examination", briefLensSuffix: "Brief",
    curb65Score: "CURB-65 Score", opdSchedule: "OPD Schedule", room: "Room", regLabel: "Reg",
    bookingDoctor: "Doctor & OPD timings", noTests: "No tests ordered.",
    report: "Prescription or lab report", completeVisit: "Save visit and queue memory sync",
    consent: "I confirm the patient agreed to save these visit facts to their Geniffy history.",
    saved: "Visit saved and memory sync queued.", savedSynced: "Saved & synced to Geniffy",
    savedQueued: "Saved to profile (syncing memory in background)",
    submitTimedOut: "The request timed out. Check the visit status before retrying.",
    loading: "Loading…",
    error: "Something went wrong.", emptyBrief: "No verified clinical history is available.",
    created: "Account created.", invalid: "Please complete the required fields.",
    status: "Status", symptomsCol: "Symptoms", keywordsEmpty: "No keywords",
    outsideHospital: "Only the doctor's assigned hospital can be opened.",
    privacyNote: "Your clinical memory remains private to your Geniffy space.",
    labReports: "My Pathlab reports", noLabReports: "No completed Pathlab reports yet.",
    refreshLab: "Refresh reports",
    labQueue: "Pathlab queue", pendingLab: "Pending", completedLab: "Completed",
    allHospitals: "All hospitals", selectLabOrder: "Select a pending order to enter verified results.",
    requestedTests: "Requested tests", orderedBy: "Ordered by", patientPhone: "Patient phone",
    pathlabInstructions: "Collection instructions", completeLab: "Complete Pathlab test",
    resultSummary: "Result summary", resultValue: "Result value", resultUnit: "Unit",
    referenceRange: "Reference range", findings: "Findings", labReportImage: "Optional lab report image",
    publishReport: "Publish report to patient profile & memory",
    labPublished: "Pathlab report saved and memory sync queued.",
    labSynced: "Report saved & synced to Geniffy",
    labQueued: "Report saved to profile (syncing memory in background)",
    diagnosis: "Clinician-recorded diagnosis",
    unsupportedFile: "Use JPEG, PNG, WebP, or PDF files only.",
    suggestMedicine: "Search medicine or brand",
    suggestTest: "Search diagnostic test",
    suggestDisease: "Search diagnosis",
    selectSuggestion: "Choose a catalog match or keep your own text.",
    catalogLoading: "Searching NIH NLM references…",
    localCatalog: "Local reference",
    nlmCatalog: "NIH NLM reference",
    tabRecords: "Prescriptions & reports",
    tabPatientHistory: "History & memory",
    upcomingVisits: "Upcoming OPD visits",
    noUpcomingVisits: "No upcoming OPD visits.",
    medicineDefaults: "Reference defaults are suggestions only. Confirm and edit every prescription.",
    catalogReference: "Illustrative reference range — verify against this laboratory's method and patient context.",
    labPanel: "Panel parameters", labSingle: "Single numeric test",
    labQualitative: "Qualitative result", labImaging: "Imaging report",
    parameter: "Parameter", flag: "Flag", low: "Low", high: "High",
    normal: "Within range", abnormal: "Review result", info: "Informational",
    labValues: "Structured results", impression: "Impression",
    recommendation: "Recommendation", enterFindings: "Enter verified findings",
    tabBooking: "Book OPD", tabVisits: "My visits", tabReports: "Lab reports",
    tabMemory: "Memory vault", tabQueue: "OPD queue", tabHistory: "Patient history",
    tabCare: "Continue care", tabPathlab: "Pathlab queue", tabResult: "Enter results",
    diagnosisRecorded: "Recorded diagnosis",
    pendingAtLab: "Pending at Pathlab", reportReady: "Report ready",
    doctorLabReports: "Completed Pathlab reports", noDoctorLabReports: "No Pathlab reports for this patient.",
    selectAllTests: "Confirm every ordered test is completed before publishing.",
    clinicalHighlights: "Recent clinical highlights", latest: "Latest",
    history: "Structured visit history", noHistory: "No completed visits recorded.",
    activeReferral: "Active referral", recentMedicines: "Recent medicines",
    recentVisit: "Most recent visit", doctorNotes: "Doctor notes",
    documents: "Uploaded documents", viewPrescription: "View prescription",
    viewLabReport: "View lab report", download: "Download", close: "Close",
    chooseDocument: "Add images or PDFs",
    fileTooLarge: "Choose up to 6 files, each 5 MB or smaller.",
    imageBadge: "Image", pdfBadge: "PDF", removeFile: "Remove file",
    openNewTab: "Open in new tab",
    noAllergies: "No allergy details recorded.", nurseName: "Pathlab staff",
    visitDate: "Date", visitDoctor: "Doctor", viewDocument: "View document",
  },
  bn: {
    tagline: "চিকিৎসার ধারাবাহিকতা", title: "নতুন হাসপাতালে যেন আবার শূন্য থেকে শুরু না হয়।",
    intro: "OPD বুকিং এবং রোগী-নিয়ন্ত্রিত চিকিৎসার ধারাবাহিকতা—এক জায়গায়।",
    signIn: "সাইন ইন", create: "অ্যাকাউন্ট তৈরি", phone: "ফোন নম্বর",
    fullName: "পুরো নাম", password: "পাসওয়ার্ড", role: "আমি একজন",
    doctorRegNo: "চিকিৎসকের নিবন্ধন নম্বর", nurseRegNo: "নার্স / ল্যাব নিবন্ধন আইডি",
    adminCode: "চিকিৎসক যাচাইকরণ কোড", nurseAdminCode: "নার্স / প্যাথল্যাব যাচাইকরণ কোড",
    patient: "রোগী", doctor: "চিকিৎসক", hospital: "হাসপাতাল", department: "বিভাগ",
    nurse: "নার্স / প্যাথল্যাব",
    continue: "নিরাপদে এগিয়ে যান", register: "অ্যাকাউন্ট তৈরি",
    demo: "ডেমো সাইন-ইন · পাসওয়ার্ড: demo123", language: "English",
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
    visitNotes: "চিকিৎসকের নোট", prescribedMeds: "ডিজিটাল প্রেসক্রিপশন",
    medicine: "ওষুধ", medicineName: "ওষুধের নাম", dose: "ডোজ",
    timing: "সময় / ব্যবধান", duration: "সময়কাল", addMedicine: "যাচাই করে ওষুধ যোগ করুন",
    remove: "সরান", testsOrdered: "ডায়াগনস্টিক পরীক্ষা দিন", orderedTests: "পরীক্ষার তালিকা",
    testInstructions: "নির্দেশ / নোট", customTest: "নিজস্ব পরীক্ষার নাম",
    addTest: "যাচাই করে নিজস্ব পরীক্ষা যোগ করুন", referred: "অন্য বিভাগ / হাসপাতালে রেফার করুন",
    referralHospital: "লক্ষ্য হাসপাতাল", referralDepartment: "লক্ষ্য বিভাগ",
    referralReason: "রেফারের কারণ", reviewCheck: "Geniffy নিরাপত্তা যাচাই",
    addAfterReview: "সতর্কতা পর্যালোচনা করে যোগ করুন", cancelReview: "বাতিল",
    prescriptionCard: "ডিজিটাল প্রেসক্রিপশন ও কেয়ার কার্ড",
    testChecklist: "রোগীর পরীক্ষা তালিকা", referralBanner: "রেফারেল",
    bookReferred: "রেফার করা OPD বুক করুন", referralBooked: "OPD বুক করা হয়েছে", noPrescription: "প্রেসক্রিপশনের তথ্য নেই।",
    moreDemoDoctors: "ডাক্তার ও প্যাথল্যাব",
    staffDirectoryTitle: "হাসপাতালের ডাক্তার ও প্যাথল্যাব",
    doctorsHeading: "ডাক্তার",
    pathlabHeading: "প্যাথলজি ল্যাব",
    staffDirectoryEmpty: "হাসপাতালের তালিকা লোড করা যায়নি। ব্যাকএন্ড চালু আছে কিনা দেখুন।",
    retryDirectory: "আবার চেষ্টা করুন",
    abhaOptional: "আভা (ABHA) আইডি (ঐচ্ছিক, ১৪ সংখ্যা)",
    abhaLinkTitle: "আভা (ABHA) হেলথ আইডি (ABDM প্রস্তুত)",
    abhaLinkDesc: "জাতীয় স্বাস্থ্য সংযোগের জন্য আপনার ১৪-সংখ্যার ABHA আইডি যুক্ত করুন।",
    abhaLinked: "যুক্ত",
    abhaLinkAction: "ABHA আইডি যুক্ত করুন",
    abhaPlaceholder: "যেমন 91-1234-5678-9012",
    voiceSpeak: "বলুন (বাংলা / EN)",
    voiceStop: "থামুন ও লিখুন",
    voiceTranscribing: "শোনা হচ্ছে...",
    voiceUnsupported: "এই ব্রাউজারে মাইক্রোফোন রেকর্ডিং সমর্থিত নয়।",
    voiceDenied: "উপসর্গ বলার জন্য মাইক্রোফোনের অনুমতি দিন।",
    printPrescription: "প্রেসক্রিপশন প্রিন্ট করুন",
    printLabReport: "ল্যাব রিপোর্ট প্রিন্ট করুন",
    printNow: "প্রিন্ট / PDF সংরক্ষণ",
    govtOpdHeader: "সরকারি OPD ক্লিনিক্যাল প্রেসক্রিপশন",
    govtLabHeader: "সরকারি প্যাথল্যাব ডায়াগনস্টিক রিপোর্ট",
    physicalPlateNote: "সফটকপি রিপোর্ট পোর্টালে সংরক্ষিত আছে। প্রয়োজনে ফিজিক্যাল এক্স-রে / ইমেজিং প্লেট হাসপাতালের প্যাথল্যাব কাউন্টার থেকে সংগ্রহ করুন।",
    consentGranted: "পূর্ববর্তী রেকর্ড ডাক্তারের সাথে শেয়ার করা আছে",
    consentRevoked: "পূর্ববর্তী রেকর্ড লক করা (ডাক্তার দেখতে পারবেন না)",
    revokeAccess: "রেকর্ড লক করুন",
    grantAccess: "অনুমতি দিন",
    auditLogTitle: "রেকর্ড অ্যাক্সেস অডিট লগ",
    auditLogEmpty: "এখনও কোনো অ্যাক্সেস রেকর্ড নেই।",
    zeroPiiNote: "জিরো-PII Geniffy স্পেস: পাসওয়ার্ড, ফোন নম্বর ও ABHA আইডি কখনোই Geniffy-তে পাঠানো হয় না।",
    referralSpecialist: "লক্ষ্য বিশেষজ্ঞ", anySpecialist: "বিভাগের যেকোনো উপলব্ধ বিশেষজ্ঞ",
    clinicalSupportNote: "ক্লিনিক্যাল সিদ্ধান্ত সহায়তা — চিকিৎসকের বিচারে যাচাই করুন।",
    specialistExam: "বিশেষজ্ঞ পরীক্ষা", briefLensSuffix: "ব্রিফ",
    curb65Score: "CURB-65 স্কোর", opdSchedule: "OPD সময়সূচি", room: "রুম", regLabel: "রেজি",
    bookingDoctor: "ডাক্তার ও OPD সময়সূচি",
    noTests: "কোনো পরীক্ষা দেওয়া হয়নি।",
    report: "প্রেসক্রিপশন বা ল্যাব রিপোর্ট", completeVisit: "ভিজিট সংরক্ষণ ও মেমরি সিঙ্ক কিউ করুন",
    consent: "রোগী এই তথ্য Geniffy-তে সংরক্ষণে সম্মতি দিয়েছেন বলে নিশ্চিত করছি।",
    saved: "ভিজিট সংরক্ষিত এবং মেমরি সিঙ্ক কিউ হয়েছে।",
    savedSynced: "সংরক্ষিত এবং Geniffy-তে সিঙ্ক হয়েছে",
    savedQueued: "প্রোফাইলে সংরক্ষিত (মেমরি ব্যাকগ্রাউন্ডে সিঙ্ক হচ্ছে)",
    submitTimedOut: "সময় শেষ হয়েছে। আবার পাঠানোর আগে ভিজিটের অবস্থা দেখুন।",
    loading: "লোড হচ্ছে…",
    error: "সমস্যা হয়েছে।", emptyBrief: "যাচাইকৃত চিকিৎসার ইতিহাস নেই।",
    created: "অ্যাকাউন্ট তৈরি হয়েছে।", invalid: "প্রয়োজনীয় তথ্য পূরণ করুন।",
    status: "অবস্থা", symptomsCol: "উপসর্গ", keywordsEmpty: "কোনো শব্দ নেই",
    outsideHospital: "শুধু চিকিৎসকের নির্ধারিত হাসপাতালের রোগী খোলা যাবে।",
    privacyNote: "আপনার চিকিৎসার মেমরি আপনার Geniffy স্পেসেই ব্যক্তিগত থাকে।",
    labReports: "আমার প্যাথল্যাব রিপোর্ট", noLabReports: "এখনও কোনো সম্পন্ন প্যাথল্যাব রিপোর্ট নেই।",
    refreshLab: "রিপোর্ট রিফ্রেশ করুন",
    labQueue: "প্যাথল্যাব সারি", pendingLab: "অপেক্ষমাণ", completedLab: "সম্পন্ন",
    allHospitals: "সব হাসপাতাল", selectLabOrder: "যাচাইকৃত ফল দিতে একটি অপেক্ষমাণ অর্ডার বাছুন।",
    requestedTests: "অনুরোধ করা পরীক্ষা", orderedBy: "অনুরোধকারী চিকিৎসক", patientPhone: "রোগীর ফোন",
    pathlabInstructions: "নমুনা সংগ্রহের নির্দেশ", completeLab: "প্যাথল্যাব পরীক্ষা সম্পন্ন করুন",
    resultSummary: "ফলাফলের সারাংশ", resultValue: "ফল", resultUnit: "একক",
    referenceRange: "স্বাভাবিক সীমা", findings: "পর্যবেক্ষণ", labReportImage: "ঐচ্ছিক ল্যাব রিপোর্ট ছবি",
    publishReport: "রোগীর প্রোফাইল ও মেমরিতে রিপোর্ট প্রকাশ করুন",
    labPublished: "প্যাথল্যাব রিপোর্ট সংরক্ষিত এবং মেমরি সিঙ্ক কিউ হয়েছে।",
    labSynced: "রিপোর্ট সংরক্ষিত এবং Geniffy-তে সিঙ্ক হয়েছে",
    labQueued: "প্রোফাইলে রিপোর্ট সংরক্ষিত (মেমরি ব্যাকগ্রাউন্ডে সিঙ্ক হচ্ছে)",
    diagnosis: "চিকিৎসকের নথিভুক্ত রোগ নির্ণয়",
    unsupportedFile: "শুধু JPEG, PNG, WebP অথবা PDF ফাইল ব্যবহার করুন।",
    suggestMedicine: "ওষুধ বা ব্র্যান্ড খুঁজুন",
    suggestTest: "ডায়াগনস্টিক পরীক্ষা খুঁজুন",
    suggestDisease: "রোগ নির্ণয় খুঁজুন",
    selectSuggestion: "ক্যাটালগ থেকে বাছুন অথবা নিজের লেখা রাখুন।",
    catalogLoading: "NIH NLM রেফারেন্স খোঁজা হচ্ছে…",
    localCatalog: "স্থানীয় রেফারেন্স",
    nlmCatalog: "NIH NLM রেফারেন্স",
    tabRecords: "প্রেসক্রিপশন ও রিপোর্ট",
    tabPatientHistory: "ইতিহাস ও মেমরি",
    upcomingVisits: "আসন্ন OPD ভিজিট",
    noUpcomingVisits: "কোনো আসন্ন OPD ভিজিট নেই।",
    medicineDefaults: "রেফারেন্স ডিফল্ট কেবল পরামর্শ। প্রেসক্রিপশনের প্রতিটি তথ্য যাচাই ও সম্পাদনা করুন।",
    catalogReference: "উদাহরণস্বরূপ রেফারেন্স সীমা—ল্যাব পদ্ধতি ও রোগীর প্রেক্ষাপটে যাচাই করুন।",
    labPanel: "প্যানেল পরিমাপ", labSingle: "একক সংখ্যাসূচক পরীক্ষা",
    labQualitative: "গুণগত ফল", labImaging: "ইমেজিং রিপোর্ট",
    parameter: "পরিমাপ", flag: "চিহ্ন", low: "কম", high: "বেশি",
    normal: "সীমার মধ্যে", abnormal: "ফল পর্যালোচনা করুন", info: "তথ্য",
    labValues: "গঠিত ফলাফল", impression: "ইমপ্রেশন",
    recommendation: "সুপারিশ", enterFindings: "যাচাইকৃত পর্যবেক্ষণ লিখুন",
    tabBooking: "OPD বুক", tabVisits: "আমার ভিজিট", tabReports: "ল্যাব রিপোর্ট",
    tabMemory: "মেমরি ভল্ট", tabQueue: "OPD সারি", tabHistory: "রোগীর ইতিহাস",
    tabCare: "চিকিৎসা চালিয়ে যান", tabPathlab: "প্যাথল্যাব সারি", tabResult: "ফল লিখুন",
    diagnosisRecorded: "নথিভুক্ত রোগ নির্ণয়",
    pendingAtLab: "প্যাথল্যাবে অপেক্ষমাণ", reportReady: "রিপোর্ট প্রস্তুত",
    doctorLabReports: "সম্পন্ন প্যাথল্যাব রিপোর্ট", noDoctorLabReports: "এই রোগীর কোনো প্যাথল্যাব রিপোর্ট নেই।",
    selectAllTests: "প্রকাশের আগে প্রতিটি অনুরোধ করা পরীক্ষা সম্পন্ন হয়েছে নিশ্চিত করুন।",
    clinicalHighlights: "সাম্প্রতিক চিকিৎসার গুরুত্বপূর্ণ তথ্য",
    latest: "সর্বশেষ", history: "ভিজিটের বিস্তারিত ইতিহাস",
    noHistory: "সম্পন্ন ভিজিটের তথ্য নেই।",
    activeReferral: "সক্রিয় রেফারেল", recentMedicines: "সাম্প্রতিক ওষুধ",
    recentVisit: "সর্বশেষ ভিজিট", doctorNotes: "চিকিৎসকের নোট",
    documents: "আপলোড করা নথি", viewPrescription: "প্রেসক্রিপশন দেখুন",
    viewLabReport: "ল্যাব রিপোর্ট দেখুন", download: "ডাউনলোড", close: "বন্ধ করুন",
    chooseDocument: "ছবি বা PDF যোগ করুন",
    fileTooLarge: "সর্বোচ্চ ৬টি ফাইল বাছুন, প্রতিটি ৫ MB বা কম।",
    imageBadge: "ছবি", pdfBadge: "PDF", removeFile: "ফাইল সরান",
    openNewTab: "নতুন ট্যাবে খুলুন",
    noAllergies: "অ্যালার্জির তথ্য নথিভুক্ত নেই।",
    nurseName: "প্যাথল্যাব কর্মী", visitDate: "তারিখ", visitDoctor: "চিকিৎসক",
    viewDocument: "নথি দেখুন",
  },
};

function formatAbhaId(value) {
  const digits = String(value || "").replace(/\D/g, "");
  return digits.length === 14
    ? `${digits.slice(0, 2)}-${digits.slice(2, 6)}-${digits.slice(6, 10)}-${digits.slice(10, 14)}`
    : String(value || "");
}

function splitList(value) {
  return value.split(/\r?\n|,/).map((part) => part.trim()).filter(Boolean);
}

function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

async function compressClinicalFile(file) {
  if (file.type === "application/pdf") return file;
  const image = await createImageBitmap(file);
  try {
    const scale = Math.min(1, 1400 / image.width);
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Image compression is not supported in this browser.");
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const compressed = await new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => (blob ? resolve(blob) : reject(new Error("Could not compress the selected image."))),
        "image/jpeg",
        0.78,
      );
    });
    const filename = file.name.replace(/\.[^.]+$/, "") + ".jpg";
    return new File([compressed], filename, { type: "image/jpeg", lastModified: file.lastModified });
  } finally {
    image.close();
  }
}

async function compressClinicalFiles(files) {
  return Promise.all(files.map(compressClinicalFile));
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(SESSION_TOKEN_KEY) || "");
  const [profile, setProfile] = useState(null);
  const [language, setLanguage] = useState("en");
  const [authMode, setAuthMode] = useState("signin");
  const [patientTab, setPatientTab] = useState("booking");
  const [doctorTab, setDoctorTab] = useState("queue");
  const [nurseTab, setNurseTab] = useState("queue");
  const [form, setForm] = useState({
    phone: "9000000001", password: "demo123", full_name: "",
    role: "patient", hospital: HOSPITALS[0], department: DEPARTMENTS[0],
    reg_no: "", admin_code: "", abha_id: "",
  });
  const [abhaDraft, setAbhaDraft] = useState("");
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState("");
  const [recording, setRecording] = useState(false);
  const mediaRecorderRef = useRef(null);
  const [symptoms, setSymptoms] = useState("");
  const [triage, setTriage] = useState(null);
  const [hospital, setHospital] = useState(HOSPITALS[0]);
  const [department, setDepartment] = useState(DEPARTMENTS[0]);
  const [selectedDoctorPhone, setSelectedDoctorPhone] = useState("");
  const [appointments, setAppointments] = useState([]);
  const [memories, setMemories] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [patientLabOrders, setPatientLabOrders] = useState([]);
  const [doctorPatientLabOrders, setDoctorPatientLabOrders] = useState([]);
  const [patientHistory, setPatientHistory] = useState(null);
  const [documentPreview, setDocumentPreview] = useState(null);
  const [printDoc, setPrintDoc] = useState(null);
  const [labOrders, setLabOrders] = useState([]);
  const [nurseStatus, setNurseStatus] = useState("pending");
  const [selectedLabOrder, setSelectedLabOrder] = useState(null);
  const [checkedLabTests, setCheckedLabTests] = useState([]);
  const [labResultDetails, setLabResultDetails] = useState([]);
  const [labTemplates, setLabTemplates] = useState({});
  const [labSummary, setLabSummary] = useState("");
  const [labReport, setLabReport] = useState([]);
  const [selected, setSelected] = useState(null);
  const [brief, setBrief] = useState(null);
  const [visitNotes, setVisitNotes] = useState("");
  const [diagnosis, setDiagnosis] = useState("");
  const [medicines, setMedicines] = useState([]);
  const [medicineDraft, setMedicineDraft] = useState({ name: "", dose: "", timing: "", duration: "" });
  const [orderedTests, setOrderedTests] = useState([]);
  const [testDraft, setTestDraft] = useState({ name: "", instructions: "" });
  const [testsOrdered, setTestsOrdered] = useState(false);
  const [referred, setReferred] = useState(false);
  const [referralHospital, setReferralHospital] = useState(HOSPITALS[0]);
  const [referralDepartment, setReferralDepartment] = useState(DEPARTMENTS[0]);
  const [referralDoctorPhone, setReferralDoctorPhone] = useState("");
  const [referralReason, setReferralReason] = useState("");
  const [specialistExam, setSpecialistExam] = useState({});
  const [doctorsDirectory, setDoctorsDirectory] = useState([]);
  const [pathlabsDirectory, setPathlabsDirectory] = useState([]);
  const [directoryLoading, setDirectoryLoading] = useState(false);
  const [showStaffDrawer, setShowStaffDrawer] = useState(false);
  const [drawerHospital, setDrawerHospital] = useState(HOSPITALS[0]);
  const [pendingSafetyAdd, setPendingSafetyAdd] = useState(null);
  const [safetyReview, setSafetyReview] = useState(null);
  const [allergies, setAllergies] = useState("");
  const [report, setReport] = useState([]);
  const [consent, setConsent] = useState(false);
  const t = TEXT[language];

  useEffect(() => {
    const objectUrl = documentPreview?.url;
    if (!objectUrl) return undefined;
    return () => URL.revokeObjectURL(objectUrl);
  }, [documentPreview?.url]);

  const loadStaffDirectory = useCallback(() => {
    setDirectoryLoading(true);
    return fetch(`${API}/api/doctors`)
      .then((response) => (response.ok ? response.json() : { doctors: [], pathlabs: [] }))
      .then((data) => {
        if (Array.isArray(data.doctors)) setDoctorsDirectory(data.doctors);
        if (Array.isArray(data.pathlabs)) setPathlabsDirectory(data.pathlabs);
      })
      .catch(() => {})
      .finally(() => setDirectoryLoading(false));
  }, []);

  useEffect(() => {
    loadStaffDirectory();
  }, [loadStaffDirectory]);

  const request = useCallback(async (path, options = {}) => {
    const headers = { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) };
    if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
    const response = await fetch(`${API}${path}`, { ...options, headers });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(apiError(data));
    return data;
  }, [token]);

  async function requestWithSubmitTimeout(path, options) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20_000);
    try {
      return await request(path, { ...options, signal: controller.signal });
    } catch (error) {
      if (error.name === "AbortError") throw new Error(t.submitTimedOut);
      throw error;
    } finally {
      clearTimeout(timeout);
    }
  }

  const loadAppointments = useCallback(async () => {
    if (!profile || !["patient", "doctor"].includes(profile.role)) return;
    const data = await request("/api/appointments");
    setAppointments(data.appointments || []);
  }, [profile, request]);

  const loadPatientLabOrders = useCallback(async () => {
    const data = await request("/api/lab-orders");
    setPatientLabOrders(data.lab_orders || []);
  }, [request]);

  const loadNurseLabOrders = useCallback(async () => {
    const query = new URLSearchParams({ status: nurseStatus });
    const data = await request(`/api/lab-orders?${query.toString()}`);
    setLabOrders(data.lab_orders || []);
  }, [nurseStatus, request]);

  const loadMemories = useCallback(async () => {
    const data = await request("/api/memory");
    setMemories(data.memories || []);
  }, [request]);

  const loadAuditLogs = useCallback(async () => {
    const data = await request("/api/audit-logs");
    setAuditLogs(data.audit_logs || []);
  }, [request]);

  async function toggleAppointmentConsent(appointment) {
    const nextGranted = !(appointment.history_access_consent !== false);
    setBusy(`consent-${appointment.id}`);
    try {
      const updated = await request(`/api/appointments/${appointment.id}/consent`, {
        method: "PATCH",
        body: JSON.stringify({ granted: nextGranted }),
      });
      setAppointments((prev) => prev.map((item) => (item.id === appointment.id ? updated : item)));
      setToast(nextGranted
        ? (language === "bn" ? "ডাক্তারের জন্য পূর্ববর্তী রেকর্ড খুলে দেওয়া হয়েছে।" : "Doctor access granted for past records.")
        : (language === "bn" ? "পূর্ববর্তী রেকর্ড লক করা হয়েছে।" : "Past records locked from doctor."));
      await loadAuditLogs();
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  const loadPatientHistory = useCallback(async () => {
    if (profile?.role !== "patient" || !profile.phone) return;
    const data = await request(`/api/patients/${encodeURIComponent(profile.phone)}/history`);
    setPatientHistory(data);
  }, [profile, request]);

  useEffect(() => {
    if (!token) return;
    request("/api/auth/me")
      .then(setProfile)
      .catch(() => {
        sessionStorage.removeItem(SESSION_TOKEN_KEY);
        setToken("");
        setProfile(null);
        setDocumentPreview(null);
      });
  }, [request, token]);

  useEffect(() => {
    if (!profile) return;
    if (profile.role === "patient") {
      loadAppointments().catch((error) => setToast(error.message));
      loadMemories().catch((error) => setToast(error.message));
      loadPatientLabOrders().catch((error) => setToast(error.message));
      loadPatientHistory().catch((error) => setToast(error.message));
      loadAuditLogs().catch(() => {});
    } else if (profile.role === "doctor") {
      loadAppointments().catch((error) => setToast(error.message));
    } else if (profile.role === "nurse") {
      loadNurseLabOrders().catch((error) => setToast(error.message));
    }
  }, [profile, loadAppointments, loadMemories, loadPatientLabOrders, loadPatientHistory, loadAuditLogs, loadNurseLabOrders]);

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
      phone: data.phone,
      abha_id: data.abha_id || null,
      hospital: data.hospital,
      department: data.department,
    });
    setAbhaDraft(data.abha_id ? formatAbhaId(data.abha_id) : "");
  }

  async function submitAuth(event) {
    event.preventDefault();
    setBusy("auth");
    try {
      const path = authMode === "signin" ? "/api/auth/login" : "/api/auth/register";
      const payload = authMode === "signin"
        ? { phone: form.phone, password: form.password }
        : {
          phone: form.phone, password: form.password, full_name: form.full_name,
          role: form.role,
          ...(form.role === "patient" && form.abha_id.trim() ? { abha_id: form.abha_id.trim() } : {}),
          ...(form.role === "doctor" ? {
            hospital: form.hospital, department: form.department,
            reg_no: form.reg_no, admin_code: form.admin_code,
          } : form.role === "nurse" ? {
            hospital: form.hospital, reg_no: form.reg_no,
            department: "Pathology Lab", admin_code: form.admin_code,
          } : {}),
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
    setPatientLabOrders([]);
    setDoctorPatientLabOrders([]);
    setPatientHistory(null);
    setLabOrders([]);
    setSelected(null);
    setBrief(null);
    setSelectedLabOrder(null);
    setDocumentPreview(null);
  }

  async function linkAbhaId(event) {
    event.preventDefault();
    setBusy("abha");
    try {
      const result = await request("/api/auth/abha", {
        method: "POST",
        body: JSON.stringify({ abha_id: abhaDraft }),
      });
      setProfile((prev) => (prev ? { ...prev, abha_id: result.abha_id } : prev));
      setAbhaDraft(formatAbhaId(result.abha_id));
      setToast(language === "bn" ? "ABHA আইডি যুক্ত হয়েছে।" : "14-digit ABHA ID linked.");
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function toggleVoiceSymptoms() {
    if (recording) {
      mediaRecorderRef.current?.stop();
      setRecording(false);
      return;
    }
    const mediaDevices = window.navigator?.mediaDevices;
    const Recorder = window.MediaRecorder;
    if (!mediaDevices?.getUserMedia || !Recorder) {
      setToast(t.voiceUnsupported);
      return;
    }
    try {
      const stream = await mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      const recorder = new Recorder(stream);
      mediaRecorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) chunks.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        if (!chunks.length) return;
        const mimeType = recorder.mimeType || "audio/webm";
        const audioBlob = new window.Blob(chunks, { type: mimeType });
        const body = new FormData();
        body.append("audio", audioBlob, "symptoms.webm");
        body.append("language", language);
        setBusy("transcribe");
        try {
          const result = await request("/api/triage/transcribe", {
            method: "POST",
            body,
          });
          const transcript = String(result?.transcript || "").trim();
          if (transcript) {
            setSymptoms((prev) => (prev.trim() ? `${prev.trim()} ${transcript}` : transcript));
          }
        } catch (error) {
          setToast(error.message);
        } finally {
          setBusy("");
        }
      };
      recorder.start();
      setRecording(true);
    } catch {
      setToast(t.voiceDenied);
    }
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
      setSelectedDoctorPhone("");
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function bookOPD() {
    if (!triage) return;
    const matchingDoctors = doctorsDirectory.filter(
      (doc) => doc.hospital === hospital && normalizeDepartmentName(doc.department) === normalizeDepartmentName(department)
    );
    const activeDoctor = matchingDoctors.find((doc) => doc.phone === selectedDoctorPhone) || matchingDoctors[0] || null;
    setBusy("book");
    try {
      await request("/api/appointments", {
        method: "POST",
        body: JSON.stringify({
          hospital, department, symptoms_raw: symptoms,
          extracted_keywords: triage.keywords, triage_summary: triage.reason,
          ...(activeDoctor ? { assigned_doctor_phone: activeDoctor.phone } : {}),
        }),
      });
      setToast(language === "bn" ? "OPD বুকিং সম্পন্ন হয়েছে।" : "OPD visit booked.");
      setSymptoms("");
      setTriage(null);
      setSelectedDoctorPhone("");
      await loadAppointments();
      await loadPatientLabOrders();
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function openPatient(appointment) {
    setSelected(appointment);
    setDoctorTab("history");
    setBrief(null);
    setPatientHistory(null);
    setDoctorPatientLabOrders([]);
    setVisitNotes("");
    setDiagnosis("");
    setMedicines([]);
    setMedicineDraft({ name: "", dose: "", timing: "", duration: "" });
    setOrderedTests([]);
    setTestDraft({ name: "", instructions: "" });
    setTestsOrdered(false);
    setReferred(false);
    setReferralHospital(appointment.hospital);
    setReferralDepartment(normalizeDepartmentName(appointment.department) || DEPARTMENTS[0]);
    setReferralDoctorPhone("");
    setReferralReason("");
    setSpecialistExam({});
    setAllergies("");
    setPendingSafetyAdd(null);
    setSafetyReview(null);
    setConsent(false);
    setBusy("brief");
    try {
      const [data, labData, historyData] = await Promise.all([
        request("/api/brief", {
          method: "POST",
          body: JSON.stringify({
          reason: appointment.symptoms_raw, hospital: appointment.hospital, language,
          patient_username: appointment.patient_username, appointment_id: appointment.id,
          }),
        }),
        request(`/api/lab-orders?patient_phone=${encodeURIComponent(appointment.patient_phone)}`),
        request(`/api/patients/${encodeURIComponent(appointment.patient_phone)}/history`),
      ]);
      setBrief(data);
      setDoctorPatientLabOrders(labData.lab_orders || []);
      setPatientHistory(historyData);
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function openDocument(document) {
    setBusy("document");
    try {
      const response = await fetch(`${API}/api/documents/${document.id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(apiError(data));
      }
      const blob = await response.blob();
      setDocumentPreview({
        url: URL.createObjectURL(blob),
        filename: document.filename,
        contentType: document.content_type || blob.type,
      });
    } catch (error) {
      setToast(error.message || t.error);
    } finally {
      setBusy("");
    }
  }

  function chooseUploads(event, currentFiles, setFiles) {
    const selectedFiles = Array.from(event.target.files || []);
    const supportedTypes = new Set(["image/jpeg", "image/png", "image/webp", "application/pdf"]);
    if (selectedFiles.some((file) => !supportedTypes.has(file.type))) {
      event.target.value = "";
      setToast(t.unsupportedFile);
      return;
    }
    const files = [
      ...currentFiles,
      ...selectedFiles.filter((file) => !currentFiles.some((existing) => (
        existing.name === file.name
        && existing.size === file.size
        && existing.lastModified === file.lastModified
      ))),
    ];
    if (files.length > 6 || files.some((file) => file.size > 5 * 1024 * 1024)) {
      event.target.value = "";
      setToast(t.fileTooLarge);
      return;
    }
    setFiles(files);
    event.target.value = "";
  }

  async function checkAndAdd(kind, value) {
    if (!selected || !value.name.trim()) return setToast(t.invalid);
    setBusy(kind === "medicine" ? "medicine-check" : "test-check");
    setSafetyReview(null);
    try {
      const result = await request("/api/check", {
        method: "POST",
        body: JSON.stringify({
          proposal: value.name, kind, reason: selected.symptoms_raw, language,
          patient_username: selected.patient_username, appointment_id: selected.id,
        }),
      });
      if (result.alerts?.length || !result.safe_to_proceed) {
        setSafetyReview(result);
        setPendingSafetyAdd({ kind, value });
      } else {
        addCheckedItem(kind, value);
      }
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  function chooseMedicine(item) {
    setMedicineDraft({
      name: item.name,
      dose: item.default_dose || "",
      timing: item.default_timing || "",
      duration: item.default_duration || "",
    });
  }

  function chooseTest(item) {
    setTestDraft({ ...testDraft, name: item.name });
  }

  function chooseDiagnosis(item) {
    setDiagnosis(`${item.name} (${item.icd10})`);
  }

  function addCheckedItem(kind, value) {
    if (kind === "medicine") {
      setMedicines((current) => [...current, value]);
      setMedicineDraft({ name: "", dose: "", timing: "", duration: "" });
    } else {
      setOrderedTests((current) => (
        current.some((item) => item.name.toLowerCase() === value.name.toLowerCase())
          ? current
          : [...current, value]
      ));
      setTestsOrdered(true);
      setTestDraft({ name: "", instructions: "" });
    }
    setPendingSafetyAdd(null);
    setSafetyReview(null);
  }

  async function bookReferral(appointment) {
    if (appointment.referral_booked || busy === "referral") return;
    setBusy("referral");
    try {
      const targetHospital = appointment.referral_hospital;
      const targetDepartment = appointment.referred_to_department || appointment.referral_department;
      const created = await request("/api/appointments", {
        method: "POST",
        body: JSON.stringify({
          hospital: targetHospital,
          department: targetDepartment,
          symptoms_raw: appointment.symptoms_raw || appointment.referral_reason,
          extracted_keywords: appointment.extracted_keywords || [],
          triage_summary: `Referral: ${appointment.referral_reason} (from ${appointment.hospital}, ${appointment.department})`,
          referred_from_appointment_id: appointment.id,
          ...(appointment.referred_to_doctor_phone
            ? { assigned_doctor_phone: appointment.referred_to_doctor_phone }
            : {}),
        }),
      });
      setAppointments((prev) => prev.map((item) => (
        item.id === appointment.id
          ? { ...item, referral_booked: true, referral_booked_appointment_id: created?.id ?? item.referral_booked_appointment_id }
          : item
      )));
      setHospital(targetHospital);
      setDepartment(targetDepartment);
      setToast(language === "bn" ? "রেফার করা OPD বুক হয়েছে।" : "Referred OPD booked.");
      await loadAppointments();
    } catch (error) {
      setToast(error.message);
    } finally {
      setBusy("");
    }
  }

  async function completeVisit(event) {
    event.preventDefault();
    if (!selected || !consent) return setToast(t.invalid);
    setBusy("complete");
    try {
      const compressedFiles = await compressClinicalFiles(report);
      if (compressedFiles.some((file) => file.size > 5 * 1024 * 1024)) {
        setToast(t.fileTooLarge);
        return;
      }
      const body = new FormData();
      body.append("consent", "true");
      body.append("doctor_notes", visitNotes);
      body.append("diagnosis", diagnosis);
      body.append("medicines", JSON.stringify(medicines));
      body.append("tests_ordered", String(testsOrdered));
      body.append("ordered_tests", JSON.stringify(orderedTests));
      body.append("referred", String(referred));
      body.append("referral_hospital", referred ? referralHospital : "");
      body.append("referral_department", referred ? referralDepartment : "");
      body.append("referred_to_department", referred ? referralDepartment : "");
      body.append("referred_to_doctor_phone", referred ? referralDoctorPhone : "");
      body.append("referral_reason", referred ? referralReason : "");
      const doctorDept = profile?.doctor_profile?.department || profile?.department;
      const examConfig = getSpecialistExamConfig(doctorDept);
      const cleanedExam = Object.fromEntries(
        Object.entries(specialistExam).filter(([, value]) => value !== "" && value !== null && value !== undefined && value !== false)
      );
      if (examConfig && Object.keys(cleanedExam).length > 0) {
        if (examConfig.hasCurb65) {
          cleanedExam.curb65_score = computeCurb65(specialistExam).score;
        }
        body.append("specialist_exam_json", JSON.stringify(cleanedExam));
      }
      body.append("allergies", JSON.stringify(splitList(allergies)));
      compressedFiles.forEach((file) => body.append("files", file));
      const result = await requestWithSubmitTimeout(
        `/api/appointments/${selected.id}/complete`,
        { method: "POST", body },
      );
      setToast(result.memory_sync_status === "synced" ? t.savedSynced : t.savedQueued);
      setSelected(null);
      setBrief(null);
      setVisitNotes("");
      setDiagnosis("");
      setMedicines([]);
      setOrderedTests([]);
      setTestsOrdered(false);
      setReferred(false);
      setReferralDoctorPhone("");
      setSpecialistExam({});
      setPendingSafetyAdd(null);
      setSafetyReview(null);
      setAllergies("");
      setReport([]);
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

  async function openLabOrder(order) {
    setSelectedLabOrder(order);
    setCheckedLabTests([]);
    setLabResultDetails([]);
    setNurseTab(order.status === "completed" ? "queue" : "result");
    setLabSummary("");
    setLabReport([]);
    if (order.status === "pending") {
      const requestedTests = (order.tests_requested || []).map((item) => (
        typeof item === "string" ? item : item.name
      ));
      const templateEntries = await Promise.all(requestedTests.map(async (name) => {
        try {
          const result = await request(`/api/reference/test-template?name=${encodeURIComponent(name)}`);
          return [name, result.template];
        } catch {
          return [name, { report_type: "panel", parameters: [] }];
        }
      }));
      setLabTemplates(Object.fromEntries(templateEntries));
    }
  }

  function toggleLabTest(name, checked) {
    setCheckedLabTests((current) => checked
      ? [...current, name]
      : current.filter((test) => test !== name));
    const template = labTemplates[name] || { report_type: "panel", parameters: [] };
    setLabResultDetails((current) => checked
      ? [...current, {
        test_name: name,
        report_type: template.report_type,
        parameters: (template.parameters || []).map((parameter) => ({
          name: parameter.name,
          value: "",
          unit: parameter.unit || "",
          reference_range: parameter.reference_range || "",
          low: parameter.low,
          high: parameter.high,
        })),
        findings: "",
        impression: "",
        recommendation: "",
        value: "",
        unit: "",
        reference_range: "",
      }]
      : current.filter((item) => item.test_name !== name));
  }

  function changeLabResult(testName, field, value) {
    setLabResultDetails((current) => current.map((item) => (
      item.test_name === testName ? { ...item, [field]: value } : item
    )));
  }

  function changeLabParameter(testName, parameterName, field, value) {
    setLabResultDetails((current) => current.map((item) => (
      item.test_name !== testName
        ? item
        : {
          ...item,
          parameters: item.parameters.map((parameter) => (
            parameter.name === parameterName
              ? { ...parameter, [field]: value }
              : parameter
          )),
        }
    )));
  }

  async function publishLabReport(event) {
    event.preventDefault();
    if (!selectedLabOrder) return;
    const requested = (selectedLabOrder.tests_requested || []).map((item) => (
      typeof item === "string" ? item : item.name
    ));
    if (requested.some((name) => !checkedLabTests.includes(name))) {
      return setToast(t.selectAllTests);
    }
    const hasDetails = labResultDetails.some((item) => (
      item.value?.trim()
      || item.findings?.trim()
      || item.impression?.trim()
      || item.recommendation?.trim()
      || item.parameters?.some((parameter) => parameter.value?.trim())
    ));
    if (!labSummary.trim() && !hasDetails && !labReport.length) {
      return setToast(t.invalid);
    }
    setBusy("publish-lab");
    try {
      const compressedFiles = await compressClinicalFiles(labReport);
      if (compressedFiles.some((file) => file.size > 5 * 1024 * 1024)) {
        setToast(t.fileTooLarge);
        return;
      }
      const body = new FormData();
      body.append("checked_tests", JSON.stringify(checkedLabTests));
      body.append("result_summary", labSummary);
      body.append("result_details", JSON.stringify(labResultDetails));
      compressedFiles.forEach((file) => body.append("files", file));
      const result = await requestWithSubmitTimeout(
        `/api/lab-orders/${selectedLabOrder.id}/complete`,
        { method: "POST", body },
      );
      setToast(result.memory_sync_status === "synced" ? t.labSynced : t.labQueued);
      setSelectedLabOrder(null);
      await loadNurseLabOrders();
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
          <div className="brand"><span className="brand-mark brand-mark-logo"><img src="/swasthyasetu-logo.png" alt="SwasthyaSetu" className="brand-logo-img" /></span><span>Swasthya<span className="brand-light">Setu</span></span></div>
          <div className="signin-copy">
            <p className="eyebrow">{t.tagline}</p><h1>{t.title}</h1><p>{t.intro}</p>
            <div className="trust-line"><ShieldCheck size={18} /> Patient-controlled · Private by design</div>
          </div>
          <span className="aside-caption">CONTINUITY IS A CLINICAL FEATURE</span>
        </section>
        <section className="signin-panel">
          <div className="signin-corner-controls">
            <button
              type="button"
              className="corner-staff-button"
              onClick={() => {
                setShowStaffDrawer(true);
                if (!doctorsDirectory.length && !pathlabsDirectory.length) loadStaffDirectory();
              }}
            >
              <Menu size={15} /><span>{t.moreDemoDoctors}</span>
            </button>
            <div className="language-control"><Languages size={16} /><button onClick={() => setLanguage(language === "en" ? "bn" : "en")}>{t.language}</button></div>
          </div>
          <form className="signin-card" onSubmit={submitAuth}>
            <div className="signin-icon"><LockKeyhole size={21} /></div>
            <p className="eyebrow">OPD · DIAGNOSTICS · CONTINUITY</p>
            <div className="auth-toggle">
              <button type="button" className={authMode === "signin" ? "active" : ""} onClick={() => setAuthMode("signin")}>{t.signIn}</button>
              <button type="button" className={authMode === "create" ? "active" : ""} onClick={() => setAuthMode("create")}>{t.create}</button>
            </div>
            {authMode === "create" && <>
              <label>{t.fullName}<input value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} required /></label>
              <label>{t.role}<select value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}><option value="patient">{t.patient}</option><option value="doctor">{t.doctor}</option><option value="nurse">{t.nurse}</option></select></label>
              {form.role === "patient" && (
                <label>{t.abhaOptional}<input inputMode="numeric" placeholder={t.abhaPlaceholder} value={form.abha_id} onChange={(event) => setForm({ ...form, abha_id: event.target.value })} /></label>
              )}
              {form.role === "doctor" && <>
                <label>{t.doctorRegNo}<input value={form.reg_no} onChange={(event) => setForm({ ...form, reg_no: event.target.value })} required /></label>
                <label>{t.adminCode}<input type="password" autoComplete="off" value={form.admin_code} onChange={(event) => setForm({ ...form, admin_code: event.target.value })} required /></label>
                <label>{t.hospital}<select value={form.hospital} onChange={(event) => setForm({ ...form, hospital: event.target.value })}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label>
                <label>{t.department}<select value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}>{DEPARTMENTS.map((item) => <option key={item}>{item}</option>)}</select></label>
              </>}
              {form.role === "nurse" && <>
                <label>{t.nurseRegNo}<input value={form.reg_no} onChange={(event) => setForm({ ...form, reg_no: event.target.value })} required /></label>
                <label>{t.nurseAdminCode}<input type="password" autoComplete="off" value={form.admin_code} onChange={(event) => setForm({ ...form, admin_code: event.target.value })} required /></label>
                <label>{t.hospital}<select value={form.hospital} onChange={(event) => setForm({ ...form, hospital: event.target.value })}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label>
              </>}
            </>}
            <label>{t.phone}<input type="tel" autoComplete="tel" value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} required /></label>
            <label>{t.password}<input type="password" autoComplete={authMode === "signin" ? "current-password" : "new-password"} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} required minLength={authMode === "create" ? 8 : 1} /></label>
            <button className="button primary full" disabled={busy === "auth"}>{busy === "auth" ? <LoaderCircle className="spin" size={17} /> : null}{authMode === "signin" ? t.continue : t.register}</button>
            <p className="demo-hint">{t.demo}</p>
            <div className="demo-account-list">{DEMO_ACCOUNTS.map((account) => <button type="button" key={account.phone} onClick={() => { setAuthMode("signin"); setForm({ ...form, phone: account.phone, password: "demo123" }); }}><b>{account.phone}</b><span>{account.name}</span></button>)}</div>
            <p className="safety-note"><ShieldCheck size={15} /> Demo-only accounts. Do not enter real patient data.</p>
          </form>
        </section>
        {showStaffDrawer && (() => {
          const hospitalDoctors = doctorsDirectory.filter((doc) => doc.hospital === drawerHospital);
          const hospitalPathlabs = pathlabsDirectory.filter((nurse) => nurse.hospital === drawerHospital);
          return <div className="staff-drawer-backdrop" role="presentation" onClick={() => setShowStaffDrawer(false)}>
            <aside className="staff-side-drawer" role="dialog" aria-modal="true" aria-label={t.staffDirectoryTitle} onClick={(event) => event.stopPropagation()}>
              <header className="staff-drawer-header">
                <div>
                  <b>{t.staffDirectoryTitle}</b>
                  <small>{t.demo}</small>
                </div>
                <button type="button" className="modal-close" onClick={() => setShowStaffDrawer(false)} aria-label={t.close || "Close"}><X size={17} /></button>
              </header>
              <div className="staff-drawer-tabs">
                {HOSPITALS.map((hosp) => (
                  <button
                    type="button"
                    key={hosp}
                    className={drawerHospital === hosp ? "active" : ""}
                    onClick={() => setDrawerHospital(hosp)}
                  >{hosp}</button>
                ))}
              </div>
              <div className="staff-drawer-body">
                {directoryLoading && !hospitalDoctors.length && !hospitalPathlabs.length && (
                  <EmptyState text={t.loading} />
                )}
                {!directoryLoading && !hospitalDoctors.length && !hospitalPathlabs.length && (
                  <div className="staff-drawer-empty">
                    <EmptyState text={t.staffDirectoryEmpty} />
                    <button type="button" className="button secondary" onClick={loadStaffDirectory}>
                      <RefreshCw size={15} />{t.retryDirectory}
                    </button>
                  </div>
                )}
                {hospitalDoctors.length > 0 && <div className="staff-drawer-section">
                  <h4>{t.doctorsHeading} ({hospitalDoctors.length})</h4>
                  <div className="staff-drawer-list">
                    {hospitalDoctors.map((doc) => (
                      <button
                        type="button"
                        className="staff-drawer-item"
                        key={doc.phone}
                        onClick={() => {
                          setAuthMode("signin");
                          setForm({ ...form, phone: doc.phone, password: "demo123" });
                          setShowStaffDrawer(false);
                        }}
                      >
                        <div>
                          <b><Stethoscope size={13} className="inline-staff-icon" /> {doc.full_name}</b>
                          <span>{doc.department} · {doc.room_label}</span>
                          <small>{doc.opd_schedule}</small>
                        </div>
                        <span className="staff-phone-pill">{doc.phone}</span>
                      </button>
                    ))}
                  </div>
                </div>}
                {hospitalPathlabs.length > 0 && <div className="staff-drawer-section">
                  <h4>{t.pathlabHeading} ({hospitalPathlabs.length})</h4>
                  <div className="staff-drawer-list">
                    {hospitalPathlabs.map((nurse) => (
                      <button
                        type="button"
                        className="staff-drawer-item pathlab"
                        key={nurse.phone}
                        onClick={() => {
                          setAuthMode("signin");
                          setForm({ ...form, phone: nurse.phone, password: "demo123" });
                          setShowStaffDrawer(false);
                        }}
                      >
                        <div>
                          <b><Activity size={13} className="inline-staff-icon" /> {nurse.full_name}</b>
                          <span>{nurse.department} · {nurse.reg_no}</span>
                        </div>
                        <span className="staff-phone-pill">{nurse.phone}</span>
                      </button>
                    ))}
                  </div>
                </div>}
              </div>
            </aside>
          </div>;
        })()}
        <Toast message={toast} onClose={() => setToast("")} />
      </main>
    );
  }

  const isPatient = profile.role === "patient";
  const isNurse = profile.role === "nurse";
  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={(event) => event.preventDefault()}><span className="brand-mark brand-mark-logo"><img src="/swasthyasetu-logo.png" alt="SwasthyaSetu" className="brand-logo-img" /></span><span>Swasthya<span className="brand-light">Setu</span></span></a>
        <div className="topbar-right">
          <span className="role-pill"><UserRound size={14} />{isPatient ? t.patient : isNurse ? t.nurse : t.doctor}</span>
          <button className="language-button" onClick={() => setLanguage(language === "en" ? "bn" : "en")}><Languages size={16} />{t.language}</button>
          <button className="account-button" onClick={signOut} title={t.signOut}><span className="avatar">{profile.display_name?.[0]}</span><span className="account-name">{profile.display_name}</span><LogOut size={15} /></button>
        </div>
      </header>
      <main className="workspace">
        <div className="page-heading"><div><p className="eyebrow">{t.tagline}</p><h1>{t.title}</h1><p>{t.intro}</p></div><div className="privacy-chip"><ShieldCheck size={17} /><span>{profile.role.toUpperCase()}<br /><b>{profile.user_id}</b></span></div></div>
        <RoleTabs
          role={profile.role}
          active={isPatient ? patientTab : isNurse ? nurseTab : doctorTab}
          onChange={isPatient ? setPatientTab : isNurse ? setNurseTab : setDoctorTab}
          t={t}
        />
        {isPatient ? (
          <div className={`patient-layout patient-tab-${patientTab}`}>
            {patientTab === "booking" && <div className="booking-grid">
              <section className="content-card">
              <SectionTitle icon={<Activity size={20} />} title={t.triageTitle} />
              <form className="triage-form" onSubmit={findDepartment}>
                <label className="field">{t.symptoms}<textarea rows="4" placeholder={t.symptomHint} value={symptoms} onChange={(event) => setSymptoms(event.target.value)} required /></label>
                <div className="triage-actions">
                  <button type="button" className={`button ${recording ? "danger-outline" : "secondary"}`} onClick={toggleVoiceSymptoms} disabled={busy === "transcribe" || busy === "triage"}>
                    {busy === "transcribe" ? <LoaderCircle className="spin" size={16} /> : recording ? <Square size={15} /> : <Mic size={16} />}
                    {busy === "transcribe" ? t.voiceTranscribing : recording ? t.voiceStop : t.voiceSpeak}
                  </button>
                  <button className="button primary" disabled={busy === "triage" || recording}>{busy === "triage" ? <LoaderCircle className="spin" size={16} /> : <Stethoscope size={16} />}{t.findDepartment}</button>
                </div>
              </form>
              {triage && (() => {
                const matchingDoctors = doctorsDirectory.filter(
                  (doc) => doc.hospital === hospital && normalizeDepartmentName(doc.department) === normalizeDepartmentName(department)
                );
                const activeDoctor = matchingDoctors.find((doc) => doc.phone === selectedDoctorPhone) || matchingDoctors[0] || null;
                return <div className="triage-result">
                  <div><span className="result-label">{t.recommended}</span><strong>{triage.department}</strong><select value={department} onChange={(event) => { setDepartment(event.target.value); setSelectedDoctorPhone(""); }}>{DEPARTMENTS.map((item) => <option key={item}>{item}</option>)}</select></div>
                  <div><span className="result-label">{t.keywords}</span><div className="keyword-list">{triage.keywords?.map((word) => <span key={word}>{word}</span>)}</div></div>
                  <p><b>{t.reason}:</b> {triage.reason}</p><p className="disclaimer">{triage.disclaimer || t.disclaimer}</p>
                  <div className="book-row">
                    <label className="field">{t.hospital}<select value={hospital} onChange={(event) => { setHospital(event.target.value); setSelectedDoctorPhone(""); }}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label>
                    <button className="button primary" onClick={bookOPD} disabled={busy === "book"}>{busy === "book" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.book}</button>
                  </div>
                  {matchingDoctors.length > 0 && <div className="booking-doctor-picker">
                    <label className="field">{t.bookingDoctor}<select value={activeDoctor?.phone || ""} onChange={(event) => setSelectedDoctorPhone(event.target.value)}>
                      {matchingDoctors.map((doc) => (
                        <option key={doc.phone} value={doc.phone}>
                          {doc.full_name} · {doc.opd_schedule} · {doc.room_label}
                        </option>
                      ))}
                    </select></label>
                    {activeDoctor && <div className="specialist-preview-card">
                      <b>{activeDoctor.full_name} · {activeDoctor.qualifications}</b>
                      <span>{activeDoctor.designation} · {activeDoctor.department}</span>
                      <small>{t.opdSchedule}: {activeDoctor.opd_schedule} · {activeDoctor.room_label} · {activeDoctor.sub_specialty}</small>
                    </div>}
                  </div>}
                </div>;
              })()}
              </section>
              <section className="content-card">
                <SectionTitle icon={<Clock3 size={20} />} title={t.upcomingVisits} />
                {appointments.filter((item) => item.status === "booked").length
                  ? <div className="appointment-list">{appointments.filter((item) => item.status === "booked").map((item) => <AppointmentCard key={item.id} appointment={item} t={t} onBookReferred={bookReferral} onOpenDocument={openDocument} onToggleConsent={toggleAppointmentConsent} busy={busy} labOrders={patientLabOrders} />)}</div>
                  : <EmptyState text={t.noUpcomingVisits} />}
              </section>
            </div>}
            {patientTab === "visits" && <div className="patient-records-grid">
              <section className="content-card">
                <SectionTitle icon={<Clock3 size={20} />} title={t.bookings} />
                {appointments.filter((item) => item.status === "completed").length
                  ? <div className="appointment-list">{appointments.filter((item) => item.status === "completed").map((item) => <AppointmentCard key={item.id} appointment={item} t={t} onBookReferred={bookReferral} onOpenDocument={openDocument} onPrint={(docItem) => setPrintDoc({ kind: "prescription", data: docItem })} busy={busy} labOrders={patientLabOrders} />)}</div>
                  : <EmptyState text={t.noBookings} />}
              </section>
              <section className="content-card">
                <div className="section-head"><div className="head-icon teal"><Activity size={20} /></div><div><h2>{t.labReports}</h2></div><button className="button secondary refresh-button" onClick={() => loadPatientLabOrders().catch((error) => setToast(error.message))}><RefreshCw size={15} />{t.refreshLab}</button></div>
                {patientLabOrders.filter((order) => order.status === "completed").length
                  ? <div className="lab-report-list">{patientLabOrders.filter((order) => order.status === "completed").map((order) => <LabReportCard key={order.id} order={order} t={t} onOpenDocument={openDocument} onPrint={(docOrder) => setPrintDoc({ kind: "lab", data: docOrder })} />)}</div>
                  : <EmptyState text={t.noLabReports} />}
              </section>
            </div>}
            {patientTab === "memory" && <div className="patient-history-memory-grid">
              <section className="content-card">
                {patientHistory ? <ClinicalHistoryPanel history={patientHistory} t={t} onOpenDocument={openDocument} /> : <EmptyState text={t.loading} />}
              </section>
              <section className="content-card memory-card">
              <div className="abha-card">
                <div className="abha-card-head">
                  <div>
                    <b>{t.abhaLinkTitle}</b>
                    <small>{t.abhaLinkDesc}</small>
                  </div>
                  {profile.abha_id && <span className="abha-badge">{t.abhaLinked}: {formatAbhaId(profile.abha_id)}</span>}
                </div>
                <form className="abha-form" onSubmit={linkAbhaId}>
                  <input
                    inputMode="numeric"
                    placeholder={t.abhaPlaceholder}
                    value={abhaDraft}
                    onChange={(event) => setAbhaDraft(event.target.value)}
                    required
                  />
                  <button type="submit" className="button secondary" disabled={busy === "abha"}>
                    {busy === "abha" ? <LoaderCircle size={15} className="spin" /> : <ShieldCheck size={15} />}
                    {t.abhaLinkAction}
                  </button>
                </form>
              </div>
              <div className="section-head"><div className="head-icon violet"><ShieldCheck size={20} /></div><div><h2>{t.memoryVault}</h2><p>{t.privacyNote}</p></div><button className="button secondary refresh-button" onClick={() => loadMemories().catch((error) => setToast(error.message))}><RefreshCw size={15} />{t.viewMemory}</button></div>
              <p className="zero-pii-banner"><ShieldCheck size={14} /> {t.zeroPiiNote}</p>
              {memories.length ? <div className="memory-list">{memories.map((item, index) => <article className="memory-row" key={item.id ?? index}><div className="memory-dot"><Activity size={15} /></div><div className="memory-body"><p>{item.text || item.content || item.fact || item.statement || JSON.stringify(item)}</p><div className="memory-meta">{item.date && <span>{item.date}</span>}{item.status && <span>{item.status}</span>}</div></div></article>)}</div> : <EmptyState text={memories.length === 0 ? t.noMemories : t.loading} />}
              <div className="audit-log-panel">
                <div className="audit-log-head">
                  <b>{t.auditLogTitle}</b>
                  <button type="button" className="text-button" onClick={() => loadAuditLogs().catch(() => {})}><RefreshCw size={13} /></button>
                </div>
                {auditLogs.length ? <div className="audit-log-list">
                  {auditLogs.slice(0, 8).map((entry) => (
                    <div className={`audit-log-row ${entry.allowed ? "allowed" : "blocked"}`} key={entry.id}>
                      <div>
                        <b>{entry.actor_name}</b>
                        <span>{entry.action.replace(/_/g, " ")}{entry.hospital ? ` · ${entry.hospital}` : ""}</span>
                      </div>
                      <span className={`audit-pill ${entry.allowed ? "allowed" : "blocked"}`}>{entry.allowed ? "ALLOWED" : "BLOCKED"}</span>
                    </div>
                  ))}
                </div> : <small className="audit-empty">{t.auditLogEmpty}</small>}
              </div>
              <div className="forget-zone"><div><b>{t.forget}</b><span>{t.forgetConfirm}</span></div><button className="button danger-outline" onClick={forgetMemory} disabled={busy === "forget"}><Trash2 size={15} />{t.forget}</button></div>
              </section>
            </div>}
          </div>
        ) : isNurse ? (
          <div className="lab-workspace">
            {nurseTab === "queue" && <section className="content-card lab-queue-card">
              <div className="section-head">
                <div className="head-icon blue"><Activity size={20} /></div>
                <div><h2>{t.labQueue}</h2><p>{profile.hospital}</p></div>
                <span className="queue-filter"><Hospital size={15} /><span>{profile.hospital}</span></span>
              </div>
              <div className="lab-tabs">
                <button className={nurseStatus === "pending" ? "active" : ""} onClick={() => { setNurseStatus("pending"); setSelectedLabOrder(null); }}>{t.pendingLab}</button>
                <button className={nurseStatus === "completed" ? "active" : ""} onClick={() => { setNurseStatus("completed"); setSelectedLabOrder(null); }}>{t.completedLab}</button>
              </div>
              {labOrders.length ? <div className="lab-queue-list">{labOrders.map((order) => {
                const requested = (order.tests_requested || []).map((item) => typeof item === "string" ? item : item.name);
                return <article className={`lab-queue-item ${selectedLabOrder?.id === order.id ? "selected" : ""}`} key={order.id}>
                  <button className="lab-queue-select" disabled={order.status === "pending" && order.hospital !== profile.hospital} title={order.status === "pending" && order.hospital !== profile.hospital ? t.outsideHospital : ""} onClick={() => openLabOrder(order)}>
                    <span className="avatar"><UserRound size={16} /></span>
                    <span className="lab-order-identity"><b>{order.patient_name}</b><small>{t.patientPhone}: {order.patient_phone}</small><small>{order.hospital} · {t.orderedBy}: {order.ordered_by_doctor}</small><span className="keyword-list">{requested.map((test) => <i key={test}>{test}</i>)}</span>{order.instructions && <small>{t.pathlabInstructions}: {order.instructions}</small>}</span>
                    <span className={`status-pill ${order.status}`}>{order.status === "completed" ? t.completedLab : t.pendingLab}</span>
                  </button>
                  {order.hospital === profile.hospital && <DocumentLinks documents={order.documents} t={t} onOpenDocument={openDocument} />}
                </article>;
              })}</div> : <EmptyState text={nurseStatus === "pending" ? t.noQueue : t.noLabReports} />}
            </section>}
            {(nurseTab === "result" || (selectedLabOrder?.status === "completed" && nurseTab === "queue")) && <section className="content-card">
              {!selectedLabOrder ? <EmptyState text={t.selectLabOrder} /> : selectedLabOrder.status === "completed" ? <LabReportCard order={selectedLabOrder} t={t} onOpenDocument={openDocument} /> : <>
                <div className="section-head"><div className="head-icon teal"><Activity size={20} /></div><div><h2>{t.completeLab}</h2><p>{selectedLabOrder.patient_name} · {selectedLabOrder.hospital}</p></div></div>
                <p className="lab-patient-phone">{t.patientPhone}: <b>{selectedLabOrder.patient_phone}</b></p>
                <form className="lab-result-form" onSubmit={publishLabReport}>
                  <h3>{t.requestedTests}</h3>
                  {(selectedLabOrder.tests_requested || []).map((test) => {
                    const name = typeof test === "string" ? test : test.name;
                    const checked = checkedLabTests.includes(name);
                    return <div className="lab-result-test" key={name}>
                      <label className="test-check-item"><input type="checkbox" checked={checked} onChange={(event) => toggleLabTest(name, event.target.checked)} /><span>{name}{typeof test === "object" && test.instructions ? ` · ${test.instructions}` : ""}</span></label>
                      {checked && <div className="lab-result-fields">
                        {(() => {
                          const detail = labResultDetails.find((item) => item.test_name === name);
                          const template = labTemplates[name] || {};
                          const reportType = template.report_type || detail?.report_type;
                          if (reportType === "imaging") {
                            return <>
                              <b className="lab-type-label">{t.labImaging}</b>
                              <label className="field">{t.findings}<textarea rows="3" value={detail?.findings || ""} onChange={(event) => changeLabResult(name, "findings", event.target.value)} /></label>
                              <label className="field">{t.impression}<textarea rows="2" value={detail?.impression || ""} onChange={(event) => changeLabResult(name, "impression", event.target.value)} /></label>
                              <label className="field">{t.recommendation}<textarea rows="2" value={detail?.recommendation || ""} onChange={(event) => changeLabResult(name, "recommendation", event.target.value)} /></label>
                            </>;
                          }
                          if (detail?.parameters?.length) {
                            return <div className="lab-parameter-list">
                              <b className="lab-type-label">{reportType === "qualitative" ? t.labQualitative : reportType === "single_numeric" ? t.labSingle : t.labPanel}</b>
                              <p className="catalog-disclaimer">{t.catalogReference}</p>
                              {detail.parameters.map((parameter) => {
                                const definition = (template.parameters || []).find((item) => item.name === parameter.name) || {};
                                const qualitative = definition.input_type === "qualitative";
                                return <div className="lab-parameter-row" key={parameter.name}>
                                  <label className="field">{parameter.name}
                                    {qualitative ? <select
                                      value={parameter.value}
                                      onChange={(event) => changeLabParameter(name, parameter.name, "value", event.target.value)}
                                    >
                                      <option value="">—</option>
                                      {(definition.options || ["Negative", "Positive", "Reactive", "Non-reactive"]).map((option) => <option key={option}>{option}</option>)}
                                    </select> : <input
                                      type="text"
                                      inputMode={definition.input_type === "numeric" ? "decimal" : undefined}
                                      placeholder={definition.unit ? `${t.resultValue} (${definition.unit})` : t.resultValue}
                                      value={parameter.value}
                                      onChange={(event) => changeLabParameter(name, parameter.name, "value", event.target.value)}
                                    />}
                                  </label>
                                  {parameter.unit && <small>{t.resultUnit}: {parameter.unit}</small>}
                                  {parameter.reference_range && <small>{t.referenceRange}: {parameter.reference_range}</small>}
                                  {parameter.value && <ResultFlag value={parameter.value} low={parameter.low} high={parameter.high} t={t} />}
                                </div>;
                              })}
                            </div>;
                          }
                          return <>
                            <label className="field">{t.resultValue}<input value={detail?.value || ""} onChange={(event) => changeLabResult(name, "value", event.target.value)} /></label>
                            <label className="field">{t.resultUnit}<input value={detail?.unit || ""} onChange={(event) => changeLabResult(name, "unit", event.target.value)} /></label>
                            <label className="field">{t.referenceRange}<input value={detail?.reference_range || ""} onChange={(event) => changeLabResult(name, "reference_range", event.target.value)} /></label>
                            <label className="field">{t.findings}<input value={detail?.findings || ""} onChange={(event) => changeLabResult(name, "findings", event.target.value)} /></label>
                          </>;
                        })()}
                      </div>}
                    </div>;
                  })}
                  <label className="field">{t.resultSummary}<textarea rows="3" value={labSummary} onChange={(event) => setLabSummary(event.target.value)} /></label>
                  <label className="field report-picker">{t.labReportImage}<span className="button secondary"><Upload size={15} />{t.chooseDocument}<input type="file" multiple accept="image/jpeg,image/png,image/webp,application/pdf" onChange={(event) => chooseUploads(event, labReport, setLabReport)} /></span></label>
                  <SelectedFiles files={labReport} t={t} onRemove={(index) => setLabReport(labReport.filter((_, itemIndex) => itemIndex !== index))} />
                  <button className="button primary" disabled={busy === "publish-lab" || checkedLabTests.length !== (selectedLabOrder.tests_requested || []).length                   || (!labSummary.trim() && !labResultDetails.some((item) => item.value?.trim() || item.findings?.trim() || item.impression?.trim() || item.recommendation?.trim() || item.parameters?.some((parameter) => parameter.value?.trim())) && !labReport.length)}>
                    {busy === "publish-lab" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.publishReport}
                  </button>
                </form>
              </>}
            </section>}
          </div>
        ) : (
          <div className="doctor-layout">
            {profile.doctor_profile && <div className="doctor-profile-banner">
              <div>
                <b>{profile.doctor_profile.full_name}</b>
                <span>{profile.doctor_profile.qualifications} · {profile.doctor_profile.designation}</span>
              </div>
              <div className="doctor-profile-meta">
                <span>{profile.doctor_profile.department}</span>
                <span>{profile.doctor_profile.room_label} · {profile.doctor_profile.opd_schedule}</span>
                <span>{t.regLabel}: {profile.doctor_profile.registration_no} · {profile.doctor_profile.council}</span>
              </div>
            </div>}
            {doctorTab === "queue" && <section className="content-card">
              <div className="section-head"><div className="head-icon blue"><Stethoscope size={20} /></div><div><h2>{t.queue}</h2><p>{profile.hospital || t.hospital}</p></div><span className="queue-filter"><Hospital size={15} /><span>{profile.hospital || t.hospital}</span></span></div>
              {appointments.length ? <div className="queue-list">{appointments.map((item) => <button className={`queue-item ${selected?.id === item.id ? "selected" : ""}`} key={item.id} disabled={item.hospital !== profile.hospital} title={item.hospital !== profile.hospital ? t.outsideHospital : ""} onClick={() => openPatient(item)}>
                <span className="avatar"><UserRound size={16} /></span><span className="queue-patient"><b>{item.patient_name}</b><small>{item.hospital} · {item.department}</small><small>{item.extracted_keywords?.join(" · ") || t.keywordsEmpty}</small></span><span className="button secondary queue-select">{language === "bn" ? "দেখুন" : "Select"}</span>
              </button>)}</div> : <EmptyState text={t.noQueue} />}
            </section>}
            {doctorTab !== "queue" && <section className="content-card">
              {!selected ? <EmptyState text={t.selectPatient} /> : <>
                <div className="section-head"><div className="head-icon teal"><ShieldCheck size={20} /></div><div><h2>{t.brief}</h2><p>{selected.patient_name} · {selected.department} · {selected.hospital}</p></div><div className="brief-badges">{brief?.specialty_lens && <span className="specialty-lens-badge">{brief.specialty_lens} {t.briefLensSuffix}</span>}<span className="time-badge"><Clock3 size={14} />30-SECOND READ</span></div></div>
                {doctorTab === "history" && (busy === "brief" ? <EmptyState text={t.loading} /> : brief && <>
                  <ClinicalHighlights highlights={patientHistory?.latest_highlights} t={t} />
                  <div className="safety-checks"><b>{t.safety}</b><div className={brief.allergies?.length ? "safety-red" : "safety-amber"}><AlertCircle size={16} />{brief.allergies?.length ? `${t.redCheck} ${brief.allergies.join(" · ")}` : t.amberCheck}</div><div className="safety-amber"><ShieldCheck size={16} />{t.amberCheck}</div></div>
                  <div className="clinical-columns">
                    <div className="brief-grid">
                      <BriefPanel title={t.allergies} values={brief.allergies || []} empty={t.emptyBrief} />
                      <BriefPanel title={t.meds} values={(brief.medications || []).map((item) => [item.name, item.dose, item.status].filter(Boolean).join(" · "))} empty={t.emptyBrief} />
                      <BriefPanel title={t.labs} values={(brief.recent_tests || []).map((item) => [item.name, item.date, item.hospital, item.result].filter(Boolean).join(" · "))} empty={t.emptyBrief} />
                    </div>
                    <LabReportsPanel reports={doctorPatientLabOrders.filter((order) => order.status === "completed")} t={t} onOpenDocument={openDocument} />
                  </div>
                  <div className="summary-panel"><div className="panel-title"><span className="panel-icon blue"><Activity size={16} /></span><h3>{language === "bn" ? "সারাংশ" : "Clinical summary"}</h3></div><p>{brief.summary || t.emptyBrief}</p></div>
                  <ClinicalHistoryPanel history={patientHistory} t={t} onOpenDocument={openDocument} />
                </>)}
                {doctorTab === "care" && <form className="complete-form" onSubmit={completeVisit}>
                    <h3>{language === "bn" ? "চিকিৎসা চালিয়ে যান" : "Continue care"}</h3>
                    <label className="field">{t.diagnosis}<CatalogInput
                      kind="disease"
                      department={profile?.doctor_profile?.department || profile?.department || ""}
                      value={diagnosis}
                      onChange={setDiagnosis}
                      onSelect={chooseDiagnosis}
                      request={request}
                      t={t}
                      placeholder={t.suggestDisease}
                    /></label>
                    <label className="field">{t.visitNotes}<textarea rows="3" value={visitNotes} onChange={(event) => setVisitNotes(event.target.value)} /></label>
                    <SpecialistExamPanel
                      department={profile?.doctor_profile?.department || profile?.department}
                      values={specialistExam}
                      onChange={setSpecialistExam}
                      language={language}
                      t={t}
                    />
                    <section className="structured-editor">
                      <h4>{t.prescribedMeds}</h4>
                      <div className="structured-fields medicine-fields">
                        <label className="field">{t.medicineName}<CatalogInput
                          kind="medicine"
                          department={profile?.doctor_profile?.department || profile?.department || ""}
                          value={medicineDraft.name}
                          onChange={(name) => setMedicineDraft({ ...medicineDraft, name })}
                          onSelect={chooseMedicine}
                          request={request}
                          t={t}
                          placeholder={t.suggestMedicine}
                        /></label>
                        <label className="field">{t.dose}<input value={medicineDraft.dose} onChange={(event) => setMedicineDraft({ ...medicineDraft, dose: event.target.value })} /></label>
                        <label className="field">{t.timing}<input value={medicineDraft.timing} onChange={(event) => setMedicineDraft({ ...medicineDraft, timing: event.target.value })} /></label>
                        <label className="field">{t.duration}<input value={medicineDraft.duration} onChange={(event) => setMedicineDraft({ ...medicineDraft, duration: event.target.value })} /></label>
                      </div>
                      <button type="button" className="button secondary" onClick={() => checkAndAdd("medicine", medicineDraft)} disabled={busy === "medicine-check" || !medicineDraft.name.trim()}>
                        {busy === "medicine-check" ? <LoaderCircle size={15} className="spin" /> : <ShieldCheck size={15} />}{t.addMedicine}
                      </button>
                      <p className="catalog-disclaimer">{t.medicineDefaults}</p>
                      {medicines.length > 0 && <div className="structured-list">{medicines.map((item, index) => <div className="structured-row" key={`${item.name}-${index}`}><span><b>{item.name}</b><small>{[item.dose, item.timing, item.duration].filter(Boolean).join(" · ")}</small></span><button type="button" className="text-button" onClick={() => setMedicines(medicines.filter((_, itemIndex) => itemIndex !== index))}>{t.remove}</button></div>)}</div>}
                    </section>
                    {safetyReview && <div className="review-result has-alert">
                      <b>{t.reviewCheck}</b>
                      {safetyReview.alerts?.length ? safetyReview.alerts.map((alert, index) => <div className={`clash-alert ${alert.severity === "red" ? "red" : "amber"}`} key={`${alert.title}-${index}`}><strong>{alert.title}</strong><span>{alert.detail}</span></div>) : <p className="review-rationale">{safetyReview.rationale || t.amberCheck}</p>}
                      {pendingSafetyAdd && <div className="continue-save"><button type="button" className="button secondary" onClick={() => { setPendingSafetyAdd(null); setSafetyReview(null); }}>{t.cancelReview}</button><button type="button" className="button primary" onClick={() => addCheckedItem(pendingSafetyAdd.kind, pendingSafetyAdd.value)}>{t.addAfterReview}</button></div>}
                    </div>}
                    <section className="structured-editor">
                      <label className="consent-box compact"><input type="checkbox" checked={testsOrdered} onChange={(event) => { setTestsOrdered(event.target.checked); if (!event.target.checked) setOrderedTests([]); }} /><span className="checkmark">✓</span><span>{t.testsOrdered}</span></label>
                      {testsOrdered && <>
                        <h4>{t.orderedTests}</h4>
                        <div className="test-checklist">{STANDARD_TESTS.map((name) => {
                          const checked = orderedTests.some((item) => item.name === name);
                          return <label className="test-check-item" key={name}><input type="checkbox" checked={checked} disabled={busy === "test-check"} onChange={(event) => {
                            if (event.target.checked) checkAndAdd("test", { name, instructions: "" });
                            else setOrderedTests(orderedTests.filter((item) => item.name !== name));
                          }} /><span>{name}</span></label>;
                        })}</div>
                        <div className="structured-fields test-fields">
                          <label className="field">{t.customTest}<CatalogInput
                            kind="test"
                            department={profile?.doctor_profile?.department || profile?.department || ""}
                            value={testDraft.name}
                            onChange={(name) => setTestDraft({ ...testDraft, name })}
                            onSelect={chooseTest}
                            request={request}
                            t={t}
                            placeholder={t.suggestTest}
                          /></label>
                          <label className="field">{t.testInstructions}<input value={testDraft.instructions} onChange={(event) => setTestDraft({ ...testDraft, instructions: event.target.value })} /></label>
                        </div>
                        <button type="button" className="button secondary" onClick={() => checkAndAdd("test", testDraft)} disabled={busy === "test-check" || !testDraft.name.trim()}>
                          {busy === "test-check" ? <LoaderCircle size={15} className="spin" /> : <ShieldCheck size={15} />}{t.addTest}
                        </button>
                        {orderedTests.length > 0 && <div className="structured-list">{orderedTests.map((item, index) => <div className="structured-row" key={`${item.name}-${index}`}><span><b>{item.name}</b><small>{item.instructions}</small></span><button type="button" className="text-button" onClick={() => setOrderedTests(orderedTests.filter((_, itemIndex) => itemIndex !== index))}>{t.remove}</button></div>)}</div>}
                      </>}
                    </section>
                    <section className="structured-editor">
                      <label className="consent-box compact"><input type="checkbox" checked={referred} onChange={(event) => setReferred(event.target.checked)} /><span className="checkmark">✓</span><span>{t.referred}</span></label>
                      {referred && (() => {
                        const hospitalDoctors = doctorsDirectory.filter((doc) => doc.hospital === referralHospital);
                        const availableDepts = hospitalDoctors.length
                          ? Array.from(new Set(hospitalDoctors.map((doc) => doc.department)))
                          : DEPARTMENTS;
                        const matchingSpecialists = hospitalDoctors.filter(
                          (doc) => normalizeDepartmentName(doc.department) === normalizeDepartmentName(referralDepartment)
                        );
                        const selectedSpecialist = matchingSpecialists.find((doc) => doc.phone === referralDoctorPhone);
                        return <div className="structured-fields referral-fields">
                          <label className="field">{t.referralHospital}<select value={referralHospital} onChange={(event) => {
                            const nextHospital = event.target.value;
                            const nextDocs = doctorsDirectory.filter((doc) => doc.hospital === nextHospital);
                            const nextDepts = nextDocs.length ? Array.from(new Set(nextDocs.map((doc) => doc.department))) : DEPARTMENTS;
                            setReferralHospital(nextHospital);
                            if (!nextDepts.includes(referralDepartment)) setReferralDepartment(nextDepts[0] || DEPARTMENTS[0]);
                            setReferralDoctorPhone("");
                          }}>{HOSPITALS.map((item) => <option key={item}>{item}</option>)}</select></label>
                          <label className="field">{t.referralDepartment}<select value={referralDepartment} onChange={(event) => {
                            setReferralDepartment(event.target.value);
                            setReferralDoctorPhone("");
                          }}>{availableDepts.map((item) => <option key={item}>{item}</option>)}</select></label>
                          <label className="field wide">{t.referralSpecialist}<select value={referralDoctorPhone} onChange={(event) => setReferralDoctorPhone(event.target.value)}>
                            <option value="">{t.anySpecialist}</option>
                            {matchingSpecialists.map((doc) => (
                              <option key={doc.phone} value={doc.phone}>
                                {doc.full_name} · {doc.qualifications} · {doc.opd_schedule} · {doc.room_label}
                              </option>
                            ))}
                          </select></label>
                          {selectedSpecialist && <div className="specialist-preview-card wide">
                            <b>{selectedSpecialist.full_name}</b>
                            <span>{selectedSpecialist.qualifications} · {selectedSpecialist.designation}</span>
                            <small>{t.opdSchedule}: {selectedSpecialist.opd_schedule} · {selectedSpecialist.room_label} · {selectedSpecialist.sub_specialty}</small>
                          </div>}
                          <label className="field wide">{t.referralReason}<textarea rows="2" value={referralReason} onChange={(event) => setReferralReason(event.target.value)} required={referred} /></label>
                        </div>;
                      })()}
                    </section>
                    <label className="field">{t.allergies}<input value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Separate with commas" /></label>
                    <label className="field report-picker">{t.report}<span className="button secondary"><Upload size={15} />{t.chooseDocument}<input type="file" multiple accept="image/jpeg,image/png,image/webp,application/pdf" onChange={(event) => chooseUploads(event, report, setReport)} /></span></label>
                    <SelectedFiles files={report} t={t} onRemove={(index) => setReport(report.filter((_, itemIndex) => itemIndex !== index))} />
                    <label className="consent-box"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span className="checkmark">✓</span><span>{t.consent}</span></label>
                    <button className="button primary" disabled={busy === "complete" || !consent || (testsOrdered && !orderedTests.length) || (referred && !referralReason.trim())}>{busy === "complete" ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />}{t.completeVisit}</button>
                  </form>}
              </>}
            </section>}
          </div>
        )}
        <footer className="app-footer"><span><HeartPulse size={14} /> SwasthyaSetu · OPD continuity</span><span>Decision support only · Verify with the patient</span></footer>
      </main>
      {documentPreview && <DocumentPreviewModal
        document={documentPreview}
        t={t}
        onClose={() => setDocumentPreview(null)}
      />}
      {printDoc && <PrintDocumentSheet
        printDoc={printDoc}
        profile={profile}
        t={t}
        onClose={() => setPrintDoc(null)}
      />}
      <Toast message={toast} onClose={() => setToast("")} />
    </div>
  );
}

function SectionTitle({ icon, title }) {
  return <div className="section-head"><div className="head-icon teal">{icon}</div><div><h2>{title}</h2></div></div>;
}

export function RoleTabs({ role, active, onChange, t }) {
  const tabs = role === "patient"
    ? [["booking", t.tabBooking], ["visits", t.tabRecords], ["memory", t.tabPatientHistory]]
    : role === "doctor"
      ? [["queue", t.tabQueue], ["history", t.tabHistory], ["care", t.tabCare]]
      : [["queue", t.tabPathlab], ["result", t.tabResult]];
  return <nav className="role-tabs" aria-label="Dashboard sections">
    {tabs.map(([value, label]) => <button
      type="button"
      key={value}
      className={active === value ? "active" : ""}
      aria-current={active === value ? "page" : undefined}
      onClick={() => onChange(value)}
    >{label}</button>)}
  </nav>;
}

function CatalogInput({ kind, department = "", value, onChange, onSelect, request, t, placeholder }) {
  const [suggestions, setSuggestions] = useState([]);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    if (!value.trim()) {
      setSuggestions([]);
      setLoading(false);
      return () => { active = false; };
    }
    const timer = setTimeout(() => {
      setLoading(true);
      setSuggestions([]);
      const query = new URLSearchParams({ type: kind, q: value, limit: "8" });
      if (department) query.set("department", department);
      request(`/api/reference/suggest?${query.toString()}`)
        .then((result) => {
          if (active) {
            setSuggestions(result.items || []);
            setActiveIndex(-1);
          }
        })
        .catch(() => {
          if (active) setSuggestions([]);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 120);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [kind, department, request, value]);

  function select(item) {
    onSelect(item);
    setOpen(false);
    setActiveIndex(-1);
  }

  function handleKeyDown(event) {
    if (!open || !suggestions.length) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) => (index + 1) % suggestions.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => (index - 1 + suggestions.length) % suggestions.length);
    } else if (event.key === "Enter" && activeIndex >= 0) {
      event.preventDefault();
      select(suggestions[activeIndex]);
    } else if (event.key === "Escape") {
      setOpen(false);
    }
  }

  const secondary = (item) => kind === "medicine"
    ? [...(item.brands || []), item.category, ...(item.strengths_and_forms || []).slice(0, 2)].filter(Boolean).join(" · ")
    : kind === "disease"
      ? `${item.icd10} · ${item.default_department}`
      : `${item.code} · ${item.category}`;

  return <div className="catalog-autocomplete">
    <input
      value={value}
      placeholder={placeholder}
      onChange={(event) => { onChange(event.target.value); setOpen(true); }}
      onFocus={() => setOpen(true)}
      onBlur={() => setTimeout(() => setOpen(false), 120)}
      onKeyDown={handleKeyDown}
      role="combobox"
      aria-expanded={open && suggestions.length > 0}
      aria-autocomplete="list"
    />
    {open && suggestions.length > 0 && <ul className="catalog-suggestions" role="listbox">
      {suggestions.map((item, index) => <li key={`${item.name}-${item.code || item.icd10 || ""}`}>
        <button
          type="button"
          role="option"
          aria-selected={activeIndex === index}
          className={activeIndex === index ? "active" : ""}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => select(item)}
        >
          <strong>{item.name}</strong><small>{secondary(item)} · {item.source === "nlm" ? t.nlmCatalog : t.localCatalog}</small>
        </button>
      </li>)}
    </ul>}
    {open && value.trim() && <small className="catalog-hint">
      {loading ? t.catalogLoading : t.selectSuggestion}
    </small>}
  </div>;
}

export function AppointmentCard({ appointment, t, onBookReferred, onOpenDocument, onPrint, onToggleConsent, busy, labOrders }) {
  const medicines = appointment.prescription_medicines || [];
  const tests = appointment.ordered_tests || [];
  const labOrder = labOrders.find((order) => order.appointment_id === appointment.id);
  const assignedDoctor = appointment.assigned_doctor_profile;
  const completingDoctor = appointment.completed_by_doctor_profile;
  const referredDoctor = appointment.referred_to_doctor_profile;
  const consentGranted = appointment.history_access_consent !== false;
  return (
    <article className="appointment-card">
      <div className="appointment-heading">
        <b>{appointment.hospital}</b>
        <span className={`status-pill ${appointment.status}`}>{appointment.status === "completed" ? t.completed : t.upcoming}</span>
      </div>
      <p>{appointment.department} · {new Date(appointment.created_at).toLocaleString()}</p>
      {assignedDoctor && <p className="assigned-specialist-pill">{assignedDoctor.full_name} · {assignedDoctor.room_label} · {assignedDoctor.opd_schedule}</p>}
      <div className="keyword-list">{(appointment.extracted_keywords || []).map((word) => <span key={word}>{word}</span>)}</div>
      <small>{t.symptomsCol}: {appointment.symptoms_raw}</small>
      {appointment.status === "booked" && onToggleConsent && (
        <div className={`consent-control-row ${consentGranted ? "granted" : "revoked"}`}>
          <span><ShieldCheck size={14} /> {consentGranted ? t.consentGranted : t.consentRevoked}</span>
          <button
            type="button"
            className={`button ${consentGranted ? "secondary" : "primary"}`}
            disabled={busy === `consent-${appointment.id}`}
            onClick={() => onToggleConsent(appointment)}
          >
            {consentGranted ? t.revokeAccess : t.grantAccess}
          </button>
        </div>
      )}
      {appointment.status === "completed" && <div className="care-card">
        <h3>{t.prescriptionCard}</h3>
        {completingDoctor && <DoctorLetterhead doctor={completingDoctor} t={t} />}
        {appointment.diagnosis && <div className="history-detail"><b>{t.diagnosisRecorded}</b><p>{appointment.diagnosis}</p></div>}
        {appointment.specialist_exam_json && <SpecialistExamSummary exam={appointment.specialist_exam_json} t={t} />}
        <h4>{t.prescribedMeds}</h4>
        {medicines.length ? <ul className="care-medicine-list">{medicines.map((item, index) => <li key={`${item.name}-${index}`}><b>{item.name}</b><span>{[item.dose, item.timing, item.duration].filter(Boolean).join(" · ")}</span></li>)}</ul> : <p className="empty-note">{t.noPrescription}</p>}
        {appointment.tests_ordered && <section className="patient-tests"><h4>{t.testChecklist}</h4>{tests.length ? <CareTestChecklist tests={tests} labOrder={labOrder} t={t} /> : <p className="empty-note">{t.noTests}</p>}</section>}
        {appointment.referred && (() => {
          const referralBooked = Boolean(appointment.referral_booked);
          return <div className="referral-banner">
            <div>
              <b>{t.referralBanner}: {appointment.referral_hospital} · {appointment.referred_to_department || appointment.referral_department}</b>
              {referredDoctor && <small>{referredDoctor.full_name} · {referredDoctor.qualifications} · {referredDoctor.opd_schedule} · {referredDoctor.room_label}</small>}
              <p>{appointment.referral_reason}</p>
            </div>
            <button
              className={`button ${referralBooked ? "referral-booked" : "primary"}`}
              onClick={() => onBookReferred(appointment)}
              disabled={referralBooked || busy === "referral"}
            >
              {!referralBooked && busy === "referral" ? <LoaderCircle size={15} className="spin" /> : <CheckCircle2 size={15} />}
              {referralBooked ? t.referralBooked : t.bookReferred}
            </button>
          </div>;
        })()}
        <DocumentLinks documents={appointment.documents} t={t} onOpenDocument={onOpenDocument} />
        {onPrint && <div className="print-action-row"><button type="button" className="button secondary" onClick={() => onPrint(appointment)}><Printer size={15} />{t.printPrescription}</button></div>}
      </div>}
    </article>
  );
}

function CareTestChecklist({ tests, labOrder, t }) {
  const checkedTests = labOrder?.result_details?.checked_tests || [];
  return <div className="patient-test-list">{tests.map((test, index) => {
    const reportReady = checkedTests.some((name) => name.toLowerCase() === test.name.toLowerCase());
    return <div key={`${test.name}-${index}`} className={`patient-test-row ${reportReady ? "checked" : ""}`}>
      <span><b>{test.name}</b>{test.instructions && <small>{test.instructions}</small>}</span>
      <strong className={`test-status ${reportReady ? "ready" : "pending"}`}>{reportReady ? t.reportReady : t.pendingAtLab}</strong>
    </div>;
  })}</div>;
}

function LabReportsPanel({ reports, t, onOpenDocument }) {
  return <section className="doctor-lab-reports">
    <h3>{t.doctorLabReports}</h3>
    {reports.length ? <div className="lab-report-list">{reports.map((order) => <LabReportCard key={order.id} order={order} t={t} onOpenDocument={onOpenDocument} />)}</div> : <p className="empty-note">{t.noDoctorLabReports}</p>}
  </section>;
}

export function LabReportCard({ order, t, onOpenDocument, onPrint }) {
  const details = order.result_details || {};
  const results = Array.isArray(details) ? details : details.results || [];
  const completedTests = Array.isArray(details) ? [] : details.checked_tests || [];
  const requested = (order.tests_requested || []).map((item) => (
    typeof item === "string" ? item : item.name
  ));
  return <article className="lab-report-card">
    <div className="lab-report-heading"><b>{order.patient_name}</b><span>{order.hospital} · {order.created_at ? new Date(order.created_at).toLocaleDateString() : ""}</span></div>
    {(order.ordered_by_doctor || order.nurse_name) && <p>{order.ordered_by_doctor ? `${t.orderedBy}: ${order.ordered_by_doctor}` : `${t.nurseName}: ${order.nurse_name}`}</p>}
    <div className="keyword-list">{(completedTests.length ? completedTests : requested).map((test) => <span key={test}>{test}</span>)}</div>
    {order.result_summary && <p className="lab-summary">{order.result_summary}</p>}
    {results.map((item, index) => <div className="lab-result-line" key={`${item.test_name}-${index}`}>
      <b>{item.test_name}</b>
      {item.parameters?.length
        ? <div className="lab-result-parameters">{item.parameters.map((parameter, parameterIndex) => <div className="lab-result-parameter" key={`${parameter.name}-${parameterIndex}`}>
          <strong>{parameter.name}</strong>
          <span>{[parameter.value, parameter.unit, parameter.reference_range && `${t.referenceRange}: ${parameter.reference_range}`].filter(Boolean).join(" · ")}</span>
          {parameter.flag && <ResultFlag flag={parameter.flag} t={t} />}
        </div>)}</div>
        : <span>{[item.value, item.unit, item.reference_range && `${t.referenceRange}: ${item.reference_range}`, item.findings].filter(Boolean).join(" · ")}</span>}
      {[item.findings, item.impression, item.recommendation].filter(Boolean).map((text, textIndex) => <p key={`${item.test_name}-note-${textIndex}`}>{text}</p>)}
    </div>)}
    {order.report_image_name && <small>{t.labReportImage}: {order.report_image_name}</small>}
    {order.nurse_name && <small>{t.nurseName}: {order.nurse_name}</small>}
    {order.completed_at && <small>{new Date(order.completed_at).toLocaleString()}</small>}
    <DocumentLinks documents={order.documents} t={t} onOpenDocument={onOpenDocument} />
    {onPrint && order.status === "completed" && <div className="print-action-row"><button type="button" className="button secondary" onClick={() => onPrint(order)}><Printer size={15} />{t.printLabReport}</button></div>}
  </article>;
}

function ResultFlag({ value, low, high, flag: givenFlag, t }) {
  let flag = givenFlag;
  if (!flag && value !== undefined && value !== null && String(value).trim()) {
    const text = String(value).trim().toLowerCase();
    if (["positive", "reactive", "detected", "present", "abnormal"].includes(text)) flag = "abnormal";
    else if (["negative", "non-reactive", "not detected", "absent", "normal"].includes(text)) flag = "info";
    else {
      const numeric = Number(text);
      if (Number.isFinite(numeric) && low != null && numeric < Number(low)) flag = "low";
      else if (Number.isFinite(numeric) && high != null && numeric > Number(high)) flag = "high";
      else if (Number.isFinite(numeric) && (low != null || high != null)) flag = "normal";
      else flag = "info";
    }
  }
  if (!flag) return null;
  const label = flag === "low" ? t.low
    : flag === "high" ? t.high
      : flag === "normal" ? t.normal
        : flag === "abnormal" ? t.abnormal : t.info;
  return <span className={`result-flag ${flag}`}>{label}</span>;
}

export function DocumentLinks({ documents = [], t, onOpenDocument }) {
  if (!documents.length) return null;
  return <div className="document-links">
    {documents.map((document) => <button
      type="button"
      className="document-link"
      key={document.id}
      onClick={() => onOpenDocument(document)}
    >
      {document.content_type === "application/pdf"
        ? <FileText size={14} />
        : <ImageIcon size={14} />}
      <span>{document.content_type === "application/pdf" ? t.pdfBadge : t.imageBadge}</span>
      <small>{document.filename}</small>
    </button>)}
  </div>;
}

function SelectedFiles({ files, t, onRemove }) {
  if (!files.length) return null;
  return <ul className="selected-files" aria-label={t.documents}>
    {files.map((file, index) => {
      const isPdf = file.type === "application/pdf";
      return <li className="selected-file" key={`${file.name}-${file.lastModified}-${index}`}>
        {isPdf ? <FileText size={15} /> : <ImageIcon size={15} />}
        <span className="file-type-badge">{isPdf ? t.pdfBadge : t.imageBadge}</span>
        <span className="selected-file-name" title={file.name}>{file.name}</span>
        <small>{formatFileSize(file.size)}</small>
        <button
          type="button"
          className="remove-file"
          aria-label={`${t.removeFile}: ${file.name}`}
          onClick={() => onRemove(index)}
        >
          <X size={14} />
        </button>
      </li>;
    })}
  </ul>;
}

function ClinicalHighlights({ highlights, t }) {
  if (!highlights) return null;
  const visit = highlights.most_recent_visit;
  const referral = highlights.active_referral;
  const lab = highlights.latest_lab_report;
  const labDetails = lab?.result_details?.results || [];
  return <section className="clinical-highlights">
    <h3>{t.clinicalHighlights}</h3>
    <div className="highlight-grid">
      <article className="highlight-card allergy-highlight">
        <b>{t.allergies} / {t.safety}</b>
        <p>{highlights.allergies?.length ? highlights.allergies.join(" · ") : t.noAllergies}</p>
      </article>
      {referral && <article className="highlight-card referral-highlight">
        <b>{t.activeReferral}</b>
        <p>{referral.source_hospital} · {referral.source_doctor}</p>
        <strong>{referral.hospital} · {referral.department}</strong>
        <small>{referral.reason}</small>
      </article>}
      {visit && <article className="highlight-card visit-highlight">
        <b>{t.recentVisit}</b>
        <p>{visit.hospital} · {visit.department}</p>
        <small>{visit.doctor_name} · {visit.date ? new Date(visit.date).toLocaleString() : ""}</small>
        {visit.diagnosis && <strong>{t.diagnosisRecorded}: {visit.diagnosis}</strong>}
        {visit.doctor_notes && <blockquote>{visit.doctor_notes}</blockquote>}
      </article>}
      <article className="highlight-card medicines-highlight">
        <b>{t.recentMedicines}</b>
        {highlights.recent_medicines?.length
          ? highlights.recent_medicines.map((item, index) => <span key={`${item.name}-${index}`}><strong>{item.name}</strong> · {[item.dose, item.timing, item.duration].filter(Boolean).join(" · ")}</span>)
          : <p>{t.noPrescription}</p>}
      </article>
      {lab && <article className="highlight-card lab-highlight">
        <b>{t.labs} · {lab.hospital}</b>
        <p>{lab.tests?.map((item) => typeof item === "string" ? item : item.name).join(" · ")}</p>
        {lab.result_summary && <strong>{lab.result_summary}</strong>}
        {labDetails.map((item, index) => <div className="highlight-lab-result" key={`${item.test_name}-${index}`}>
          <strong>{item.test_name}</strong>
          {item.parameters?.length
            ? item.parameters.map((parameter, parameterIndex) => <small key={`${parameter.name}-${parameterIndex}`}>
              {parameter.name}: {[parameter.value, parameter.unit].filter(Boolean).join(" ")}
              {parameter.flag && <ResultFlag flag={parameter.flag} t={t} />}
            </small>)
            : <small>{[item.value, item.unit, item.findings].filter(Boolean).join(" · ")}</small>}
        </div>)}
      </article>}
    </div>
  </section>;
}

export function ClinicalHistoryPanel({ history, t, onOpenDocument }) {
  if (!history) return null;
  return <section className="clinical-history">
    <div className="history-heading"><h3>{t.history}</h3><span>{history.patient?.full_name}{history.patient?.abha_id ? ` · ABHA ${formatAbhaId(history.patient.abha_id)}` : ""}</span></div>
    {history.recent_visits?.length ? <div className="history-timeline">
      {history.recent_visits.map((visit, index) => <article className={`history-visit ${index === 0 ? "latest" : ""}`} key={visit.appointment_id}>
        <div className="history-visit-heading">
          <div><b>{visit.hospital}</b><span>{visit.department} · {visit.date ? new Date(visit.date).toLocaleString() : ""}</span></div>
          {index === 0 && <strong className="latest-badge">{t.latest}</strong>}
        </div>
        <p className="history-doctor">{t.visitDoctor}: {visit.doctor_name}</p>
        <p className="history-symptoms"><b>{t.symptomsCol}:</b> {visit.symptoms}</p>
        {visit.diagnosis && <div className="history-detail"><b>{t.diagnosisRecorded}</b><p>{visit.diagnosis}</p></div>}
        {visit.specialist_exam_json && <SpecialistExamSummary exam={visit.specialist_exam_json} t={t} />}
        {visit.doctor_notes && <div className="doctor-notes-callout"><b>{t.doctorNotes}</b><p>{visit.doctor_notes}</p></div>}
        <HistoryMedicines medicines={visit.prescription_medicines} t={t} />
        {visit.ordered_tests?.length > 0 && <div className="history-detail"><b>{t.orderedTests}</b><div className="keyword-list">{visit.ordered_tests.map((test, testIndex) => <span key={`${test.name}-${testIndex}`}>{test.name}{test.instructions ? ` · ${test.instructions}` : ""}</span>)}</div></div>}
        {visit.referral && <div className="history-referral"><b>{t.referralBanner}: {visit.referral.hospital} · {visit.referral.department}</b><p>{visit.referral.reason}</p></div>}
        <DocumentLinks documents={visit.documents} t={t} onOpenDocument={onOpenDocument} />
      </article>)}
    </div> : <p className="empty-note">{t.noHistory}</p>}
    {history.lab_reports?.length > 0 && <section className="history-labs">
      <h4>{t.doctorLabReports}</h4>
      <div className="lab-report-list">{history.lab_reports.map((report) => <LabReportCard
        key={report.lab_order_id}
        order={{
          id: report.lab_order_id,
          patient_name: history.patient?.full_name,
          hospital: report.hospital,
          created_at: report.date,
          completed_at: report.status === "completed" ? report.date : null,
          status: report.status,
          tests_requested: report.tests,
          result_summary: report.result_summary,
          result_details: report.result_details,
          nurse_name: report.nurse_name,
          documents: report.documents,
        }}
        t={t}
        onOpenDocument={onOpenDocument}
      />)}</div>
    </section>}
    {history.documents?.length > 0 && <div className="all-documents">
      <h4>{t.documents}</h4>
      <DocumentLinks documents={history.documents} t={t} onOpenDocument={onOpenDocument} />
    </div>}
  </section>;
}

function HistoryMedicines({ medicines = [], t }) {
  return <div className="history-detail">
    <b>{t.prescribedMeds}</b>
    {medicines.length
      ? <ul className="history-medicines">{medicines.map((item, index) => <li key={`${item.name}-${index}`}>
        <strong>{item.name}</strong>
        <span>{[item.dose, item.timing, item.duration].filter(Boolean).join(" · ")}</span>
      </li>)}</ul>
      : <p className="empty-note">{t.noPrescription}</p>}
  </div>;
}

function DocumentPreviewModal({ document, t, onClose }) {
  const isPdf = document.contentType === "application/pdf";
  return <div className="document-modal-backdrop" role="presentation" onClick={onClose}>
    <section className="document-modal" role="dialog" aria-modal="true" aria-label={document.filename} onClick={(event) => event.stopPropagation()}>
      <header className="document-modal-heading">
        <div><FileText size={18} /><div><b>{document.filename}</b><small>{document.contentType}</small></div></div>
        <button type="button" className="modal-close" onClick={onClose} aria-label={t.close}><X size={17} /></button>
      </header>
      <div className="document-preview-content">
        {isPdf
          ? <iframe title={document.filename} src={document.url} />
          : <img src={document.url} alt={document.filename} />}
      </div>
      <footer className="document-modal-actions">
        <a className="button secondary" href={document.url} target="_blank" rel="noopener noreferrer">
          {t.openNewTab}
        </a>
        <a className="button primary" href={document.url} download={document.filename}><Download size={15} />{t.download}</a>
        <button type="button" className="button secondary" onClick={onClose}>{t.close}</button>
      </footer>
    </section>
  </div>;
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

export function PrintDocumentSheet({ printDoc, profile, t, onClose }) {
  if (!printDoc) return null;
  const isPrescription = printDoc.kind === "prescription";
  const item = printDoc.data || {};
  const abhaDisplay = profile?.abha_id ? formatAbhaId(profile.abha_id) : "";
  const doctor = item.completed_by_doctor_profile;
  const medicines = item.prescription_medicines || [];
  const orderedTests = item.ordered_tests || [];
  const examEntries = Object.entries(item.specialist_exam_json || {}).filter(
    ([, val]) => val !== "" && val !== null && val !== undefined && val !== false
  );
  const labDetails = item.result_details || {};
  const labResults = Array.isArray(labDetails) ? labDetails : labDetails.results || [];
  const attachments = item.documents || [];

  return <div className="print-sheet-backdrop" role="presentation" onClick={onClose}>
    <section className="print-sheet-modal" role="dialog" aria-modal="true" onClick={(event) => event.stopPropagation()}>
      <div className="print-sheet-toolbar">
        <b>{isPrescription ? t.govtOpdHeader : t.govtLabHeader}</b>
        <div className="print-sheet-toolbar-actions">
          <button type="button" className="button primary" onClick={() => window.print()}><Printer size={15} />{t.printNow}</button>
          <button type="button" className="button secondary" onClick={onClose}><X size={15} />{t.close || "Close"}</button>
        </div>
      </div>
      <article className="print-sheet" id="print-sheet-root">
        <header className="print-sheet-header">
          <div className="print-sheet-brand">
            <img src="/swasthyasetu-logo.png" alt="SwasthyaSetu" />
            <div>
              <small>{isPrescription ? t.govtOpdHeader : t.govtLabHeader}</small>
              <h2>{item.hospital}</h2>
              <p>SwasthyaSetu · Dept. of Health &amp; Family Welfare (Prototype Template)</p>
            </div>
          </div>
          <div className="print-sheet-id">
            <b>{isPrescription ? `RX-${item.id}` : `LAB-${item.id}`}</b>
            <span>{new Date(item.completed_at || item.created_at || Date.now()).toLocaleString()}</span>
            {isPrescription && <span>{item.department}</span>}
          </div>
        </header>

        <section className="print-meta-grid">
          <div><b>{t.fullName || "Patient"}:</b> {item.patient_name || profile?.display_name}</div>
          <div><b>{t.phone || "Phone"}:</b> {item.patient_phone || profile?.phone}</div>
          {abhaDisplay && <div><b>ABHA ID:</b> {abhaDisplay}</div>}
          {isPrescription && doctor && (
            <div className="wide">
              <b>{t.visitDoctor || "Clinician"}:</b> {doctor.full_name} ({doctor.qualifications} · {doctor.designation}) · {doctor.room_label} · {t.regLabel}: {doctor.registration_no} ({doctor.council})
            </div>
          )}
          {!isPrescription && (
            <>
              {item.ordered_by_doctor && <div><b>{t.orderedBy}:</b> {item.ordered_by_doctor}</div>}
              {item.nurse_name && <div><b>{t.nurseName}:</b> {item.nurse_name}</div>}
            </>
          )}
        </section>

        {isPrescription ? <>
          <section className="print-section">
            <h4>{t.symptomsCol || "Chief Complaints"} &amp; {t.diagnosisRecorded || "Diagnosis"}</h4>
            <p><b>{t.symptomsCol}:</b> {item.symptoms_raw}</p>
            {item.diagnosis && <p><b>{t.diagnosisRecorded}:</b> {item.diagnosis}</p>}
            {item.doctor_notes && <p><b>{t.doctorNotes}:</b> {item.doctor_notes}</p>}
          </section>

          {examEntries.length > 0 && <section className="print-section">
            <h4>{t.specialistExam}</h4>
            <div className="print-kv-grid">
              {examEntries.map(([key, val]) => (
                <div key={key}><span>{key.replace(/_/g, " ")}:</span> <b>{typeof val === "boolean" ? "Yes" : String(val)}</b></div>
              ))}
            </div>
          </section>}

          <section className="print-section">
            <h4>Rx · {t.prescribedMeds}</h4>
            {medicines.length ? <table className="print-table">
              <thead><tr><th>#</th><th>{t.medicineName}</th><th>{t.dose}</th><th>{t.timing}</th><th>{t.duration}</th></tr></thead>
              <tbody>
                {medicines.map((med, idx) => (
                  <tr key={`${med.name}-${idx}`}><td>{idx + 1}</td><td><b>{med.name}</b></td><td>{med.dose || "-"}</td><td>{med.timing || "-"}</td><td>{med.duration || "-"}</td></tr>
                ))}
              </tbody>
            </table> : <p>{t.noPrescription}</p>}
          </section>

          {item.tests_ordered && orderedTests.length > 0 && <section className="print-section">
            <h4>{t.orderedTests}</h4>
            <ul className="print-bullets">
              {orderedTests.map((test, idx) => <li key={`${test.name}-${idx}`}><b>{test.name}</b>{test.instructions ? ` — ${test.instructions}` : ""}</li>)}
            </ul>
          </section>}

          {item.referred && <section className="print-section print-referral-box">
            <h4>{t.referralBanner}</h4>
            <p><b>{item.referral_hospital} · {item.referred_to_department || item.referral_department}</b></p>
            {item.referred_to_doctor_profile && <p>{item.referred_to_doctor_profile.full_name} ({item.referred_to_doctor_profile.qualifications}) · {item.referred_to_doctor_profile.opd_schedule} · {item.referred_to_doctor_profile.room_label}</p>}
            <p>{item.referral_reason}</p>
          </section>}
        </> : <>
          {item.result_summary && <section className="print-section">
            <h4>{t.resultSummary || "Result Summary"}</h4>
            <p>{item.result_summary}</p>
          </section>}

          <section className="print-section">
            <h4>{t.labReports}</h4>
            {labResults.map((res, idx) => <div className="print-lab-block" key={`${res.test_name}-${idx}`}>
              <b>{res.test_name}</b>
              {res.parameters?.length ? <table className="print-table">
                <thead><tr><th>Parameter</th><th>Value</th><th>Unit</th><th>{t.referenceRange}</th><th>Flag</th></tr></thead>
                <tbody>
                  {res.parameters.map((p, pIdx) => (
                    <tr key={`${p.name}-${pIdx}`}><td>{p.name}</td><td><b>{p.value || "-"}</b></td><td>{p.unit || "-"}</td><td>{p.reference_range || "-"}</td><td>{(p.flag || "info").toUpperCase()}</td></tr>
                  ))}
                </tbody>
              </table> : <p>{[res.value, res.unit, res.reference_range && `${t.referenceRange}: ${res.reference_range}`].filter(Boolean).join(" · ")}</p>}
              {[res.findings, res.impression, res.recommendation].filter(Boolean).map((note, nIdx) => <p key={nIdx}>{note}</p>)}
            </div>)}
          </section>
        </>}

        {attachments.length > 0 && <section className="print-section">
          <h4>{t.documents} (Softcopy in Portal)</h4>
          <ul className="print-bullets">
            {attachments.map((doc) => <li key={doc.id}>{doc.filename} ({doc.content_type})</li>)}
          </ul>
        </section>}

        <footer className="print-sheet-footer">
          <p className="print-plate-note">{t.physicalPlateNote}</p>
          <div className="print-signatures">
            <span>Self-printable from SwasthyaSetu Portal · Decision-support template</span>
            <span>Authorised Signatory ({isPrescription ? (doctor?.full_name || "OPD Clinician") : (item.nurse_name || "Pathlab Verifier")})</span>
          </div>
        </footer>
      </article>
    </section>
  </div>;
}

function DoctorLetterhead({ doctor, t }) {
  if (!doctor) return null;
  return <div className="doctor-letterhead">
    <div>
      <b>{doctor.full_name}</b>
      <span>{doctor.qualifications} · {doctor.designation}</span>
    </div>
    <small>{doctor.department} · {doctor.room_label} · {t.regLabel}: {doctor.registration_no} ({doctor.council})</small>
  </div>;
}

function SpecialistExamPanel({ department, values, onChange, language, t }) {
  const config = getSpecialistExamConfig(department);
  if (!config) return null;
  const isBn = language === "bn";
  const curb = config.hasCurb65 ? computeCurb65(values) : null;
  return <section className="structured-editor specialist-exam-panel">
    <div className="specialist-exam-head">
      <h4>{isBn ? config.titleBn : config.titleEn}</h4>
      {curb && <span className={`curb65-badge ${curb.tier}`}>
        {t.curb65Score}: {curb.score}/5 · {isBn ? curb.labelBn : curb.labelEn}
      </span>}
    </div>
    <div className="structured-fields specialist-fields">
      {config.fields.map((field) => {
        const label = isBn ? field.labelBn : field.labelEn;
        const helper = isBn ? field.helperBn : field.helperEn;
        if (field.type === "checkbox") {
          return <label className="consent-box compact specialist-check" key={field.key}>
            <input
              type="checkbox"
              checked={Boolean(values[field.key])}
              onChange={(event) => onChange({ ...values, [field.key]: event.target.checked })}
            />
            <span className="checkmark">✓</span>
            <span>{label}</span>
          </label>;
        }
        if (field.type === "select") {
          return <label className="field" key={field.key}>
            {label}
            <select
              value={values[field.key] || ""}
              onChange={(event) => onChange({ ...values, [field.key]: event.target.value })}
            >
              <option value="">--</option>
              {(field.options || []).map((option) => <option key={option} value={option}>{option}</option>)}
            </select>
          </label>;
        }
        return <label className="field" key={field.key}>
          {label}
          <input
            type={field.type === "number" ? "number" : "text"}
            step={field.type === "number" ? "any" : undefined}
            value={values[field.key] ?? ""}
            placeholder={isBn ? (field.placeholderBn || field.placeholderEn || "") : (field.placeholderEn || "")}
            onChange={(event) => onChange({ ...values, [field.key]: event.target.value })}
          />
          {helper && <small className="specialist-helper">{helper}</small>}
        </label>;
      })}
    </div>
    <p className="catalog-disclaimer">{t.clinicalSupportNote}</p>
  </section>;
}

function SpecialistExamSummary({ exam, t }) {
  if (!exam || typeof exam !== "object") return null;
  const entries = Object.entries(exam).filter(([, value]) => value !== "" && value !== null && value !== undefined && value !== false);
  if (!entries.length) return null;
  return <div className="history-detail specialist-exam-summary">
    <b>{t.specialistExam}</b>
    <div className="keyword-list">
      {entries.map(([key, value]) => <span key={key}>{key.replace(/_/g, " ")}: {typeof value === "boolean" ? "yes" : String(value)}</span>)}
    </div>
  </div>;
}
