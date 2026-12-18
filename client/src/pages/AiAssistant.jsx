import { useEffect, useRef, useState } from "react";
import { Bot, Check, Copy, Download, FileText, Scale, Send, Sparkles, User } from "lucide-react";
import { downloadDocx, sendChat } from "../api/client";

const QA_PROMPTS = [
  "Summarize last court order & deadline",
  "Which Division must submit inputs?",
  "Find similar disposed cases",
];

const DRAFT_PROMPTS = [
  "Draft a humble Counter Affidavit analyzing all case documents",
  "Draft a respectful Compliance Affidavit citing latest steps",
  "Draft a Time Petition humbly seeking 4 weeks extension",
  "Draft Written Instructions to Government Advocate",
];

const DRAFT_TYPES = [
  { value: "counter_affidavit", label: "Counter Affidavit" },
  { value: "compliance_affidavit", label: "Compliance Affidavit" },
  { value: "showcause_affidavit", label: "Showcause Affidavit" },
  { value: "time_petition", label: "Time Petition" },
  { value: "para_wise_reply", label: "Para-Wise Reply" },
  { value: "written_instructions", label: "Written Instructions to AG" },
  { value: "requisition_letter", label: "Requisition Letter" },
];

const REFINEMENT_CHIPS = [
  "Make the tone even more humble and formal",
  "Add a prayer seeking 4 weeks further time",
  "Cite exact dates and document page references",
];

export default function AiAssistant({ cases, selectedCaseNo, onSelectCase }) {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [typingCaseNo, setTypingCaseNo] = useState("");
  const [histories, setHistories] = useState({});
  const [chatMode, setChatMode] = useState("auto"); // "auto" | "qa" | "draft"
  const [draftType, setDraftType] = useState("counter_affidavit");
  const [copiedIdx, setCopiedIdx] = useState(null);
  const [downloadingIdx, setDownloadingIdx] = useState(null);
  const bottomRef = useRef(null);
  const timerRef = useRef(null);

  const activeCaseNo = selectedCaseNo || cases[0]?.case_no || "";
  const messages = histories[activeCaseNo] || [];
  const isTyping = typingCaseNo === activeCaseNo;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  const typeOutMessage = (targetCaseNo, fullText, citations, model, isDraft, suggestedDocType) => {
    if (timerRef.current) clearInterval(timerRef.current);

    setHistories((prev) => ({
      ...prev,
      [targetCaseNo]: [
        ...(prev[targetCaseNo] || []),
        {
          role: "assistant",
          text: "",
          citations: [],
          model,
          isDraft,
          suggestedDocType,
          typing: true,
        },
      ],
    }));
    setTypingCaseNo(targetCaseNo);

    let index = 0;
    const step = Math.max(4, Math.ceil(fullText.length / 80));

    timerRef.current = setInterval(() => {
      index = Math.min(index + step, fullText.length);
      const done = index >= fullText.length;

      setHistories((prev) => {
        const list = [...(prev[targetCaseNo] || [])];
        const lastIdx = list.length - 1;
        if (lastIdx >= 0 && list[lastIdx].role === "assistant") {
          list[lastIdx] = {
            ...list[lastIdx],
            text: fullText.slice(0, index),
            citations: done ? citations : [],
            typing: !done,
          };
        }
        return { ...prev, [targetCaseNo]: list };
      });

      if (done) {
        clearInterval(timerRef.current);
        timerRef.current = null;
        setTypingCaseNo("");
      }
    }, 18);
  };

  const handleSend = async (promptText, overrideMode = null) => {
    const q = (promptText ?? input).trim();
    if (!q || !activeCaseNo || loading || isTyping) return;

    const effectiveMode = overrideMode || chatMode;
    const recentHistory = messages.slice(-6).map((m) => ({
      role: m.role,
      text: m.text,
    }));

    if (!promptText) setInput("");
    setHistories((prev) => ({
      ...prev,
      [activeCaseNo]: [...(prev[activeCaseNo] || []), { role: "user", text: q }],
    }));

    setLoading(true);
    try {
      const includePrecedents = q.toLowerCase().includes("similar");
      const res = await sendChat(activeCaseNo, q, {
        includePrecedents,
        mode: effectiveMode,
        draftType: effectiveMode === "draft" ? draftType : null,
        history: recentHistory,
      });
      setLoading(false);
      typeOutMessage(
        activeCaseNo,
        res.answer,
        res.citations || [],
        res.model,
        Boolean(res.is_draft),
        res.suggested_doc_type || draftType
      );
    } catch (err) {
      setLoading(false);
      setHistories((prev) => ({
        ...prev,
        [activeCaseNo]: [
          ...(prev[activeCaseNo] || []),
          { role: "assistant", text: `Error: ${err.message}`, citations: [] },
        ],
      }));
    }
  };

  const handleCopy = async (text, idx) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  const handleDownloadDraft = async (msg, idx) => {
    setDownloadingIdx(idx);
    try {
      await downloadDocx(
        activeCaseNo,
        msg.suggestedDocType || draftType || "counter_affidavit",
        msg.text
      );
    } finally {
      setDownloadingIdx(null);
    }
  };

  const activePrompts = chatMode === "draft" ? DRAFT_PROMPTS : [...QA_PROMPTS, ...DRAFT_PROMPTS.slice(0, 2)];

  return (
    <div className="space-y-4">
      {/* Top Case Selector & Mode Controls */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">AI Legal Assistant & Court Drafter</h2>
          <p className="text-xs text-slate-500">
            Strictly scoped to the selected Case Number using ChromaDB + Gemini — supports Q&A and humble High Court drafting
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {/* Mode Toggle */}
          <div className="inline-flex rounded-lg border border-slate-300 bg-slate-100 p-0.5 text-xs font-medium">
            <button
              type="button"
              onClick={() => setChatMode("auto")}
              className={`px-2.5 py-1.5 rounded-md cursor-pointer transition ${
                chatMode === "auto" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Auto
            </button>
            <button
              type="button"
              onClick={() => setChatMode("qa")}
              className={`px-2.5 py-1.5 rounded-md cursor-pointer transition ${
                chatMode === "qa" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Ask Q&A
            </button>
            <button
              type="button"
              onClick={() => setChatMode("draft")}
              className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md cursor-pointer transition ${
                chatMode === "draft" ? "bg-blue-600 text-white shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Scale className="w-3.5 h-3.5" />
              Draft Court Doc
            </button>
          </div>

          {chatMode === "draft" && (
            <select
              value={draftType}
              onChange={(e) => setDraftType(e.target.value)}
              className="px-2.5 py-1.5 text-xs font-medium border border-blue-300 rounded-lg bg-blue-50 text-blue-900"
            >
              {DRAFT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          )}

          <div className="flex items-center gap-1.5">
            <label className="text-xs font-semibold text-slate-600">Case:</label>
            <select
              value={activeCaseNo}
              onChange={(e) => onSelectCase(e.target.value)}
              className="px-3 py-1.5 text-sm font-medium border border-slate-300 rounded-lg bg-white"
            >
              {cases.map((c) => (
                <option key={c.case_no} value={c.case_no}>
                  {c.case_no} ({c.category})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Suggested Legal Prompts */}
      <div className="flex flex-wrap gap-2">
        {activePrompts.map((chip) => (
          <button
            key={chip}
            onClick={() => handleSend(chip)}
            disabled={loading || !activeCaseNo}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-300 text-xs font-medium text-slate-700 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 cursor-pointer disabled:opacity-50"
          >
            <Sparkles className="w-3.5 h-3.5 text-blue-600" />
            {chip}
          </button>
        ))}
      </div>

      {/* Chat Window */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-[560px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center text-slate-400">
              <Bot className="w-10 h-10 mb-2 text-slate-300" />
              <p className="text-sm font-medium text-slate-600">
                Ask a question or draft a court filing for{" "}
                <span className="text-slate-900 font-semibold">{activeCaseNo}</span>
              </p>
              <p className="text-xs mt-1">
                Drafts are generated in humble Orissa High Court format grounded in this case's PDFs.
              </p>
            </div>
          )}

          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                  {m.isDraft ? <FileText className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>
              )}
              <div
                className={`max-w-3xl rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-slate-900 text-white"
                    : "bg-slate-50 border border-slate-200 text-slate-800"
                }`}
              >
                {m.role === "assistant" && m.isDraft && (
                  <div className="mb-2 inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 text-[11px] font-semibold">
                    <Scale className="w-3 h-3" />
                    Court Draft ({DRAFT_TYPES.find((t) => t.value === m.suggestedDocType)?.label || "Legal Filing"})
                  </div>
                )}

                <div>{m.text}</div>

                {m.typing && (
                  <span className="inline-block w-1.5 h-4 ml-1 align-middle bg-blue-600 animate-pulse" />
                )}

                {m.role === "assistant" && m.isDraft && !m.typing && (
                  <div className="mt-3 pt-2.5 border-t border-slate-200 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleCopy(m.text, idx)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
                      >
                        {copiedIdx === idx ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                        {copiedIdx === idx ? "Copied" : "Copy Draft"}
                      </button>
                      <button
                        type="button"
                        disabled={downloadingIdx === idx}
                        onClick={() => handleDownloadDraft(m, idx)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-blue-600 text-white text-xs font-medium hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
                      >
                        <Download className="w-3.5 h-3.5" />
                        {downloadingIdx === idx ? "Exporting..." : "Download .docx"}
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {REFINEMENT_CHIPS.map((chip) => (
                        <button
                          key={chip}
                          type="button"
                          disabled={loading || isTyping}
                          onClick={() => handleSend(chip, "draft")}
                          className="px-2 py-0.5 rounded-full bg-white border border-slate-300 text-[11px] text-slate-600 hover:bg-blue-50 hover:text-blue-700 hover:border-blue-300 cursor-pointer disabled:opacity-50"
                        >
                          + {chip}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {m.citations && m.citations.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-slate-200 flex flex-wrap gap-1.5">
                    {m.citations.slice(0, 5).map((cit, i) => (
                      <span
                        key={i}
                        className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 text-[11px] font-medium"
                      >
                        {cit.doc_name} · p.{cit.page}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              {m.role === "user" && (
                <div className="w-8 h-8 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center shrink-0">
                  <User className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-3 justify-start">
              <div className="w-8 h-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="rounded-xl px-4 py-3 bg-slate-50 border border-slate-200 text-sm text-slate-600 flex items-center gap-2">
                <span>{chatMode === "draft" ? "Analyzing case records & drafting" : "Typing"}</span>
                <span className="flex gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-blue-600 animate-bounce [animation-delay:0ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-blue-600 animate-bounce [animation-delay:150ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-blue-600 animate-bounce [animation-delay:300ms]" />
                </span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-3 border-t border-slate-200 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              chatMode === "draft"
                ? `Describe what to draft for ${activeCaseNo} (e.g., "Draft a humble Compliance Affidavit")...`
                : `Ask a question or request a court draft for ${activeCaseNo}...`
            }
            className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading || isTyping || !input.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Send className="w-4 h-4" /> {chatMode === "draft" ? "Draft" : "Send"}
          </button>
        </form>
      </div>
    </div>
  );
}
