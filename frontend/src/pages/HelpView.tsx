import { Database, FileSearch, Mic, ShieldCheck } from "lucide-react";

export function HelpView() {
  const cards = [
    {
      icon: FileSearch,
      title: "Policy RAG + ChromaDB",
      desc: "Answers HR and IT policy questions using chunked PDF documents with verified source citations and similarity thresholds.",
    },
    {
      icon: Database,
      title: "MCP + PostgreSQL",
      desc: "Retrieves personal employee records, leave balances, and leave history through an official MCP server with parameterized SQL.",
    },
    {
      icon: ShieldCheck,
      title: "Layered Security Guardrails",
      desc: "Blocks prompt injection, enforces employee-level authorization, redacts PII, and refuses out-of-domain queries.",
    },
    {
      icon: Mic,
      title: "Unified Voice Pipeline",
      desc: "Speech-to-text transcripts pass through the exact same guardrails, LangGraph router, and output validation as text.",
    },
  ];

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Help &amp; Architecture Information</h2>
        <p className="text-sm text-slate-600">
          Overview of how the HR/IT Helpdesk AI Agent routes queries and enforces security.
        </p>
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.title} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center gap-2.5">
                <Icon className="h-5 w-5 text-blue-600" />
                <h3 className="text-sm font-semibold text-slate-900">{c.title}</h3>
              </div>
              <p className="mt-2 text-sm text-slate-600">{c.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
