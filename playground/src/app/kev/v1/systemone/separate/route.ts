import { forwardToRuntime } from "@/lib/kev-proxy";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(request: Request): Promise<Response> {
  return forwardToRuntime(request, "POST", "v1/systemone/separate");
}
