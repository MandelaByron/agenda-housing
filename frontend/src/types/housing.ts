export type KeywordCategory = "Housing" | "Planning" | "Development" | "Policy";
export type MatchType = "Exact" | "Phrase";
export interface KeywordRule {
  id: string;
  term: string;
  category: KeywordCategory;
  matchType: MatchType;
  description: string;
  active: boolean;
}

export type SourceStatus = "Success" | "Partial" | "Failed" | "Pending";
export interface HousingSource {
  id: string;
  city: string;
  name: string;
  url: string;
  active: boolean;
  status: SourceStatus;
  lastRun: string | null;
  itemsFound: number | null;
}

export interface AgendaItem {
  id: string;
  number: string;
  sourceId: string;
  city: string;
  date: string;
  meeting: string;
  section: string;
  title: string;
  text: string;
  documentType: "HTML" | "PDF";
}

export interface ScrapeRun {
  id: string;
  sourceId: string;
  city: string;
  startedAt: string;
  status: Exclude<SourceStatus, "Pending">;
  itemsFound: number | null;
  matches: number | null;
  durationSeconds: number;
  logs: { time: string; message: string; level: "Info" | "Warning" | "Error" }[];
}

export interface HousingDataset {
  items: AgendaItem[];
  keywords: KeywordRule[];
  sources: HousingSource[];
  runs: ScrapeRun[];
}
