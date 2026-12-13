function formatDetail(detail) {
  if (typeof detail === "string") return detail.trim();

  if (Array.isArray(detail)) {
    return detail.map(formatDetail).filter(Boolean).join("; ");
  }

  if (!detail || typeof detail !== "object") {
    return detail == null ? "" : String(detail);
  }

  const message = detail.msg || detail.message || detail.title;
  if (typeof message === "string") {
    const location = Array.isArray(detail.loc)
      ? detail.loc.filter((part) => !["body", "query", "path", "header"].includes(part)).join(".")
      : "";
    return location ? `${location}: ${message}` : message;
  }

  if (Object.hasOwn(detail, "detail")) return formatDetail(detail.detail);

  return Object.entries(detail)
    .filter(([key]) => !["input", "ctx", "type", "url"].includes(key))
    .map(([key, value]) => {
      const readable = formatDetail(value);
      return readable ? `${key}: ${readable}` : "";
    })
    .filter(Boolean)
    .join("; ");
}

export function apiError(response, fallback = "Something went wrong. Please try again.") {
  const detail = response && typeof response === "object" && !Array.isArray(response)
    ? response.detail ?? response.message
    : response;
  return formatDetail(detail) || fallback;
}
