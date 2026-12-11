import { useState } from "react";
import { ArrowRight, Search } from "lucide-react";
import PriorityBadge from "../components/PriorityBadge";

export default function CaseList({ cases, onOpenAnalysis }) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");
  const [priority, setPriority] = useState("ALL");

  const filtered = cases.filter((c) => {
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      c.case_no.toLowerCase().includes(q) ||
      (c.petitioner || "").toLowerCase().includes(q) ||
      (c.concerned_division || "").toLowerCase().includes(q) ||
      (c.status || "").toLowerCase().includes(q);
    const matchesCategory = category === "ALL" || c.category.toUpperCase() === category;
    const matchesPriority = priority === "ALL" || c.priority === priority;
    return matchesSearch && matchesCategory && matchesPriority;
  });

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Case List</h2>
        <p className="text-sm text-slate-500">
          Each case folder (CONTC / WP(C)) is strictly isolated by Case Number
        </p>
      </div>

      {/* Search & Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Case No., Petitioner, Division, or Stage..."
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="ALL">All Categories</option>
          <option value="CONTC">CONTC</option>
          <option value="WP(C)">WP(C)</option>
          <option value="EXP">EXP</option>
        </select>
        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="ALL">All Priorities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-5 py-3">Case No.</th>
                <th className="px-5 py-3">Category</th>
                <th className="px-5 py-3">Petitioner</th>
                <th className="px-5 py-3">Concerned Division</th>
                <th className="px-5 py-3">Stage</th>
                <th className="px-5 py-3">Next Hearing</th>
                <th className="px-5 py-3">PDFs</th>
                <th className="px-5 py-3">Priority</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {filtered.map((c) => (
                <tr key={c.case_no} className="hover:bg-slate-50">
                  <td className="px-5 py-3.5 font-semibold text-slate-900">{c.case_no}</td>
                  <td className="px-5 py-3.5">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-medium">
                      {c.category}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-slate-700">{c.petitioner || "—"}</td>
                  <td className="px-5 py-3.5 text-slate-600 max-w-xs truncate">{c.concerned_division}</td>
                  <td className="px-5 py-3.5 text-slate-700">{c.status}</td>
                  <td className="px-5 py-3.5 text-slate-700">{c.next_hearing_date}</td>
                  <td className="px-5 py-3.5 text-slate-600">{c.document_count} files</td>
                  <td className="px-5 py-3.5">
                    <PriorityBadge priority={c.priority} />
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <button
                      onClick={() => onOpenAnalysis(c.case_no)}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-medium hover:bg-blue-700 cursor-pointer"
                    >
                      AI Analysis <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={9} className="px-5 py-8 text-center text-slate-500">
                    No cases match your filters.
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
