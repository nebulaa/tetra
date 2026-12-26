import type { Metadata } from "next";
import Link from "next/link";
import { getAiStatus, getRange } from "../lib/api";
import RangeRoom from "../components/RangeRoom";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Break an assistant" };

export default async function RangePage() {
  const [info, ai] = await Promise.all([getRange(), getAiStatus()]);
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <header>
        <p className="mb-2 text-sm text-neutral-500"><Link href="/track/ai" className="hover:text-accent-400">AI Security</Link></p>
        <h1 className="page-title">Break an assistant</h1>
        <p className="mt-2 text-sm text-neutral-400">It answers support tickets alone, with tools for bookings, email and refunds. All pretend.</p>
      </header>
      <RangeRoom info={info} available={ai.available} />
    </div>
  );
}
