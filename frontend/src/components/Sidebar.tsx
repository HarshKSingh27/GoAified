import {
  Bot,
  FileText,
  HelpCircle,
  LayoutDashboard,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { NavSection } from "../types/helpdesk";

interface SidebarProps {
  activeSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  employeeId: string | null;
  onChangeEmployeeId: (id: string | null) => void;
}

const DEMO_EMPLOYEES = [
  { id: "E101", label: "E101 — Aarav Sharma (Engineering)" },
  { id: "E102", label: "E102 — Maya Lin (Product)" },
  { id: "E103", label: "E103 — Liam O'Connor (IT Ops)" },
  { id: "E104", label: "E104 — Priya Nair (HR)" },
  { id: "E105", label: "E105 — Noah Alvarez (Security)" },
];

const NAV_ITEMS: { id: NavSection; label: string; icon: typeof Bot }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "assistant", label: "AI Assistant", icon: Bot },
  { id: "hr_policies", label: "HR Policies", icon: FileText },
  { id: "it_support", label: "IT Support", icon: Wrench },
  { id: "help", label: "Help & Information", icon: HelpCircle },
];

export function Sidebar({
  activeSection,
  onSelectSection,
  employeeId,
  onChangeEmployeeId,
}: SidebarProps) {
  return (
    <aside className="flex w-full flex-col border-b border-slate-200 bg-white md:w-72 md:border-b-0 md:border-r">
      <div className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-slate-900">Acme Helpdesk AI</h1>
          <p className="text-xs text-slate-500">HR &amp; IT Support Agent</p>
        </div>
      </div>

      <nav className="flex flex-row gap-1 overflow-x-auto p-3 md:flex-1 md:flex-col">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectSection(item.id)}
              className={`flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                active
                  ? "bg-blue-50 text-blue-700"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="border-t border-slate-200 bg-slate-50 p-4">
        <label
          htmlFor="employee-auth-select"
          className="block text-xs font-semibold uppercase tracking-wide text-slate-500"
        >
          Authenticated Employee
        </label>
        <select
          id="employee-auth-select"
          value={employeeId || ""}
          onChange={(e) => onChangeEmployeeId(e.target.value || null)}
          className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800 focus:border-blue-500 focus:outline-none"
        >
          <option value="">Unauthenticated (Guest)</option>
          {DEMO_EMPLOYEES.map((emp) => (
            <option key={emp.id} value={emp.id}>
              {emp.label}
            </option>
          ))}
        </select>
        <p className="mt-1.5 text-[11px] text-slate-500">
          Sent via <code className="font-mono">X-Employee-Id</code> header. Never trusted from prompt text.
        </p>
      </div>
    </aside>
  );
}
