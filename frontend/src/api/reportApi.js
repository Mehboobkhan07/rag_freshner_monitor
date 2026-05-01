import axiosClient from "./axiosClient";

export const reportApi = {
  list: () => axiosClient.get("/reports"),
  detail: (id) => axiosClient.get(`/reports/${id}`),
  byDocument: (id) => axiosClient.get(`/reports/document/${id}`)
};

