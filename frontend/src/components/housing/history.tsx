"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Activity, CheckCircle2, CircleAlert } from "lucide-react";
import type { ScrapeRun } from "@/types/housing";
import {
  formatDateTime,
  formatDuration,
  inPeriod,
  runSuccessRate,
  type Period,
} from "@/lib/housing/queries";
import { useHousing } from "./workspace";
import {
  HousingSelect,
  EmptyState,
  HousingSheet,
  PageHeading,
  Pagination,
  PeriodSelect,
  Status,
} from "./ui";

const PAGE_SIZE = 8;
export default function History() {
  const { data } = useHousing(),
    params = useSearchParams();
  const [source, setSource] = useState(params.get("source") ?? ""),
    [status, setStatus] = useState(params.get("status") ?? "");
  const [period, setPeriod] = useState<Period>(30),
    [page, setPage] = useState(1);
  const [selected, setSelected] = useState<ScrapeRun | null>(null);
  const periodRuns = data.runs.filter((run) => inPeriod(run.startedAt, period));
  const allSources = [...new Map(data.runs.map((run) => [run.sourceId, run.city])).entries()].sort(
    (a, b) => a[1].localeCompare(b[1]),
  );
  const filtered = periodRuns
    .filter(
      (run) =>
        (!source || run.sourceId === source) &&
        (!status || (status === "Issues" ? run.status !== "Success" : run.status === status)),
    )
    .sort((a, b) => b.startedAt.localeCompare(a.startedAt));
  const current = Math.min(page, Math.max(1, Math.ceil(filtered.length / PAGE_SIZE)));
  const rows = filtered.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);
  const rate = runSuccessRate(periodRuns);
  function clear() {
    setStatus("");
    setSource("");
    setPage(1);
  }
  return (
    <>
      <PageHeading
        title="Scrape history"
        inlineActions
        actions={
          <PeriodSelect
            period={period}
            onChange={(value) => {
              setPeriod(value);
              setPage(1);
            }}
          />
        }
      />
      <div className="ht-total-bar">
        <div className="ht-panel ht-mini-panel">
          <span className="ht-metric-icon">
            <Activity size={20} />
          </span>
          <div>
            <strong>{periodRuns.length}</strong>
            <span>Runs</span>
          </div>
        </div>
        <div className="ht-panel ht-mini-panel">
          <span className="ht-metric-icon green">
            <CheckCircle2 size={20} />
          </span>
          <div>
            <strong>{rate === null ? "—" : rate + "%"}</strong>
            <span>Success rate</span>
          </div>
        </div>
        <div className="ht-panel ht-mini-panel">
          <span className="ht-metric-icon purple">
            <CircleAlert size={20} />
          </span>
          <div>
            <strong>{periodRuns.filter((run) => run.status !== "Success").length}</strong>
            <span>Partial or failed</span>
          </div>
        </div>
      </div>
      <section className="ht-panel">
        <div className="ht-toolbar ht-history-toolbar">
          <HousingSelect
            label="Run source filter"
            value={source}
            onChange={(value) => {
              setSource(value);
              setPage(1);
            }}
            options={[
              { value: "", label: "All sources" },
              ...allSources.map(([id, city]) => ({ value: id, label: city })),
            ]}
          />
          <HousingSelect
            label="Run status filter"
            value={status}
            onChange={(value) => {
              setStatus(value);
              setPage(1);
            }}
            options={[
              { value: "", label: "All statuses" },
              { value: "Issues", label: "Failed or partial" },
              ...["Success", "Partial", "Failed"].map((value) => ({ value, label: value })),
            ]}
          />
          {(source || status) && (
            <button className="ht-button" onClick={clear}>
              Clear filters
            </button>
          )}
        </div>
        {rows.length ? (
          <div
            className="ht-table-scroll"
            role="region"
            aria-label="Run history table"
            // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- Keyboard users must be able to scroll the table region.
            tabIndex={0}
          >
            <table className="ht-table">
              <thead>
                <tr>
                  <th scope="col">Run time (PT)</th>
                  <th scope="col">Source</th>
                  <th scope="col">Status</th>
                  <th scope="col">Items found</th>
                  <th scope="col">Housing matches</th>
                  <th scope="col">Duration</th>
                  <th scope="col">Details</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((run) => (
                  <tr
                    key={run.id}
                    className="ht-run-row"
                    onClick={(event) => {
                      // Keep the details button keyboard-accessible; don't intercept its click.
                      if (
                        event.defaultPrevented ||
                        event.button !== 0 ||
                        (event.target instanceof Element &&
                          event.target.closest("a,button,input,select,textarea")) ||
                        window.getSelection()?.type === "Range"
                      )
                        return;
                      event.currentTarget.querySelector<HTMLButtonElement>("button")?.focus();
                      setSelected(run);
                    }}
                  >
                    <td className="ht-nowrap">
                      {formatDateTime(run.startedAt)}
                      <span className="ht-subtext">{run.id}</span>
                    </td>
                    <td>
                      <strong>{run.city}</strong>
                    </td>
                    <td>
                      <Status value={run.status} />
                    </td>
                    <td>{run.itemsFound ?? "—"}</td>
                    <td>{run.matches ?? "—"}</td>
                    <td className="ht-nowrap">{formatDuration(run.durationSeconds)}</td>
                    <td>
                      <button className="ht-link" onClick={() => setSelected(run)}>
                        {run.status === "Failed" ? "View logs" : "View details"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No runs match these filters"
            action={
              <button onClick={clear} className="ht-button">
                Clear filters
              </button>
            }
          />
        )}
        <Pagination
          page={current}
          total={filtered.length}
          pageSize={PAGE_SIZE}
          onChange={setPage}
          itemLabel="runs"
        />
      </section>
      <HousingSheet
        title={selected ? `Run details · ${selected.city}` : "Run details"}
        titleAside={selected ? <Status value={selected.status} /> : undefined}
        description={
          selected ? `${selected.id} · ${formatDateTime(selected.startedAt)} PT` : "Run diagnostics"
        }
        open={!!selected}
        onClose={() => setSelected(null)}
      >
        {selected && (
          <>
            <div className="ht-dialog-body">
              <div className="ht-run-summary">
                <div className="ht-run-stat">
                  <span>Items found</span>
                  <strong>{selected.itemsFound ?? "—"}</strong>
                </div>
                <div className="ht-run-stat">
                  <span>Matches</span>
                  <strong>{selected.matches ?? "—"}</strong>
                </div>
                <div className="ht-run-stat">
                  <span>Duration</span>
                  <strong>{formatDuration(selected.durationSeconds)}</strong>
                </div>
              </div>
              <div>
                <h3>Logs</h3>
                <ul className="ht-log">
                  {selected.logs.map((entry, index) => (
                    <li key={index}>
                      <time>{entry.time}</time>
                      <span className={entry.level}>{entry.level}</span>
                      <span>{entry.message}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </>
        )}
      </HousingSheet>
    </>
  );
}
