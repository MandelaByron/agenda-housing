import { describe, expect, it } from "vitest";
import { createMockDataset } from "./mock-data";
import { agendaCsv, chartSeries, getHighlights, getMatches, inPeriod } from "./queries";

describe("mock housing domain", () => {
  it("matches exact words rather than stems and ignores inactive rules", () => {
    const data = createMockDataset(),
      target = data.items[0]!;
    const term = { ...data.keywords[0]!, term: "ADU" };
    expect(getMatches(target, [term])).toHaveLength(1);
    expect(getMatches({ ...target, title: "ADUs", text: "adjacent" }, [term])).toHaveLength(0);
    expect(getMatches(target, [{ ...term, active: false }])).toHaveLength(0);
  });
  it("escapes literal regex metacharacters and highlights matched text without changing it", () => {
    const data = createMockDataset(),
      target = data.items[0]!;
    const rule = { ...data.keywords[0]!, term: "(ADU)", matchType: "Phrase" as const };
    expect(getMatches(target, [rule])).toHaveLength(1);
    const parts = getHighlights(target.text, [rule]);
    expect(parts.map((part) => part.text).join("")).toBe(target.text);
    expect(parts.find((part) => part.match)?.text).toBe("(ADU)");
  });
  it("chart buckets cover exactly the selected period and CSV includes matched terms", () => {
    const data = createMockDataset();
    const series = chartSeries(data.items, data.keywords, 30);
    expect(series.reduce((sum, point) => sum + point.total, 0)).toBe(
      data.items.filter((item) => inPeriod(item.date, 30)).length,
    );
    const csv = agendaCsv(data.items.slice(0, 1), data.keywords);
    expect(csv).toContain("housing");
    expect(csv).toContain("Match");
    expect(csv).not.toContain("Traffic safety");
  });
});
