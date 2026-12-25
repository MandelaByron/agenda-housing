"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import type { HousingDataset, HousingSource, KeywordRule } from "@/types/housing";
import { createMockDataset } from "@/lib/housing/mock-data";

type HousingContext = {
  data: HousingDataset;
  saveKeyword: (rule: KeywordRule) => void;
  deleteKeyword: (id: string) => void;
  saveSource: (source: HousingSource) => void;
  deleteSource: (id: string) => void;
  reset: () => void;
};

const WorkspaceContext = createContext<HousingContext | null>(null);

/** UI-only repository: replace these methods with the agreed backend adapter later. */
export function HousingWorkspace({ children }: { children: ReactNode }) {
  const [data, setData] = useState(createMockDataset);
  function saveKeyword(rule: KeywordRule) {
    setData((previous) => ({
      ...previous,
      keywords: previous.keywords.some((item) => item.id === rule.id)
        ? previous.keywords.map((item) => (item.id === rule.id ? { ...rule } : item))
        : [...previous.keywords, { ...rule }],
    }));
  }
  function saveSource(source: HousingSource) {
    setData((previous) => ({
      ...previous,
      sources: previous.sources.some((item) => item.id === source.id)
        ? previous.sources.map((item) => (item.id === source.id ? { ...source } : item))
        : [...previous.sources, { ...source }],
    }));
  }
  return (
    <WorkspaceContext.Provider
      value={{
        data,
        saveKeyword,
        saveSource,
        deleteKeyword: (id) =>
          setData((previous) => ({
            ...previous,
            keywords: previous.keywords.filter((rule) => rule.id !== id),
          })),
        deleteSource: (id) =>
          setData((previous) => ({
            ...previous,
            sources: previous.sources.filter((source) => source.id !== id),
          })),
        reset: () => setData(createMockDataset()),
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useHousing() {
  const context = useContext(WorkspaceContext);
  if (!context) throw new Error("Housing workspace is required.");
  return context;
}
