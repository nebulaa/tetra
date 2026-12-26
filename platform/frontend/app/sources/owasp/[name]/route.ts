import { NextRequest } from "next/server";
import { forward } from "../../../lib/proxy";

// The OWASP cheat sheets shipped with the app, linked from topic resources.
export async function GET(req: NextRequest, { params }: { params: Promise<{ name: string }> }): Promise<Response> {
  const { name } = await params;
  return forward(req, `/sources/owasp/${encodeURIComponent(name)}`);
}

export const dynamic = "force-dynamic";
