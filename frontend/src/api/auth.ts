import request from "./request";
import type { LoginPayload, LoginResponse, UserInfo } from "../types";
import { clearAuthStorage, getStoredToken, getStoredUser, saveAuthSession } from "./session";

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  const { data } = await request.post<LoginResponse>("/api/auth/login", payload);
  return data;
}

export async function fetchCurrentUser(): Promise<UserInfo> {
  const { data } = await request.get<UserInfo>("/api/auth/me");
  return data;
}

export { clearAuthStorage, getStoredToken, getStoredUser, saveAuthSession };
