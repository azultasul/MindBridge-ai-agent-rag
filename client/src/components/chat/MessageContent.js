"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import {
  oneDark,
  oneLight,
} from "react-syntax-highlighter/dist/esm/styles/prism";
import { useAnalysisStore } from "@/stores/analysisStore";

/**
 * 챗봇 메시지 내용을 마크다운으로 렌더링하는 컴포넌트
 *
 * 지원 포맷:
 * - Markdown 링크: [텍스트](URL)
 * - 헤딩: # ## ###
 * - 목록: - * 1.
 * - 코드 블록: ```언어 (syntax highlighting 포함)
 * - 인라인 코드: `code`
 * - 볼드/이탤릭: **bold** *italic*
 * - 테이블 (GFM)
 * - YouTube 타임스탬프 링크: 클릭 시 임베드 영상으로 이동
 */
export default function MessageContent({ content, role = "assistant" }) {
  const metadata = useAnalysisStore((state) => state.metadata);
  const seekTo = useAnalysisStore((state) => state.seekTo);

  // YouTube 타임스탬프 링크인지 확인하고 초 단위 시간 추출
  const extractYouTubeTimestamp = (url) => {
    try {
      const urlObj = new URL(url);
      const hostname = urlObj.hostname;

      // YouTube 도메인 확인
      if (!hostname.includes("youtube.com") && !hostname.includes("youtu.be")) {
        return null;
      }

      // 현재 분석 중인 영상인지 확인
      let videoId = null;
      if (hostname.includes("youtu.be")) {
        videoId = urlObj.pathname.slice(1);
      } else {
        videoId = urlObj.searchParams.get("v");
      }

      // 현재 영상과 다른 영상이면 null 반환 (새 창으로 열림)
      if (metadata?.video_id && videoId !== metadata.video_id) {
        return null;
      }

      // 타임스탬프 추출 (t 파라미터)
      const timeParam = urlObj.searchParams.get("t");
      if (timeParam) {
        // "123s" 또는 "123" 형식 처리
        const seconds = parseInt(timeParam.replace("s", ""), 10);
        if (!isNaN(seconds)) {
          return seconds;
        }
      }

      return null;
    } catch {
      return null;
    }
  };

  // 링크 클릭 핸들러
  const handleLinkClick = (e, href) => {
    const timestamp = extractYouTubeTimestamp(href);
    console.log("[MessageContent] link click", {
      href,
      timestamp,
      videoId: metadata?.video_id,
    });
    if (timestamp !== null) {
      e.preventDefault();
      seekTo(timestamp);
    }
    // timestamp가 null이면 기본 동작 (새 창으로 열림)
  };

  if (!content) return null;

  const textColorClass = role === "user"
    ? "text-white prose-p:text-white prose-li:text-white prose-strong:text-white prose-headings:text-white"
    : "text-slate-200 prose-p:text-slate-200 prose-li:text-slate-200 prose-strong:text-white prose-headings:text-white";

  return (
    <div className={`text-sm prose max-w-none ${textColorClass}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          // 링크 스타일 (YouTube 타임스탬프 링크는 임베드 영상으로 이동)
          a: ({ node, children, href, ...props }) => (
            <a
              {...props}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => handleLinkClick(e, href)}
              className={
                role === "user"
                  ? "text-white underline hover:text-gray-200 font-semibold"
                  : "text-blue-600 underline hover:text-blue-800"
              }
            >
              {children}
            </a>
          ),
          // 코드 블록 스타일 (syntax highlighting 포함)
          code: ({ node, inline, className, children, ...props }) => {
            // 인라인 코드
            if (inline) {
              return (
                <code
                  className={
                    role === "user"
                      ? "bg-blue-700 text-white px-1.5 py-0.5 rounded text-xs font-mono"
                      : "bg-slate-200 text-slate-800 px-1.5 py-0.5 rounded text-xs font-mono"
                  }
                  {...props}
                >
                  {children}
                </code>
              );
            }

            // 코드 블록 (```로 감싼 부분)
            const match = /language-(\w+)/.exec(className || "");
            const language = match ? match[1] : "text";

            return (
              <SyntaxHighlighter
                style={role === "user" ? oneDark : oneLight}
                language={language}
                PreTag="div"
                customStyle={{
                  margin: "0.5rem 0",
                  borderRadius: "0.375rem",
                  fontSize: "0.75rem",
                }}
                {...props}
              >
                {String(children).replace(/\n$/, "")}
              </SyntaxHighlighter>
            );
          },
          // 목록 스타일
          ul: ({ node, children, ...props }) => (
            <ul className={`list-disc ml-4 my-2 space-y-1 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </ul>
          ),
          ol: ({ node, children, ...props }) => (
            <ol className={`list-decimal ml-4 my-2 space-y-1 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </ol>
          ),
          li: ({ node, children, ...props }) => (
            <li className={`text-sm ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </li>
          ),
          // 헤딩 스타일
          h1: ({ node, children, ...props }) => (
            <h1 className={`text-lg font-bold mb-2 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </h1>
          ),
          h2: ({ node, children, ...props }) => (
            <h2 className={`text-base font-bold mt-3 mb-2 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </h2>
          ),
          h3: ({ node, children, ...props }) => (
            <h3 className={`text-sm font-bold mt-2 mb-1 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </h3>
          ),
          // 단락 스타일
          p: ({ node, children, ...props }) => (
            <p className={`mb-2 last:mb-0 ${role === "user" ? "text-white" : "text-slate-200"}`} {...props}>
              {children}
            </p>
          ),
          // 인용구 스타일
          blockquote: ({ node, children, ...props }) => (
            <blockquote
              className={`border-l-4 ${
                role === "user" ? "border-blue-300" : "border-slate-300"
              } pl-4 my-2 italic`}
              {...props}
            >
              {children}
            </blockquote>
          ),
          // 테이블 스타일
          table: ({ node, children, ...props }) => (
            <div className="overflow-x-auto my-2">
              <table
                className="min-w-full divide-y divide-slate-200 text-xs"
                {...props}
              >
                {children}
              </table>
            </div>
          ),
          thead: ({ node, children, ...props }) => (
            <thead className="bg-slate-100" {...props}>
              {children}
            </thead>
          ),
          tbody: ({ node, children, ...props }) => (
            <tbody className="divide-y divide-slate-200" {...props}>
              {children}
            </tbody>
          ),
          tr: ({ node, children, ...props }) => <tr {...props}>{children}</tr>,
          th: ({ node, children, ...props }) => (
            <th
              className="px-3 py-2 text-left font-semibold text-slate-900"
              {...props}
            >
              {children}
            </th>
          ),
          td: ({ node, children, ...props }) => (
            <td className="px-3 py-2" {...props}>
              {children}
            </td>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
