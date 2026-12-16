// Server-side only: where the machine's Kev runtime answers and the bearer key it requires.
// `bin/kev open` (and a workbench Load) serves one model at http://127.0.0.1:8009 and writes its key once to
// .local/consumer-runtime/api-key (0600). Never import this from a client component: the key must not reach a browser.
import { lstatSync, readFileSync } from "node:fs";
import path from "node:path";

const PROJECT_ROOT = path.resolve(process.cwd(), "..");
const KEY_FILE = path.join(PROJECT_ROOT, ".local", "consumer-runtime", "api-key");

export const KEV_API = process.env.KEV_API ?? "http://127.0.0.1:8009";

/** The runtime's API key: KEV_API_KEY when set, else the managed runtime's key file, else null (an open server). */
export function runtimeApiKey(): string | null {
  const fromEnv = process.env.KEV_API_KEY?.trim();
  if (fromEnv) return fromEnv;
  try {
    const info = lstatSync(KEY_FILE);
    if (!info.isFile() || (info.mode & 0o077) !== 0) return null;
    const key = readFileSync(KEY_FILE, "utf8").trim();
    return key && !/\s/.test(key) ? key : null;
  } catch {
    return null;
  }
}

/** Headers that authorize one request to the runtime; empty when no key is configured. */
export function runtimeAuthHeaders(): Record<string, string> {
  const key = runtimeApiKey();
  return key ? { authorization: `Bearer ${key}` } : {};
}
