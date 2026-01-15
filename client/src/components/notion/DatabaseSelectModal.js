"use client";

import { useState, useEffect } from "react";
import { createPortal } from "react-dom";
import { useNotionStore } from "@/stores/notionStore";
import {
  fetchNotionDatabases,
  fetchNotionDatabaseSchema,
  createNotionPage,
} from "@/lib/notionApi";

// 지원하는 속성 타입 (입력 가능한 것들만)
const SUPPORTED_TYPES = [
  "title",
  "rich_text",
  "number",
  "select",
  "multi_select",
  "status",
  "date",
  "checkbox",
  "url",
  "email",
  "phone_number",
];

export default function DatabaseSelectModal({
  isOpen,
  onClose,
  title,
  markdownContent,
  onSuccess,
}) {
  // 개별 selector 사용 (객체 반환 대신)
  const accessToken = useNotionStore((state) => state.accessToken);
  const databases = useNotionStore((state) => state.databases);
  const setDatabases = useNotionStore((state) => state.setDatabases);
  const selectedDatabaseId = useNotionStore((state) => state.selectedDatabaseId);
  const selectDatabase = useNotionStore((state) => state.selectDatabase);

  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState(null);

  // 스키마 관련 상태
  const [schema, setSchema] = useState([]);
  const [isLoadingSchema, setIsLoadingSchema] = useState(false);
  const [propertyValues, setPropertyValues] = useState({});

  // 모달 열릴 때 데이터베이스 목록 가져오기 + 선택 초기화
  useEffect(() => {
    if (isOpen) {
      // 선택 상태 초기화
      selectDatabase(null);
      setSchema([]);
      setPropertyValues({});

      if (accessToken && databases.length === 0) {
        loadDatabases();
      }
    }
  }, [isOpen]);

  // 데이터베이스 선택 시 스키마 가져오기
  useEffect(() => {
    if (selectedDatabaseId && accessToken) {
      loadSchema(selectedDatabaseId);
    } else {
      setSchema([]);
      setPropertyValues({});
    }
  }, [selectedDatabaseId, accessToken]);

  const loadDatabases = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const dbs = await fetchNotionDatabases(accessToken);
      setDatabases(dbs);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const loadSchema = async (databaseId) => {
    setIsLoadingSchema(true);
    setError(null);

    try {
      const properties = await fetchNotionDatabaseSchema(accessToken, databaseId);
      // 지원하는 타입만 필터링하고 title은 제외 (title은 기본 제목으로 사용)
      const filteredProps = properties.filter(
        (prop) => SUPPORTED_TYPES.includes(prop.type) && prop.type !== "title"
      );
      setSchema(filteredProps);

      // 기본값 설정
      const defaultValues = {};
      filteredProps.forEach((prop) => {
        if (prop.type === "checkbox") {
          defaultValues[prop.name] = false;
        } else if (prop.type === "multi_select") {
          defaultValues[prop.name] = [];
        } else {
          defaultValues[prop.name] = "";
        }
      });
      setPropertyValues(defaultValues);
    } catch (err) {
      setError(err.message);
      setSchema([]);
    } finally {
      setIsLoadingSchema(false);
    }
  };

  const handlePropertyChange = (propName, value) => {
    setPropertyValues((prev) => ({
      ...prev,
      [propName]: value,
    }));
  };

  const handleMultiSelectToggle = (propName, optionName) => {
    setPropertyValues((prev) => {
      const current = prev[propName] || [];
      if (current.includes(optionName)) {
        return { ...prev, [propName]: current.filter((v) => v !== optionName) };
      } else {
        return { ...prev, [propName]: [...current, optionName] };
      }
    });
  };

  const handleSave = async () => {
    if (!selectedDatabaseId) {
      setError("데이터베이스를 선택해주세요.");
      return;
    }

    setIsSaving(true);
    setError(null);

    try {
      // 속성 값을 API 형식으로 변환
      const properties = {};
      schema.forEach((prop) => {
        const value = propertyValues[prop.name];
        if (value !== "" && value !== null && value !== undefined) {
          if (prop.type === "multi_select" && Array.isArray(value) && value.length === 0) {
            return; // 빈 배열은 스킵
          }
          properties[prop.name] = {
            type: prop.type,
            value: value,
          };
        }
      });

      const result = await createNotionPage(
        accessToken,
        selectedDatabaseId,
        title,
        markdownContent,
        Object.keys(properties).length > 0 ? properties : null
      );

      onSuccess?.(result);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSaving(false);
    }
  };

  const renderPropertyInput = (prop) => {
    const value = propertyValues[prop.name];
    const inputClass = "w-full rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/50";

    switch (prop.type) {
      case "rich_text":
      case "url":
      case "email":
      case "phone_number":
        return (
          <input
            type={prop.type === "email" ? "email" : prop.type === "url" ? "url" : "text"}
            value={value || ""}
            onChange={(e) => handlePropertyChange(prop.name, e.target.value)}
            className={inputClass}
            placeholder={`${prop.name} 입력...`}
          />
        );

      case "number":
        return (
          <input
            type="number"
            value={value || ""}
            onChange={(e) => handlePropertyChange(prop.name, e.target.value)}
            className={inputClass}
            placeholder="0"
          />
        );

      case "date":
        return (
          <input
            type="date"
            value={value || ""}
            onChange={(e) => handlePropertyChange(prop.name, e.target.value)}
            className={inputClass}
          />
        );

      case "checkbox":
        return (
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={value || false}
              onChange={(e) => handlePropertyChange(prop.name, e.target.checked)}
              className="h-4 w-4 rounded border-white/20 bg-white/10 text-violet-500 focus:ring-violet-500 focus:ring-offset-0"
            />
            <span className="text-sm text-slate-300">체크</span>
          </label>
        );

      case "select":
      case "status":
        return (
          <select
            value={value || ""}
            onChange={(e) => handlePropertyChange(prop.name, e.target.value)}
            className={inputClass}
          >
            <option value="" className="bg-slate-900 text-slate-400">선택...</option>
            {prop.options?.map((opt) => (
              <option key={opt.name} value={opt.name} className="bg-slate-900 text-white">
                {opt.name}
              </option>
            ))}
          </select>
        );

      case "multi_select":
        return (
          <div className="flex flex-wrap gap-2">
            {prop.options?.map((opt) => {
              const isSelected = (value || []).includes(opt.name);
              return (
                <button
                  key={opt.name}
                  type="button"
                  onClick={() => handleMultiSelectToggle(prop.name, opt.name)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                    isSelected
                      ? "bg-gradient-to-r from-blue-500/30 to-violet-600/30 text-white ring-1 ring-violet-500/50"
                      : "bg-white/10 text-slate-300 hover:bg-white/20"
                  }`}
                >
                  {opt.name}
                </button>
              );
            })}
            {(!prop.options || prop.options.length === 0) && (
              <span className="text-xs text-slate-500">옵션 없음</span>
            )}
          </div>
        );

      default:
        return null;
    }
  };

  if (!isOpen) return null;

  // 서버사이드 렌더링 체크
  if (typeof document === "undefined") return null;

  const modalContent = (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/70 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="mx-4 w-full max-w-lg max-h-[80vh] overflow-hidden rounded-2xl border border-white/10 bg-black/95 shadow-2xl flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* 헤더 */}
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-4">
          <h2 className="text-lg font-semibold text-white">Notion에 저장</h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* 본문 - 스크롤 가능 */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {/* 에러 메시지 */}
          {error && (
            <div className="mb-4 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
              {error}
            </div>
          )}

          {/* 로딩 */}
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-white/20 border-t-violet-500" />
              <span className="ml-2 text-sm text-slate-400">데이터베이스 로딩 중...</span>
            </div>
          ) : (
            <>
              {/* 데이터베이스 선택 */}
              <div className="mb-4">
                <label className="mb-2 block text-sm font-medium text-slate-300">
                  저장할 데이터베이스
                </label>
                {databases.length === 0 ? (
                  <p className="text-sm text-slate-400">
                    접근 가능한 데이터베이스가 없습니다.
                    <br />
                    Notion에서 Integration 권한을 확인해주세요.
                  </p>
                ) : (
                  <select
                    value={selectedDatabaseId || ""}
                    onChange={(e) => selectDatabase(e.target.value)}
                    className="w-full rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-sm text-white focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/50"
                  >
                    <option value="" className="bg-slate-900 text-slate-400">데이터베이스 선택...</option>
                    {databases.map((db) => (
                      <option key={db.id} value={db.id} className="bg-slate-900 text-white">
                        {db.title || "무제"}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {/* 페이지 제목 */}
              <div className="mb-4">
                <label className="mb-1 block text-sm font-medium text-slate-300">
                  페이지 제목
                </label>
                <div className="rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-300">
                  {title}
                </div>
              </div>

              {/* 스키마 기반 속성 입력 */}
              {selectedDatabaseId && (
                <>
                  {isLoadingSchema ? (
                    <div className="flex items-center py-4">
                      <div className="h-4 w-4 animate-spin rounded-full border-2 border-white/20 border-t-violet-500" />
                      <span className="ml-2 text-sm text-slate-400">속성 로딩 중...</span>
                    </div>
                  ) : schema.length > 0 ? (
                    <div className="space-y-4">
                      <div className="border-t border-white/10 pt-4">
                        <h3 className="mb-3 text-sm font-medium text-slate-300">
                          속성 설정 (선택사항)
                        </h3>
                        {schema.map((prop) => (
                          <div key={prop.id} className="mb-3">
                            <label className="mb-1 block text-xs font-medium text-slate-400">
                              {prop.name}
                              <span className="ml-1 text-slate-500">({prop.type})</span>
                            </label>
                            {renderPropertyInput(prop)}
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </>
              )}
            </>
          )}
        </div>

        {/* 푸터 */}
        <div className="flex justify-end gap-3 border-t border-white/10 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-xl border border-white/20 bg-white/5 px-4 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
          >
            취소
          </button>
          <button
            onClick={handleSave}
            disabled={isSaving || !selectedDatabaseId}
            className="rounded-xl bg-gradient-to-r from-blue-500 to-violet-600 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-violet-500/20 transition-all hover:shadow-xl hover:shadow-violet-500/30 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSaving ? "저장 중..." : "저장"}
          </button>
        </div>
      </div>
    </div>
  );

  return createPortal(modalContent, document.body);
}
