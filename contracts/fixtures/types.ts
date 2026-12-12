import type { components, operations } from "../generated/typescript/schema";

type TaskUpdate = operations["updateTask"]["requestBody"]["content"]["application/json"];
type Scan = components["schemas"]["Scan"];

export const taskChanges = [
  { assignee_user_id: null },
  { status: "IN_PROGRESS", note: "Started" },
  { status: "IN_PROGRESS", assignee_user_id: "00000000-0000-4000-8000-000000000004" },
] satisfies TaskUpdate[];

// @ts-expect-error A note alone supplies no task change.
export const noTaskChange: TaskUpdate = { note: "Checked" };

export const pendingResult = {
  quality_status: null,
  inference_source: null,
  evidence_metadata: null,
} satisfies Pick<Scan, "quality_status" | "inference_source" | "evidence_metadata">;
