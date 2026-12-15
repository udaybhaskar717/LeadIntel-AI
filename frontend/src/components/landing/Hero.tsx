import { motion } from "motion/react";
import { Bot, ArrowRight, Workflow } from "lucide-react";
import { Link } from "react-router-dom";

function Hero() {
  return (
    <section className="relative flex min-h-[580px] items-center
                     justify-center overflow-hidden bg-[#0B1120]">

      <div className="absolute left-1/4 top-1/4 h-96 w-96
                      rounded-full bg-indigo-600/20 blur-[120px]" />

      <div className="absolute bottom-1/4 right-1/4 h-96 w-96
                      rounded-full bg-violet-600/20 blur-[120px]" />

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
        className="relative z-10 mx-auto max-w-5xl px-6 text-center"
      >
        <div className="mb-8 inline-flex items-center gap-2
                        rounded-full border border-indigo-400/20
                        bg-indigo-500/10 px-4 py-2
                        text-sm text-indigo-300">
          <Bot size={18} />
          Intelligent Agentic Automation
        </div>

        <h1 className="text-5xl font-bold tracking-tight
                       text-white md:text-7xl">
          Conversations into
          <span className="block bg-gradient-to-r
                           from-indigo-400 to-violet-400
                           bg-clip-text text-transparent">
            Opportunities.
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-lg
                      leading-relaxed text-slate-400">
          Intelligent AI agents that understand your customers,
          retain context, and automate business decisions.
        </p>

        <div className="mt-10 flex flex-wrap
                        justify-center gap-4">

          <Link to="/workspace" className="flex items-center gap-2 rounded-xl
                             bg-indigo-600 px-7 py-4 font-medium
                             text-white transition
                             hover:bg-indigo-500">
            Explore Live Demo
            <ArrowRight size={18} />
          </Link>

          <Link to="/architecture" className="flex items-center gap-2 rounded-xl
                             border border-slate-700 px-7 py-4
                             text-slate-300 transition
                             hover:bg-slate-800">
            <Workflow size={18} />
            View Architecture
          </Link>

        </div>
      </motion.div>
    </section>
  );
}

export default Hero;