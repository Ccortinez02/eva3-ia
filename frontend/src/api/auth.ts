import client from "./client";
import type { User } from "../types";

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  const res = await client.post<LoginResponse>("/api/auth/login", { email, password });
  return res.data;
}

export async function getMe(): Promise<User> {
  const res = await client.get<User>("/api/auth/me");
  return res.data;
}

export async function logout(): Promise<void> {
  await client.post("/api/auth/logout");
}
