import axiosClient from "./axiosClient";

export const alertApi = {
  list: () => axiosClient.get("/alerts"),
  detail: (id) => axiosClient.get(`/alerts/${id}`),
  resolve: (id) => axiosClient.patch(`/alerts/${id}/resolve`)
};

