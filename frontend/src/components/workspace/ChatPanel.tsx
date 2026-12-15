import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Bot, User, Send, Sparkles, LoaderCircle } from "lucide-react";
import type { ChatMessage } from "../../types/chat";

interface ChatPanelProps {
  messages: ChatMessage[];
  isLoading: boolean;
  isDisabled: boolean;
  onSend: (message: string) => void;
}

const suggestions = [
  "I'm looking for a 3 BHK in Whitefield.",
  "My budget is ₹85 lakhs.",
  "I want to purchase within two months.",
];

export default function ChatPanel({
  messages,
  isLoading,
  isDisabled,
  onSend,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "auto",
      block: "nearest",
    });
  }, [messages, isLoading]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = input.trim();
    if (!message || isLoading || isDisabled) {
      return;
    }

    onSend(message);
    setInput("");
  }

  return (
    <section className="flex h-[680px] min-w-0 flex-col overflow-hidden
                        rounded-2xl border border-white/10 bg-[#111827]">
      <div className="flex items-center gap-4 border-b border-white/10 p-5">
        <div className="flex h-12 w-12 items-center justify-center rounded-xl
                        bg-indigo-500/15 text-indigo-400">
          <Bot size={26} />
        </div>
        <div>
          <h2 className="font-semibold text-white">Lead Qualification Agent</h2>
          <p className="mt-1 text-xs text-slate-400">Powered by LangGraph</p>
        </div>
      </div>

      <div className="min-h-0 flex-1 space-y-6 overflow-y-auto p-5">
        {messages.length === 0 && (
          <div className="flex min-h-full flex-col items-center justify-center
                          py-8 text-center">
            <div className="mb-6 flex h-16 w-16 items-center justify-center
                            rounded-2xl bg-indigo-500/10 text-indigo-400">
              <Sparkles size={30} />
            </div>
            <h3 className="text-2xl font-semibold text-white">Start a conversation</h3>
            <p className="mt-3 max-w-sm text-sm leading-6 text-slate-400">
              Tell the agent about your property requirements and watch how it
              understands and qualifies your lead.
            </p>
            <div className="mt-8 w-full max-w-sm space-y-3">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  disabled={isLoading || isDisabled}
                  onClick={() => setInput(suggestion)}
                  className="w-full rounded-xl border border-white/10 px-4 py-3
                             text-left text-sm text-slate-300 transition
                             hover:border-indigo-500/40 hover:bg-indigo-500/5"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => {
          const isUser = message.role === "user";
          return (
            <div
              key={message.id}
              className={`flex items-start gap-3 ${isUser ? "flex-row-reverse" : ""}`}
            >
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                  isUser
                    ? "bg-slate-700 text-slate-300"
                    : "bg-indigo-500/15 text-indigo-400"
                }`}
              >
                {isUser ? <User size={18} /> : <Bot size={18} />}
              </div>
              <div
                className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl
                            px-4 py-3 text-sm leading-7 ${
                  isUser
                    ? "bg-indigo-600 text-white"
                    : "border border-white/5 bg-slate-800 text-slate-200"
                }`}
              >
                {message.content}
              </div>
            </div>
          );
        })}

        {isLoading && (
          <div role="status" className="flex items-center gap-3 text-sm text-slate-400">
            <LoaderCircle
              size={18}
              className="animate-spin text-indigo-400 motion-reduce:animate-none"
            />
            Processing your message...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="border-t border-white/10 p-5">
        <form
          onSubmit={handleSubmit}
          className="flex items-center gap-3 rounded-xl border border-slate-700
                     bg-[#0B1120] p-2 focus-within:border-indigo-500"
        >
          <input
            aria-label="Customer message"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Enter your message..."
            maxLength={4000}
            disabled={isLoading || isDisabled}
            className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm text-white
                       outline-none placeholder:text-slate-600"
          />
          <button
            type="submit"
            aria-label="Send message"
            disabled={!input.trim() || isLoading || isDisabled}
            className="flex h-11 w-11 shrink-0 items-center justify-center
                       rounded-lg bg-indigo-600 text-white transition
                       hover:bg-indigo-500 disabled:cursor-not-allowed
                       disabled:opacity-40"
          >
            <Send size={19} />
          </button>
        </form>
        <p className="mt-3 text-center text-xs text-slate-500">
          Use fictional customer information for this demo.
        </p>
      </div>
    </section>
  );
}