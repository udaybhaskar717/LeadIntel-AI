import { Link } from "react-router-dom";
import { ArrowRight, Workflow, Sparkles } from "lucide-react";

export default function CallToAction() {
  return (
    <section className="px-6 pb-24">
      <div className="relative mx-auto max-w-6xl overflow-hidden rounded-3xl
                      border border-indigo-500/25 bg-[#111827] px-6 py-20 text-center">
        <div className="pointer-events-none absolute bottom-0 left-1/2 h-80 w-80
                        -translate-x-1/2 rounded-full bg-indigo-600/25 blur-[110px]" />
        <div className="relative z-10">
          <div className="mb-6 inline-flex items-center gap-2 text-xs font-medium
                          uppercase tracking-widest text-indigo-300">
            <Sparkles size={16} />
            Experience the possibilities
          </div>
          <h2 className="text-4xl font-bold tracking-tight text-white md:text-6xl">
            Your business.
            <span className="mt-2 block bg-gradient-to-r from-indigo-400
                             to-violet-400 bg-clip-text text-transparent">
              Your intelligent workflow.
            </span>
          </h2>
          <p className="mx-auto mt-6 max-w-xl leading-relaxed text-slate-400">
            Explore how a customized AI agent can understand customers, manage
            information and automate business processes.
          </p>
          <div className="mt-10 flex flex-wrap justify-center gap-4">
            <Link
              to="/workspace"
              className="inline-flex items-center gap-3 rounded-xl bg-indigo-600
                         px-7 py-4 font-medium text-white shadow-lg shadow-indigo-500/20
                         transition hover:bg-indigo-500"
            >
              Experience the Live Agent
              <ArrowRight size={19} />
            </Link>
            <Link
              to="/architecture"
              className="inline-flex items-center gap-3 rounded-xl border
                         border-slate-700 px-7 py-4 font-medium text-slate-300
                         transition hover:bg-white/5"
            >
              <Workflow size={19} />
              Explore Architecture
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
