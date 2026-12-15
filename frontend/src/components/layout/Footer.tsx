import { Link } from "react-router-dom";
import { GitFork, Workflow } from "lucide-react";

const currentYear = new Date().getFullYear();

export default function Footer() {
  return (
    <footer className="border-t border-white/10 bg-[#080E1C] px-6 py-10">
      <div className="mx-auto flex max-w-7xl flex-col gap-8
                      md:flex-row md:items-center md:justify-between">
        <div>
          <Link to="/" className="inline-flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg
                            bg-indigo-500/15 text-indigo-400">
              <Workflow size={21} />
            </div>
            <span className="text-lg font-bold tracking-tight text-white">
              LeadIntel<span className="ml-1 text-indigo-400">AI</span>
            </span>
          </Link>
          <p className="mt-4 text-sm text-slate-400">
            Intelligent agentic workflows for businesses.
          </p>
          <p className="mt-2 text-xs text-slate-500">
            Designed and developed by Uday Kumar Reddy.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-6 text-sm text-slate-400">
          <a
            href="https://github.com/udaybhaskar717/LeadIntel-AI"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 transition hover:text-white"
          >
            <GitFork size={18} />
            GitHub
          </a>
          <Link to="/architecture" className="transition hover:text-white">
            Architecture
          </Link>
          <Link to="/workspace" className="transition hover:text-white">
            Live Demo
          </Link>
        </div>
      </div>
      <div className="mx-auto mt-10 max-w-7xl border-t border-white/5 pt-6">
        <p className="text-center text-xs text-slate-500">
          © {currentYear} LeadIntel AI. An independent AI engineering
          portfolio project.
        </p>
      </div>
    </footer>
  );
}
