import type { ChatRequest, ChatResponse, LeadInformation } from "../types/chat";

export class ChatApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ChatApiError";
    this.status = status;
  }
}

function isLeadInformation(value: unknown): value is LeadInformation {
  return (
    typeof value === "object" &&
    value !== null &&
    "requirement" in value &&
    (value.requirement === null || typeof value.requirement === "string") &&
    "budget" in value &&
    (value.budget === null || typeof value.budget === "string") &&
    "currency" in value &&
    (value.currency === null || typeof value.currency === "string") &&
    "location" in value &&
    (value.location === null || typeof value.location === "string") &&
    "timeline_days" in value &&
    (value.timeline_days === null ||
      (typeof value.timeline_days === "number" &&
        Number.isSafeInteger(value.timeline_days) &&
        value.timeline_days >= 0))
  );
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function isChatResponse(value: unknown): value is ChatResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "conversation_id" in value &&
    typeof value.conversation_id === "string" &&
    value.conversation_id.trim().length > 0 &&
    "message" in value &&
    typeof value.message === "string" &&
    value.message.trim().length > 0 &&
    "qualification_status" in value &&
    (value.qualification_status === "pending" ||
      value.qualification_status === "qualified" ||
      value.qualification_status === "unqualified") &&
    "lead_information" in value &&
    isLeadInformation(value.lead_information) &&
    "missing_fields" in value &&
    isStringArray(value.missing_fields) &&
    "qualification_reasons" in value &&
    isStringArray(value.qualification_reasons)
  );
}

export async function sendChatMessage(request: ChatRequest): Promise<ChatResponse> {
  let response: Response;
  try {
    response = await fetch("/api/v1/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Unable to reach the AI agent. Check the backend connection.");
    }
    throw error;
  }

  if (!response.ok) {
    switch (response.status) {
      case 404:
        throw new ChatApiError(
          "Conversation expired. Please start a new conversation.",
          response.status,
        );
      case 422:
        throw new ChatApiError("Invalid message. Please check your input.", response.status);
      case 502:
        throw new ChatApiError(
          "The AI agent could not process your message.",
          response.status,
        );
      default:
        throw new ChatApiError(
          "Something went wrong while processing your message.",
          response.status,
        );
    }
  }

  let data: unknown;
  try {
    data = await response.json();
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new ChatApiError("The AI agent returned an invalid response.", response.status);
    }
    throw error;
  }
  if (!isChatResponse(data)) {
    throw new ChatApiError("The AI agent returned an invalid response.", response.status);
  }
  return data;
}