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
    // Log details to console for debugging, but do not expose to UI
    const errorBody = await response.text();
    console.error(`API Error (${response.status}):`, errorBody);

    // Return user-friendly messages based on status code
    if (response.status === 401) {
      throw new Error("認証の有効期限が切れました。再ログインしてください。");
    } else if (response.status === 400) {
      throw new Error("入力内容に問題があります。内容を確認してください。");
    } else if (response.status === 429) {
      throw new Error("リクエストが多すぎます。しばらく待ってから再度お試しください。");
    } else {
      throw new Error("サーバーでエラーが発生しました。しばらく待ってから再度お試しください。");
    }
  }

  return response.json();
}
