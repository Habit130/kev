import { forwardToRuntime } from "@/lib/kev-proxy";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: Request): Promise<Response> {
  return forwardToRuntime(request, "GET", "v1/models");
}
