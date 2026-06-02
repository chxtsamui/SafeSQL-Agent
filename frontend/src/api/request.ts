import axios from "axios";
import { message } from "antd";

import { clearAuthStorage, getStoredToken } from "./session";

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  timeout: 30000,
});

request.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

request.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const apiMessage =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "请求失败";

    if (status === 401) {
      clearAuthStorage();
      message.error("登录已失效，请重新登录。");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    } else if (error.code === "ECONNABORTED") {
      message.error("查询超时，后端可能仍在执行，请稍后重试。");
    } else {
      message.error(apiMessage);
    }

    return Promise.reject(error);
  },
);

export default request;
