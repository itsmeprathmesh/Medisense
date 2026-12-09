"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

export interface SlideTabItem {
  href: string;
  label: string;
  current?: boolean;
}

interface SlideTabsProps {
  items: SlideTabItem[];
  ariaLabel: string;
  className?: string;
}

interface IndicatorPosition {
  left: number;
  width: number;
  opacity: number;
}

export function SlideTabs({ items, ariaLabel, className = "" }: SlideTabsProps) {
  const pathname = usePathname();
  const listRef = useRef<HTMLUListElement>(null);
  const tabRefs = useRef<Array<HTMLAnchorElement | null>>([]);
  const [position, setPosition] = useState<IndicatorPosition>({ left: 0, width: 0, opacity: 0 });
  const activeIndex = Math.max(0, items.findIndex((item) => item.current));

  const positionIndicator = useCallback((index: number) => {
    const tab = tabRefs.current[index];
    const list = listRef.current;
    if (!tab || !list) return;
    const listBounds = list.getBoundingClientRect();
    const tabBounds = tab.getBoundingClientRect();
    setPosition({ left: tabBounds.left - listBounds.left + list.scrollLeft, width: tabBounds.width, opacity: 1 });
  }, []);

  useEffect(() => {
    const frame = window.requestAnimationFrame(() => positionIndicator(activeIndex));
    const handleResize = () => positionIndicator(activeIndex);
    window.addEventListener("resize", handleResize);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("resize", handleResize);
    };
  }, [activeIndex, pathname, positionIndicator]);

  return (
    <nav className={`slide-tabs-nav ${className}`} aria-label={ariaLabel}>
      <ul
        ref={listRef}
        className="slide-tabs-list"
        onMouseLeave={() => positionIndicator(activeIndex)}
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) positionIndicator(activeIndex);
        }}
      >
        <li className="slide-tabs-indicator" aria-hidden="true" style={position} />
        {items.map((item, index) => (
          <li className="slide-tabs-item" key={item.href}>
            <Link
              href={item.href}
              ref={(element) => { tabRefs.current[index] = element; }}
              className="slide-tabs-link"
              aria-current={item.current ? "page" : undefined}
              onMouseEnter={() => positionIndicator(index)}
              onFocus={() => positionIndicator(index)}
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
