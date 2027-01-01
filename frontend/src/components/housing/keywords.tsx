"use client";

import { useState, type FormEvent } from "react";
import { nanoid } from "nanoid";
import { Pencil, Plus, Trash2 } from "lucide-react";
import type { KeywordCategory, KeywordRule, MatchType } from "@/types/housing";
import { useHousing } from "./workspace";
import {
  HousingSelect,
  EmptyState,
  Field,
  KeywordBadge,
  LocalDialog,
  MobileFilters,
  PageHeading,
  SearchField,
} from "./ui";

const categories: KeywordCategory[] = ["Housing", "Planning", "Development", "Policy"];
const blank = (): KeywordRule => ({
  id: "",
  term: "",
  category: "Housing",
  matchType: "Exact",
  description: "",
  active: true,
});

export default function Keywords() {
  const { data, saveKeyword, deleteKeyword } = useHousing();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [active, setActive] = useState("");
  const [editing, setEditing] = useState<KeywordRule | null>(null);
  const [removing, setRemoving] = useState<KeywordRule | null>(null);
  const [error, setError] = useState("");
  const filtered = data.keywords.filter(
    (rule) =>
      (!category || rule.category === category) &&
      (!active || rule.active === (active === "active")) &&
      (!search ||
        `${rule.term} ${rule.description}`.toLowerCase().includes(search.trim().toLowerCase())),
  );
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!editing) return;
    const term = editing.term.trim();
    if (!term) {
      setError("Enter a keyword.");
      return;
    }
    if (
      data.keywords.some(
        (rule) => rule.id !== editing.id && rule.term.toLowerCase() === term.toLowerCase(),
      )
    ) {
      setError("This keyword already exists.");
      return;
    }
    saveKeyword({
      ...editing,
      term,
      id: editing.id || nanoid(),
      description: editing.description.trim(),
    });
    setEditing(null);
  }
  function edit(rule: KeywordRule) {
    setError("");
    setEditing({ ...rule });
  }
  const filters = [
    {
      label: "Keyword category",
      title: "Category",
      value: category,
      onChange: setCategory,
      options: [
        { value: "", label: "All categories" },
        ...categories.map((value) => ({ value, label: value })),
      ],
    },
    {
      label: "Keyword status",
      title: "Status",
      value: active,
      onChange: setActive,
      options: [
        { value: "", label: "All statuses" },
        { value: "active", label: "Active" },
        { value: "inactive", label: "Inactive" },
      ],
    },
  ];
  function resetFilters() {
    setSearch("");
    setCategory("");
    setActive("");
  }
  return (
    <>
      <PageHeading
        title="Keyword management"
        inlineActions
        actions={
          <button
            type="button"
            className="ht-button ht-button-primary ht-heading-action"
            aria-label="Add keyword"
            title="Add keyword"
            onClick={() => edit(blank())}
          >
            <Plus size={17} aria-hidden="true" />
            <span>Add keyword</span>
          </button>
        }
      />
      <section className="ht-panel">
        <div className="ht-toolbar ht-search-filter-toolbar">
          <SearchField
            value={search}
            onChange={setSearch}
            placeholder="Search keywords…"
            label="Search keywords"
          />
          <div className="ht-desktop-filters">
            {filters.map(({ title, ...filter }) => (
              <HousingSelect key={title} {...filter} />
            ))}
          </div>
          <MobileFilters
            count={[category, active].filter(Boolean).length}
            onReset={() => {
              setCategory("");
              setActive("");
            }}
          >
            {filters.map(({ title, ...filter }) => (
              <div className="ht-filter-field" key={title}>
                <span>{title}</span>
                <HousingSelect {...filter} fullWidth />
              </div>
            ))}
          </MobileFilters>
        </div>
        {filtered.length ? (
          // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- Keyboard users must be able to scroll the table region.
          <div className="ht-table-scroll" role="region" aria-label="Keyword table" tabIndex={0}>
            <table className="ht-table">
              <thead>
                <tr>
                  <th scope="col">Keyword</th>
                  <th scope="col">Category</th>
                  <th scope="col">Match type</th>
                  <th scope="col">Description</th>
                  <th scope="col">Active</th>
                  <th scope="col" style={{ textAlign: "right" }}>
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((rule) => (
                  <tr key={rule.id}>
                    <td>
                      <strong>{rule.term}</strong>
                    </td>
                    <td>
                      <KeywordBadge rule={{ ...rule, term: rule.category }} />
                    </td>
                    <td>{rule.matchType}</td>
                    <td style={{ minWidth: 175 }}>{rule.description || "—"}</td>
                    <td>
                      <button
                        type="button"
                        role="switch"
                        aria-checked={rule.active}
                        aria-label={`Toggle ${rule.term}`}
                        className="ht-switch"
                        onClick={() => saveKeyword({ ...rule, active: !rule.active })}
                      >
                        <span />
                      </button>
                    </td>
                    <td>
                      <div className="ht-row-actions">
                        <button
                          className="ht-icon"
                          onClick={() => edit(rule)}
                          aria-label={`Edit ${rule.term}`}
                          title="Edit rule"
                        >
                          <Pencil size={17} />
                        </button>
                        <button
                          className="ht-icon ht-icon-danger"
                          onClick={() => setRemoving(rule)}
                          aria-label={`Delete ${rule.term}`}
                          title="Remove rule"
                        >
                          <Trash2 size={17} />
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
            title="No keywords found"
            action={
              <button className="ht-button" onClick={resetFilters}>
                Clear filters
              </button>
            }
          />
        )}
        <div className="ht-pagination">
          Showing {filtered.length} of {data.keywords.length} keywords
        </div>
      </section>
      <LocalDialog
        open={!!editing}
        onClose={() => setEditing(null)}
        title={editing?.id ? "Edit keyword" : "Add keyword"}
      >
        {editing && (
          <form onSubmit={submit}>
            <div className="ht-dialog-body">
              <Field label="Keyword">
                {(id) => (
                  <input
                    id={id}
                    required
                    maxLength={80}
                    placeholder="e.g. affordable housing"
                    value={editing.term}
                    onChange={(e) => setEditing({ ...editing, term: e.target.value })}
                  />
                )}
              </Field>
              <div className="ht-form-grid">
                <Field label="Category">
                  {(id) => (
                    <HousingSelect
                      id={id}
                      label="Category"
                      fullWidth
                      value={editing.category}
                      onChange={(value) =>
                        setEditing({ ...editing, category: value as KeywordCategory })
                      }
                      options={categories.map((value) => ({ value, label: value }))}
                    />
                  )}
                </Field>
                <Field label="Match type">
                  {(id) => (
                    <HousingSelect
                      id={id}
                      label="Match type"
                      fullWidth
                      value={editing.matchType}
                      onChange={(value) =>
                        setEditing({ ...editing, matchType: value as MatchType })
                      }
                      options={["Exact", "Phrase"].map((value) => ({ value, label: value }))}
                    />
                  )}
                </Field>
              </div>
              <Field label="Description (optional)">
                {(id) => (
                  <textarea
                    id={id}
                    maxLength={180}
                    value={editing.description}
                    onChange={(e) => setEditing({ ...editing, description: e.target.value })}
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
              <button className="ht-button ht-button-primary" type="submit">
                Save keyword
              </button>
            </div>
          </form>
        )}
      </LocalDialog>
      <LocalDialog open={!!removing} onClose={() => setRemoving(null)} title="Remove keyword?">
        <div className="ht-dialog-body">
          <p className="ht-confirm-copy">
            Existing agenda text is retained. Keyword matches will be recalculated without “
            {removing?.term}”.
          </p>
        </div>
        <div className="ht-dialog-actions">
          <button className="ht-button" onClick={() => setRemoving(null)}>
            Cancel
          </button>
          <button
            className="ht-button ht-button-danger"
            onClick={() => {
              if (removing) deleteKeyword(removing.id);
              setRemoving(null);
            }}
          >
            Remove keyword
          </button>
        </div>
      </LocalDialog>
    </>
  );
}
