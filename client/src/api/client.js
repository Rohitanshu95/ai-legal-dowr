const API_BASE = "/api";

export async function fetchKpis() {
  const res = await fetch(`${API_BASE}/kpis`);
  if (!res.ok) throw new Error("Failed to fetch KPIs");
  return res.json();
}

export async function fetchCases({ search = "", category = "ALL", priority = "ALL" } = {}) {
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (category && category !== "ALL") params.set("category", category);
  if (priority && priority !== "ALL") params.set("priority", priority);
  const res = await fetch(`${API_BASE}/cases?${params.toString()}`);
  if (!res.ok) throw new Error("Failed to fetch cases");
  return res.json();
}

export async function fetchCaseAnalysis(caseNo) {
  const encoded = encodeURIComponent(caseNo);
  const res = await fetch(`${API_BASE}/cases/${encoded}/analysis`);
  if (!res.ok) throw new Error("Failed to fetch case analysis");
  return res.json();
}

export async function triggerSync(forceAi = false) {
  const res = await fetch(`${API_BASE}/sync?force_ai=${forceAi}`, { method: "POST" });
  if (!res.ok) throw new Error("Sync failed");
  return res.json();
}

export async function sendChat(caseNo, question, options = {}) {
  const normalized =
    typeof options === "boolean"
      ? { includePrecedents: options }
      : options || {};

  const {
    includePrecedents = false,
    mode = "auto",
    draftType = null,
    history = [],
  } = normalized;

  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      case_no: caseNo,
      question,
      include_precedents: includePrecedents,
      mode,
      draft_type: draftType,
      history,
    }),
  });
  if (!res.ok) throw new Error("Chat request failed");
  return res.json();
}

export async function downloadDocx(caseNo, docType, customContent = null, customTitle = null) {
  const res = await fetch(`${API_BASE}/draft-docx`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      case_no: caseNo,
      doc_type: docType,
      custom_content: customContent,
      custom_title: customTitle,
    }),
  });
  if (!res.ok) throw new Error("Failed to generate DOCX");

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  const safeName = caseNo.replace(/[^A-Za-z0-9_-]+/g, "_");
  a.download = `${safeName}_${docType}.docx`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
