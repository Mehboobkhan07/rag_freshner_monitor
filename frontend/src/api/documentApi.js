import axiosClient from "./axiosClient";

export const documentApi = {
  list: () => axiosClient.get("/documents"),
  detail: (id) => axiosClient.get(`/documents/${id}`),
  issues: (id) => axiosClient.get(`/documents/${id}/issues`),
  upload: ({ file, url, title }) => {
    const form = new FormData();
    if (file) form.append("file", file);
    if (url) form.append("url", url);
    if (title) form.append("title", title);
    return axiosClient.post("/documents/upload", form);
  },
  reindex: (id) => axiosClient.post(`/documents/${id}/reindex`),
  remove: (id) => axiosClient.delete(`/documents/${id}`)
};
