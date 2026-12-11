import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Calendar,
  Clock,
  Download,
  FileText,
  Gavel,
  History,
  Info,
  ListChecks,
  MessageSquare,
} from "lucide-react";
import { downloadDocx, fetchCaseAnalysis } from "../api/client";
import PriorityBadge from "../components/PriorityBadge";

const SUB_TABS = [
  { id: "info", label: "Case Information", icon: Info },
  { id: "summary", label: "Case Summary", icon: FileText },
  { id: "chronology", label: "Case Chronology", icon: ListChecks },
  { id: "documents", label: "Case Documents", icon: FileText },
  { id: "history", label: "Case History", icon: History },
];

function DocTable({ headers, rows }) {
  return (
    <div className="overflow-x-auto border border-slate-300 rounded-lg">
      <table className="w-full text-left text-sm border-collapse">
        <thead>
          <tr className="bg-slate-100 border-b border-slate-300 text-slate-800">
            {headers.map((h, i) => (
              <th key={i} className="px-3.5 py-2.5 text-xs font-bold border-r border-slate-300 last:border-r-0">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={headers.length} className="px-3.5 py-4 text-center text-xs text-slate-500">
                No records available.
              </td>
            </tr>
          ) : (
            rows.map((cells, rIdx) => (
              <tr key={rIdx} className="border-b border-slate-200 last:border-b-0 hover:bg-slate-50/70">
                {cells.map((cell, cIdx) => (
                  <td
                    key={cIdx}
                    className={`px-3.5 py-2.5 text-xs text-slate-800 align-top border-r border-slate-200 last:border-r-0 ${
                      cIdx === 0 ? "font-semibold text-slate-900" : ""
                    }`}
                  >
                    {cell}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

export default function CaseAnalysis({ cases = [], caseNo, onSelectCase, onOpenChat }) {
  const [data, setData] = useState(null);
  const [activeSubTab, setActiveSubTab] = useState("info");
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
        Select a case from the Dashboard or Case List to view its Case Analysis.
      </div>
    );
  }

  if (loading) return <div className="p-8 text-center text-slate-500">Loading Case Analysis...</div>;
  if (error) return <div className="p-8 text-center text-red-600">{error}</div>;
  if (!data) return null;

  const analysis = data.ai_analysis || {};
  const caseInfo = analysis.case_info || {};
  const caseSummary = analysis.case_summary || {};
  const caseChronology = analysis.case_chronology || {};
  const caseHistory = analysis.case_history || {};
  const docs = data.documents || [];

  return (
    <div className="space-y-4">
      {/* Top LMS-Style Case Header */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 shadow-sm">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-xl font-bold text-slate-900">{data.case_no}</h2>
            <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-semibold">
              {data.category}
            </span>
            <PriorityBadge priority={data.priority} />
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold">
              Next Hearing: {data.next_hearing_date}
            </span>
            {analysis.personal_appearance_risk && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-red-600 text-white text-xs font-bold">
                <AlertTriangle className="w-3.5 h-3.5" /> {data.status}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Petitioner: <strong>{data.petitioner || "N/A"}</strong> | Judge: {data.judge_name || "N/A"} | Stage:{" "}
            <strong>{data.status}</strong>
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
            <MessageSquare className="w-4 h-4" /> AI Case Chat
          </button>
        </div>
      </div>

      {/* 5-Tab Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-1.5 flex flex-wrap gap-1.5 shadow-sm">
        {SUB_TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeSubTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id)}
              className={`flex-1 min-w-[140px] inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                active
                  ? "bg-red-800 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
              {tab.id === "documents" && (
                <span className={`px-1.5 py-0.5 rounded text-[10px] ${active ? "bg-red-950 text-white" : "bg-slate-200 text-slate-700"}`}>
                  {docs.length}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB 1: CASE INFORMATION */}
      {activeSubTab === "info" && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-6 shadow-sm">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Case Information: {data.case_no}</h3>
            <p className="text-xs text-slate-500">Structured registration, party, counsel, and communication tables</p>
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Registration details</h4>
            <DocTable
              headers={["Field", "Details"]}
              rows={(caseInfo.registration_details || []).map((r) => [r.field, r.details])}
            />
          </div>

          {(caseInfo.linked_cases || []).length > 0 && (
            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-800">Parent and linked cases</h4>
              <DocTable
                headers={["Case", "Outcome"]}
                rows={caseInfo.linked_cases.map((r) => [r.case, r.outcome])}
              />
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-800">Petitioner</h4>
              <div className="p-3.5 rounded-lg border border-slate-300 bg-slate-50 text-xs text-slate-800">
                {caseInfo.petitioner || data.petitioner || "N/A"}
              </div>
            </div>
            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-800">Opposite parties / Respondents</h4>
              <ol className="list-decimal list-inside p-3.5 rounded-lg border border-slate-300 bg-slate-50 text-xs text-slate-800 space-y-1">
                {(caseInfo.opposite_parties || []).map((op, i) => (
                  <li key={i}>{op}</li>
                ))}
              </ol>
            </div>
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Government counsel</h4>
            <DocTable
              headers={["Name", "Role"]}
              rows={(caseInfo.government_counsel || []).map((r) => [r.name, r.role])}
            />
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Hearings so far</h4>
            <DocTable
              headers={["Date", "Cause list", "Purpose", "Result"]}
              rows={(caseInfo.hearings_so_far || []).map((r) => [r.date, r.cause_list, r.purpose, r.result])}
            />
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Documents on record</h4>
            <DocTable
              headers={["Document", "Pages / Date"]}
              rows={(caseInfo.documents_on_record || []).map((r) => [r.document, r.date])}
            />
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Communications from the AG's office</h4>
            <DocTable
              headers={["Date", "Letter No.", "Subject", "Status"]}
              rows={(caseInfo.ag_communications || []).map((r) => [r.date, r.letter_no, r.subject, r.status])}
            />
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-800">Pending from DoWR</h4>
            <ul className="list-disc list-inside text-xs text-slate-800 space-y-1 bg-amber-50 border border-amber-200 rounded-lg p-3.5">
              {(caseInfo.pending_from_dowr || []).map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* TAB 2: CASE SUMMARY */}
      {activeSubTab === "summary" && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-6 shadow-sm">
          <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4 border-b border-slate-200 pb-4">
            <div>
              <h3 className="text-lg font-bold text-slate-900">{caseSummary.title || `Case Summary – ${data.case_no}`}</h3>
              <p className="text-xs font-medium text-slate-600">{caseSummary.subtitle}</p>
              <p className="text-xs text-slate-700 mt-2">
                <strong>Sub:</strong> {caseSummary.subject_line}
              </p>
            </div>
            <div className="flex flex-wrap gap-2 shrink-0">
              <button
                onClick={() => handleDownload("requisition_letter")}
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" /> Requisition (.DOCX)
              </button>
              <button
                onClick={() => handleDownload(data.category === "CONTC" ? "compliance_affidavit" : "counter_affidavit")}
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 text-white text-xs font-medium hover:bg-emerald-800 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" /> {data.category === "CONTC" ? "Compliance Affidavit" : "Counter Affidavit"}
              </button>
              <button
                onClick={() => handleDownload("written_instructions")}
                disabled={!!downloading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-medium hover:bg-slate-50 cursor-pointer disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" /> Written Instructions
              </button>
            </div>
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-900">1. Case particulars</h4>
            <DocTable
              headers={["Particular", "Details"]}
              rows={(caseSummary.case_particulars || []).map((r) => [r.particular, r.details])}
            />
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-900">2. Brief facts</h4>
            <div className="space-y-1.5 text-xs text-slate-800">
              {(caseSummary.brief_facts || []).map((f, i) => (
                <p key={i}><strong>2.{i + 1}</strong> {f}</p>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-900">3. Orders of the Hon'ble High Court</h4>
            <div className="space-y-1.5 text-xs text-slate-800">
              {(caseSummary.court_orders || []).map((o, i) => (
                <p key={i}><strong>3.{i + 1}</strong> {o}</p>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-900">4. Action taken by the Department</h4>
            <div className="space-y-1.5 text-xs text-slate-800">
              {(caseSummary.department_action || []).map((a, i) => (
                <p key={i}><strong>4.{i + 1}</strong> {a}</p>
              ))}
            </div>
          </div>

          <div className="space-y-2.5">
            <h4 className="text-sm font-bold text-slate-900">5. Present status</h4>
            {(caseSummary.present_status_notes || []).length > 0 && (
              <div className="space-y-1.5 text-xs text-slate-800">
                {caseSummary.present_status_notes.map((n, i) => (
                  <p key={i}><strong>5.{i + 1}</strong> {n}</p>
                ))}
              </div>
            )}
            <DocTable
              headers={["Date", "Purpose", "Outcome"]}
              rows={(caseSummary.present_status_hearings || []).map((h) => [h.date, h.purpose, h.outcome])}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-lg border border-emerald-200 bg-emerald-50/40 space-y-2">
              <h4 className="text-xs font-bold uppercase text-emerald-800">6. Examination — Points in favour</h4>
              <ul className="list-disc list-inside text-xs text-slate-800 space-y-1">
                {(caseSummary.examination_in_favour || []).map((pt, i) => (
                  <li key={i}>{pt}</li>
                ))}
              </ul>
            </div>
            <div className="p-4 rounded-lg border border-red-200 bg-red-50/40 space-y-2">
              <h4 className="text-xs font-bold uppercase text-red-800">6. Examination — Points of concern</h4>
              <ul className="list-disc list-inside text-xs text-slate-800 space-y-1">
                {(caseSummary.examination_concerns || []).map((pt, i) => (
                  <li key={i}>{pt}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="space-y-3">
            <h4 className="text-sm font-bold text-slate-900">7. Points for decision and action required</h4>
            <DocTable
              headers={["Course of Action", "Details & Risk"]}
              rows={(caseSummary.decision_options || []).map((opt) => [opt.option, opt.description])}
            />
            <ol className="list-decimal list-inside text-xs text-slate-800 space-y-1 bg-slate-50 border border-slate-200 rounded-lg p-3.5">
              {(caseSummary.immediate_steps || []).map((st, i) => (
                <li key={i}>{st}</li>
              ))}
            </ol>
          </div>
        </div>
      )}

      {/* TAB 3: CASE CHRONOLOGY */}
      {activeSubTab === "chronology" && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-6 shadow-sm">
          <div>
            <h3 className="text-lg font-bold text-slate-900">{caseChronology.title || `Case Chronology – ${data.case_no}`}</h3>
            <p className="text-xs font-medium text-slate-600">{caseChronology.subtitle}</p>
            <p className="text-xs text-slate-700 mt-2">{caseChronology.intro}</p>
          </div>

          {(caseChronology.phases || []).map((phase, idx) => (
            <div key={idx} className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">{phase.heading}</h4>
              <DocTable
                headers={["Date", "Event", "Reference"]}
                rows={(phase.rows || []).map((r) => [r.date, r.event, r.reference])}
              />
            </div>
          ))}

          {(caseChronology.related_cases || []).length > 0 && (
            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">Related cases relied on</h4>
              <DocTable
                headers={["Employee", "Post / Division", "Court history", "Government action"]}
                rows={caseChronology.related_cases.map((r) => [r.employee, r.division, r.court_history, r.govt_action])}
              />
            </div>
          )}

          {caseChronology.note && (
            <p className="text-xs italic text-slate-500 border-t border-slate-200 pt-3">
              Note: {caseChronology.note}
            </p>
          )}
        </div>
      )}

      {/* TAB 4: CASE DOCUMENTS */}
      {activeSubTab === "documents" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <div className="lg:col-span-4 bg-white rounded-xl border border-slate-200 p-4 space-y-2 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-2">
              Case Documents ({docs.length}) — {data.case_no}
            </h3>
            {docs.map((d) => (
              <button
                key={d.url_path}
                onClick={() => setSelectedPdf(d.url_path)}
                className={`w-full text-left px-3 py-2.5 rounded-lg border text-xs transition cursor-pointer flex items-center justify-between gap-2 ${
                  selectedPdf === d.url_path
                    ? "bg-red-800 text-white border-red-800"
                    : "bg-slate-50 text-slate-800 border-slate-200 hover:bg-slate-100"
                }`}
              >
                <span className="font-medium truncate">{d.name}</span>
                <span className={`shrink-0 text-[11px] ${selectedPdf === d.url_path ? "text-red-100" : "text-slate-500"}`}>
                  {d.page_count}p
                </span>
              </button>
            ))}
          </div>

          <div className="lg:col-span-8 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden h-[760px]">
            {selectedPdf ? (
              <iframe title="Case PDF Viewer" src={encodeURI(selectedPdf)} className="w-full h-full border-0" />
            ) : (
              <div className="h-full flex items-center justify-center text-slate-400 text-sm">
                Select a document to preview
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: CASE HISTORY (LMS 3.0 Timeline + 4-Part Tabular Proceedings) */}
      {activeSubTab === "history" && (
        <div className="space-y-6">
          {/* LMS 3.0 Visual Hearing Timeline */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-red-50 text-red-700 flex items-center justify-center">
                <Gavel className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">Hearing History & Cause List Outcomes</h3>
                <p className="text-xs text-slate-500">
                  Chronological tracking of court hearings, cause list postings, orders, and subsequent dates
                </p>
              </div>
            </div>

            <div className="relative pl-6 border-l-2 border-slate-200 space-y-4">
              {(caseHistory.timeline || []).map((item, idx) => (
                <div key={idx} className="relative bg-slate-50/70 rounded-xl border border-slate-200 p-4">
                  <span className="absolute -left-[31px] top-5 w-3.5 h-3.5 rounded-full bg-red-700 ring-4 ring-white" />
                  <div className="flex flex-wrap items-center gap-2 mb-3">
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-white border border-red-200 text-red-800 text-xs font-bold">
                      <Calendar className="w-3.5 h-3.5" /> {item.date}
                    </span>
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-blue-50 border border-blue-200 text-blue-800 text-xs font-semibold">
                      <Clock className="w-3.5 h-3.5" /> {item.purpose}
                    </span>
                    <span className="px-2.5 py-1 rounded bg-white border border-slate-200 text-slate-500 text-xs">
                      {item.order_status}
                    </span>
                    <span className="px-2.5 py-1 rounded bg-white border border-slate-300 text-slate-700 text-xs font-semibold">
                      {item.cause_list_type}
                    </span>
                  </div>

                  {!item.is_upcoming && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                      <div className="bg-white rounded-lg border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-400">Bench / Judge</div>
                        <div className="text-xs font-semibold text-slate-800 mt-0.5">{item.judge}</div>
                      </div>
                      <div className="bg-white rounded-lg border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-400">Appearing Advocate</div>
                        <div className="text-xs font-semibold text-slate-800 mt-0.5">{item.advocate}</div>
                      </div>
                      <div className="bg-white rounded-lg border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-400">Purpose / Stage</div>
                        <div className="text-xs font-semibold text-slate-800 mt-0.5">{item.stage}</div>
                      </div>
                      <div className="bg-red-50/50 rounded-lg border border-red-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-red-700">Adjourned Date</div>
                        <div className="text-xs font-bold text-slate-900 mt-0.5">{item.adjourned_date}</div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* 4-Part Tabular Court Proceedings (Exact Word/PDF Format) */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-6 shadow-sm">
            <h3 className="text-base font-bold text-slate-900">CASE HISTORY / CHRONOLOGY OF COURT PROCEEDINGS</h3>

            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">1. Case Particulars</h4>
              <DocTable
                headers={["Particulars", "Details"]}
                rows={(caseHistory.particulars || []).map((r) => [r.particular, r.details])}
              />
            </div>

            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">2. Chronology of Court Proceedings</h4>
              <DocTable
                headers={[
                  "Sl. No.",
                  "Date of Hearing",
                  "Court / Hon'ble Bench",
                  "Cause List Details",
                  "Stage / Purpose of Hearing",
                  "Advocate Appeared",
                  "Proceedings / Outcome",
                  "Next Date",
                ]}
                rows={(caseHistory.proceedings_table || []).map((r) => [
                  r.sl_no,
                  r.date,
                  r.bench,
                  r.cause_list_details,
                  r.purpose,
                  r.advocate,
                  r.outcome,
                  r.next_date,
                ])}
              />
            </div>

            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">3. Present Position of the Case</h4>
              <ul className="list-disc list-inside text-xs text-slate-800 space-y-1 bg-slate-50 border border-slate-200 rounded-lg p-3.5">
                {(caseHistory.present_position || []).map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
            </div>

            <div className="space-y-2">
              <h4 className="text-sm font-bold text-slate-900">4. Action Required by the Department</h4>
              <DocTable
                headers={["Sl. No.", "Action Point", "Status"]}
                rows={(caseHistory.department_actions || []).map((r) => [r.sl_no, r.action_point, r.status])}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
