import type { NextRequest } from "next/server";

const API_BASE = process.env.API_BASE_URL ?? "http://api:8000";

// Headers that describe one hop's framing; fetch has already decoded the body.
const DROP = new Set(["content-encoding", "content-length", "transfer-encoding", "connection", "keep-alive"]);

export async function forward(req: NextRequest, path: string): Promise<Response> {
  const headers = new Headers();
  for (const name of ["content-type", "accept"]) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  const hasBody = req.method !== "GET" && req.method !== "HEAD";

  let upstream: Response;
  try {
    upstream = await fetch(`${API_BASE}${path}`, {
      method: req.method,
      headers,
      cache: "no-store",
      ...(hasBody ? { body: req.body, duplex: "half" } : {}),
    } as RequestInit);
  } catch {
    return Response.json({ detail: "The Tetra API is not reachable. Is it still starting?" }, { status: 502 });
  }

  const out = new Headers();
  upstream.headers.forEach((value, name) => {
    if (!DROP.has(name)) out.set(name, value);
  });
  // The body is passed through as a stream, so Oracle's answer arrives as it is written.
  return new Response(upstream.body, { status: upstream.status, headers: out });
}
