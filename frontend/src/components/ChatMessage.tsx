"use client";

import ReactMarkdown, { type Components } from "react-markdown";
import type { AnchorHTMLAttributes, ImgHTMLAttributes } from "react";

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

interface ChatMessageProps {
  message: Message;
}

/**
 * Sanitized Markdown components to prevent XSS.
 * - Links: only allow http/https, open in new tab with noopener noreferrer
 * - Images: only allow http/https sources
 * - Scripts/iframes: blocked by ReactMarkdown by default (no rehype-raw)
 */
const SAFE_URL_PATTERN = /^https?:\/\//i;

const safeComponents: Components = {
  a: ({ href, children, ...props }: AnchorHTMLAttributes<HTMLAnchorElement>) => {
    // Block javascript:, data:, vbscript: and other dangerous URI schemes
    if (href && !SAFE_URL_PATTERN.test(href)) {
      return <span>{children}</span>;
    }
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        {...props}
      >
        {children}
      </a>
    );
  },
  img: ({ src, alt, ...props }: ImgHTMLAttributes<HTMLImageElement>) => {
    if (src && !SAFE_URL_PATTERN.test(src)) {
      return <span>[image blocked]</span>;
    }
    return <img src={src} alt={alt || ""} loading="lazy" {...props} />;
  },
};

export default function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex w-full mb-4 ${isUser ? "justify-end" : "justify-start"}`}
    >
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-3 ${
          isUser
            ? "bg-blue-600 text-white rounded-br-md"
            : "bg-gray-100 text-gray-900 rounded-bl-md"
        }`}
      >
        {/* Avatar */}
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-semibold opacity-70">
            {isUser ? "You" : "AWS Cost Advisor"}
          </span>
        </div>

        {/* Message Content */}
        <div className={`prose prose-sm max-w-none ${isUser ? "prose-invert" : ""}`}>
          {isUser ? (
            <p className="m-0 whitespace-pre-wrap">{message.content}</p>
          ) : (
            <ReactMarkdown
              components={safeComponents}
              allowedElements={[
                "p", "br", "strong", "em", "del",
                "h1", "h2", "h3", "h4", "h5", "h6",
                "ul", "ol", "li",
                "blockquote", "pre", "code",
                "table", "thead", "tbody", "tr", "th", "td",
                "a", "img", "hr",
              ]}
            >
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {/* Timestamp */}
        <div className={`text-[10px] mt-1 ${isUser ? "text-blue-200" : "text-gray-400"}`}>
          {message.timestamp.toLocaleTimeString("ja-JP", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </div>
      </div>
    </div>
  );
}
