"use client";

import { useState, type MouseEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowDown, ArrowUp, ArrowUpRight, Download, SlidersHorizontal } from "lucide-react";
import { agendaCsv, formatDate, getMatches, inPeriod, type Period } from "@/lib/housing/queries";
import { useHousing } from "./workspace";
import { useHousingHref } from "./shell";
import {
  HousingSelect,
  EmptyState,
  KeywordBadge,
  MobileFilters,
  PageHeading,
  Pagination,
  SearchField,
  Status,
} from "./ui";

const PAGE_SIZE = 8;

export default function AgendaList() {
  const { data } = useHousing();
  const to = useHousingHref();
  const params = useSearchParams();
  const router = useRouter();
  const [search, setSearch] = useState(params.get("q") ?? "");
  const [city, setCity] = useState(params.get("city") ?? "");
  const [source, setSource] = useState(params.get("source") ?? "");
  const [period, setPeriod] = useState(params.get("period") ?? "");
  const [match, setMatch] = useState(params.get("match") ?? "");
  const [direction, setDirection] = useState(params.get("sort") === "asc" ? "asc" : "desc");
  const [page, setPage] = useState(Math.max(1, Number(params.get("page")) || 1));
  const [showMore, setShowMore] = useState(false);
  const cities = [...new Set(data.items.map((item) => item.city))].sort();
  const query = search.trim().toLocaleLowerCase();
  const filtered = data.items
    .map((item) => ({ item, matches: getMatches(item, data.keywords) }))
    .filter(
      ({ item, matches }) =>
        (!query ||
          [
            item.title,
            item.city,
            item.meeting,
            item.number,
            item.text,
            ...matches.map((rule) => rule.term),
          ]
            .join(" ")
            .toLowerCase()
            .includes(query)) &&
        (!city || item.city === city) &&
        (!source || item.sourceId === source) &&
        (!period || inPeriod(item.date, Number(period) as Period)) &&
        (!match || (match === "matched" ? matches.length > 0 : matches.length === 0)),
    )
    .sort((a, b) =>
      direction === "desc"
        ? b.item.date.localeCompare(a.item.date)
        : a.item.date.localeCompare(b.item.date),
    );
  const current = Math.min(page, Math.max(1, Math.ceil(filtered.length / PAGE_SIZE)));
  const rows = filtered.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);
  const filterCount = [city, source, period, match].filter(Boolean).length;
  const change = (setter: (value: string) => void) => (value: string) => {
    setter(value);
    setPage(1);
  };
  function resetFilters() {
    setCity("");
    setSource("");
    setPeriod("");
    setMatch("");
    setPage(1);
  }
  function reset() {
    setSearch("");
    resetFilters();
  }
  const filters = [
    {
      label: "City filter",
      title: "City",
      value: city,
      onChange: change(setCity),
      options: [
        { value: "", label: "All cities" },
        ...cities.map((name) => ({ value: name, label: name })),
      ],
    },
    {
      label: "Date filter",
      title: "Date",
      value: period,
      onChange: change(setPeriod),
      options: [
        { value: "", label: "All dates" },
        ...[7, 30, 90].map((days) => ({ value: String(days), label: `Last ${days} days` })),
      ],
    },
    {
      label: "Match filter",
      title: "Match",
      value: match,
      onChange: change(setMatch),
      options: [
        { value: "", label: "All matches" },
        { value: "matched", label: "Housing matches" },
        { value: "unmatched", label: "No match" },
      ],
    },
    {
      label: "Source filter",
      title: "Source",
      value: source,
      onChange: change(setSource),
      options: [
        { value: "", label: "All sources" },
        ...data.sources.map((item) => ({ value: item.id, label: item.name })),
      ],
    },
  ];
  function exportCsv() {
    const blob = new Blob(
      [
        "\uFEFF",
        agendaCsv(
          filtered.map((row) => row.item),
          data.keywords,
        ),
      ],
      { type: "text/csv;charset=utf-8" },
    );
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "housing-agenda-sample.csv";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function openRow(event: MouseEvent<HTMLElement>, id: string) {
    // Keep native title / detail links, modifier clicks and text selection intact.
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    if (
      event.target instanceof Element &&
      event.target.closest("a, button, input, select, textarea, [role=button]")
    )
      return;
    if (window.getSelection()?.type === "Range") return;
    router.push(detailHref(id));
  }
  function detailHref(id: string) {
    const back = new URLSearchParams();
    Object.entries({
      q: search,
      city,
      source,
      period,
      match,
      sort: direction,
      page: String(current),
    }).forEach(([key, value]) => {
      if (value) back.set(key, value);
    });
    return to(`/housing/agenda/${id}?return=${encodeURIComponent(back.toString())}`);
  }
  return (
    <>
      <PageHeading
        title="Agenda items"
        inlineActions
        actions={
          <button
            type="button"
            className="ht-button ht-button-primary ht-heading-action"
            aria-label="Export CSV"
            title="Export CSV"
            disabled={!filtered.length}
            onClick={exportCsv}
          >
            <Download size={17} aria-hidden="true" />
            <span>Export CSV</span>
          </button>
        }
      />
      <section className="ht-panel" aria-label="Agenda items">
        <div className="ht-toolbar ht-search-filter-toolbar">
          <SearchField
            value={search}
            onChange={change(setSearch)}
            placeholder="Search by keyword, title or item text…"
            label="Search agenda items"
          />
          <div className="ht-desktop-filters">
            {filters.slice(0, 3).map(({ title, ...filter }) => (
              <HousingSelect key={title} {...filter} />
            ))}
            <button
              type="button"
              className="ht-button"
              aria-expanded={showMore || !!source}
              onClick={() => {
                setShowMore(!showMore);
                if (showMore) change(setSource)("");
              }}
            >
              <SlidersHorizontal size={15} aria-hidden="true" />
              Filters{source && " (1)"}
            </button>
            {(showMore || source) && <HousingSelect {...filters[3]!} />}
            {filterCount > 0 && (
              <button type="button" className="ht-button" onClick={resetFilters}>
                Clear filters
              </button>
            )}
          </div>
          <MobileFilters count={filterCount} onReset={resetFilters}>
            {filters.map(({ title, ...filter }) => (
              <div className="ht-filter-field" key={title}>
                <span>{title}</span>
                <HousingSelect {...filter} fullWidth />
              </div>
            ))}
          </MobileFilters>
        </div>
        {rows.length ? (
          <>
            <div className="ht-table-scroll ht-agenda-desktop">
              <table className="ht-table">
                <thead>
                  <tr>
                    <th scope="col" aria-sort={direction === "asc" ? "ascending" : "descending"}>
                      <button
                        className="ht-sort"
                        onClick={() => {
                          setDirection(direction === "asc" ? "desc" : "asc");
                          setPage(1);
                        }}
                      >
                        Date {direction === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />}
                      </button>
                    </th>
                    <th scope="col">City</th>
                    <th scope="col">Meeting / item</th>
                    <th scope="col">Agenda item</th>
                    <th scope="col">Matched keywords</th>
                    <th scope="col">Status</th>
                    <th scope="col">Details</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(({ item, matches }) => (
                    // Row activation is a pointer convenience; the title and details remain keyboard-accessible links.
                    <tr
                      key={item.id}
                      className="ht-agenda-row"
                      onClick={(event) => openRow(event, item.id)}
                    >
                      <td className="ht-cell-date ht-nowrap">{formatDate(item.date)}</td>
                      <td>
                        {item.city}
                        <span className="ht-subtext">California</span>
                      </td>
                      <td>
                        <span>{item.meeting}</span>
                        <span className="ht-subtext">Item {item.number}</span>
                      </td>
                      <td className="ht-cell-title">
                        <Link
                          href={detailHref(item.id)}
                          className="ht-link"
                          style={{ fontWeight: 600 }}
                        >
                          {item.title}
                        </Link>
                      </td>
                      <td>
                        <div className="ht-keywords">
                          {matches.length ? (
                            matches
                              .slice(0, 3)
                              .map((rule) => <KeywordBadge key={rule.id} rule={rule} />)
                          ) : (
                            <span className="ht-subtext">—</span>
                          )}
                          {matches.length > 3 && (
                            <span
                              className="ht-keyword"
                              title={matches
                                .slice(3)
                                .map((rule) => rule.term)
                                .join(", ")}
                            >
                              +{matches.length - 3}
                            </span>
                          )}
                        </div>
                      </td>
                      <td>
                        <Status value={matches.length ? "Match" : "No match"} />
                      </td>
                      <td>
                        <Link
                          className="ht-icon"
                          href={detailHref(item.id)}
                          aria-label={`View ${item.title}`}
                          title="View details"
                        >
                          <ArrowUpRight size={18} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="ht-agenda-mobile">
              <div className="ht-mobile-sort">
                <button
                  className="ht-sort"
                  onClick={() => {
                    setDirection(direction === "asc" ? "desc" : "asc");
                    setPage(1);
                  }}
                >
                  {direction === "asc" ? "Oldest first" : "Newest first"}
                  {direction === "asc" ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
                </button>
              </div>
              <ul aria-label="Agenda item results">
                {rows.map(({ item, matches }) => (
                  // The title link provides keyboard navigation; touch can activate the entire card.
                  // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-noninteractive-element-interactions
                  <li
                    key={item.id}
                    className="ht-mobile-agenda-item ht-agenda-row"
                    onClick={(event) => openRow(event, item.id)}
                  >
                    <div className="ht-mobile-item-meta">
                      <span>
                        {formatDate(item.date)} · {item.city}
                      </span>
                      <Status value={matches.length ? "Match" : "No match"} />
                    </div>
                    <Link href={detailHref(item.id)} className="ht-link ht-mobile-item-title">
                      {item.title}
                      <ArrowUpRight size={17} />
                    </Link>
                    <p className="ht-subtext">
                      {item.meeting} · Item {item.number}
                    </p>
                    {matches.length > 0 && (
                      <div className="ht-keywords">
                        {matches.slice(0, 4).map((rule) => (
                          <KeywordBadge key={rule.id} rule={rule} />
                        ))}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          </>
        ) : (
          <EmptyState
            action={
              <button className="ht-button" onClick={reset}>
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
        />
      </section>
    </>
  );
}
