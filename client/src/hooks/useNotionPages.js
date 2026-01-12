"use client";

import { useCallback } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNotionStore } from "@/stores/notionStore";
import {
  searchNotionPagesMetadata,
  searchNotionContent,
} from "@/lib/notionApi";

export function useNotionPages() {
  // 개별 selector 사용 (객체 반환 대신)
  const accessToken = useNotionStore((state) => state.accessToken);
  const availablePages = useNotionStore((state) => state.availablePages);
  const setAvailablePages = useNotionStore((state) => state.setAvailablePages);
  const setLoadingPages = useNotionStore((state) => state.setLoadingPages);
  const setError = useNotionStore((state) => state.setError);

  // 페이지 목록 가져오기 (자동 실행 - 메타데이터만)
  const { isLoading, refetch } = useQuery({
    queryKey: ["notion-pages", accessToken],
    queryFn: () => searchNotionPagesMetadata(accessToken),
    enabled: !!accessToken,
    onSuccess: (data) => {
      setAvailablePages(data?.pages || []);  // ✅ 배열만 저장
    },
    onError: (error) => {
      setError(error.message);
    },
  });

  // 페이지 검색 (수동 실행 - 제목, 메타데이터만)
  const searchMutation = useMutation({
    mutationFn: (query) => searchNotionPagesMetadata(accessToken, query),
    onSuccess: (data) => {
      setAvailablePages(data?.pages || []);  // ✅ 배열만 저장
      setLoadingPages(false);
    },
    onError: (error) => {
      setError(error.message);
      setLoadingPages(false);
    },
  });

  // 페이지 내용 검색 (수동 실행 - 내용)
  const searchContentMutation = useMutation({
    mutationFn: (keyword) => searchNotionContent(accessToken, keyword),
    onSuccess: (data) => {
      setAvailablePages(data?.results || []);  // ✅ results 배열 저장
      setLoadingPages(false);
    },
    onError: (error) => {
      setError(error.message);
      setLoadingPages(false);
    },
  });

  const search = useCallback(
    (query) => {
      setLoadingPages(true);
      searchMutation.mutate(query);
    },
    [searchMutation, setLoadingPages]
  );

  const searchByContent = useCallback(
    (keyword) => {
      setLoadingPages(true);
      searchContentMutation.mutate(keyword);
    },
    [searchContentMutation, setLoadingPages]
  );

  return {
    pages: availablePages,  // store 기반
    isLoading: isLoading || searchMutation.isPending || searchContentMutation.isPending,
    search,  // 제목 검색
    searchByContent,  // 내용 검색
    refetch,
  };
}




