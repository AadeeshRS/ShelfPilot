import createClient from "openapi-fetch";
import type { components, paths } from "../generated/typescript/schema";

// openapi-fetch exposes JSON arrays as arrays throughout the decoded response.
type JsonArrays<T> = T extends readonly (infer Item)[] ? JsonArrays<Item>[] :
  T extends object ? { [K in keyof T]: JsonArrays<T[K]> } : T;
export type Wire = JsonArrays<components["schemas"]>;
export type SessionProvider = {
  accessToken: () => Promise<string | undefined>;
  refresh: (staleToken?: string) => Promise<string | undefined>;
};

export class ApiError extends Error {
  readonly status: number;
  readonly problem?: Wire["ErrorEnvelope"]["error"];

  constructor(status: number, problem?: Wire["ErrorEnvelope"]["error"]) {
    super(problem?.message ?? "Could not reach ShelfPilot. Check your connection and try again.");
    this.status = status;
    this.problem = problem;
  }
}

export function apiClient(baseUrl: string, session: SessionProvider) {
  let refresh: Promise<string | undefined> | undefined;
  return createClient<paths>({
    baseUrl,
    fetch: async (request) => {
      const token = await session.accessToken();
      if (token) request.headers.set("Authorization", `Bearer ${token}`);
      const retry = request.clone();
      const result = await fetch(request);
      if (result.status !== 401 || !token) return result;
      refresh ??= session.refresh(token).finally(() => { refresh = undefined; });
      const newToken = await refresh;
      if (!newToken) return result;
      retry.headers.set("Authorization", `Bearer ${newToken}`);
      return fetch(retry);
    },
  });
}

export type Client = ReturnType<typeof apiClient>;

export async function read<T>(request: Promise<{
  data?: T;
  error?: Wire["ErrorEnvelope"];
  response: Response;
}>): Promise<T> {
  let result;
  try {
    result = await request;
  } catch {
    throw new ApiError(0);
  }
  if (result.data !== undefined) return result.data;
  throw new ApiError(result.response.status, result.error?.error);
}

export function reason(scan: Wire["Scan"]) {
  const codes = scan.evidence_metadata?.quality_reason_codes ?? [];
  if (codes.includes("UNSUPPORTED_FIXTURE")) return "Photo uploaded. This demo analyzes the supplied sample images.";
  if (codes.includes("INCOMPLETE_COVERAGE")) return "Shelf coverage is incomplete. Retake from farther back.";
  if (codes.includes("ALIGNMENT_UNRELIABLE")) return "The sample and shelf layout do not align. Check the selected shelf and its planogram.";
  if (scan.status === "FAILED") return "Scan processing failed. Capture a new photo to retry.";
  return null;
}

export function boxPercent([x1, y1, x2, y2]: number[]) {
  return {
    left: `${x1 * 100}%` as const,
    top: `${y1 * 100}%` as const,
    width: `${(x2 - x1) * 100}%` as const,
    height: `${(y2 - y1) * 100}%` as const,
  };
}
