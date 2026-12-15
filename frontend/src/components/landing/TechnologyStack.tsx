import {
  Workflow,
  BrainCircuit,
  Zap,
  Atom,
  Code2,
  ShieldCheck,
} from "lucide-react";

const technologies = [
  { name: "LangGraph", icon: Workflow },
  { name: "OpenAI", icon: BrainCircuit },
  { name: "FastAPI", icon: Zap },
  { name: "React", icon: Atom },
  { name: "Python", icon: Code2 },
  { name: "Pydantic", icon: ShieldCheck },
];

export default function TechnologyStack() {
  return (
    <section className="border-y border-white/5 bg-white/[0.015] px-6 py-12">
      <div className="mx-auto max-w-6xl">
        <p className="mb-9 text-center text-xs font-medium uppercase
                      tracking-[0.25em] text-slate-500">
          Engineered with modern AI technology
        </p>
        <div className="flex flex-wrap items-center justify-center gap-x-12 gap-y-8">
          {technologies.map(({ name, icon: Icon }) => (
            <div
              key={name}
              className="group flex items-center gap-3 text-slate-400
                         transition-colors hover:text-white"
            >
              <Icon size={27} className="transition-colors group-hover:text-indigo-400" />
              <span className="text-xl font-semibold tracking-tight">{name}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
