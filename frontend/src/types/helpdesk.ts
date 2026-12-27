export type ResponseCategory =
  | "policy_rag"
  | "employee_db"
  | "mixed"
  | "security_refusal"
  | "insufficient_info"
  | "auth_required"
  | "out_of_domain"
  | "error";

export interface SourceCitation {
  document: string;
  section?: string | null;
  page?: number | null;
  category?: string | null;
  relevance_score?: number | null;
}

export interface ChatResponse {
  answer: string;
  category: ResponseCategory;
  route_used: string;
  citations: SourceCitation[];
  mcp_tools_used: string[];
  pii_redacted: boolean;
  blocked: boolean;
}

export interface VoiceTranscribeResponse {
  transcript: string;
  chat_response: ChatResponse;
}

export interface PolicyDocumentInfo {
  filename: string;
  category: string;
  title: string;
  path: string;
}

export interface EmployeeProfile {
  employee_id: string;
  full_name: string;
  department: string;
  designation: string;
  joining_date: string;
}

export interface LeaveBalance {
  employee_id: string;
  casual_leave_balance: number;
  sick_leave_balance: number;
  earned_leave_balance: number;
  updated_at: string;
}

export interface LeaveHistoryItem {
  leave_type: string;
  start_date: string;
  end_date: string;
  status: string;
  days_taken: number;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  isVoice?: boolean;
  autoPlay?: boolean;
  response?: ChatResponse;
}

export type NavSection =
  | "assistant"
  | "dashboard"
  | "hr_policies"
  | "it_support"
  | "help";
