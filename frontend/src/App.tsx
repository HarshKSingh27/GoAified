import { FormEvent, useRef, useState } from "react";
import { Loader2, Mic, Send, Square } from "lucide-react";
import { MessageBubble } from "./components/MessageBubble";
import { Sidebar } from "./components/Sidebar";
import { useVoiceRecorder } from "./hooks/useVoiceRecorder";
import { DashboardView } from "./pages/DashboardView";
import { HelpView } from "./pages/HelpView";
import { PoliciesView } from "./pages/PoliciesView";
import { sendChatMessage, sendVoiceAudio } from "./services/api";
import { ChatMessage, NavSection } from "./types/helpdesk";

const EXAMPLE_PROMPTS = [
  "What is the WFH policy?",
  "Check my leave balance.",
  "How do I reset my VPN password?",
  "Can I carry forward unused leaves?",
];

export function App() {
  const [activeSection, setActiveSection] = useState<NavSection>("assistant");
  const [employeeId, setEmployeeId] = useState<string | null>("E101");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isVoiceOrigin, setIsVoiceOrigin] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const {
    isRecording,
    error: micError,
    startRecording,
    stopRecording,
    clearError,
  } = useVoiceRecorder();

  const scrollToBottom = () => {
    setTimeout(() => {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, 50);
  };

  const submitTextQuery = async (text: string, fromVoiceOverride?: boolean) => {
    const trimmed = text.trim();
    if (!trimmed || isLoading || isTranscribing) return;

    const fromVoice =
      fromVoiceOverride !== undefined ? fromVoiceOverride : isVoiceOrigin;
    setIsVoiceOrigin(false);
    setError(null);
    const userMsg: ChatMessage = {
      id: `${Date.now()}-u`,
      role: "user",
      content: trimmed,
      timestamp: new Date().toISOString(),
      isVoice: fromVoice,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsLoading(true);
    scrollToBottom();

    try {
      const resp = await sendChatMessage(trimmed, employeeId);
      const botMsg: ChatMessage = {
        id: `${Date.now()}-a`,
        role: "assistant",
        content: resp.answer,
        timestamp: new Date().toISOString(),
        autoPlay: fromVoice,
        response: resp,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach backend.");
    } finally {
      setIsLoading(false);
      scrollToBottom();
    }
  };

  const handleFormSubmit = (e: FormEvent) => {
    e.preventDefault();
    void submitTextQuery(input);
  };

  const handleVoiceToggle = async () => {
    if (isLoading || isTranscribing) return;
    clearError();
    setError(null);

    if (!isRecording) {
      await startRecording();
      return;
    }

    const blob = await stopRecording();
    if (!blob || blob.size === 0) {
      setError("No audio was captured.");
      return;
    }

    setIsTranscribing(true);
    try {
      const result = await sendVoiceAudio(blob, employeeId);
      const transcript = (result.transcript || "").trim();
      if (!transcript) {
        setError("No speech was recognized. Please try recording again.");
        return;
      }
      setInput((prev) => (prev.trim() ? `${prev.trim()} ${transcript}` : transcript));
      setIsVoiceOrigin(true);
      setTimeout(() => inputRef.current?.focus(), 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Voice transcription failed.");
    } finally {
      setIsTranscribing(false);
    }
  };

  const handleAskFromPolicy = (prompt: string) => {
    setActiveSection("assistant");
    void submitTextQuery(prompt, false);
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 md:h-screen md:flex-row">
      <Sidebar
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        employeeId={employeeId}
        onChangeEmployeeId={setEmployeeId}
      />

      <main className="flex flex-1 flex-col overflow-hidden">
        {activeSection === "dashboard" && <DashboardView employeeId={employeeId} />}
        {activeSection === "hr_policies" && (
          <PoliciesView categoryFilter="HR" onAskQuestion={handleAskFromPolicy} />
        )}
        {activeSection === "it_support" && (
          <PoliciesView categoryFilter="IT" onAskQuestion={handleAskFromPolicy} />
        )}
        {activeSection === "help" && <HelpView />}

        {activeSection === "assistant" && (
          <div className="flex flex-1 flex-col overflow-hidden">
            <div className="flex-1 overflow-y-auto p-4 sm:p-6">
              <div className="mx-auto max-w-3xl space-y-6">
                {messages.length === 0 && (
                  <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                    <h2 className="text-base font-bold text-slate-900">
                      Welcome to Acme HR &amp; IT Helpdesk AI
                    </h2>
                    <p className="mt-1 text-sm text-slate-600">
                      Ask about company HR/IT policies (grounded via ChromaDB RAG), or check your
                      personal leave balance and history (retrieved securely via MCP + PostgreSQL).
                    </p>
                    <div className="mt-4 flex flex-wrap gap-2">
                      {EXAMPLE_PROMPTS.map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => void submitTextQuery(prompt, false)}
                          className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700"
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {messages.map((msg) => (
                  <MessageBubble key={msg.id} message={msg} />
                ))}

                {(isLoading || isTranscribing) && (
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                    <span>
                      {isTranscribing
                        ? "Transcribing voice input..."
                        : "Processing through guardrails & agent pipeline..."}
                    </span>
                  </div>
                )}

                {(error || micError) && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-700">
                    {error || micError}
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            </div>

            <div className="border-t border-slate-200 bg-white p-4">
              <form
                onSubmit={handleFormSubmit}
                className="mx-auto flex max-w-3xl items-center gap-2"
              >
                <button
                  type="button"
                  onClick={() => void handleVoiceToggle()}
                  disabled={isLoading || isTranscribing}
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border transition-colors ${
                    isRecording
                      ? "animate-pulse border-red-500 bg-red-500 text-white"
                      : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                  } disabled:opacity-50`}
                  title={isRecording ? "Stop recording" : "Start voice input"}
                >
                  {isRecording ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </button>

                <input
                  ref={inputRef}
                  type="text"
                  value={input}
                  onChange={(e) => {
                    const next = e.target.value;
                    setInput(next);
                    if (!next.trim()) {
                      setIsVoiceOrigin(false);
                    }
                  }}
                  placeholder={
                    isRecording
                      ? "Recording voice... click stop when finished"
                      : isTranscribing
                        ? "Transcribing voice..."
                        : "Ask about HR policies, leave balance, or IT support..."
                  }
                  disabled={isLoading || isRecording || isTranscribing}
                  className="h-10 flex-1 rounded-lg border border-slate-300 px-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none disabled:bg-slate-100"
                />

                <button
                  type="submit"
                  disabled={isLoading || isRecording || isTranscribing || !input.trim()}
                  className="inline-flex h-10 items-center gap-1.5 rounded-lg bg-blue-600 px-4 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                  <span className="hidden sm:inline">Send</span>
                </button>
              </form>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
