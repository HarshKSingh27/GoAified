import { BookOpen, FileText } from "lucide-react";
import { SourceCitation } from "../types/helpdesk";

interface CitationCardProps {
  citation: SourceCitation;
}

export function CitationCard({ citation }: CitationCardProps) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-blue-200 bg-blue-50/70 px-3 py-2 text-xs text-slate-700">
      <FileText className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 font-medium text-slate-900">
          <span>{citation.document}</span>
          {citation.category && (
            <span className="rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-blue-700">
              {citation.category}
            </span>
          )}
          {citation.page != null && (
            <span className="text-slate-500">Page {citation.page}</span>
          )}
        </div>
        {citation.section && (
          <div className="mt-0.5 flex items-center gap-1 text-slate-600">
            <BookOpen className="h-3 w-3 shrink-0" />
            <span className="truncate">{citation.section}</span>
          </div>
        )}
      </div>
      {citation.relevance_score != null && (
        <span className="shrink-0 rounded bg-white px-1.5 py-0.5 text-[10px] font-medium text-slate-500 ring-1 ring-slate-200">
          {Math.round(citation.relevance_score * 100)}%
        </span>
      )}
    </div>
  );
}
