import axiosClient from "./axiosClient";

export const chatApi = {
  query: (payload) => axiosClient.post("/chat/query", payload)
};

