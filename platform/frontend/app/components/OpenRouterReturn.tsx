"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { send } from "./SettingsForms";

export default function OpenRouterReturn({ code, next, retry }: { code: string; next: string; retry: string }) {
  const router = useRouter();
  const [error, setError] = useState(code ? "" : "OpenRouter did not finish the sign-in.");
  const sent = useRef(false); // the code works once, and React may run effects twice

  useEffect(() => {
    if (!code || sent.current) return;
    sent.current = true;
    (async () => {
      try {
        await send("/api/ai/openrouter/finish", "POST", { code });
        const test = await send("/api/ai/test", "POST");
        if (!test.ok) throw new Error(test.detail);
        router.replace(next);
        router.refresh();
      } catch (err) {
        setError(err instanceof Error ? err.message : "The sign-in did not finish.");
      }
    })();
  }, [code, next, router]);

  return (
    <div className="mx-auto max-w-xl py-16">
      {error ? (
        <>
          <p role="alert" className="text-lg text-red-300">{error}</p>
          <Link href={retry} className="btn-quiet mt-6">Back</Link>
        </>
      ) : (
        <p role="status" className="text-lg text-neutral-200">Connecting…</p>
      )}
    </div>
  );
}
