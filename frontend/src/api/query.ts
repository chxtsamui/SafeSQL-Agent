import request from "./request";
import type { QueryResponse } from "../types";

export async function runQuery(question: string): Promise<QueryResponse> {
  const { data } = await request.post<QueryResponse>(
    "/api/query",
    { question },
    {
      timeout: 90000,
    },
  );
  return data;
}
