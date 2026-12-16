// Same-origin proxy from Classic and Chess to the local Kev runtime (KEV_API, default http://127.0.0.1:8009).
// It replaces a plain rewrite so the server can add the runtime's bearer key: the browser never sees the key, and
// only this app's own loopback pages can use it (localOriginFailure). Only the System One routes under
// src/app/kev/v1/ exist, one route file each, so nothing else is forwarded.
import { localOriginFailure } from "@/lib/workbench/local-origin";
import { KEV_API, runtimeAuthHeaders } from "@/lib/kev-runtime";

export type KevRoute = "v1/models" | "v1/systemone" | "v1/systemone/permute" | "v1/systemone/separate";
const MAX_BODY_BYTES = 10_000_000;
const TIMEOUT_MS = 300_000;

function failure(status: number, category: string, message: string): Response {
  return Response.json({ error: { category, message } }, { status, headers: { "Cache-Control": "no-store" } });
}

export async function forwardToRuntime(request: Request, method: "GET" | "POST", route: KevRoute): Promise<Response> {
  const local = localOriginFailure(request, method === "POST");
  if (local) return failure(403, local.category, local.message);

  const headers: Record<string, string> = { ...runtimeAuthHeaders() };
  let body: string | undefined;
  if (method === "POST") {
    body = await request.text();
    if (Buffer.byteLength(body, "utf8") > MAX_BODY_BYTES) return failure(413, "invalid_input", "Request is larger than the 10 MB limit.");
    headers["content-type"] = "application/json";
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${KEV_API}/${route}`, { method, headers, body, cache: "no-store", signal: AbortSignal.timeout(TIMEOUT_MS) });
  } catch {
    return failure(502, "runtime_unavailable", `No Kev runtime answered at ${KEV_API}. Load a model in the workbench (or run bin/kev open), then retry.`);
  }
  return new Response(await upstream.arrayBuffer(), {
    status: upstream.status,
    headers: {
      "Cache-Control": "no-store",
      "content-type": upstream.headers.get("content-type") ?? "application/json",
    },
  });
}

