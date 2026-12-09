"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown } from "lucide-react";
import { useEffect, useRef, useState, type ElementType } from "react";

export interface DropdownNavLink {
  label: string;
  description: string;
  href: string;
  icon: ElementType;
}

export interface DropdownNavGroup {
  title: string;
  items: DropdownNavLink[];
}

export interface DropdownNavItem {
  id: number;
  label: string;
  href?: string;
  subMenus?: DropdownNavGroup[];
}

interface DropdownNavigationProps {
  navItems: DropdownNavItem[];
  ariaLabel: string;
}

export function DropdownNavigation({ navItems, ariaLabel }: DropdownNavigationProps) {
  const pathname = usePathname();
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [hovered, setHovered] = useState<number | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onPointerDown(event: PointerEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpenMenu(null);
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpenMenu(null);
    }
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  return (
    <div className="dropdown-navigation" ref={rootRef}>
      <nav aria-label={ariaLabel}>
        <ul className="dropdown-navigation-list">
          {navItems.map((item) => {
            const expanded = openMenu === item.label;
            const hasMenu = Boolean(item.subMenus?.length);
            return (
              <li
                className="dropdown-navigation-item"
                key={item.id}
                onMouseEnter={() => { setHovered(item.id); if (hasMenu) setOpenMenu(item.label); }}
                onMouseLeave={() => { setHovered(null); setOpenMenu((open) => open === item.label ? null : open); }}
              >
                {hasMenu ? (
                  <button
                    type="button"
                    className="dropdown-navigation-trigger"
                    aria-expanded={expanded}
                    aria-controls={`dropdown-panel-${item.id}`}
                    onKeyDown={(event) => {
                      if (event.key === "ArrowDown" || event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        setOpenMenu(item.label);
                        window.requestAnimationFrame(() => rootRef.current?.querySelector<HTMLAnchorElement>(`#dropdown-panel-${item.id} a`)?.focus());
                      }
                    }}
                    onClick={() => setOpenMenu((open) => open === item.label ? null : item.label)}
                    onFocus={() => setHovered(item.id)}
                  >
                    <span>{item.label}</span>
                    <ChevronDown className={expanded ? "dropdown-chevron is-open" : "dropdown-chevron"} aria-hidden="true" />
                    {(hovered === item.id || expanded) && <motion.span className="dropdown-hover-pill" layoutId="medisense-nav-hover" />}
                  </button>
                ) : (
                  <Link className="dropdown-navigation-trigger" href={item.href ?? "/"} aria-current={item.href === pathname ? "page" : undefined} onFocus={() => setHovered(item.id)}>
                    <span>{item.label}</span>
                    {(hovered === item.id) && <motion.span className="dropdown-hover-pill" layoutId="medisense-nav-hover" />}
                  </Link>
                )}

                <AnimatePresence>
                  {expanded && hasMenu && (
                    <motion.div
                      id={`dropdown-panel-${item.id}`}
                      className="dropdown-navigation-panel"
                      initial={{ opacity: 0, y: 7, scale: 0.98 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 5, scale: 0.99 }}
                      transition={{ duration: 0.16, ease: "easeOut" }}
                    >
                      {item.subMenus?.map((group) => (
                        <section className="dropdown-navigation-group" key={group.title}>
                          <h3>{group.title}</h3>
                          <ul>
                            {group.items.map((entry) => {
                              const Icon = entry.icon;
                              return (
                                <li key={entry.href}>
                                  <Link href={entry.href} className="dropdown-navigation-entry" aria-current={entry.href.split("#", 1)[0] === pathname ? "page" : undefined} onClick={() => setOpenMenu(null)}>
                                    <span className="dropdown-navigation-icon"><Icon aria-hidden="true" /></span>
                                    <span className="dropdown-navigation-copy"><strong>{entry.label}</strong><small>{entry.description}</small></span>
                                  </Link>
                                </li>
                              );
                            })}
                          </ul>
                        </section>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}
