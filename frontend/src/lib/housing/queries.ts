import type { AgendaItem, KeywordRule, ScrapeRun } from "@/types/housing";
import { DEMO_NOW } from "./mock-data";

export const DAYS_OPTIONS = [7, 30, 90] as const;
export type Period = (typeof DAYS_OPTIONS)[number];

export function inPeriod(date: string, days: Period) {
  const time = new Date(date).getTime();
  const end = new Date(DEMO_NOW).getTime();
  return time >= end - days * 86_400_000 && time < end;
}
export function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(value));
}
export function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "America/Los_Angeles",
  }).format(new Date(value));
}
export function formatDuration(seconds: number) {
  return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}
export function keywordPattern(rule: KeywordRule) {
  const escaped = rule.term.trim().replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return rule.matchType === "Exact" ? `\\b${escaped}\\b` : escaped.replace(/\s+/g, "\\s+");
}
export function getMatches(item: AgendaItem, rules: KeywordRule[]) {
  const text = `${item.title} ${item.text}`;
  return rules.filter(
    (rule) => rule.active && rule.term.trim() && new RegExp(keywordPattern(rule), "i").test(text),
  );
}
export function getHighlights(text: string, rules: KeywordRule[]) {
  const patterns = rules
    .filter((rule) => rule.active && rule.term.trim())
    .sort((a, b) => b.term.length - a.term.length)
    .map(keywordPattern);
  if (!patterns.length) return [{ text, match: false }];
  const re = new RegExp(`(${patterns.join("|")})`, "gi");
  return text
    .split(re)
    .filter(Boolean)
    .map((part) => ({
      text: part,
      match: new RegExp(`^(?:${patterns.join("|")})$`, "i").test(part),
    }));
}
export function countMeetings(items: AgendaItem[]) {
  return new Set(items.map((item) => `${item.city}|${item.date}|${item.meeting}`)).size;
}
export function chartSeries(items: AgendaItem[], rules: KeywordRule[], days: Period) {
  const end = new Date(DEMO_NOW).getTime(),
    count = days === 7 ? 7 : days === 30 ? 6 : 9;
  const start = end - days * 86_400_000;
  return Array.from({ length: count }, (_, index) => {
    const min = start + Math.floor((index * days) / count) * 86_400_000;
    const max = start + Math.floor(((index + 1) * days) / count) * 86_400_000;
    const bucket = items.filter((item) => {
      const timestamp = new Date(item.date).getTime();
      return timestamp >= min && timestamp < max;
    });
    return {
      label: new Intl.DateTimeFormat("en-US", {
        month: "short",
        day: "numeric",
        timeZone: "UTC",
      }).format(new Date(min)),
      total: bucket.length,
      matches: bucket.filter((item) => getMatches(item, rules).length).length,
    };
  });
}
export function countsByCity(items: AgendaItem[], rules: KeywordRule[]) {
  const counts = new Map<string, number>();
  items.forEach((item) => {
    if (getMatches(item, rules).length) counts.set(item.city, (counts.get(item.city) ?? 0) + 1);
  });
  return [...counts]
    .map(([city, count]) => ({ city, count }))
    .sort((a, b) => b.count - a.count || a.city.localeCompare(b.city));
}
export function runSuccessRate(runs: ScrapeRun[]) {
  if (!runs.length) return null;
  return Math.round((100 * runs.filter((run) => run.status === "Success").length) / runs.length);
}
export function csvCell(value: string | number) {
  const string = String(value);
  // Prevent spreadsheet formula injection for user-editable values.
  const safe = /^[=+\-@\t\r\n]/.test(string) ? "'" + string : string;
  return '"' + safe.replaceAll('"', '""') + '"';
}
export function agendaCsv(items: AgendaItem[], rules: KeywordRule[]) {
  return [
    ["Date", "City", "Meeting", "Item", "Title", "Matched keywords", "Status"],
    ...items.map((item) => {
      const matches = getMatches(item, rules);
      return [
        item.date,
        item.city,
        item.meeting,
        item.number,
        item.title,
        matches.map((rule) => rule.term).join("; "),
        matches.length ? "Match" : "No match",
      ];
    }),
  ]
    .map((row) => row.map(csvCell).join(","))
    .join("\r\n");
}
