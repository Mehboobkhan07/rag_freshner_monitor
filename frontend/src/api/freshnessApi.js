import axiosClient from "./axiosClient";

export const freshnessApi = {
  scan: (id) => axiosClient.post(`/freshness/scan/${id}`),
  scanAll: () => axiosClient.post("/freshness/scan-all"),
  status: (id) => axiosClient.get(`/freshness/status/${id}`)
};

