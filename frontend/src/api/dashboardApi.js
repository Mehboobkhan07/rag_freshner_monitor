import axiosClient from "./axiosClient";

export const dashboardApi = {
  summary: () => axiosClient.get("/dashboard/summary"),
  trends: () => axiosClient.get("/dashboard/freshness-trends"),
  retrievalHealth: () => axiosClient.get("/dashboard/retrieval-health")
};

