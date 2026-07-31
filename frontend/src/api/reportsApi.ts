import apiClient from './client';

export interface ReportFilters {
  start_date?: string;
  end_date?: string;
  product_id?: string;
  batch_number?: string;
  category?: string;
  risk_level?: string;
  status?: string;
}

export interface DashboardReportResponse {
  kpis: {
    total_complaints: number;
    open_complaints: number;
    closed_complaints: number;
    critical_complaints: number;
    needs_review: number;
    avg_resolution_days: number;
    avg_ai_confidence: number;
  };
  trends: Array<{ date: string; count: number }>;
  categories: Array<{ name: string; count: number }>;
  products: Array<{ id: string; name: string; count: number; open: number; closed: number; critical: number; review: number }>;
  batches: Array<{ batch: string; product: string; count: number; critical: number }>;
  risks: Array<{ name: string; count: number }>;
  root_causes: Array<{ name: string; count: number }>;
  capa: Array<{ name: string; count: number }>;
  statuses: Array<{ name: string; count: number }>;
}

export const reportsApi = {
  getDashboard: (filters: ReportFilters) => {
    return apiClient.get<DashboardReportResponse>('/reports/dashboard', { params: filters });
  }
};
