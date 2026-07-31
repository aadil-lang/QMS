import client from './client';

export interface ListComplaintsParams {
  page?: number;
  size?: number;
  sort_by?: string;
  sort_desc?: boolean;
  complaint_number?: string;
  status?: string;
  severity?: string;
}

export const complaintsApi = {
  list: (params: ListComplaintsParams = {}) =>
    client.get('/complaints', { params }),

  getById: (id: string) =>
    client.get(`/complaints/${id}`),

  update: (id: string, payload: any) =>
    client.put(`/complaints/${id}`, payload),

  upload: (formData: FormData) =>
    client.post('/upload', formData),

  getDashboardStats: async () => {
    const [total, critical, pendingReview] = await Promise.all([
      client.get('/complaints', { params: { page: 1, size: 1 } }),
      client.get('/complaints', { params: { page: 1, size: 1, severity: 'CRITICAL' } }),
      client.get('/complaints', { params: { page: 1, size: 1, status: 'UNDER_REVIEW' } }),
    ]);
    return {
      total: total.data.total ?? 0,
      critical: critical.data.total ?? 0,
      pendingReview: pendingReview.data.total ?? 0,
    };
  },
};

export const copilotApi = {
  chat: (messages: { role: string; content: string }[]) =>
    client.post('/copilot/chat', { messages }),

  extract: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return client.post('/copilot/extract', formData);
  },
};

export const reportsApi = {
  getDashboard: (params: any = {}) =>
    client.get('/reports/dashboard', { params }),
};
