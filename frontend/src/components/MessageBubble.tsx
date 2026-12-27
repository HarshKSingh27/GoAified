import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Bot,
  Database,
  FileCheck2,
  Layers,
  Lock,
  Mic,
  ShieldAlert,
  User,
  Volume2,
  Loader2,
} from "lucide-react";
import { ChatMessage, ResponseCategory } from "../types/helpdesk";
import { synthesizeSpeech } from "../services/api";
import { CitationCard } from "./CitationCard";

interface MessageBubbleProps {
  message: ChatMessage;
}

const CATEGORY_META: Record<
  ResponseCategory,
  { label: string; badgeClass: string; boxClass: string; icon: typeof Bot }
> = {
  policy_rag: {
    label: "Policy RAG",
    badgeClass: "bg-blue-100 text-blue-800 border-blue-200",
    boxClass: "bg-white border-slate-200",
    icon: FileCheck2,
  },
  employee_db: {
    label: "Employee Data (MCP + PostgreSQL)",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    boxClass: "bg-emerald-50/40 border-emerald-200",
    icon: Database,
  },
  mixed: {
    label: "Mixed (MCP + Policy RAG)",
    badgeClass: "bg-indigo-100 text-indigo-800 border-indigo-200",
    boxClass: "bg-indigo-50/30 border-indigo-200",
    icon: Layers,
  },
  security_refusal: {
    label: "Security Refusal",
    badgeClass: "bg-red-100 text-red-800 border-red-200",
    boxClass: "bg-red-50 border-red-200",
    icon: ShieldAlert,
  },
  insufficient_info: {
    label: "Insufficient Information",
    badgeClass: "bg-amber-100 text-amber-800 border-amber-200",
    boxClass: "bg-amber-50/60 border-amber-200",
    icon: AlertTriangle,
  },
  auth_required: {
    label: "Authentication Required",
    badgeClass: "bg-amber-100 text-amber-800 border-amber-200",
    boxClass: "bg-amber-50/60 border-amber-200",
    icon: Lock,
  },
  out_of_domain: {
    label: "Out of Domain",
    badgeClass: "bg-slate-200 text-slate-700 border-slate-300",
    boxClass: "bg-slate-100 border-slate-300",
    icon: AlertTriangle,
  },
  error: {
    label: "Service Error",
    badgeClass: "bg-red-100 text-red-800 border-red-200",
    boxClass: "bg-red-50 border-red-200",
    icon: AlertTriangle,
  },
};

export function MessageBubble({ message }: MessageBubbleProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioError, setAudioError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const isPlayingRef = useRef(false);
  const hasAutoPlayedRef = useRef(false);

  const cleanupAudio = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current = null;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    isPlayingRef.current = false;
    setIsPlaying(false);
  }, []);

  const playAudio = useCallback(
    async (isAutoPlay = false) => {
      if (isPlayingRef.current || !message.content.trim()) return;
      setAudioError(null);
      isPlayingRef.current = true;
      setIsPlaying(true);

      try {
        const blob = await synthesizeSpeech(message.content);
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audioUrlRef.current = url;
        audioRef.current = audio;

        audio.onended = () => {
          cleanupAudio();
        };
        audio.onerror = () => {
          cleanupAudio();
          setAudioError("Audio playback failed.");
        };

        await audio.play();
      } catch (err) {
        cleanupAudio();
        if (
          isAutoPlay &&
          err instanceof DOMException &&
          err.name === "NotAllowedError"
        ) {
          setAudioError(
            "Autoplay was blocked by your browser. Click Listen to play audio."
          );
        } else {
          setAudioError(err instanceof Error ? err.message : "TTS unavailable.");
        }
      }
    },
    [cleanupAudio, message.content]
  );

  useEffect(() => {
    if (
      message.role === "assistant" &&
      message.autoPlay &&
      !hasAutoPlayedRef.current
    ) {
      hasAutoPlayedRef.current = true;
      void playAudio(true);
    }
  }, [message.role, message.autoPlay, playAudio]);

  useEffect(() => {
    return () => {
      cleanupAudio();
    };
  }, [cleanupAudio]);

  if (message.role === "user") {
    return (
      <div className="flex justify-end gap-3">
        <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-slate-900 px-4 py-3 text-sm text-white shadow-sm">
          {message.isVoice && (
            <div className="mb-1 flex items-center gap-1 text-[11px] text-slate-300">
              <Mic className="h-3 w-3" />
              <span>Voice transcription</span>
            </div>
          )}
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
          <User className="h-4 w-4" />
        </div>
      </div>
    );
  }

  const resp = message.response;
  const category = resp?.category || "policy_rag";
  const meta = CATEGORY_META[category];
  const Icon = meta.icon;

  return (
    <div className="flex justify-start gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-600 text-white">
        <Bot className="h-4 w-4" />
      </div>
      <div className={`max-w-2xl flex-1 rounded-2xl rounded-tl-sm border p-4 shadow-sm ${meta.boxClass}`}>
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.badgeClass}`}
            >
              <Icon className="h-3.5 w-3.5" />
              {meta.label}
            </span>
            {resp?.mcp_tools_used?.map((tool) => (
              <span
                key={tool}
                className="rounded bg-emerald-100/80 px-2 py-0.5 font-mono text-[11px] text-emerald-800"
              >
                mcp:{tool}
              </span>
            ))}
            {resp?.pii_redacted && (
              <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800">
                PII Redacted
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={() => void playAudio(false)}
            disabled={isPlaying}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
            title="Play audio response"
          >
            {isPlaying ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Volume2 className="h-3.5 w-3.5" />
            )}
            <span>{isPlaying ? "Playing..." : "Listen"}</span>
          </button>
        </div>

        <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
          {message.content}
        </p>

        {audioError && (
          <p className="mt-2 text-xs text-red-600">{audioError}</p>
        )}

        {resp?.citations && resp.citations.length > 0 && (
          <div className="mt-3 space-y-1.5 border-t border-slate-200/80 pt-3">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Verified Sources
            </div>
            {resp.citations.map((cit, idx) => (
              <CitationCard key={`${cit.document}-${cit.page}-${idx}`} citation={cit} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
