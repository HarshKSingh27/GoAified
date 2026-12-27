import { useEffect, useState } from "react";
import { Calendar, Lock, UserCheck } from "lucide-react";
import {
  fetchEmployeeProfile,
  fetchLeaveBalance,
  fetchLeaveHistory,
} from "../services/api";
import {
  EmployeeProfile,
  LeaveBalance,
  LeaveHistoryItem,
} from "../types/helpdesk";

interface DashboardViewProps {
  employeeId: string | null;
}

export function DashboardView({ employeeId }: DashboardViewProps) {
  const [profile, setProfile] = useState<EmployeeProfile | null>(null);
  const [balance, setBalance] = useState<LeaveBalance | null>(null);
  const [history, setHistory] = useState<LeaveHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!employeeId) {
      setProfile(null);
      setBalance(null);
      setHistory([]);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      fetchEmployeeProfile(employeeId),
      fetchLeaveBalance(employeeId),
      fetchLeaveHistory(employeeId),
    ])
      .then(([p, b, h]) => {
        if (cancelled) return;
        setProfile(p);
        setBalance(b);
        setHistory(h);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to load dashboard.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [employeeId]);

  if (!employeeId) {
    return (
      <div className="mx-auto max-w-3xl p-6">
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-center">
          <Lock className="mx-auto h-8 w-8 text-amber-600" />
          <h2 className="mt-3 text-base font-semibold text-slate-900">
            Authentication Required
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Select an authenticated employee in the sidebar to view personal leave balances and profile details.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      <h2 className="text-lg font-bold text-slate-900">Employee Dashboard</h2>
      {loading && <p className="text-sm text-slate-500">Loading employee records...</p>}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {profile && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-100 text-blue-700">
              <UserCheck className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900">
                {profile.full_name}{" "}
                <span className="text-xs font-normal text-slate-500">
                  ({profile.employee_id})
                </span>
              </h3>
              <p className="text-xs text-slate-600">
                {profile.designation} • {profile.department} • Joined {profile.joining_date}
              </p>
            </div>
          </div>
        </div>
      )}

      {balance && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Casual Leave</div>
            <div className="mt-1 text-2xl font-bold text-slate-900">
              {balance.casual_leave_balance} <span className="text-xs font-normal">days</span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Sick Leave</div>
            <div className="mt-1 text-2xl font-bold text-slate-900">
              {balance.sick_leave_balance} <span className="text-xs font-normal">days</span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Earned Leave</div>
            <div className="mt-1 text-2xl font-bold text-slate-900">
              {balance.earned_leave_balance} <span className="text-xs font-normal">days</span>
            </div>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Calendar className="h-4 w-4 text-blue-600" />
          <span>Leave History</span>
        </div>
        {history.length === 0 ? (
          <p className="text-sm text-slate-500">No leave history found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Type</th>
                  <th className="py-2">Dates</th>
                  <th className="py-2">Days</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((item, idx) => (
                  <tr key={idx}>
                    <td className="py-2 font-medium text-slate-800">{item.leave_type}</td>
                    <td className="py-2 text-slate-600">
                      {item.start_date} to {item.end_date}
                    </td>
                    <td className="py-2 text-slate-600">{item.days_taken}</td>
                    <td className="py-2">
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {item.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
