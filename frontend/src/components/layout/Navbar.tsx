import { useState } from "react";
import { Link } from "react-router-dom";
import { Workflow, ArrowUpRight, Menu, X } from "lucide-react";

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b
                       border-white/5 bg-[#0B1120]/80
                       backdrop-blur-xl">
      <nav className="mx-auto flex h-20 max-w-7xl
                      items-center justify-between px-6">
        <Link to="/" className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center
                          justify-center rounded-xl
                          bg-gradient-to-br from-indigo-500
                          to-violet-600 shadow-lg
                          shadow-indigo-500/20">
            <Workflow size={23} className="text-white" />
          </div>
          <span className="text-xl font-bold tracking-tight">
            LeadIntel
            <span className="ml-1 text-indigo-400">AI</span>
          </span>
        </Link>

        <div className="hidden items-center gap-8 md:flex">
          <a href="/#product" className="text-sm text-slate-400 transition hover:text-white">
            Product
          </a>
          <a href="/#features" className="text-sm text-slate-400 transition hover:text-white">
            Features
          </a>
          <Link to="/architecture" className="text-sm text-slate-400 transition hover:text-white">
            Architecture
          </Link>
        </div>

        <Link
          to="/workspace"
          className="hidden items-center gap-2 rounded-xl
                     bg-indigo-600 px-5 py-3 text-sm
                     font-medium transition
                     hover:bg-indigo-500 md:flex"
        >
          Live Demo
          <ArrowUpRight size={16} />
        </Link>

        <button
          type="button"
          aria-label="Toggle navigation"
          aria-expanded={isOpen}
          className="md:hidden"
          onClick={() => setIsOpen(!isOpen)}
        >
          {isOpen ? <X /> : <Menu />}
        </button>
      </nav>

      {isOpen && (
        <div className="flex flex-col gap-5 border-t
                        border-white/5 px-6 py-6 md:hidden">
          <a href="/#product" onClick={() => setIsOpen(false)}>
            Product
          </a>
          <a href="/#features" onClick={() => setIsOpen(false)}>
            Features
          </a>
          <Link to="/architecture" onClick={() => setIsOpen(false)}>
            Architecture
          </Link>
          <Link
            to="/workspace"
            onClick={() => setIsOpen(false)}
            className="text-indigo-400"
          >
            Live Demo
          </Link>
        </div>
      )}
    </header>
  );
}
