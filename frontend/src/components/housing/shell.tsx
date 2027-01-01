"use client";

import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  ChevronRight,
  CircleHelp,
  Database,
  FileText,
  LayoutDashboard,
  Menu,
  PanelLeft,
  Settings,
  Tags,
  X,
} from "lucide-react";
import { HousingWorkspace } from "./workspace";

const nav = [
  { href: "/housing", label: "Dashboard", icon: LayoutDashboard },
  { href: "/housing/agenda", label: "Agenda items", icon: FileText },
  { href: "/housing/keywords", label: "Keywords", icon: Tags },
  { href: "/housing/sources", label: "Sources", icon: Database },
  { href: "/housing/history", label: "Scrape history", icon: Activity },
  { href: "/housing/settings", label: "Settings", icon: Settings },
];

export function useHousingHref() {
  const pathname = usePathname();
  return (path: string) => (pathname.startsWith("/pl/") ? `/pl${path}` : path);
}

export function HousingShell({
  children,
  initialCollapsed,
}: {
  children: ReactNode;
  initialCollapsed: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(initialCollapsed);
  function toggleSidebar() {
    const next = !collapsed;
    setCollapsed(next);
    document.cookie = `housing_sidebar=${next ? "collapsed" : "expanded"}; Path=/; Max-Age=31536000; SameSite=Lax${location.protocol === "https:" ? "; Secure" : ""}`;
  }
  const sidebarRef = useRef<HTMLElement>(null);
  const bodyRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const sidebar = sidebarRef.current;
    const menu = menuRef.current;
    const focusable = () =>
      Array.from(
        sidebar?.querySelectorAll<HTMLElement>("a[href], button:not([disabled])") ?? [],
      ).filter((element) => element.getClientRects().length);
    sidebar?.querySelector<HTMLButtonElement>(".ht-sidebar-close")?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
      }
      if (event.key === "Tab" && window.matchMedia("(max-width:850px)").matches) {
        const elements = focusable(),
          first = elements[0],
          last = elements.at(-1);
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first?.focus();
        }
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      menu?.focus();
    };
  }, [open]);
  const pathname = usePathname();
  useLayoutEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = 0;
  }, [pathname]);
  const to = useHousingHref();
  const relativePath = pathname.replace(/^\/pl(?=\/)/, "");
  const active =
    nav.find(
      (item) =>
        item.href !== "/housing" &&
        (relativePath === item.href || relativePath.startsWith(item.href + "/")),
    ) ?? nav[0]!;
  const renderNav = (items: typeof nav) =>
    items.map(({ href, label, icon: Icon }) => (
      <Link
        key={href}
        href={to(href)}
        onClick={() => setOpen(false)}
        className={`ht-nav-link ${active.href === href ? "is-current" : ""}`}
        aria-current={active.href === href ? "page" : undefined}
        aria-label={label}
        title={label}
      >
        <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
        <span>{label}</span>
      </Link>
    ));
  return (
    <HousingWorkspace>
      <div className={collapsed ? "ht-shell ht-sidebar-collapsed" : "ht-shell"}>
        {open && (
          <button
            className="ht-scrim"
            aria-label="Close navigation"
            onClick={() => setOpen(false)}
          />
        )}
        <aside
          ref={sidebarRef}
          id="housing-sidebar"
          className={`ht-sidebar ${open ? "is-open" : ""}`}
          aria-label="Workspace navigation"
        >
          <div className="ht-brand">
            <Link
              href={to("/housing")}
              className="ht-brand-link"
              aria-label="Housing Agenda Tracker"
              title="Housing Agenda Tracker"
              onClick={() => setOpen(false)}
            >
              <span className="ht-logo">
                <svg viewBox="0 0 32 32" width="29" height="29" fill="none" aria-hidden="true">
                  <path
                    d="M5 13 16 5l11 8v13a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2Z"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinejoin="round"
                  />
                  <path
                    d="M11 16h10M11 21h7"
                    stroke="#94b5f3"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
              <span className="ht-brand-wordmark">
                <strong>Housing</strong>
                <small>Agenda Tracker</small>
              </span>
            </Link>
            <button
              className="ht-sidebar-close"
              onClick={() => setOpen(false)}
              aria-label="Close menu"
            >
              <X size={20} />
            </button>
          </div>
          <nav className="ht-nav" aria-label="Main navigation">
            <p className="ht-nav-heading">Workspace</p>
            {renderNav(nav.slice(0, 2))}
            <p className="ht-nav-heading">Monitoring</p>
            {renderNav(nav.slice(2, 5))}
          </nav>
          <div className="ht-sidebar-bottom">
            <nav aria-label="Workspace settings">{renderNav(nav.slice(5))}</nav>
          </div>
        </aside>
        <div ref={bodyRef} className="ht-body">
          <header className="ht-topbar">
            <div className="ht-crumbs">
              <button
                ref={menuRef}
                className="ht-menu-button"
                aria-controls="housing-sidebar"
                onClick={() => setOpen(true)}
                aria-label="Open menu"
                aria-expanded={open}
              >
                <Menu size={22} />
              </button>
              <button
                type="button"
                className="ht-sidebar-toggle"
                aria-controls="housing-sidebar"
                aria-expanded={!collapsed}
                aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                onClick={toggleSidebar}
              >
                <PanelLeft size={18} strokeWidth={1.8} aria-hidden="true" />
              </button>
              {active.href === "/housing" ? (
                <strong className="ht-crumb-root" aria-current="page">
                  Workspace
                </strong>
              ) : (
                <>
                  <Link className="ht-crumb-root" href={to("/housing")}>
                    Workspace
                  </Link>
                  <ChevronRight size={15} className="ht-crumb-chevron" aria-hidden="true" />
                  <strong aria-current="page">{active.label}</strong>
                </>
              )}
            </div>
            <div className="ht-topbar-actions">
              <Link
                aria-label="Settings and help"
                className="ht-icon ht-help"
                href={to("/housing/settings")}
              >
                <CircleHelp size={19} />
              </Link>
              <span className="ht-avatar" aria-label="Housing workspace">
                HT
              </span>
            </div>
          </header>
          <main id="main" tabIndex={-1} className="ht-content">
            {children}
          </main>
        </div>
      </div>
    </HousingWorkspace>
  );
}
