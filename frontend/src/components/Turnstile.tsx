"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";

type Props = {
  siteKey: string;
  onToken: (token: string) => void;
};

declare global {
  interface Window {
    turnstile?: {
      render: (element: HTMLElement, options: Record<string, unknown>) => string;
      remove: (widgetId: string) => void;
      reset: () => void;
    };
  }
}

export function Turnstile({ siteKey, onToken }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (window.turnstile) setLoaded(true);
  }, []);

  useEffect(() => {
    if (!loaded || !container.current || !window.turnstile) return;
    const widgetId = window.turnstile.render(container.current, {
      sitekey: siteKey,
      callback: onToken,
      "expired-callback": () => onToken(""),
    });
    return () => window.turnstile?.remove(widgetId);
  }, [loaded, siteKey, onToken]);

  return (
    <>
      <Script
        src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"
        strategy="afterInteractive"
        onLoad={() => setLoaded(true)}
      />
      <div ref={container} />
    </>
  );
}
