export const reportsApi = {
  url: (id: string, format: 'json' | 'html' | 'pdf') => `/api/v1/scans/${id}/reports/${format}`,
};
