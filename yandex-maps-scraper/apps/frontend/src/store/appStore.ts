import { useEffect, useState } from "react";
import {
  CategoryPreset,
  Job,
  Organization,
  SettingsPayload,
  fetchCategoryPresets,
  fetchJobs,
  fetchOrganizations,
  fetchSettings,
} from "../api/client";

export function useJobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchJobs()
      .then((data) => setJobs(data.items))
      .finally(() => setLoading(false));
  }, []);

  return { jobs, loading, setJobs };
}

export function useOrganizations(jobId?: string) {
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOrganizations(jobId)
      .then(setOrganizations)
      .finally(() => setLoading(false));
  }, [jobId]);

  return { organizations, loading };
}

export function useSettings() {
  const [settings, setSettings] = useState<SettingsPayload | null>(null);

  useEffect(() => {
    fetchSettings().then(setSettings);
  }, []);

  return settings;
}

export function useCategoryPresets() {
  const [presets, setPresets] = useState<CategoryPreset[]>([]);

  useEffect(() => {
    fetchCategoryPresets().then(setPresets);
  }, []);

  return presets;
}

