"use client";

import { useState, useEffect } from "react";
import { useNotionStore } from "@/stores/notionStore";
import { useNotionPages } from "@/hooks/useNotionPages";
import { fetchPagesContent } from "@/lib/notionApi";

export default function NotionPageSelector({ onComplete }) {
  const [step, setStep] = useState("choice");  // 'choice' | 'loading-all' | 'search-mode' | 'searching' | 'listing'
  const [searchMode, setSearchMode] = useState(null);  // 'title' | 'content'
  const [searchQuery, setSearchQuery] = useState("");
  const [isFetchingContent, setIsFetchingContent] = useState(false);

  const { pages, isLoading, search, searchByContent, refetch } =
    useNotionPages();
  const { selectedPages, togglePageSelection, accessToken, updatePagesContent } =
    useNotionStore();

  // Step 2a: 로딩이 완료되면 자동으로 listing으로 이동
  useEffect(() => {
    if (step === "loading-all" && !isLoading && pages.length > 0) {
      setStep("listing");
    }
  }, [step, isLoading, pages.length]);

  // 완료 버튼 핸들러 - 선택된 페이지의 content 가져오기
  const handleComplete = async () => {
    if (selectedPages.length === 0) {
      onComplete();
      return;
    }

    setIsFetchingContent(true);
    try {
      const pageIds = selectedPages.map((page) => page.id);
      const result = await fetchPagesContent(accessToken, pageIds);

      if (result.success && result.pages.length > 0) {
        updatePagesContent(result.pages);
      }

      onComplete();
    } catch (error) {
      console.error("Failed to fetch pages content:", error);
      // 에러가 발생해도 onComplete 호출 (메타데이터만 있는 상태로 진행)
      onComplete();
    } finally {
      setIsFetchingContent(false);
    }
  };

  // Step 1: 선택 화면
  if (step === "choice") {
    return (
      <div className="mx-auto max-w-md space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            어떻게 페이지를 찾으시겠어요?
          </h2>
          <p className="mt-2 text-slate-600">
            Notion 페이지를 선택하는 방법을 선택하세요
          </p>
        </div>

        <div className="space-y-3">
          <button
            onClick={() => {
              setStep("loading-all");
              refetch();  // 전체 페이지 로드
            }}
            className="w-full rounded-lg border border-slate-300 bg-white p-4 text-left hover:border-blue-500 hover:bg-blue-50"
          >
            <h3 className="font-semibold text-slate-900">
              전체 페이지 불러오기
            </h3>
            <p className="mt-1 text-sm text-slate-600">
              모든 페이지를 한번에 가져옵니다
            </p>
          </button>

          <button
            onClick={() => setStep("search-mode")}
            className="w-full rounded-lg border border-slate-300 bg-white p-4 text-left hover:border-blue-500 hover:bg-blue-50"
          >
            <h3 className="font-semibold text-slate-900">검색으로 찾기</h3>
            <p className="mt-1 text-sm text-slate-600">
              제목 또는 내용으로 검색합니다
            </p>
          </button>
        </div>

        <button
          onClick={onComplete}
          className="w-full rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          선택하지 않고 나가기
        </button>
      </div>
    );
  }

  // Step 2a: 전체 로딩
  if (step === "loading-all") {
    return (
      <div className="flex min-h-[300px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
          <p className="mt-4 text-slate-600">페이지를 불러오는 중...</p>
        </div>
      </div>
    );
  }

  // Step 2b: 검색 방법 선택
  if (step === "search-mode") {
    return (
      <div className="mx-auto max-w-md space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            검색 방법을 선택하세요
          </h2>
          <p className="mt-2 text-slate-600">
            페이지를 찾을 검색 방법을 선택하세요
          </p>
        </div>

        <div className="space-y-3">
          <button
            onClick={() => {
              setSearchMode("title");
              setStep("searching");
            }}
            className="w-full rounded-lg border border-slate-300 bg-white p-4 text-left hover:border-blue-500 hover:bg-blue-50"
          >
            <h3 className="font-semibold text-slate-900">제목으로 검색</h3>
            <p className="mt-1 text-sm text-slate-600">
              페이지 제목에서 검색합니다
            </p>
          </button>

          <button
            onClick={() => {
              setSearchMode("content");
              setStep("searching");
            }}
            className="w-full rounded-lg border border-slate-300 bg-white p-4 text-left hover:border-blue-500 hover:bg-blue-50"
          >
            <h3 className="font-semibold text-slate-900">내용으로 검색</h3>
            <p className="mt-1 text-sm text-slate-600">
              페이지 내용에서 검색합니다
            </p>
          </button>
        </div>

        <button
          onClick={() => {
            setSearchMode(null);
            setSearchQuery("");
            setStep("choice");
          }}
          className="text-sm text-slate-500 hover:text-slate-700"
        >
          ← 뒤로가기
        </button>
      </div>
    );
  }

  // Step 3b: 검색 입력 & 결과
  if (step === "searching") {
    const handleSearch = (e) => {
      e.preventDefault();
      if (!searchQuery.trim()) return;

      if (searchMode === "title") {
        search(searchQuery);
      } else {
        searchByContent(searchQuery);
      }
    };

    return (
      <div className="mx-auto max-w-2xl space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            {searchMode === "title" ? "제목으로 검색" : "내용으로 검색"}
          </h2>
        </div>

        {/* 검색 입력 폼 */}
        <form onSubmit={handleSearch} className="flex gap-2">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={
              searchMode === "title"
                ? "페이지 제목 검색..."
                : "내용 검색..."
            }
            className="flex-1 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={isLoading || !searchQuery.trim()}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            검색
          </button>
          <button
            type="button"
            onClick={() => {
              setSearchQuery("");
              setStep("search-mode");
            }}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            ← 뒤로
          </button>
        </form>

        {/* 검색 결과 표시 */}
        <PageList pages={pages} isLoading={isLoading} />

        {/* 완료 버튼 */}
        <div className="flex justify-end">
          <button
            onClick={handleComplete}
            disabled={isFetchingContent}
            className="rounded-lg bg-blue-600 px-6 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {isFetchingContent
              ? "내용 불러오는 중..."
              : `완료 (${selectedPages.length}개 선택)`}
          </button>
        </div>

        <button
          onClick={onComplete}
          className="text-sm text-slate-500 hover:text-slate-700"
        >
          선택하지 않고 나가기
        </button>
      </div>
    );
  }

  // Step 3a: 페이지 목록 (전체 불러오기 결과)
  if (step === "listing") {
    return (
      <div className="mx-auto max-w-2xl space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            페이지를 선택하세요
          </h2>
          <p className="mt-2 text-slate-600">
            연결할 Notion 페이지를 선택하세요
          </p>
        </div>

        <PageList pages={pages} isLoading={isLoading} />

        <div className="flex justify-between">
          <button
            onClick={() => setStep("choice")}
            className="text-sm text-slate-500 hover:text-slate-700"
          >
            ← 뒤로가기
          </button>
          <button
            onClick={handleComplete}
            disabled={isFetchingContent}
            className="rounded-lg bg-blue-600 px-6 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {isFetchingContent
              ? "내용 불러오는 중..."
              : `완료 (${selectedPages.length}개 선택)`}
          </button>
        </div>

        <button
          onClick={onComplete}
          className="text-sm text-slate-500 hover:text-slate-700"
        >
          선택하지 않고 나가기
        </button>
      </div>
    );
  }

  return null;
}

// 페이지 목록 컴포넌트 (재사용)
function PageList({ pages, isLoading }) {
  const { selectedPages, togglePageSelection } = useNotionStore();

  if (isLoading) {
    return (
      <div className="flex min-h-[200px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
          <p className="mt-4 text-slate-600">검색 중...</p>
        </div>
      </div>
    );
  }

  if (pages.length === 0) {
    return (
      <div className="flex min-h-[200px] items-center justify-center">
        <p className="text-slate-500">페이지를 찾을 수 없습니다.</p>
      </div>
    );
  }

  return (
    <div className="max-h-96 space-y-2 overflow-y-auto">
      {pages.map((page) => {
        const isSelected = selectedPages.some((p) => p.id === page.id);
        return (
          <button
            key={page.id}
            onClick={() => togglePageSelection(page)}
            className={`w-full rounded-lg border p-4 text-left transition-colors ${
              isSelected
                ? "border-blue-500 bg-blue-50"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <h3 className="font-medium text-slate-900">{page.title}</h3>
                <p className="mt-1 text-sm text-slate-500">
                  {page.content_length} characters
                </p>
              </div>
              <div
                className={`flex h-5 w-5 items-center justify-center rounded border-2 ${
                  isSelected
                    ? "border-blue-500 bg-blue-500"
                    : "border-slate-300"
                }`}
              >
                {isSelected && (
                  <svg
                    className="h-3 w-3 text-white"
                    fill="none"
                    strokeWidth="2"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M5 13l4 4L19 7"
                    />
                  </svg>
                )}
              </div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
