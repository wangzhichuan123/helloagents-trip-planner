import axios from "axios";
import type {
  RecommendationResponse,
  TripFormData,
  TripPlan,
  TripPlanResponse,
} from "@/types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000, // 2分钟超时
  headers: {
    "Content-Type": "application/json",
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    console.log("发送请求:", config.method?.toUpperCase(), config.url);
    return config;
  },
  (error) => {
    console.error("请求错误:", error);
    return Promise.reject(error);
  },
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    console.log("收到响应:", response.status, response.config.url);
    return response;
  },
  (error) => {
    console.error("响应错误:", error.response?.status, error.message);
    return Promise.reject(error);
  },
);

/**
 * 生成旅行计划
 */
export async function generateTripPlan(
  formData: TripFormData,
): Promise<TripPlanResponse> {
  try {
    const response = await apiClient.post<TripPlanResponse>(
      "/api/trip/plan",
      formData,
    );
    return response.data;
  } catch (error: any) {
    console.error("生成旅行计划失败:", error);
    throw new Error(
      error.response?.data?.detail || error.message || "生成旅行计划失败",
    );
  }
}

export async function getRecommendedPlaces(payload: {
  city: string;
  preferences: string[];
  budget_level: string;
  travel_companions: string;
  source?: "local" | "xiaohongshu" | "hybrid";
  limit?: number;
}): Promise<RecommendationResponse> {
  try {
    const response = await apiClient.post<RecommendationResponse>(
      "/api/poi/recommendations",
      payload,
    );
    return response.data;
  } catch (error: any) {
    console.error("获取推荐地点失败:", error);
    throw new Error(
      error.response?.data?.detail || error.message || "获取推荐地点失败",
    );
  }
}

export async function getPlacePhoto(name: string): Promise<string | null> {
  try {
    const response = await apiClient.get("/api/poi/photo", {
      params: { name },
    });
    return response.data?.data?.photo_url || null;
  } catch (error) {
    console.error("获取地点图片失败:", error);
    return null;
  }
}

export interface TripPlanStreamEvent {
  type: "progress" | "chunk" | "result" | "error" | "log";
  step?: string;
  progress?: number;
  message?: string;
  content?: string;
  data?: TripPlan;
  level?: "info" | "success" | "warning" | "error";
  title?: string;
  detail?: string;
}

interface StreamHandlers {
  onEvent?: (event: TripPlanStreamEvent) => void;
}

export async function generateTripPlanStream(
  formData: TripFormData,
  handlers: StreamHandlers = {},
): Promise<TripPlanResponse> {
  const response = await fetch(`${API_BASE_URL}/api/trip/plan/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify(formData),
  });

  if (!response.ok) {
    throw new Error(`请求失败: ${response.status}`);
  }

  if (!response.body) {
    throw new Error("浏览器不支持流式响应");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalData: TripPlan | undefined;

  const emitEvent = (rawEvent: string) => {
    const lines = rawEvent.split("\n");
    let eventName = "message";
    const dataLines: string[] = [];

    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }

    if (!dataLines.length) {
      return;
    }

    const parsed = JSON.parse(dataLines.join("\n")) as TripPlanStreamEvent;
    parsed.type = (parsed.type || eventName) as TripPlanStreamEvent["type"];

    handlers.onEvent?.(parsed);

    if (parsed.type === "error") {
      throw new Error(parsed.message || "流式生成失败");
    }

    if (parsed.type === "result" && parsed.data) {
      finalData = parsed.data;
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });

    let boundaryIndex = buffer.indexOf("\n\n");
    while (boundaryIndex !== -1) {
      const rawEvent = buffer.slice(0, boundaryIndex).trim();
      buffer = buffer.slice(boundaryIndex + 2);
      if (rawEvent) {
        emitEvent(rawEvent);
      }
      boundaryIndex = buffer.indexOf("\n\n");
    }

    if (done) {
      break;
    }
  }

  if (!finalData) {
    throw new Error("未收到完整的旅行计划结果");
  }

  return {
    success: true,
    message: "旅行计划生成成功",
    data: finalData,
  };
}

/**
 * 健康检查
 */
export async function healthCheck(): Promise<any> {
  try {
    const response = await apiClient.get("/health");
    return response.data;
  } catch (error: any) {
    console.error("健康检查失败:", error);
    throw new Error(error.message || "健康检查失败");
  }
}

export default apiClient;
