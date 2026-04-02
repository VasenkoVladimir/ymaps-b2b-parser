const API_BASE_URL = "http://localhost:8000/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export type Job = {
  id: number;
  status: string;
  keywords_json: string[];
  categories_json: string[];
  region: string;
  city: string;
  max_results: number | null;
  max_scrolls: number;
  open_each_card: boolean;
  save_raw_html: boolean;
  headless: boolean;
  interactive: boolean;
  delay_min_ms: number;
  delay_max_ms: number;
  progress_current: number;
  progress_total: number | null;
  last_message: string | null;
  error_message: string | null;
  created_at: string;
};

export type Organization = {
  id: number;
  title: string;
  primary_category: string | null;
  address_full: string | null;
  city: string | null;
  region: string | null;
  phones_json: string[];
  websites_json: string[];
  rating: number | null;
  reviews_count: number | null;
  source_url: string | null;
  description: string | null;
  all_categories_json: string[];
  raw_html_path: string | null;
};

export type CategoryPreset = {
  id: number;
  name: string;
  categories_json: string[];
  description: string | null;
};

export type SettingsPayload = {
  app_name: string;
  app_env: string;
  playwright_browser: string;
  playwright_timeout_ms: number;
  exports_dir: string;
  artifacts_dir: string;
  logs_dir: string;
};

export type ExportResponse = {
  file_name: string;
  format: "csv" | "jsonl";
  path: string;
};

export async function fetchJobs(): Promise<{ items: Job[]; total: number }> {
  return request("/jobs");
}

export async function createJob(payload: Record<string, unknown>): Promise<Job> {
  return request("/jobs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchOrganizations(jobId?: string): Promise<Organization[]> {
  const search = jobId ? `?job_id=${jobId}` : "";
  return request(`/organizations${search}`);
}

export async function fetchOrganization(id: string): Promise<Organization> {
  return request(`/organizations/${id}`);
}

export async function fetchSettings(): Promise<SettingsPayload> {
  return request("/settings");
}

export async function fetchCategoryPresets(): Promise<CategoryPreset[]> {
  return request("/category-presets");
}

export async function createExport(format: "csv" | "jsonl", jobId?: number): Promise<ExportResponse> {
  return request("/exports", {
    method: "POST",
    body: JSON.stringify({ format, job_id: jobId ?? null }),
  });
}
