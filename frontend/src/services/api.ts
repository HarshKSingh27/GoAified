import {
  ChatResponse,
  EmployeeProfile,
  LeaveBalance,
  LeaveHistoryItem,
  PolicyDocumentInfo,
  VoiceTranscribeResponse,
} from "../types/helpdesk";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function buildHeaders(employeeId: string | null, isJson = true): HeadersInit {
  const headers: Record<string, string> = {};
  if (isJson) {
    headers["Content-Type"] = "application/json";
  }
  if (employeeId) {
    headers["X-Employee-Id"] = employeeId;
  }
  return headers;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function sendChatMessage(
  message: string,
  employeeId: string | null
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: buildHeaders(employeeId, true),
    body: JSON.stringify({ message }),
  });
  return handleResponse<ChatResponse>(res);
}

export async function sendVoiceAudio(
  audioBlob: Blob,
  employeeId: string | null
): Promise<VoiceTranscribeResponse> {
  const formData = new FormData();
  formData.append("file", audioBlob, "recording.webm");
  const res = await fetch(`${API_BASE}/api/voice/transcribe`, {
    method: "POST",
    headers: buildHeaders(employeeId, false),
    body: formData,
  });
  return handleResponse<VoiceTranscribeResponse>(res);
}

export async function synthesizeSpeech(text: string): Promise<Blob> {
  const res = await fetch(`${API_BASE}/api/voice/synthesize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) {
    let detail = `Speech synthesis failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.blob();
}

export async function fetchPolicies(): Promise<PolicyDocumentInfo[]> {
  const res = await fetch(`${API_BASE}/api/policies`);
  return handleResponse<PolicyDocumentInfo[]>(res);
}

export async function fetchEmployeeProfile(
  employeeId: string
): Promise<EmployeeProfile> {
  const res = await fetch(`${API_BASE}/api/employee/me`, {
    headers: buildHeaders(employeeId, false),
  });
  return handleResponse<EmployeeProfile>(res);
}

export async function fetchLeaveBalance(
  employeeId: string
): Promise<LeaveBalance> {
  const res = await fetch(`${API_BASE}/api/employee/leave-balance`, {
    headers: buildHeaders(employeeId, false),
  });
  return handleResponse<LeaveBalance>(res);
}

export async function fetchLeaveHistory(
  employeeId: string
): Promise<LeaveHistoryItem[]> {
  const res = await fetch(`${API_BASE}/api/employee/leave-history`, {
    headers: buildHeaders(employeeId, false),
  });
  return handleResponse<LeaveHistoryItem[]>(res);
}
