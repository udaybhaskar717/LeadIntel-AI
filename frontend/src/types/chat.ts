export type QualificationStatus = "pending" | "qualified" | "unqualified";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
}

export interface ChatRequest {
  conversation_id?: string;
  message: string;
}

export interface LeadInformation {
  requirement: string | null;
  budget: string | null;
  currency: string | null;
  location: string | null;
  timeline_days: number | null;
}

export interface ChatResponse {
  conversation_id: string;
  message: string;
  qualification_status: QualificationStatus;
  lead_information: LeadInformation;
  missing_fields: string[];
  qualification_reasons: string[];
}
