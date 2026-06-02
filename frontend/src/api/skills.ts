import request from "./request";
import type { SkillListResponse } from "../types";

export async function fetchSkills(): Promise<SkillListResponse> {
  const { data } = await request.get<SkillListResponse>("/api/skills");
  return data;
}
