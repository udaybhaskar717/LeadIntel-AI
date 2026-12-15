import { motion, useReducedMotion } from "motion/react";
import {
  BrainCircuit,
  Database,
  ShieldCheck,
  Workflow,
  RefreshCw,
  Server,
} from "lucide-react";

const features = [
  {
    icon: BrainCircuit,
    title: "Context-aware conversations",
    description:
      "Understand customer messages and retain information across multiple interactions without repeatedly asking the same questions.",
    category: "Conversational Memory",
    color: "text-indigo-400",
    background: "bg-indigo-500/10",
  },
  {
    icon: Database,
    title: "Structured intelligence",
    description:
      "Transform unstructured natural language into validated, structured customer information that applications can process.",
    category: "LLM Extraction",
    color: "text-violet-400",
    background: "bg-violet-500/10",
  },
  {
    icon: ShieldCheck,
    title: "Reliable business decisions",
    description:
      "Separate language understanding from deterministic business rules for consistent qualification decisions.",
    category: "Business Rules",
    color: "text-emerald-400",
    background: "bg-emerald-500/10",
  },
  {
    icon: Workflow,
    title: "Orchestrated workflows",
    description:
      "Coordinate specialized processing nodes through a stateful graph with clearly defined responsibilities.",
    category: "LangGraph Orchestration",
    color: "text-blue-400",
    background: "bg-blue-500/10",
  },
  {
    icon: RefreshCw,
    title: "Adaptive conversations",
    description:
      "Handle changing customer requirements, update collected information and reassess qualification.",
    category: "State Management",
    color: "text-amber-400",
    background: "bg-amber-500/10",
  },
  {
    icon: Server,
    title: "API-first architecture",
    description:
      "Connect intelligent workflows to application interfaces through a clean and validated backend API.",
    category: "FastAPI Backend",
    color: "text-cyan-400",
    background: "bg-cyan-500/10",
  },
];

export default function Features() {
  const reduceMotion = useReducedMotion();

  return (
    <section id="features" className="scroll-mt-24 px-6 py-28">
      <div className="mx-auto max-w-6xl">
        <div className="mb-16 text-center">
          <p className="mb-4 text-xs font-medium uppercase tracking-[0.2em] text-indigo-400">
            Built for intelligent automation
          </p>
          <h2 className="text-4xl font-bold tracking-tight text-white md:text-5xl">
            More than a chatbot.
          </h2>
          <p className="mx-auto mt-5 max-w-2xl leading-relaxed text-slate-400">
            A stateful AI workflow that turns natural conversations into structured
            information and meaningful business decisions.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {features.map((feature, index) => {
            const Icon = feature.icon;

            return (
              <motion.article
                key={feature.title}
                initial={reduceMotion ? false : { opacity: 0, y: 25 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{
                  duration: reduceMotion ? 0 : 0.5,
                  delay: reduceMotion ? 0 : index * 0.08,
                }}
                className="group relative overflow-hidden rounded-2xl border
                           border-white/10 bg-[#111827] p-7 transition-colors
                           hover:border-indigo-500/40"
              >
                <div className="pointer-events-none absolute inset-0 bg-gradient-to-br
                                from-indigo-500/5 to-transparent opacity-0
                                transition-opacity group-hover:opacity-100" />
                <div
                  className={`mb-6 flex h-14 w-14 items-center justify-center
                              rounded-xl ${feature.background} ${feature.color}`}
                >
                  <Icon size={28} strokeWidth={1.7} />
                </div>
                <h3 className="mb-3 text-xl font-semibold tracking-tight text-white">
                  {feature.title}
                </h3>
                <p className="mb-7 text-sm leading-7 text-slate-400">
                  {feature.description}
                </p>
                <span className={`text-xs font-medium uppercase tracking-wider ${feature.color}`}>
                  {feature.category}
                </span>
              </motion.article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
