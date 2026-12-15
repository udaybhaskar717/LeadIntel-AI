import { AlertCircle, Database, Clock3, CheckCircle2, XCircle, Workflow } from "lucide-react";
import { Link } from "react-router-dom";
import type { LeadInformation, QualificationStatus } from "../../types/chat";

interface LeadPanelProps {
  status: QualificationStatus | null;
  lead: LeadInformation | null;
  missingFields: string[];
  reasons: string[];
}

const statusConfig = {
  pending: {
    label: "Collecting Information",
    description: "Additional customer information is required.",
    icon: Clock3,
    style: "border-amber-500/20 bg-amber-500/10 text-amber-400",
  },
  qualified: {
    label: "Qualified Lead",
    description: "Meets the initial business qualification criteria.",
    icon: CheckCircle2,
    style: "border-emerald-500/20 bg-emerald-500/10 text-emerald-400",
  },
  unqualified: {
    label: "Unqualified Lead",
    description: "Does not currently meet the qualification criteria.",
    icon: XCircle,
    style: "border-red-500/20 bg-red-500/10 text-red-400",
  },
};

const reasonLabels: Record<string, string> = {
  budget_below_minimum: "Budget is below the minimum qualification criterion.",
  currency_mismatch: "Budget currency does not match the supported currency.",
  unsupported_location: "Preferred location is outside the supported locations.",
  timeline_exceeds_limit: "Purchase timeline exceeds the qualification limit.",
};

function formatBudget(budget: string | null, currency: string | null): string | null {
  if (budget === null) {
    return null;
  }
  const amount = Number(budget);
  if (!Number.isFinite(amount)) {
    return budget;
  }
  if (!currency) {
    return new Intl.NumberFormat("en-IN").format(amount);
  }
  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    }).format(amount);
  } catch (error) {
    if (error instanceof RangeError) {
      return `${budget} ${currency}`;
    }
    throw error;
  }
}

export default function LeadPanel({ status, lead, missingFields, reasons }: LeadPanelProps) {
  const config = status ? statusConfig[status] : null;
  const StatusIcon = config?.icon ?? Clock3;
  const fields = [
    { key: "requirement", label: "Property requirement", value: lead?.requirement ?? null },
    { key: "budget", label: "Budget", value: formatBudget(lead?.budget ?? null, lead?.currency ?? null) },
    { key: "location", label: "Preferred location", value: lead?.location ?? null },
    { key: "currency", label: "Currency", value: lead?.currency ?? null },
    {
      key: "timeline_days",
      label: "Purchase timeline",
      value: lead?.timeline_days != null ? `${lead.timeline_days} days` : null,
    },
  ];
  const isCollected = (field: (typeof fields)[number]) =>
    field.value !== null && field.value.trim() !== "" && !missingFields.includes(field.key);
  const collectedFields = fields.filter(isCollected).length;
  const progress = Math.round((collectedFields / fields.length) * 100);

  return (
    <aside className="rounded-2xl border border-white/10 bg-[#111827] p-6">
      <div className="mb-6 flex items-center gap-3">
        <Database size={22} className="text-indigo-400" />
        <h2 className="font-semibold text-white">Lead Intelligence</h2>
      </div>
      <div
        className={`rounded-xl border p-4 ${
          config?.style ?? "border-slate-700 bg-slate-800/50 text-slate-400"
        }`}
      >
        <div className="flex items-center gap-3">
          <StatusIcon size={21} />
          <span className="font-medium">{config?.label ?? "Awaiting Conversation"}</span>
        </div>
        <p className="mt-3 text-xs leading-5 opacity-80">
          {config?.description ?? "Start a conversation to evaluate a lead."}
        </p>
      </div>

      <div className="mt-7 space-y-5">
        {fields.map((field) => (
          <div key={field.key} className="border-b border-white/5 pb-4">
            <p className="text-xs uppercase tracking-wider text-slate-500">{field.label}</p>
            <div className="mt-2 flex items-center justify-between gap-3">
              <p
                className={
                  isCollected(field)
                    ? field.key === "budget"
                      ? "break-all text-xl font-semibold text-white"
                      : "break-words font-medium text-white"
                    : "text-sm text-slate-500"
                }
              >
                {isCollected(field) ? field.value : "Awaiting information"}
              </p>
              {isCollected(field) && (
                <CheckCircle2 size={17} className="shrink-0 text-emerald-400" />
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-7">
        <div className="mb-3 flex items-center justify-between text-sm">
          <span className="text-slate-400">Information collected</span>
          <span className="font-semibold text-indigo-400">{progress}%</span>
        </div>
        <div
          role="progressbar"
          aria-label="Lead information collected"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
          className="h-2 overflow-hidden rounded-full bg-slate-800"
        >
          <div
            style={{ width: `${progress}%` }}
            className="h-full rounded-full bg-gradient-to-r from-indigo-500
                       to-emerald-400 transition-all duration-500
                       motion-reduce:transition-none"
          />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          {collectedFields} of {fields.length} fields collected
        </p>
      </div>

      {status === "unqualified" && reasons.length > 0 && (
        <div className="mt-6 rounded-xl border border-red-500/20 bg-red-500/5 p-4">
          <div className="mb-3 flex items-center gap-2 text-sm font-medium text-red-400">
            <AlertCircle size={17} />
            Qualification reasons
          </div>
          <ul className="space-y-2">
            {reasons.map((reason) => (
              <li key={reason} className="text-xs leading-6 text-red-300">
                {reasonLabels[reason] ?? "A business qualification criterion was not met."}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-6 rounded-xl border border-indigo-500/15 bg-indigo-500/5 p-4">
        <p className="text-xs leading-6 text-slate-400">
          Qualification decisions are evaluated using deterministic business rules
          rather than relying entirely on the language model.
        </p>
      </div>
      <Link
        to="/architecture"
        className="mt-6 flex items-center justify-center gap-2 rounded-xl
                   border border-white/10 px-4 py-3 text-sm text-indigo-400
                   transition hover:bg-indigo-500/10"
      >
        <Workflow size={17} />
        View Agent Architecture
      </Link>
    </aside>
  );
}
