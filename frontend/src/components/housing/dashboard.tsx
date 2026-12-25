"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, LabelList, XAxis, YAxis } from "recharts";
import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import {
  ArrowRight,
  Building2,
  CalendarDays,
  Check,
  CircleAlert,
  FileText,
  House,
  TriangleAlert,
} from "lucide-react";
import {
  chartSeries,
  countMeetings,
  countsByCity,
  getMatches,
  inPeriod,
  type Period,
} from "@/lib/housing/queries";
import { DEMO_DATE_LABEL } from "@/lib/housing/mock-data";
import { useHousing } from "./workspace";
import { useHousingHref } from "./shell";
import { PageHeading, PeriodSelect, Status } from "./ui";

function Metric({
  label,
  value,
  icon,
  tone,
  footer,
  href,
}: {
  label: string;
  value: number;
  icon: ReactNode;
  tone?: string;
  footer: ReactNode;
  href?: string;
}) {
  const content = (
    <>
      <div className="ht-metric-top">
        <p>{label}</p>
        <span className={`ht-metric-icon ${tone ?? ""}`}>{icon}</span>
      </div>
      <div className="ht-metric-value">{value}</div>
      <div className="ht-metric-foot">{footer}</div>
    </>
  );
  return href ? (
    <Link className="ht-panel ht-metric" href={href}>
      {content}
    </Link>
  ) : (
    <div className="ht-panel ht-metric">{content}</div>
  );
}

const activityDate = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  timeZone: "America/Los_Angeles",
});
const activityTime = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: "America/Los_Angeles",
});

const trendConfig = {
  total: { label: "Agenda items", color: "#3265dc" },
  matches: { label: "Housing matches", color: "#16956b" },
} satisfies ChartConfig;
// Mixed blue palette, adapted from shadcn's mixed horizontal bar example.
const cityConfig = { count: { label: "Housing matches", color: "#2b7af3" } } satisfies ChartConfig;
const cityBlues = ["#8fc5fa", "#2d7df5", "#1d64f5", "#164ce4", "#1e40bf", "#203694"];

function Trend({ series }: { series: ReturnType<typeof chartSeries> }) {
  return (
    <ChartContainer
      config={trendConfig}
      className="ht-trend-chart"
      aria-label="Agenda items and housing matches over the selected period"
    >
      <AreaChart
        accessibilityLayer
        data={series}
        margin={{ left: 0, right: 14, top: 8, bottom: 0 }}
      >
        <CartesianGrid vertical={false} stroke="#e7edf4" />
        <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={10} minTickGap={12} />
        <YAxis
          allowDecimals={false}
          tickLine={false}
          axisLine={false}
          tickMargin={8}
          width={30}
          domain={[0, "auto"]}
        />
        <ChartTooltip
          content={<ChartTooltipContent className="ht-chart-tooltip" indicator="dot" />}
        />
        <ChartLegend
          verticalAlign="top"
          content={<ChartLegendContent className="ht-trend-legend" />}
        />
        <Area
          dataKey="total"
          type="monotone"
          fill="var(--color-total)"
          fillOpacity={0.09}
          stroke="var(--color-total)"
          strokeWidth={2.2}
          dot={{ r: 3, fill: "var(--color-total)" }}
          activeDot={{ r: 5 }}
          isAnimationActive={false}
        />
        <Area
          dataKey="matches"
          type="monotone"
          fill="var(--color-matches)"
          fillOpacity={0.05}
          stroke="var(--color-matches)"
          strokeWidth={2.2}
          dot={{ r: 3, fill: "var(--color-matches)" }}
          activeDot={{ r: 5 }}
          isAnimationActive={false}
        />
      </AreaChart>
    </ChartContainer>
  );
}

function CityChart({
  cities,
  to,
}: {
  cities: ReturnType<typeof countsByCity>;
  to: (path: string) => string;
}) {
  if (!cities.length)
    return <p className="ht-metric-foot ht-city-empty">No keyword matches in this period.</p>;
  return (
    <ChartContainer
      config={cityConfig}
      className="ht-city-chart"
      style={{ height: Math.max(216, cities.length * 35 + 16) }}
      aria-label="Housing matches by city"
    >
      <BarChart
        accessibilityLayer
        data={cities.map((city, index) => ({ ...city, fill: cityBlues[index % cityBlues.length] }))}
        layout="vertical"
        barCategoryGap="22%"
        margin={{ left: 0, right: 30, top: 0, bottom: 0 }}
      >
        <XAxis
          type="number"
          hide
          domain={[0, Math.max(5, Math.ceil(Math.max(...cities.map((city) => city.count)) * 1.25))]}
        />
        <YAxis
          dataKey="city"
          type="category"
          width={92}
          tickLine={false}
          axisLine={false}
          tickMargin={8}
          tick={({ y, payload }) => (
            <a
              href={to(
                `/housing/agenda?city=${encodeURIComponent(String(payload.value))}&match=matched`,
              )}
              aria-label={`View matches in ${payload.value}`}
              className="ht-chart-city-link"
            >
              <text
                x={0}
                y={y}
                dy={4}
                textAnchor="start"
                fontSize={12}
                fontWeight={500}
                fill="#40516a"
              >
                {payload.value}
              </text>
            </a>
          )}
        />
        <ChartTooltip
          cursor={false}
          content={<ChartTooltipContent className="ht-chart-tooltip" />}
        />
        <Bar dataKey="count" radius={5} maxBarSize={36} isAnimationActive={false}>
          <LabelList
            dataKey="count"
            position="right"
            offset={8}
            fill="#40516a"
            className="ht-chart-value"
          />
        </Bar>
      </BarChart>
    </ChartContainer>
  );
}

export default function HousingDashboard() {
  const { data } = useHousing();
  const to = useHousingHref();
  const [period, setPeriod] = useState<Period>(30);
  const items = data.items.filter((item) => inPeriod(item.date, period));
  const matches = items.filter((item) => getMatches(item, data.keywords).length);
  const sourceProblems = data.sources.filter(
    (source) => source.active && (source.status === "Failed" || source.status === "Partial"),
  );
  const activeSources = data.sources.filter((source) => source.active);
  const latest = [...data.runs].sort((a, b) => b.startedAt.localeCompare(a.startedAt)).slice(0, 4);
  const cities = countsByCity(items, data.keywords);
  return (
    <>
      <PageHeading
        title="Dashboard"
        inlineActions
        actions={<PeriodSelect period={period} onChange={setPeriod} />}
      />
      <div className="ht-metrics">
        <Metric
          label="Meetings scanned"
          value={countMeetings(items)}
          icon={<CalendarDays size={19} />}
          href={to("/housing/agenda")}
          footer={`Last ${period} days`}
        />
        <Metric
          label="Agenda items"
          value={items.length}
          icon={<FileText size={19} />}
          href={to("/housing/agenda")}
          footer={`Across ${new Set(items.map((item) => item.city)).size} municipalities`}
        />
        <Metric
          label="Housing matches"
          value={matches.length}
          tone="purple"
          icon={<House size={20} />}
          href={to("/housing/agenda?match=matched")}
          footer={
            <>
              <strong>
                {items.length ? Math.round((matches.length / items.length) * 100) : 0}%
              </strong>{" "}
              of agenda items
            </>
          }
        />
        <Metric
          label="Active sources"
          value={activeSources.length}
          tone="green"
          icon={<Building2 size={19} />}
          href={to("/housing/sources")}
          footer={
            sourceProblems.length ? (
              <strong className="attention">{sourceProblems.length} need attention</strong>
            ) : (
              <strong>All sources healthy</strong>
            )
          }
        />
      </div>
      <div className="ht-dashboard-grid">
        <section className="ht-panel">
          <div className="ht-panel-head">
            <div>
              <h2>Activity trend</h2>
            </div>
          </div>
          <Trend series={chartSeries(items, data.keywords, period)} />
        </section>
        <section className="ht-panel ht-activity-panel">
          <div className="ht-panel-head ht-widget-head">
            <div>
              <h2>Recent activity</h2>
            </div>
            <Link className="ht-link" href={to("/housing/history")}>
              View all <ArrowRight size={14} />
            </Link>
          </div>
          <div className="ht-activity-list">
            {latest.map((run) => (
              <div key={run.id} className="ht-activity-row">
                <span className={`ht-activity-icon ${run.status}`}>
                  {run.status === "Success" ? (
                    <Check size={17} />
                  ) : run.status === "Partial" ? (
                    <TriangleAlert size={16} />
                  ) : (
                    <CircleAlert size={17} />
                  )}
                </span>
                <div>
                  <strong>{run.city}</strong>
                  <p>
                    {run.status === "Success"
                      ? `Scrape completed · ${run.itemsFound} items`
                      : run.status === "Partial"
                        ? "Scrape incomplete · 1 attachment"
                        : "Scrape failed · Timeout"}
                  </p>
                </div>
                <time className="ht-activity-time" dateTime={run.startedAt}>
                  <span>{activityDate.format(new Date(run.startedAt))}</span>
                  <span>{activityTime.format(new Date(run.startedAt))}</span>
                </time>
              </div>
            ))}
          </div>
        </section>
      </div>
      <div className="ht-dashboard-grid">
        <section className="ht-panel ht-city-panel">
          <div className="ht-panel-head ht-widget-head">
            <div>
              <h2>Housing matches by city</h2>
            </div>
            <Link className="ht-link" href={to("/housing/agenda?match=matched")}>
              Explore <ArrowRight size={14} />
            </Link>
          </div>
          <CityChart cities={cities} to={to} />
        </section>
        <section className="ht-panel ht-health-panel">
          <div className="ht-panel-head ht-widget-head">
            <div>
              <div className="ht-health-heading">
                <h2>Source health</h2>
                {sourceProblems.length > 0 && (
                  <TooltipProvider delayDuration={200}>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Link
                          className="ht-health-warning"
                          href={to("/housing/history?status=Issues")}
                          aria-label={`${sourceProblems.length} sources need attention. Inspect failed and partial runs`}
                        >
                          <TriangleAlert size={15} aria-hidden="true" />
                          <span>{sourceProblems.length}</span>
                        </Link>
                      </TooltipTrigger>
                      <TooltipContent side="top" sideOffset={7} className="ht-health-tooltip">
                        {sourceProblems.map((source) => (
                          <div key={source.id}>
                            {source.city}: {source.status}
                          </div>
                        ))}
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )}
              </div>
              <time className="ht-widget-date">{DEMO_DATE_LABEL}</time>
            </div>
            <Link className="ht-link" href={to("/housing/sources")}>
              Manage <ArrowRight size={14} />
            </Link>
          </div>
          <div className="ht-coverage-list">
            {data.sources.slice(0, 6).map((source) => (
              <div className="ht-coverage-row" key={source.id}>
                <span>{source.city}</span>
                <Status value={source.active ? source.status : "Paused"} />
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
