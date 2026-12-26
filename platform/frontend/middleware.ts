import { NextRequest, NextResponse } from "next/server";

// The app has no login: it trusts whoever can reach it, which is meant to be the person at this
// computer. Listening on localhost is not enough, because any website open in the same browser can
// also send requests to localhost. Two checks keep them out.
const LOCAL_HOST = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/i;

export function middleware(req: NextRequest) {
  // A site can point its own domain name at 127.0.0.1 and then read the app as if it were its own.
  const host = req.headers.get("host") ?? "";
  if (!LOCAL_HOST.test(host)) return refuse("Open Tetra at http://localhost.");

  // Browsers attach Origin to every cross-site write. Tools such as curl send none.
  const origin = req.headers.get("origin");
  const reads = req.method === "GET" || req.method === "HEAD";
  if (!reads && origin !== null && origin !== `http://${host}`) return refuse("Another website tried to change Tetra.");

  return NextResponse.next();
}

function refuse(detail: string) {
  return NextResponse.json({ detail }, { status: 403 });
}
