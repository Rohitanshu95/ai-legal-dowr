import { useEffect, useState } from "react";
import { FileSearch, LayoutDashboard, List, MessageSquare, Scale } from "lucide-react";
import { fetchCases, fetchKpis, triggerSync } from "./api/client";
import Dashboard from "./pages/Dashboard";
import CaseList from "./pages/CaseList";
import CaseAnalysis from "./pages/CaseAnalysis";
import AiAssistant from "./pages/AiAssistant";

const TABS = [
  { id: "dashboard", label: "1. Dashboard KPIs", icon: LayoutDashboard },
  { id: "cases", label: "2. Case List", icon: List },
  { id: "analysis", label: "3. 1-Page Analysis", icon: FileSearch },
  { id: "chat", label: "4. AI Assistant", icon: MessageSquare },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [kpis, setKpis] = useState(null);
  const [cases, setCases] = useState([]);
  const [selectedCaseNo, setSelectedCaseNo] = useState("");
  const [syncing, setSyncing] = useState(false);

  const loadData = async () => {
    const [kpiRes, casesRes] = await Promise.all([fetchKpis(), fetchCases()]);
    setKpis(kpiRes);
    setCases(casesRes.cases || []);
    if (!selectedCaseNo && casesRes.cases?.length > 0) {
      setSelectedCaseNo(casesRes.cases[0].case_no);
    }
  };

  useEffect(() => {
    loadData().catch(console.error);
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await triggerSync(true);
      await loadData();
    } finally {
      setSyncing(false);
    }
  };

  const openAnalysis = (caseNo) => {
    setSelectedCaseNo(caseNo);
    setActiveTab("analysis");
  };

  const openChat = (caseNo) => {
    setSelectedCaseNo(caseNo);
    setActiveTab("chat");
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Top Navbar */}
      <header className="bg-slate-900 text-white border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Scale className="w-6 h-6 text-amber-400" />
            <div>
              <h1 className="text-base font-bold leading-tight">
                DoWR Odisha — AI Litigation Management Assistant
              </h1>
              <p className="text-[11px] text-slate-400">
                LMS 3.0 API-Ready Demo • SQLite + ChromaDB + Gemini 3.8 Flash
              </p>
            </div>
          </div>

          <nav className="flex flex-wrap gap-1.5">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition cursor-pointer ${
                    active
                      ? "bg-blue-600 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {activeTab === "dashboard" && (
          <Dashboard
            kpis={kpis}
            syncing={syncing}
            onSync={handleSync}
            onOpenAnalysis={openAnalysis}
          />
        )}
        {activeTab === "cases" && <CaseList cases={cases} onOpenAnalysis={openAnalysis} />}
        {activeTab === "analysis" && (
          <CaseAnalysis
            cases={cases}
            caseNo={selectedCaseNo}
            onSelectCase={setSelectedCaseNo}
            onOpenChat={openChat}
          />
        )}
        {activeTab === "chat" && (
          <AiAssistant
            cases={cases}
            selectedCaseNo={selectedCaseNo}
            onSelectCase={setSelectedCaseNo}
          />
        )}
      </main>
    </div>
  );
}
