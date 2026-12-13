import assert from "node:assert/strict";
import test from "node:test";
import { apiError } from "./apiError.js";

test("formats string FastAPI details", () => {
  assert.equal(apiError({ detail: "Consent is required." }), "Consent is required.");
});

test("formats Pydantic validation errors without exposing submitted input", () => {
  assert.equal(
    apiError({
      detail: [
        { loc: ["body", "visit_date"], msg: "Input should be a valid date", input: "bad-date" },
        { loc: ["body", "medicines", 0, "name"], msg: "Field required", input: { private: true } },
      ],
    }),
    "visit_date: Input should be a valid date; medicines.0.name: Field required",
  );
});

test("formats object details without rendering object coercion", () => {
  assert.equal(apiError({ detail: { reason: "Invalid visit", field: { name: "visit_date" } } }),
    "reason: Invalid visit; field: name: visit_date");
});

test("uses a fallback when a detail has no readable message", () => {
  assert.equal(apiError({ detail: null }), "Something went wrong. Please try again.");
});
