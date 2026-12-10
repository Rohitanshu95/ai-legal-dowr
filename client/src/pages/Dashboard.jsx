import { AlertTriangle, ArrowRight, CheckCircle2, FileText, RefreshCw, Scale } from "lucide-react";
import PriorityBadge from "../components/PriorityBadge";

export default function Dashboard({ kpis, syncing, onSync, onOpenAnalysis }) {
  const summary = kpis?.summary || {};
  const queue = kpis?.priority_queue || [];
  const syncMeta = kpis?.sync_meta || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Executive Litigation Dashboard</h2>
          <p className="text-sm text-slate-500">
            Department of Water Resources (DoWR), Govt. of Odisha — {syncMeta.source_mode || "Local Case Folder Adapter"}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-500">
            Last Sync: <strong className="text-slate-700">{syncMeta.last_sync_at || "—"}</strong>
          </span>
          <button
            onClick={onSync}
            disabled={syncing}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
          >
            <RefreshCw className={`w-4 h-4 ${syncing ? "animate-spin" : ""}`} />
            {syncing ? "Syncing..." : "Sync Case Data"}
          </button>
        </div>
      </div>

      {/* Top KPI Cards — 100% Real Ingested Data */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Total Cases</span>
            <Scale className="w-4 h-4 text-slate-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            {summary.total_cases ?? 0}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {summary.contc_count ?? 0} CONTC · {summary.wpc_count ?? 0} WP(C) · {summary.exp_count ?? 0} EXP
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Pending Cases</span>
            <FileText className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-600">
            {summary.pending_cases ?? 0}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {summary.pending_pct ?? 0}% active across loaded case files
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Disposed / Indexed PDFs</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-600">
            {summary.disposed_cases ?? 0} Disposed
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {summary.total_documents ?? 0} Case PDFs indexed in ChromaDB
          </p>
        </div>

        <div className="bg-white rounded-xl border border-red-200 p-5 shadow-sm bg-red-50/30">
          <div className="flex items-center justify-between text-red-700 text-xs font-semibold uppercase">
            <span>Critical AI Alerts</span>
            <AlertTriangle className="w-4 h-4 text-red-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-red-700">
            {summary.critical_alerts ?? 0} Critical
          </div>
          <p className="mt-1 text-xs text-red-600">
            Contempt / Showcause matters requiring priority action
          </p>
        </div>
      </div>

      {/* Priority Compliance Queue */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Priority Compliance Queue</h3>
            <p className="text-xs text-slate-500">
              High-priority CONTC & WP(C) matters isolated by Case Number
            </p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-6 py-3">Case No.</th>
                <th className="px-6 py-3">Category</th>
                <th className="px-6 py-3">Concerned Division</th>
                <th className="px-6 py-3">Stage / Status</th>
                <th className="px-6 py-3">Next Hearing</th>
                <th className="px-6 py-3">Priority</th>
                <th className="px-6 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {queue.map((item) => (
                <tr key={item.case_no} className="hover:bg-slate-50">
                  <td className="px-6 py-4 font-semibold text-slate-900">
                    {item.case_no}
                    {item.personal_appearance_risk && (
                      <span className="ml-2 inline-block px-1.5 py-0.5 text-[10px] font-bold bg-red-600 text-white rounded">
                        CONTEMPT RISK
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-medium">
                      {item.category}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-slate-600 max-w-xs truncate">{item.concerned_division}</td>
                  <td className="px-6 py-4 text-slate-700">{item.status}</td>
                  <td className="px-6 py-4 text-slate-700">
                    {item.next_hearing_date}{" "}
                    <span className="text-xs text-slate-400">({item.days_left})</span>
                  </td>
                  <td className="px-6 py-4">
                    <PriorityBadge priority={item.priority} />
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button
                      onClick={() => onOpenAnalysis(item.case_no)}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-medium hover:bg-blue-700 cursor-pointer"
                    >
                      AI Analysis <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
              {queue.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-slate-500">
                    No priority cases found. Click "Sync Case Data" to load folders from data/.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
