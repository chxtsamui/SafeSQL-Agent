import request from "./request";
import type {
  ApprovalActionPayload,
  ApprovalActionResponse,
  ApprovalListResponse,
  ApprovalStatusResponse,
} from "../types";

export async function fetchApprovals(): Promise<ApprovalListResponse> {
  const { data } = await request.get<ApprovalListResponse>("/api/approvals");
  return data;
}

export async function submitApproval(
  taskId: string,
  payload: ApprovalActionPayload,
): Promise<ApprovalActionResponse> {
  const { data } = await request.post<ApprovalActionResponse>(`/api/approval/${taskId}`, payload);
  return data;
}

export async function fetchApprovalStatus(taskId: string): Promise<ApprovalStatusResponse> {
  const { data } = await request.get<ApprovalStatusResponse>(`/api/approval/${taskId}`);
  return data;
}
