/**
 * API Client for the AI Cost Advisor Agent
 *
 * Handles communication with the backend API Gateway,
 * including authentication token management.
 */

import { fetchAuthSession } from "aws-amplify/auth";
import { API_ENDPOINT } from "./amplify-config";

export interface ChatRequest {
  message: string;
  sessionId?: string;
}

export interface ChatResponse {
  message: string;
  sessionId: string;
  error?: string;
}

/**
 * Send a chat message to the AI agent via API Gateway.
 */
export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
  // Get the current auth session token
  const session = await fetchAuthSession();
  const token = session.tokens?.idToken?.toString();

  if (!token) {
    throw new Error("認証されていません。ログインしてください。");
  }

  const response = await fetch(`${API_ENDPOINT}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      message: request.message,
      sessionId: request.sessionId,
    }),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    throw new Error(
      `API Error (${response.status}): ${errorBody}`
    );
  }

  return response.json();
}
