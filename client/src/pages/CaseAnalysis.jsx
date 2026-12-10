import { useEffect, useState } from "react";
import { AlertTriangle, Building2, CheckSquare, Download, FileText, MessageSquare } from "lucide-react";
import { downloadDocx, fetchCaseAnalysis } from "../api/client";
import PriorityBadge from "../components/PriorityBadge";

export default function CaseAnalysis({ cases = [], caseNo, onSelectCase, onOpenChat }) {
  const [data, setData] = useState(null);
  const [selectedPdf, setSelectedPdf] = useState("");
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!caseNo) return;
    setLoading(true);
    setError("");
    fetchCaseAnalysis(caseNo)
      .then((res) => {
        setData(res);
        setSelectedPdf(res.pdf_path || res.documents?.[0]?.url_path || "");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [caseNo]);

  const handleDownload = async (docType) => {
    setDownloading(docType);
    try {
      await downloadDocx(caseNo, docType);
    } finally {
      setDownloading("");
    }
  };

  if (!caseNo) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-500">
        Select a case from the Dashboard or Case List to view its 1-Page AI Analysis.
      </div>
    );
  }

  if (loading) return <div className="p-8 text-center text-slate-500">Loading 1-Page Case Analysis...</div>;
  if (error) return <div className="p-8 text-center text-red-600">{error}</div>;
  if (!data) return null;

  const analysis = data.ai_analysis || {};
  const docs = data.documents || [];

  return (
    <div className="space-y-4">
      {/* Header Bar */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-xl font-bold text-slate-900">{data.case_no}</h2>
            <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-semibold">
              {data.category}
            </span>
            <PriorityBadge priority={data.priority} />
            {analysis.personal_appearance_risk && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-red-600 text-white text-xs font-bold">
                <AlertTriangle className="w-3.5 h-3.5" /> CONTEMPT / PERSONAL APPEARANCE RISK
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Petitioner: <strong>{data.petitioner || "N/A"}</strong> | Judge: {data.judge_name || "N/A"} | Stage:{" "}
            <strong>{data.status}</strong> | Next Hearing: <strong>{data.next_hearing_date}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          {cases.length > 0 && (
            <div className="flex items-center gap-2">
              <label className="text-xs font-semibold text-slate-600">Select Case:</label>
              <select
                value={caseNo}
                onChange={(e) => onSelectCase?.(e.target.value)}
                className="px-3 py-2 text-sm font-medium border border-slate-300 rounded-lg bg-white"
              >
                {cases.map((c) => (
                  <option key={c.case_no} value={c.case_no}>
                    {c.case_no} ({c.category})
                  </option>
                ))}
              </select>
            </div>
          )}
          <button
            onClick={() => onOpenChat(data.case_no)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 cursor-pointer"
          >
            <MessageSquare className="w-4 h-4" /> Open in AI Case Chat
          </button>
        </div>
      </div>

      {/* Split-Screen Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
        {/* Left Pane: Original PDF Viewer */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex flex-col h-[760px]">
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50">
            <div className="text-xs font-semibold text-slate-700 mb-2 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-blue-600" /> Case Documents ({docs.length})
            </div>
            <div className="flex gap-1.5 overflow-x-auto pb-1">
              {docs.map((d) => (
                <button
                  key={d.url_path}
                  onClick={() => setSelectedPdf(d.url_path)}
                  className={`px-2.5 py-1 rounded text-xs font-medium whitespace-nowrap border cursor-pointer ${
                    selectedPdf === d.url_path
                      ? "bg-slate-900 text-white border-slate-900"
                      : "bg-white text-slate-700 border-slate-300 hover:bg-slate-100"
                  }`}
                >
                  {d.name} ({d.page_count}p)
                </button>
              ))}
            </div>
          </div>
          {selectedPdf ? (
            <iframe
              title="Case PDF Viewer"
              src={encodeURI(selectedPdf)}
              className="w-full flex-1 border-0"
            />
          ) : (
            <div className="flex-1 flex items-center justify-center text-slate-400 text-sm">
              No PDF selected
            </div>
          )}
        </div>

        {/* Right Pane: Structured 1-Page AI Legal Brief */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5 h-[760px] overflow-y-auto">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              1. Executive Case Summary & Chronology
            </h3>
            <p className="mt-2 text-sm text-slate-800 leading-relaxed">{analysis.summary}</p>
            <ul className="mt-3 space-y-1.5">
              {(analysis.chronology || []).map((item, i) => (
                <li key={i} className="text-xs text-slate-700 bg-slate-50 px-3 py-2 rounded-lg border border-slate-200">
                  {item}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              2. Highlighted Court Directions & Compliance Deadline
            </h3>
            <div className="mt-2 space-y-2">
              {(analysis.court_directions || []).map((dir, i) => (
                <div key={i} className="text-sm text-slate-800 bg-amber-50 border border-amber-200 px-3 py-2 rounded-lg">
                  {dir}
                </div>
              ))}
            </div>
            <p className="mt-2 text-xs text-slate-600">
              Target Deadline: <strong className="text-red-700">{analysis.deadline || data.next_hearing_date}</strong>
            </p>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              3. Auto-Identified Responsible Division / Office
            </h3>
            <div className="mt-2 flex items-start gap-2.5 bg-blue-50 border border-blue-200 rounded-lg p-3">
              <Building2 className="w-4 h-4 text-blue-700 mt-0.5 shrink-0" />
              <div className="text-xs text-blue-950 space-y-0.5">
                <div className="font-semibold">{data.concerned_division}</div>
                <div className="text-blue-800">{data.office_name}</div>
              </div>
            </div>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              4. Pending Action Checklist
            </h3>
            <div className="mt-2 flex items-start gap-2 bg-slate-50 border border-slate-200 rounded-lg p-3 text-sm text-slate-800">
              <CheckSquare className="w-4 h-4 text-emerald-600 mt-0.5 shrink-0" />
              <span>{analysis.pending_action}</span>
            </div>
          </div>

          {/* 1-Click Actions (.DOCX) */}
          <div className="pt-3 border-t border-slate-200">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
              1-Click Legal Drafts (.DOCX Export)
            </h3>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => handleDownload("requisition_letter")}
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" />
                {downloading === "requisition_letter" ? "Generating..." : "Requisition Letter (.DOCX)"}
              </button>
              <button
                onClick={() =>
                  handleDownload(data.category === "CONTC" ? "compliance_affidavit" : "counter_affidavit")
                }
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-700 text-white text-xs font-medium hover:bg-emerald-800 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" />
                {data.category === "CONTC" ? "Compliance Affidavit (.DOCX)" : "Counter Affidavit (.DOCX)"}
              </button>
              <button
                onClick={() => handleDownload("written_instructions")}
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-medium hover:bg-slate-50 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" /> Written Instructions to AG
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
