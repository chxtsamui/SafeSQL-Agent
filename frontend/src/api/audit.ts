import request from "./request";
import type { AuditLogListResponse } from "../types";

export async function fetchAuditLogs(): Promise<AuditLogListResponse> {
  const { data } = await request.get<AuditLogListResponse>("/api/audit");
  return data;
}
