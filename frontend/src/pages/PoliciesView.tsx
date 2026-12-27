import { useEffect, useState } from "react";
import { FileText, MessageSquare } from "lucide-react";
import { fetchPolicies } from "../services/api";
import { PolicyDocumentInfo } from "../types/helpdesk";

interface PoliciesViewProps {
  categoryFilter: "HR" | "IT";
  onAskQuestion: (prompt: string) => void;
}

export function PoliciesView({ categoryFilter, onAskQuestion }: PoliciesViewProps) {
  const [policies, setPolicies] = useState<PolicyDocumentInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPolicies()
      .then((all) => setPolicies(all.filter((p) => p.category === categoryFilter)))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load policies.")
      );
  }, [categoryFilter]);

  return (
    <div className="mx-auto max-w-4xl space-y-5 p-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">
          {categoryFilter === "HR" ? "HR Policy Documents" : "IT Support & Security Policies"}
        </h2>
        <p className="text-sm text-slate-600">
          Fictional demonstration policy PDFs indexed in ChromaDB for Retrieval-Augmented Generation.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {policies.map((doc) => (
          <div
            key={doc.filename}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <div className="flex items-start gap-3">
              <FileText className="mt-0.5 h-5 w-5 shrink-0 text-blue-600" />
              <div>
                <h3 className="text-sm font-semibold text-slate-900">{doc.title}</h3>
                <p className="mt-0.5 font-mono text-xs text-slate-500">{doc.path}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onAskQuestion(`Summarize the ${doc.title}`)}
              className="mt-4 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              <span>Ask AI about this policy</span>
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
