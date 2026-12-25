"use client";

import { useState, type FormEvent } from "react";
import { nanoid } from "nanoid";
import Link from "next/link";
import { Building2, ExternalLink, Pencil, Plus, Trash2 } from "lucide-react";
import type { HousingSource } from "@/types/housing";
import { formatDateTime } from "@/lib/housing/queries";
import { useHousing } from "./workspace";
import { useHousingHref } from "./shell";
import {
  HousingSelect,
  EmptyState,
  Field,
  LocalDialog,
  MobileFilters,
  PageHeading,
  SearchField,
  Status,
} from "./ui";

const blank = (): HousingSource => ({
  id: "",
  name: "",
  city: "",
  url: "",
  active: true,
  status: "Pending",
  lastRun: null,
  itemsFound: null,
});
function domain(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export default function Sources() {
  const { data, saveSource, deleteSource } = useHousing(),
    to = useHousingHref();
  const [query, setQuery] = useState(""),
    [status, setStatus] = useState("");
  const [editing, setEditing] = useState<HousingSource | null>(null),
    [removing, setRemoving] = useState<HousingSource | null>(null);
  const [error, setError] = useState("");
  const filtered = data.sources.filter(
    (source) =>
      (!status ||
        (status === "Paused" ? !source.active : source.active && source.status === status)) &&
      (!query ||
        `${source.city} ${source.name} ${source.url}`
          .toLowerCase()
          .includes(query.trim().toLowerCase())),
  );
  const statusFilter = {
    label: "Source status filter",
    value: status,
    onChange: setStatus,
    options: [
      { value: "", label: "All statuses" },
      ...["Success", "Partial", "Failed", "Pending", "Paused"].map((value) => ({
        value,
        label: value,
      })),
    ],
  };
  function edit(source: HousingSource) {
    setError("");
    setEditing({ ...source });
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!editing) return;
    const name = editing.name.trim(),
      city = editing.city.trim();
    let url: URL;
    try {
      url = new URL(editing.url);
      if (
        !["http:", "https:"].includes(url.protocol) ||
        !url.hostname ||
        url.username ||
        url.password
      )
        throw new Error();
    } catch {
      setError("Use a valid http:// or https:// municipal website URL.");
      return;
    }
    if (!name || !city) {
      setError("City and name are required.");
      return;
    }
    if (
      data.sources.some(
        (src) =>
          src.id !== editing.id && src.url.replace(/\/$/, "") === url.href.replace(/\/$/, ""),
      )
    ) {
      setError("This website is already in the source list.");
      return;
    }
    saveSource({ ...editing, name, city, url: url.href, id: editing.id || nanoid() });
    setEditing(null);
  }
  return (
    <>
      <PageHeading
        title="Scrape sources"
        inlineActions
        actions={
          <button
            type="button"
            className="ht-button ht-button-primary ht-heading-action"
            aria-label="Add source"
            title="Add source"
            onClick={() => edit(blank())}
          >
            <Plus size={17} aria-hidden="true" />
            <span>Add source</span>
          </button>
        }
      />
      <section className="ht-panel">
        <div className="ht-toolbar ht-search-filter-toolbar">
          <SearchField
            value={query}
            onChange={setQuery}
            placeholder="Search city or website…"
            label="Search sources"
          />
          <div className="ht-desktop-filters">
            <HousingSelect {...statusFilter} />
          </div>
          <MobileFilters count={status ? 1 : 0} onReset={() => setStatus("")}>
            <div className="ht-filter-field">
              <span>Status</span>
              <HousingSelect {...statusFilter} fullWidth />
            </div>
          </MobileFilters>
        </div>
        {filtered.length ? (
          // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- Keyboard users must be able to scroll the table region.
          <div className="ht-table-scroll" role="region" aria-label="Sources table" tabIndex={0}>
            <table className="ht-table">
              <thead>
                <tr>
                  <th scope="col">City / source</th>
                  <th scope="col">Website</th>
                  <th scope="col">Last run (PT)</th>
                  <th scope="col">Status</th>
                  <th scope="col">Items found</th>
                  <th scope="col">Active</th>
                  <th scope="col" style={{ textAlign: "right" }}>
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((source) => (
                  <tr key={source.id}>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                        <span className="ht-metric-icon" style={{ width: 30, height: 30 }}>
                          <Building2 size={16} />
                        </span>
                        <div>
                          <strong>{source.city}</strong>
                          <span className="ht-subtext">{source.name}</span>
                        </div>
                      </div>
                    </td>
                    <td>
                      <a
                        className="ht-link ht-nowrap"
                        href={source.url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {domain(source.url)} <ExternalLink size={13} />
                      </a>
                    </td>
                    <td className="ht-nowrap">
                      {source.lastRun ? formatDateTime(source.lastRun) : "Never"}
                    </td>
                    <td>
                      <Status value={source.active ? source.status : "Paused"} />
                    </td>
                    <td>{source.itemsFound ?? "—"}</td>
                    <td>
                      <button
                        type="button"
                        role="switch"
                        aria-checked={source.active}
                        aria-label={`Toggle ${source.city} source`}
                        className="ht-switch"
                        onClick={() => saveSource({ ...source, active: !source.active })}
                      >
                        <span />
                      </button>
                    </td>
                    <td>
                      <div className="ht-row-actions">
                        {source.lastRun && (
                          <Link
                            className="ht-link"
                            href={to(`/housing/history?source=${encodeURIComponent(source.id)}`)}
                          >
                            History
                          </Link>
                        )}
                        <button
                          className="ht-icon"
                          onClick={() => edit(source)}
                          aria-label={`Edit ${source.city} source`}
                          title="Edit source"
                        >
                          <Pencil size={16} />
                        </button>
                        <button
                          className="ht-icon ht-icon-danger"
                          onClick={() => setRemoving(source)}
                          aria-label={`Remove ${source.city} source`}
                          title="Remove source"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No sources found"
            action={
              <button
                className="ht-button"
                onClick={() => {
                  setQuery("");
                  setStatus("");
                }}
              >
                Clear filters
              </button>
            }
          />
        )}
        <div className="ht-pagination">
          Showing {filtered.length} of {data.sources.length} sources
        </div>
      </section>
      <LocalDialog
        open={!!editing}
        onClose={() => setEditing(null)}
        title={editing?.id ? "Edit source" : "Add source"}
      >
        {editing && (
          <form onSubmit={submit}>
            <div className="ht-dialog-body">
              <Field label="Municipality">
                {(id) => (
                  <input
                    id={id}
                    value={editing.city}
                    required
                    maxLength={70}
                    placeholder="e.g. San Mateo"
                    onChange={(e) => setEditing({ ...editing, city: e.target.value })}
                  />
                )}
              </Field>
              <Field label="Source name">
                {(id) => (
                  <input
                    id={id}
                    required
                    maxLength={100}
                    value={editing.name}
                    placeholder="e.g. City of San Mateo"
                    onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                  />
                )}
              </Field>
              <Field label="Website URL">
                {(id) => (
                  <input
                    id={id}
                    value={editing.url}
                    required
                    type="url"
                    placeholder="https://…"
                    onChange={(e) => setEditing({ ...editing, url: e.target.value })}
                  />
                )}
              </Field>
              {error && (
                <p role="alert" className="ht-error">
                  {error}
                </p>
              )}
            </div>
            <div className="ht-dialog-actions">
              <button type="button" className="ht-button" onClick={() => setEditing(null)}>
                Cancel
              </button>
              <button type="submit" className="ht-button ht-button-primary">
                Save source
              </button>
            </div>
          </form>
        )}
      </LocalDialog>
      <LocalDialog open={!!removing} onClose={() => setRemoving(null)} title="Remove source?">
        <div className="ht-dialog-body">
          <p className="ht-confirm-copy">
            Remove {removing?.name} from active monitoring. Its historical agenda items and runs
            will remain visible.
          </p>
        </div>
        <div className="ht-dialog-actions">
          <button className="ht-button" onClick={() => setRemoving(null)}>
            Cancel
          </button>
          <button
            className="ht-button ht-button-danger"
            onClick={() => {
              if (removing) deleteSource(removing.id);
              setRemoving(null);
            }}
          >
            Remove source
          </button>
        </div>
      </LocalDialog>
    </>
  );
}
