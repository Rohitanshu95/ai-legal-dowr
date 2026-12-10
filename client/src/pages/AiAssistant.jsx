import { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, User } from "lucide-react";
import { sendChat } from "../api/client";

const SUGGESTED_PROMPTS = [
  "Summarize last court order & deadline",
  "Which Division must submit inputs?",
  "Draft Written Instructions to AG",
  "Find similar disposed cases",
];

export default function AiAssistant({ cases, selectedCaseNo, onSelectCase }) {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [typingCaseNo, setTypingCaseNo] = useState("");
  const [histories, setHistories] = useState({});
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

  const typeOutMessage = (targetCaseNo, fullText, citations, model) => {
    if (timerRef.current) clearInterval(timerRef.current);

    setHistories((prev) => ({
      ...prev,
      [targetCaseNo]: [
        ...(prev[targetCaseNo] || []),
        { role: "assistant", text: "", citations: [], model, typing: true },
      ],
    }));
    setTypingCaseNo(targetCaseNo);

    let index = 0;
    const step = Math.max(3, Math.ceil(fullText.length / 80));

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

  const handleSend = async (promptText) => {
    const q = (promptText ?? input).trim();
    if (!q || !activeCaseNo || loading || isTyping) return;

    if (!promptText) setInput("");
    setHistories((prev) => ({
      ...prev,
      [activeCaseNo]: [...(prev[activeCaseNo] || []), { role: "user", text: q }],
    }));

    setLoading(true);
    try {
      const includePrecedents = q.toLowerCase().includes("similar");
      const res = await sendChat(activeCaseNo, q, includePrecedents);
      setLoading(false);
      typeOutMessage(activeCaseNo, res.answer, res.citations || [], res.model);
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

  return (
    <div className="space-y-4">
      {/* Top Case Selector */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">AI Legal Assistant (Case-Number Grounded)</h2>
          <p className="text-xs text-slate-500">
            Strictly scoped to the selected Case Number using ChromaDB + Gemini
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-xs font-semibold text-slate-600">Active Case:</label>
          <select
            value={activeCaseNo}
            onChange={(e) => onSelectCase(e.target.value)}
            className="px-3 py-2 text-sm font-medium border border-slate-300 rounded-lg bg-white"
          >
            {cases.map((c) => (
              <option key={c.case_no} value={c.case_no}>
                {c.case_no} ({c.category})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Suggested Legal Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((chip) => (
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
                Ask anything about <span className="text-slate-900 font-semibold">{activeCaseNo}</span>
              </p>
              <p className="text-xs mt-1">Answers are grounded in this case's PDFs with [Page X] citations.</p>
            </div>
          )}

          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-3xl rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-slate-900 text-white"
                    : "bg-slate-50 border border-slate-200 text-slate-800"
                }`}
              >
                {m.text}
                {m.typing && (
                  <span className="inline-block w-1.5 h-4 ml-1 align-middle bg-blue-600 animate-pulse" />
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
                <span>Typing</span>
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
            placeholder={`Ask a question about ${activeCaseNo}...`}
            className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading || isTyping || !input.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
}
