import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  Bot,
  User,
  CheckCircle2,
  Clock3,
  RotateCcw,
  Sparkles,
  Database,
} from "lucide-react";

const messages = [
  {
    role: "assistant",
    content: "Hello! What kind of property are you looking for?",
  },
  {
    role: "user",
    content: "I want a 3 BHK apartment in Whitefield.",
  },
  {
    role: "assistant",
    content: "What is your approximate budget?",
  },
  {
    role: "user",
    content: "My budget is ₹85 lakhs.",
  },
  {
    role: "assistant",
    content: "When are you planning to purchase?",
  },
  {
    role: "user",
    content: "Within two months.",
  },
  {
    role: "assistant",
    content:
      "Your requirements meet our initial qualification criteria.",
  },
];

const leadFields = [
  {
    label: "Property requirement",
    value: "3 BHK apartment",
    revealAt: 1,
  },
  {
    label: "Preferred location",
    value: "Whitefield",
    revealAt: 1,
  },
  {
    label: "Budget",
    value: "₹85,00,000",
    revealAt: 3,
  },
  {
    label: "Currency",
    value: "INR",
    revealAt: 3,
  },
  {
    label: "Purchase timeline",
    value: "60 days",
    revealAt: 5,
  },
];

export default function ProductPreview() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (step >= messages.length - 1) {
      return;
    }

    const timer = window.setTimeout(() => {
      setStep((previous) => previous + 1);
    }, 1600);

    return () => window.clearTimeout(timer);
  }, [step]);

  const collectedFields = leadFields.filter(
    (field) => step >= field.revealAt,
  ).length;
  const progress = (collectedFields / leadFields.length) * 100;
  const isQualified = step === messages.length - 1;

  return (
    <section id="product" className="relative scroll-mt-24 px-6 pb-24 pt-16">
      <div className="mx-auto max-w-6xl">
        <div className="mb-12 text-center">
          <div className="mb-4 inline-flex items-center gap-2
                          text-sm font-medium tracking-widest text-indigo-400">
            <Sparkles size={16} />
            INTELLIGENCE IN ACTION
          </div>
          <h2 className="text-3xl font-bold tracking-tight text-white md:text-5xl">
            Watch conversations become
            <span className="block text-indigo-400">insights.</span>
          </h2>
          <p className="mx-auto mt-5 max-w-2xl leading-relaxed text-slate-400">
            Experience how natural language is transformed into structured
            customer intelligence and actionable business decisions.
          </p>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.7 }}
          className="overflow-hidden rounded-2xl border border-slate-700/70
                     bg-[#111827] shadow-[0_0_80px_rgba(99,102,241,0.12)]"
        >
          <div className="flex items-center justify-between border-b
                          border-white/10 bg-white/[0.02] px-5 py-4">
            <div className="flex gap-2">
              <span className="h-3 w-3 rounded-full bg-red-400" />
              <span className="h-3 w-3 rounded-full bg-amber-400" />
              <span className="h-3 w-3 rounded-full bg-emerald-400" />
            </div>
            <span className="text-xs text-slate-400 md:text-sm">
              LeadIntel AI — Product Preview
            </span>
            <div className="hidden items-center gap-2 text-xs text-indigo-400 sm:flex">
              <span className="h-2 w-2 rounded-full bg-indigo-400" />
              Demo
            </div>
          </div>

          <div className="grid lg:grid-cols-[1.4fr_1fr]">
            <div className="border-b border-white/10 p-6 lg:border-b-0 lg:border-r">
              <div className="mb-8 flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center
                                rounded-xl bg-indigo-500/15 text-indigo-400">
                  <Bot size={25} />
                </div>
                <div>
                  <h3 className="font-semibold text-white">AI Assistant</h3>
                  <p className="text-xs text-slate-400">
                    Intelligent lead qualification
                  </p>
                </div>
              </div>

              <div className="flex min-h-[440px] flex-col gap-5">
                <AnimatePresence>
                  {messages.slice(0, step + 1).map((message, index) => (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0 }}
                      className={`flex items-start gap-3 ${
                        message.role === "user" ? "flex-row-reverse" : ""
                      }`}
                    >
                      <div
                        className={`flex h-8 w-8 shrink-0 items-center justify-center
                                    rounded-lg ${
                          message.role === "user"
                            ? "bg-slate-700 text-slate-300"
                            : "bg-indigo-500/20 text-indigo-400"
                        }`}
                      >
                        {message.role === "user" ? (
                          <User size={16} />
                        ) : (
                          <Bot size={16} />
                        )}
                      </div>
                      <div
                        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm
                                    leading-relaxed ${
                          message.role === "user"
                            ? "bg-slate-700/70 text-slate-100"
                            : "border border-indigo-500/15 bg-indigo-500/10 text-slate-200"
                        }`}
                      >
                        {message.content}
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            </div>

            <div className="bg-white/[0.015] p-6">
              <div className="mb-6 flex items-center gap-3">
                <Database size={20} className="text-indigo-400" />
                <h3 className="font-semibold text-white">Lead Intelligence</h3>
              </div>

              <motion.div
                layout
                className={`mb-7 flex items-center gap-3 rounded-xl border p-4 ${
                  isQualified
                    ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-400"
                    : "border-amber-500/20 bg-amber-500/10 text-amber-400"
                }`}
              >
                {isQualified ? <CheckCircle2 size={20} /> : <Clock3 size={20} />}
                <span className="text-sm font-medium">
                  {isQualified ? "Qualified Lead" : "Collecting Information"}
                </span>
              </motion.div>

              <div className="space-y-5">
                {leadFields.map((field) => {
                  const isCollected = step >= field.revealAt;

                  return (
                    <div key={field.label} className="border-b border-white/5 pb-4">
                      <p className="mb-2 text-xs font-medium uppercase
                                    tracking-wider text-slate-500">
                        {field.label}
                      </p>
                      <div className="flex items-center justify-between">
                        <AnimatePresence mode="wait">
                          <motion.span
                            key={isCollected ? field.value : "pending"}
                            initial={{ opacity: 0, y: 5 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0 }}
                            className={
                              isCollected
                                ? "font-medium text-white"
                                : "text-sm text-slate-600"
                            }
                          >
                            {isCollected ? field.value : "Awaiting information"}
                          </motion.span>
                        </AnimatePresence>
                        {isCollected && (
                          <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }}>
                            <CheckCircle2 size={17} className="text-emerald-400" />
                          </motion.div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-8">
                <div className="mb-3 flex items-center justify-between text-sm">
                  <span className="text-slate-400">Information collected</span>
                  <span className="font-semibold text-indigo-400">{progress}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                  <motion.div
                    animate={{ width: `${progress}%` }}
                    transition={{ duration: 0.6 }}
                    className="h-full rounded-full bg-gradient-to-r
                               from-indigo-500 to-emerald-400"
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between border-t
                          border-white/10 px-6 py-4">
            <span className="text-xs text-slate-500">
              Illustrative AI conversation
            </span>
            <button
              type="button"
              onClick={() => setStep(0)}
              className="flex items-center gap-2 rounded-lg border border-white/10
                         px-3 py-2 text-xs text-slate-300 transition hover:bg-white/5"
            >
              <RotateCcw size={14} />
              Replay Demo
            </button>
          </div>
        </motion.div>
      </div>
    </section>
  );
}