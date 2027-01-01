"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Drawer } from "vaul";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ChevronLeft, ChevronRight, Search, SlidersHorizontal, X } from "lucide-react";
import type { KeywordRule, SourceStatus } from "@/types/housing";
import type { Period } from "@/lib/housing/queries";
import { DAYS_OPTIONS } from "@/lib/housing/queries";

export function PageHeading({
  title,
  actions,
  inlineActions = false,
}: {
  title: string;
  actions?: ReactNode;
  inlineActions?: boolean;
}) {
  return (
    <div className={inlineActions ? "ht-page-heading ht-page-heading-inline" : "ht-page-heading"}>
      <div>
        <h1>{title}</h1>
      </div>
      {actions && <div className="ht-page-actions">{actions}</div>}
    </div>
  );
}
export type HousingOption = { value: string; label: string };
export function HousingSelect({
  value,
  onChange,
  options,
  label,
  id,
  fullWidth = false,
}: {
  value: string;
  onChange: (value: string) => void;
  options: HousingOption[];
  label: string;
  id?: string;
  fullWidth?: boolean;
}) {
  // Radix reserves the empty string for the placeholder. Prefix all values so
  // that the existing empty-string filter state remains a real selectable option.
  const encode = (value: string) => `option:${value}`;
  return (
    <Select value={encode(value)} onValueChange={(next) => onChange(next.slice(7))}>
      <SelectTrigger
        id={id}
        aria-label={label}
        className={fullWidth ? "ht-control ht-select ht-select-full" : "ht-control ht-select"}
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent className="ht-select-content" sideOffset={4}>
        {options.map((option) => (
          <SelectItem key={option.value} value={encode(option.value)} className="ht-select-item">
            {option.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
export function PeriodSelect({
  period,
  onChange,
}: {
  period: Period;
  onChange: (value: Period) => void;
}) {
  return (
    <HousingSelect
      label="Date range"
      value={String(period)}
      onChange={(value) => onChange(Number(value) as Period)}
      options={DAYS_OPTIONS.map((days) => ({ value: String(days), label: `Last ${days} days` }))}
    />
  );
}
export function MobileFilters({
  count,
  onReset,
  children,
}: {
  count: number;
  onReset: () => void;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const query = window.matchMedia("(max-width: 570px)");
    const onResize = () => {
      if (!query.matches) setOpen(false);
    };
    query.addEventListener("change", onResize);
    return () => query.removeEventListener("change", onResize);
  }, []);
  return (
    // eslint-disable-next-line jsx-a11y/no-autofocus -- Explicitly opened modal moves focus into its controls.
    <Drawer.Root open={open} onOpenChange={setOpen} shouldScaleBackground={false} autoFocus>
      <Drawer.Trigger asChild>
        <button
          type="button"
          className="ht-button ht-button-icon-only ht-mobile-filter-trigger"
          aria-label={count ? `Filters, ${count} active` : "Filters"}
          title="Filters"
        >
          <SlidersHorizontal size={19} aria-hidden="true" />
          {count > 0 && (
            <span className="ht-filter-count" aria-hidden="true">
              {count}
            </span>
          )}
        </button>
      </Drawer.Trigger>
      <Drawer.Portal>
        <Drawer.Overlay className="ht-filter-overlay" />
        <Drawer.Content className="ht-filter-drawer" aria-describedby={undefined}>
          <Drawer.Handle className="ht-filter-handle" />
          <header className="ht-filter-drawer-head">
            <Drawer.Title>Filters</Drawer.Title>
            <Drawer.Close className="ht-icon" aria-label="Close filters">
              <X size={20} />
            </Drawer.Close>
          </header>
          <div className="ht-filter-drawer-fields">{children}</div>
          <footer className="ht-filter-drawer-actions">
            <button type="button" className="ht-button" onClick={onReset} disabled={!count}>
              Clear filters
            </button>
            <Drawer.Close className="ht-button ht-button-primary">Done</Drawer.Close>
          </footer>
        </Drawer.Content>
      </Drawer.Portal>
    </Drawer.Root>
  );
}

export function SearchField({
  value,
  onChange,
  placeholder = "Search…",
  label = "Search",
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  label?: string;
}) {
  return (
    <div className="ht-search">
      <Search size={17} aria-hidden="true" />
      <input
        aria-label={label}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      {value && (
        <button aria-label="Clear search" className="ht-search-clear" onClick={() => onChange("")}>
          <X size={16} />
        </button>
      )}
    </div>
  );
}
export function Status({
  value,
}: {
  value: SourceStatus | "Match" | "No match" | "Paused" | "Active";
}) {
  const tone = ["Success", "Match", "Active"].includes(value)
    ? "green"
    : value === "Partial"
      ? "amber"
      : value === "Failed"
        ? "red"
        : "gray";
  return (
    <span className={`ht-status ht-status-${tone}`}>
      <span />
      {value}
    </span>
  );
}
export function KeywordBadge({ rule }: { rule: KeywordRule }) {
  return (
    <span className={`ht-keyword ht-keyword-${rule.category.toLowerCase()}`}>{rule.term}</span>
  );
}
export function EmptyState({
  title = "No results found",
  description = "Try changing your search or filters.",
  action,
}: {
  title?: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="ht-empty">
      <span className="ht-empty-icon">
        <Search size={23} />
      </span>
      <strong>{title}</strong>
      <p>{description}</p>
      {action}
    </div>
  );
}
export function Pagination({
  page,
  total,
  pageSize,
  onChange,
  itemLabel = "items",
}: {
  page: number;
  total: number;
  pageSize: number;
  onChange: (page: number) => void;
  itemLabel?: string;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const current = Math.min(page, pages);
  const start = total ? (current - 1) * pageSize + 1 : 0;
  return (
    <div className="ht-pagination">
      <span>
        Showing{" "}
        <strong>
          {start}–{Math.min(current * pageSize, total)}
        </strong>{" "}
        of <strong>{total}</strong> {itemLabel}
      </span>
      <nav aria-label="Pagination">
        <button
          className="ht-page-number"
          aria-label="Previous page"
          disabled={current <= 1}
          onClick={() => onChange(current - 1)}
        >
          <ChevronLeft size={17} />
        </button>
        {Array.from({ length: pages }, (_, index) => index + 1).map((n) => (
          <button
            key={n}
            className={`ht-page-number ${current === n ? "selected" : ""}`}
            onClick={() => onChange(n)}
            aria-label={`Page ${n}`}
            aria-current={current === n ? "page" : undefined}
          >
            {n}
          </button>
        ))}
        <button
          className="ht-page-number"
          aria-label="Next page"
          disabled={current >= pages}
          onClick={() => onChange(current + 1)}
        >
          <ChevronRight size={17} />
        </button>
      </nav>
    </div>
  );
}
export function LocalDialog({
  title,
  description,
  open,
  onClose,
  children,
}: {
  title: string;
  description?: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={(value) => !value && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="ht-dialog-overlay" />
        <Dialog.Content
          className="ht-dialog"
          {...(description ? {} : { "aria-describedby": undefined })}
        >
          <div className="ht-dialog-header">
            <div>
              <Dialog.Title>{title}</Dialog.Title>
              {description && <Dialog.Description>{description}</Dialog.Description>}
            </div>
            <Dialog.Close aria-label="Close dialog" className="ht-icon">
              <X size={20} />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function HousingSheet({
  title,
  titleAside,
  description,
  open,
  onClose,
  children,
}: {
  title: string;
  titleAside?: ReactNode;
  description?: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  const returnFocus = useRef<HTMLElement | null>(null);
  return (
    <Dialog.Root open={open} onOpenChange={(value) => !value && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="ht-sheet-overlay" />
        <Dialog.Content
          className="ht-sheet ht-dialog"
          onOpenAutoFocus={() => {
            returnFocus.current =
              document.activeElement instanceof HTMLElement ? document.activeElement : null;
          }}
          onCloseAutoFocus={(event) => {
            if (returnFocus.current?.isConnected) {
              event.preventDefault();
              returnFocus.current.focus();
            }
          }}
          {...(description ? {} : { "aria-describedby": undefined })}
        >
          <header className="ht-dialog-header ht-sheet-header">
            <div>
              <div className="ht-sheet-title">
                <Dialog.Title>{title}</Dialog.Title>
                {titleAside}
              </div>
              {description && <Dialog.Description>{description}</Dialog.Description>}
            </div>
            <Dialog.Close className="ht-icon" aria-label="Close">
              <X size={21} />
            </Dialog.Close>
          </header>
          <div className="ht-sheet-body">{children}</div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Field({ label, children }: { label: string; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div className="ht-field">
      <label htmlFor={id}>{label}</label>
      {children(id)}
    </div>
  );
}
