import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { fileURLToPath } from "node:url";
import parser from "@babel/parser";
import babelTraverse from "@babel/traverse";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const sourcePath = fileURLToPath(new URL("./App.jsx", import.meta.url));
const source = await readFile(sourcePath, "utf8");
const stylePath = fileURLToPath(new URL("./style.css", import.meta.url));
const styles = await readFile(stylePath, "utf8");
const traverse = babelTraverse.default || babelTraverse;

test("App document handler and role views have valid bindings", () => {
  const ast = parser.parse(source, { sourceType: "module", plugins: ["jsx"] });
  const browserGlobals = new Set([
    "AbortController", "Array", "Boolean", "Date", "document", "Error", "File",
    "FormData", "JSON", "Math", "Number", "Object", "Promise", "Set", "String",
    "URL", "URLSearchParams", "clearTimeout", "encodeURIComponent", "fetch",
    "createImageBitmap", "sessionStorage", "setTimeout", "undefined", "window",
  ]);
  const unresolved = [];
  const missingComponents = [];
  const wiredViews = new Set();
  let appPath;

  traverse(ast, {
    Program(path) {
      for (const name of Object.keys(path.scope.globals)) {
        if (!browserGlobals.has(name)) unresolved.push(name);
      }
    },
    FunctionDeclaration(path) {
      if (path.node.id?.name === "App") appPath = path;
    },
    JSXOpeningElement(path) {
      const { name } = path.node;
      if (name.type === "JSXIdentifier" && /^[A-Z]/.test(name.name)
        && !path.scope.getBinding(name.name)) {
        missingComponents.push(name.name);
      }
      const componentName = name.type === "JSXIdentifier" ? name.name : "";
      const hasDocumentHandler = path.node.attributes.some((attribute) => (
        attribute.type === "JSXAttribute"
        && attribute.name.name === "onOpenDocument"
        && attribute.value?.expression?.name === "openDocument"
      ));
      if (hasDocumentHandler) wiredViews.add(componentName);
    },
  });

  assert.deepEqual(unresolved, [], `Unexpected unbound identifiers: ${unresolved.join(", ")}`);
  assert.deepEqual(missingComponents, [], `Unbound JSX components: ${missingComponents.join(", ")}`);
  assert.ok(appPath, "App function should be present");
  const openDocumentBinding = appPath.scope.getBinding("openDocument");
  assert.ok(openDocumentBinding, "openDocument must be bound in App's render scope");
  assert.equal(openDocumentBinding.path.findParent((path) => path.isFunction()), appPath);
  for (const view of [
    "AppointmentCard", "LabReportCard", "DocumentLinks",
    "LabReportsPanel", "ClinicalHistoryPanel",
  ]) {
    assert.ok(wiredViews.has(view), `${view} must receive onOpenDocument`);
  }
});

test("Patient, Nurse/Pathlab, and Doctor document views render their actions", async () => {
  const vite = await createServer({
    configFile: fileURLToPath(new URL("../vite.config.js", import.meta.url)),
    optimizeDeps: { noDiscovery: true, include: [] },
    server: { middlewareMode: true },
    appType: "custom",
  });

  try {
    const {
      AppointmentCard,
      ClinicalHistoryPanel,
      DocumentLinks,
      LabReportCard,
      RoleTabs,
    } = await vite.ssrLoadModule("/src/App.jsx");
    const t = {
      completed: "Completed",
      upcoming: "Booked",
      symptomsCol: "Symptoms",
      prescriptionCard: "Prescription",
      prescribedMeds: "Medicines",
      noPrescription: "None recorded",
      viewPrescription: "View prescription",
      viewLabReport: "View lab report",
      orderedBy: "Ordered by",
      referenceRange: "Reference range",
      history: "Visit history",
      latest: "Latest",
      visitDoctor: "Doctor",
      doctorNotes: "Doctor notes",
      noHistory: "No visits",
      doctorLabReports: "Lab reports",
      nurseName: "Pathlab staff",
      documents: "Documents",
      imageBadge: "Image",
      pdfBadge: "PDF",
      openNewTab: "Open in new tab",
      noTests: "No tests",
      referralBanner: "Referral",
      bookReferred: "Book referred OPD",
      referralBooked: "OPD booked",
    };
    const prescription = {
      id: 11,
      doc_type: "prescription",
      filename: "visit.pdf",
      content_type: "application/pdf",
    };
    const labReport = {
      id: 12,
      doc_type: "lab_report",
      filename: "cbc.png",
      content_type: "image/png",
    };
    const openDocument = () => {};
    const render = (element) => renderToStaticMarkup(element);

    const patientBooking = render(React.createElement(AppointmentCard, {
      appointment: {
        id: 2,
        status: "completed",
        hospital: "Burdwan District Hospital",
        department: "General Medicine",
        created_at: "2026-12-15T10:00:00",
        symptoms_raw: "Cough",
        extracted_keywords: [],
        prescription_medicines: [],
        ordered_tests: [],
        documents: [prescription],
      },
      t,
      onBookReferred: () => {},
      onOpenDocument: openDocument,
      busy: "",
      labOrders: [],
    }));
    assert.match(patientBooking, /visit\.pdf/);
    assert.match(patientBooking, /PDF/);

    const openReferralCard = render(React.createElement(AppointmentCard, {
      appointment: {
        id: 20,
        status: "completed",
        hospital: "Burdwan District Hospital",
        department: "General Medicine",
        created_at: "2026-12-15T10:00:00",
        symptoms_raw: "Cough",
        extracted_keywords: [],
        prescription_medicines: [],
        ordered_tests: [],
        referred: true,
        referral_hospital: "SSKM Hospital Kolkata",
        referral_department: "Pulmonology",
        referral_reason: "Specialist chest evaluation",
        referral_booked: false,
        documents: [],
      },
      t,
      onBookReferred: () => {},
      onOpenDocument: openDocument,
      busy: "",
      labOrders: [],
    }));
    assert.match(openReferralCard, /<button class="button primary">.*Book referred OPD<\/button>/);

    const bookedReferralCard = render(React.createElement(AppointmentCard, {
      appointment: {
        id: 20,
        status: "completed",
        hospital: "Burdwan District Hospital",
        department: "General Medicine",
        created_at: "2026-12-15T10:00:00",
        symptoms_raw: "Cough",
        extracted_keywords: [],
        prescription_medicines: [],
        ordered_tests: [],
        referred: true,
        referral_hospital: "SSKM Hospital Kolkata",
        referral_department: "Pulmonology",
        referral_reason: "Specialist chest evaluation",
        referral_booked: true,
        documents: [],
      },
      t,
      onBookReferred: () => {},
      onOpenDocument: openDocument,
      busy: "",
      labOrders: [],
    }));
    assert.match(bookedReferralCard, /<button class="button referral-booked" disabled="">.*OPD booked<\/button>/);

    const patientLabReport = render(React.createElement(LabReportCard, {
      order: {
        id: 4,
        patient_name: "Patient",
        hospital: "Burdwan District Hospital",
        created_at: "2026-12-15T10:00:00",
        tests_requested: ["CBC"],
        result_details: { checked_tests: ["CBC"], results: [] },
        documents: [labReport],
      },
      t,
      onOpenDocument: openDocument,
    }));
    assert.match(patientLabReport, /cbc\.png/);
    assert.match(patientLabReport, /Image/);

    const nurseQueue = render(React.createElement(DocumentLinks, {
      documents: [prescription, labReport],
      t,
      onOpenDocument: openDocument,
    }));
    assert.match(nurseQueue, /visit\.pdf/);
    assert.match(nurseQueue, /cbc\.png/);

    const doctorHistory = render(React.createElement(ClinicalHistoryPanel, {
      history: {
        patient: { full_name: "Patient" },
        recent_visits: [{
          appointment_id: 2,
          hospital: "Burdwan District Hospital",
          department: "General Medicine",
          doctor_name: "Dr. Sen",
          date: "2026-12-15T10:00:00",
          symptoms: "Cough",
          doctor_notes: "Follow up next week.",
          prescription_medicines: [],
          ordered_tests: [],
          referral: null,
          documents: [prescription],
        }],
        lab_reports: [],
        documents: [prescription, labReport],
      },
      t,
      onOpenDocument: openDocument,
    }));
    assert.match(doctorHistory, /visit\.pdf/);
    assert.match(doctorHistory, /cbc\.png/);

    const roleTabLabels = {
      tabBooking: "Book OPD",
      tabRecords: "Prescriptions & reports",
      tabPatientHistory: "History & memory",
      tabQueue: "OPD queue",
      tabHistory: "Patient history",
      tabCare: "Continue care",
      tabPathlab: "Pathlab queue",
      tabResult: "Enter results",
    };
    for (const [role, labels] of [
      ["patient", ["Book OPD", "Prescriptions &amp; reports", "History &amp; memory"]],
      ["doctor", ["OPD queue", "Patient history", "Continue care"]],
      ["nurse", ["Pathlab queue", "Enter results"]],
    ]) {
      const markup = render(React.createElement(RoleTabs, {
        role,
        active: labels[0],
        onChange: () => {},
        t: roleTabLabels,
      }));
      for (const label of labels) assert.ok(markup.includes(label), `${role} tab missing: ${label}`);
    }
  } finally {
    await vite.close();
  }
});

test("role tab layouts use the full desktop width and stack at tablet sizes", () => {
  assert.match(styles, /\.workspace\s*\{\s*width:\s*min\(1380px,\s*95vw\)/);
  assert.match(styles, /\.doctor-layout,\s*\.lab-workspace\s*\{\s*grid-template-columns:\s*minmax\(0,\s*1fr\)/);
  assert.match(styles, /\.booking-grid,\s*\.patient-records-grid,\s*\.patient-history-memory-grid\s*\{\s*display:\s*grid/);
  assert.match(styles, /@media\s*\(max-width:\s*860px\)\s*\{\s*\.booking-grid,\s*\.patient-records-grid,\s*\.patient-history-memory-grid,\s*\.clinical-columns\s*\{\s*grid-template-columns:\s*1fr/);
});

test("specialistExamConfig computes CURB-65 tiers and handles department fallback", async () => {
  const vite = await createServer({
    configFile: fileURLToPath(new URL("../vite.config.js", import.meta.url)),
    optimizeDeps: { noDiscovery: true, include: [] },
    server: { middlewareMode: true },
    appType: "custom",
  });
  try {
    const {
      computeCurb65,
      getSpecialistExamConfig,
    } = await vite.ssrLoadModule("/src/config/specialistExamConfig.ts");

    const low = computeCurb65({ respiratory_rate: 22, confusion: true });
    assert.equal(low.score, 1);
    assert.equal(low.tier, "low");

    const moderate = computeCurb65({ respiratory_rate: 32, confusion: true });
    assert.equal(moderate.score, 2);
    assert.equal(moderate.tier, "moderate");

    const high = computeCurb65({
      respiratory_rate: 34,
      confusion: true,
      bun_gt_19: true,
      bp_low: true,
    });
    assert.equal(high.score, 4);
    assert.equal(high.tier, "high");

    assert.equal(getSpecialistExamConfig("General Medicine"), null);
    assert.equal(getSpecialistExamConfig("Pulmonology")?.hasCurb65, true);
    assert.equal(getSpecialistExamConfig("Pulmonary Medicine")?.hasCurb65, true);
    const ortho = getSpecialistExamConfig("Orthopedics");
    assert.equal(ortho?.department, "Orthopedics");
    assert.ok(ortho?.fields.some((f) => f.key === "key_exam_finding"));
  } finally {
    await vite.close();
  }
});

test("PrintDocumentSheet renders structured Government OPD prescription and Pathlab report templates", async () => {
  const vite = await createServer({
    configFile: fileURLToPath(new URL("../vite.config.js", import.meta.url)),
    optimizeDeps: { noDiscovery: true, include: [] },
    server: { middlewareMode: true },
    appType: "custom",
  });
  try {
    const { PrintDocumentSheet } = await vite.ssrLoadModule("/src/App.jsx");
    const t = {
      govtOpdHeader: "Government OPD Clinical Prescription",
      govtLabHeader: "Government Pathlab Diagnostic Report",
      printNow: "Print / Save PDF",
      close: "Close",
      fullName: "Full name",
      phone: "Phone number",
      visitDoctor: "Doctor",
      regLabel: "Reg",
      symptomsCol: "Symptoms",
      diagnosisRecorded: "Diagnosis",
      doctorNotes: "Doctor notes",
      specialistExam: "Specialist examination",
      prescribedMeds: "Medicines",
      medicineName: "Medicine name",
      dose: "Dose",
      timing: "Timing",
      duration: "Duration",
      noPrescription: "None",
      orderedTests: "Ordered tests",
      referralBanner: "Referral",
      resultSummary: "Result summary",
      labReports: "Lab reports",
      referenceRange: "Reference range",
      documents: "Documents",
      orderedBy: "Ordered by",
      nurseName: "Pathlab staff",
      physicalPlateNote: "Physical X-ray / imaging plates must be collected from the hospital Pathlab counter.",
    };

    const rxHtml = renderToStaticMarkup(React.createElement(PrintDocumentSheet, {
      printDoc: {
        kind: "prescription",
        data: {
          id: 42,
          hospital: "Burdwan District Hospital",
          department: "Pulmonary Medicine",
          patient_name: "Rahul Das",
          patient_phone: "9000000001",
          symptoms_raw: "Fever and cough",
          diagnosis: "Community-acquired pneumonia",
          prescription_medicines: [{ name: "Azithromycin", dose: "500 mg", timing: "OD", duration: "5 days" }],
          ordered_tests: [],
          documents: [{ id: 1, filename: "rx.pdf", content_type: "application/pdf" }],
        },
      },
      profile: { display_name: "Rahul Das", phone: "9000000001", abha_id: "91123456789012" },
      t,
      onClose: () => {},
    }));
    assert.match(rxHtml, /Government OPD Clinical Prescription/);
    assert.match(rxHtml, /RX-42/);
    assert.match(rxHtml, /91-1234-5678-9012/);
    assert.match(rxHtml, /Azithromycin/);
    assert.match(rxHtml, /Physical X-ray/);

    const labHtml = renderToStaticMarkup(React.createElement(PrintDocumentSheet, {
      printDoc: {
        kind: "lab",
        data: {
          id: 19,
          hospital: "Burdwan District Hospital",
          patient_name: "Rahul Das",
          patient_phone: "9000000001",
          ordered_by_doctor: "Dr. Arindam Sen",
          nurse_name: "Priya Das",
          result_summary: "Mild leukocytosis",
          result_details: {
            results: [{
              test_name: "CBC",
              parameters: [{ name: "WBC", value: "12400", unit: "/cumm", reference_range: "4000-11000", flag: "high" }],
            }],
          },
          documents: [{ id: 2, filename: "xray-plate.png", content_type: "image/png" }],
        },
      },
      profile: { display_name: "Rahul Das", phone: "9000000001" },
      t,
      onClose: () => {},
    }));
    assert.match(labHtml, /Government Pathlab Diagnostic Report/);
    assert.match(labHtml, /LAB-19/);
    assert.match(labHtml, /WBC/);
    assert.match(labHtml, /12400/);
    assert.match(labHtml, /xray-plate\.png/);
  } finally {
    await vite.close();
  }
});
