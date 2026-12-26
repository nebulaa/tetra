import { NextRequest } from "next/server";
import { forward } from "../../lib/proxy";

// Browser calls to /api/* are passed to the API service, which is not exposed to the host.
async function proxy(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }): Promise<Response> {
  const { path } = await params;
  return forward(req, `/api/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`);
}

export const dynamic = "force-dynamic";
export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE, proxy as PATCH };
