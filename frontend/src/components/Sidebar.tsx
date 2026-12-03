"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { ComponentType, SVGProps } from "react";

import {
  BoxIcon,
  ChatIcon,
  GlobeIcon,
  GridIcon,
  ListIcon,
  LogoutIcon,
  PanelIcon,
  UsersIcon,
  WalletIcon,
} from "@/components/icons";
import type { Role } from "@/lib/api";
import { authClient } from "@/lib/auth-client";

type Icon = ComponentType<SVGProps<SVGSVGElement>>;
type Item = { href: string; label: string; icon: Icon };

const SELLER_NAV: Item[] = [
  { href: "/seller", label: "Ringkasan", icon: GridIcon },
  { href: "/seller/assistant", label: "Percakapan", icon: ChatIcon },
  { href: "/seller/products", label: "Produk", icon: BoxIcon },
  { href: "/seller/markets", label: "Pasar", icon: GlobeIcon },
];

const OPERATOR_NAV: Item[] = [
  { href: "/operator", label: "Ringkasan", icon: GridIcon },
  { href: "/operator/sellers", label: "Seller", icon: UsersIcon },
  { href: "/operator/budgets", label: "Budget LLM", icon: WalletIcon },
  { href: "/operator/audit", label: "Audit log", icon: ListIcon },
];

function isActive(pathname: string, href: string): boolean {
  if (href === "/seller" || href === "/operator") return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function Sidebar({ role, name }: { role: Role; name: string }) {
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const nav = role === "platform_admin" ? OPERATOR_NAV : SELLER_NAV;
  const home = role === "platform_admin" ? "/operator" : "/seller";

  useEffect(() => {
    setCollapsed(window.localStorage.getItem("ea.sidebar") === "collapsed");
  }, []);

  const toggle = () => {
    setCollapsed((current) => {
      const next = !current;
      window.localStorage.setItem("ea.sidebar", next ? "collapsed" : "full");
      return next;
    });
  };

  const logout = async () => {
    await authClient.signOut();
    router.replace("/login");
    router.refresh();
  };

  return (
    <aside className={`sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="sidebar-top">
        <button
          className="sidebar-toggle"
          type="button"
          onClick={toggle}
          aria-label={collapsed ? "Buka sidebar" : "Ciutkan sidebar"}
          aria-expanded={!collapsed}
        >
          <PanelIcon />
        </button>
        <Link className="brand-wordmark" href={home} aria-label="Export Agent">
          Export Agent
        </Link>
      </div>

      <nav className="sidebar-nav" aria-label="Navigasi utama">
        {nav.map((item) => {
          const active = isActive(pathname, item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-link ${active ? "active" : ""}`}
              aria-label={item.label}
              aria-current={active ? "page" : undefined}
            >
              <Icon className="nav-icon" />
              <span className="nav-label">{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <p className="sidebar-user">{name}</p>
        <button className="button sidebar-logout" type="button" onClick={logout}>
          <LogoutIcon />
          <span className="nav-label">Keluar</span>
        </button>
      </div>
    </aside>
  );
}
