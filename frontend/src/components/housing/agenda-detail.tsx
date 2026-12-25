"use client";

import { useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowLeft, ArrowRight, CalendarDays, ExternalLink, FileText, MapPin } from "lucide-react";
import type { AgendaItem } from "@/types/housing";
import { formatDate, getHighlights, getMatches } from "@/lib/housing/queries";
import { useHousing } from "./workspace";
import { useHousingHref } from "./shell";
import { EmptyState, KeywordBadge, LocalDialog, Status } from "./ui";

export default function AgendaDetail({ id }: { id: string }) {
  const { data } = useHousing(),
    to = useHousingHref(),
    query = useSearchParams();
  const [showDocument, setShowDocument] = useState(false);
  const item = data.items.find((item) => item.id === id);
  const returnParams = query.get("return");
  // Return only to the local list, preserving a known subset of its query.
  const safeReturn = new URLSearchParams();
  if (returnParams) {
    const incoming = new URLSearchParams(returnParams);
    for (const key of ["q", "city", "source", "period", "match", "sort", "page"]) {
      const value = incoming.get(key);
      if (value) safeReturn.set(key, value);
    }
  }
  const backPath = to(`/housing/agenda${safeReturn.size ? "?" + safeReturn.toString() : ""}`);
  if (!item)
    return (
      <div className="ht-panel">
        <EmptyState
          title="Agenda item not found"
          description="This agenda item is no longer available."
          action={
            <Link href={backPath} className="ht-button">
              <ArrowLeft size={16} />
              Back to agenda items
            </Link>
          }
        />
      </div>
    );
  const source = data.sources.find((source) => source.id === item.sourceId);
  const matches = getMatches(item, data.keywords);
  const matchIds = new Set(matches.map((rule) => rule.id));
  const related = data.items
    .filter((other) => other.id !== id)
    .map((other) => ({
      other,
      overlap: getMatches(other, data.keywords).filter((rule) => matchIds.has(rule.id)).length,
    }))
    .filter((row) => row.overlap > 0)
    .sort((a, b) => b.overlap - a.overlap || b.other.date.localeCompare(a.other.date))
    .slice(0, 3);
  return (
    <>
      <div className="ht-back">
        <Link className="ht-link" href={backPath}>
          <ArrowLeft size={16} />
          Back to agenda items
        </Link>
      </div>
      <div className="ht-detail-title">
        <div>
          <h1>{item.title}</h1>
        </div>
        <Status value={matches.length ? "Match" : "No match"} />
      </div>
      <div className="ht-detail-meta">
        <span>
          <MapPin size={16} />
          {item.city}, CA
        </span>
        <span>
          <CalendarDays size={16} />
          {formatDate(item.date)}
        </span>
        <span>
          <FileText size={16} />
          {item.meeting}
        </span>
      </div>
      <div className="ht-detail-grid">
        <div className="ht-detail-main">
          <article className="ht-panel ht-details-text">
            <div className="ht-detail-text-head">
              <h2>Agenda item text</h2>
              {matches.length > 0 && (
                <div className="ht-detail-matches" aria-label="Matched keywords">
                  <span className="ht-match-count">
                    {matches.length} {matches.length === 1 ? "match" : "matches"}
                  </span>
                  <div className="ht-keywords">
                    {matches.map((rule) => (
                      <KeywordBadge key={rule.id} rule={rule} />
                    ))}
                  </div>
                </div>
              )}
            </div>
            <p>
              {getHighlights(item.text, matches).map((part, index) =>
                part.match ? (
                  <mark key={index}>{part.text}</mark>
                ) : (
                  <span key={index}>{part.text}</span>
                ),
              )}
            </p>
          </article>
          <section className="ht-panel">
            <div className="ht-panel-head">
              <div>
                <h2>Related agenda items</h2>
              </div>
            </div>
            <div className="ht-related-list">
              {related.length ? (
                related.map(({ other }) => (
                  <Link
                    className="ht-related-row"
                    key={other.id}
                    href={to(`/housing/agenda/${other.id}`)}
                  >
                    <div>
                      <strong>{other.title}</strong>
                      <p>
                        {formatDate(other.date)} · {other.city}
                      </p>
                    </div>
                    <ArrowRight size={17} color="#5778b2" />
                  </Link>
                ))
              ) : (
                <p className="ht-metric-foot">No related agenda items.</p>
              )}
            </div>
          </section>
        </div>
        <aside className="ht-detail-side">
          <section className="ht-panel">
            <div className="ht-panel-head">
              <div>
                <h2>Source document</h2>
              </div>
              <FileText size={20} color="#6080af" />
            </div>
            <dl className="ht-meta-list">
              <div>
                <dt>Source</dt>
                <dd>{source?.name ?? "Archived source"}</dd>
              </div>
              <div>
                <dt>Document type</dt>
                <dd>{item.documentType}</dd>
              </div>
              <div>
                <dt>Preview</dt>
                <dd>
                  <button type="button" className="ht-button" onClick={() => setShowDocument(true)}>
                    <FileText size={15} />
                    View document
                  </button>
                </dd>
              </div>
              {source && (
                <div>
                  <dt>Municipal website</dt>
                  <dd>
                    <a className="ht-link" href={source.url} target="_blank" rel="noreferrer">
                      Visit official website <ExternalLink size={13} />
                    </a>
                  </dd>
                </div>
              )}
            </dl>
          </section>
          <section className="ht-panel">
            <div className="ht-panel-head">
              <h2>Meeting information</h2>
            </div>
            <dl className="ht-meta-list">
              <div>
                <dt>City</dt>
                <dd>{item.city}, California</dd>
              </div>
              <div>
                <dt>Meeting date</dt>
                <dd>{formatDate(item.date)}</dd>
              </div>
              <div>
                <dt>Meeting title</dt>
                <dd>{item.meeting}</dd>
              </div>
              <div>
                <dt>Item number</dt>
                <dd>{item.number}</dd>
              </div>
              <div>
                <dt>Section</dt>
                <dd>{item.section}</dd>
              </div>
            </dl>
          </section>
        </aside>
      </div>
      <LocalDialog
        open={showDocument}
        onClose={() => setShowDocument(false)}
        title="Document preview"
        description="Illustrative representation of the agenda record; no official document was retrieved."
      >
        <div className="ht-dialog-body">
          <SampleDocument item={item} />
        </div>
        <div className="ht-dialog-actions">
          <button className="ht-button" onClick={() => setShowDocument(false)}>
            Close
          </button>
        </div>
      </LocalDialog>
    </>
  );
}
function SampleDocument({ item }: { item: AgendaItem }) {
  return (
    <div>
      <strong>{item.meeting}</strong>
      <p>
        {item.city} · {formatDate(item.date)}
      </p>
      <p>
        Item {item.number} · {item.title}
      </p>
      <p style={{ marginTop: 15, lineHeight: 1.8 }}>{item.text}</p>
    </div>
  );
}
