import { useRef, useState } from "react";
import { AlertCircle, Plus, Sparkles } from "lucide-react";
import Navbar from "../components/layout/Navbar";
import ChatPanel from "../components/workspace/ChatPanel";
import LeadPanel from "../components/workspace/LeadPanel";
import { sendChatMessage } from "../services/chatService";
import type { ChatMessage, LeadInformation, QualificationStatus } from "../types/chat";

export default function WorkspacePage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [qualificationStatus, setQualificationStatus] =
    useState<QualificationStatus | null>(null);
  const [leadInformation, setLeadInformation] = useState<LeadInformation | null>(null);
  const [missingFields, setMissingFields] = useState<string[]>([]);
  const [qualificationReasons, setQualificationReasons] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [requiresReset, setRequiresReset] = useState(false);
  const [chatVersion, setChatVersion] = useState(0);
  const nextMessageId = useRef(0);
  const requestInFlight = useRef(false);

  async function handleSend(message: string) {
    const content = message.trim();
    if (!content || requestInFlight.current || requiresReset) {
      return;
    }

    requestInFlight.current = true;
    setError(null);
    setIsLoading(true);
    const id = String(nextMessageId.current++);
    setMessages((previous) => [
      ...previous,
      { id, role: "user", content },
    ]);

    try {
      const response = await sendChatMessage({
        message: content,
        ...(conversationId ? { conversation_id: conversationId } : {}),
      });
      if (conversationId && response.conversation_id !== conversationId) {
        throw new Error("The AI agent returned a different conversation ID.");
      }

      setConversationId(response.conversation_id);
      setQualificationStatus(response.qualification_status);
      setLeadInformation(response.lead_information);
      setMissingFields(response.missing_fields);
      setQualificationReasons(response.qualification_reasons);
      const assistantId = String(nextMessageId.current++);
      setMessages((previous) => [
        ...previous,
        { id: assistantId, role: "assistant", content: response.message },
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to communicate with the AI agent.",
      );
      setRequiresReset(true);
    } finally {
      requestInFlight.current = false;
      setIsLoading(false);
    }
  }

  function resetConversation() {
    if (requestInFlight.current) {
      return;
    }
    setMessages([]);
    setConversationId(null);
    setQualificationStatus(null);
    setLeadInformation(null);
    setMissingFields([]);
    setQualificationReasons([]);
    setError(null);
    setRequiresReset(false);
    setChatVersion((previous) => previous + 1);
  }

  return (
    <div className="min-h-screen bg-[#0B1120]">
      <Navbar />
      <main className="mx-auto max-w-7xl px-6 py-10">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-5">
          <div>
            <div className="mb-3 flex items-center gap-2 text-xs uppercase
                            tracking-widest text-indigo-400">
              <Sparkles size={15} />
              Interactive Demonstration
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-white md:text-4xl">
              Agent Workspace
            </h1>
            <p className="mt-3 text-sm text-slate-400">
              Real estate lead qualification through intelligent conversations.
            </p>
          </div>
          <button
            type="button"
            onClick={resetConversation}
            disabled={isLoading}
            className="flex items-center gap-2 rounded-xl border border-white/10
                       bg-white/5 px-5 py-3 text-sm text-slate-300
                       transition hover:bg-white/10 disabled:cursor-not-allowed
                       disabled:opacity-40"
          >
            <Plus size={18} />
            New Conversation
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-5 flex items-start gap-3 rounded-xl border
                       border-red-500/20 bg-red-500/10 px-4 py-4 text-sm text-red-300"
          >
            <AlertCircle size={20} className="shrink-0" />
            <div>
              <p>{error}</p>
              {requiresReset && (
                <p className="mt-2 text-xs">Start a new conversation to continue.</p>
              )}
            </div>
          </div>
        )}
        <div className="grid items-start gap-6 lg:grid-cols-[1.65fr_1fr]">
          <ChatPanel
            key={chatVersion}
            messages={messages}
            isLoading={isLoading}
            isDisabled={requiresReset}
            onSend={handleSend}
          />
          <LeadPanel
            status={qualificationStatus}
            lead={leadInformation}
            missingFields={missingFields}
            reasons={qualificationReasons}
          />
        </div>
      </main>
    </div>
  );
}
